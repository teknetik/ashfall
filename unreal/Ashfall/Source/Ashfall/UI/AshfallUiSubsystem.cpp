#include "UI/AshfallUiSubsystem.h"

#include "Blueprint/UserWidget.h"
#include "Dom/JsonObject.h"
#include "Dom/JsonValue.h"
#include "Engine/Engine.h"
#include "Engine/GameInstance.h"
#include "Engine/World.h"
#include "Game/AshfallGameLog.h"
#include "GameFramework/PlayerController.h"
#include "Player/AshfallPlayerController.h"
#include "TimerManager.h"
#include "UI/AshfallDialogueWidget.h"
#include "UI/AshfallHudWidget.h"
#include "UI/AshfallSystemWidget.h"
#include "Core/AshfallCommandLine.h"
#include "Kismet/GameplayStatics.h"
#include "UI/AshfallTradeWidget.h"
#include "UI/Anchor/AshfallAnchorWidget.h"
#include "Npc/AshfallBarkDirector.h"
#include "UI/AshfallInterfaceAudio.h"
#include "UI/AshfallSettings.h"
#include "UI/AshfallFonts.h"
#include "UI/Stations/AshfallStations.h"

#include UE_INLINE_GENERATED_CPP_BY_NAME(AshfallUiSubsystem)

UAshfallUiSubsystem* UAshfallUiSubsystem::Get(const UObject* WorldContext)
{
	const UWorld* World = GEngine && WorldContext ? GEngine->GetWorldFromContextObject(WorldContext, EGetWorldErrorMode::ReturnNull) : nullptr;
	return World ? World->GetSubsystem<UAshfallUiSubsystem>() : nullptr;
}

bool UAshfallUiSubsystem::DoesSupportWorldType(const EWorldType::Type WorldType) const
{
	return WorldType == EWorldType::Game || WorldType == EWorldType::PIE;
}

void UAshfallUiSubsystem::OnWorldBeginPlay(UWorld& InWorld)
{
	Super::OnWorldBeginPlay(InWorld);
	if (IsRunningDedicatedServer())
	{
		return;
	}
	CreateAttempts = 0;
	TryCreateWidgets();
}

void UAshfallUiSubsystem::TryCreateWidgets()
{
	UWorld* World = GetWorld();
	APlayerController* PC = World ? World->GetFirstPlayerController() : nullptr;
	if (!PC || !PC->IsLocalController())
	{
		// The player controller can arrive a frame after begin play; give it a short while.
		if (World && ++CreateAttempts < 120)
		{
			World->GetTimerManager().SetTimerForNextTick(FTimerDelegate::CreateUObject(this, &UAshfallUiSubsystem::TryCreateWidgets));
		}
		else
		{
			UE_LOG(LogAshfallGame, Warning, TEXT("No local player controller; the interface was not created."));
		}
		return;
	}
	OwningPlayer = PC;

	// Keys reach the controller's UI mapping (Escape, 1-6) whenever the open screen does not consume them itself (a
	// focused screen handles them in NativeOnKeyDown and stops them there, so one press never acts twice).
	if (AAshfallPlayerController* AshfallPC = Cast<AAshfallPlayerController>(PC))
	{
		NumberKeyHandle = AshfallPC->OnNumberKeyPressed.AddUObject(this, &UAshfallUiSubsystem::HandleNumberKey);
		CancelHandle = AshfallPC->OnCancelPressed.AddUObject(this, &UAshfallUiSubsystem::HandleCancel);
	}

	CreateScreens(PC);

	// Settings: push the saved values to the game once the player exists (Interface Scale, sensitivity, captions...).
	FAshfallSettings::Get().Apply(World);

	// Bark captions (people area): empty text hides; Side -1 / 0 / +1.
	if (UAshfallBarkDirector* Director = World->GetSubsystem<UAshfallBarkDirector>())
	{
		Barks = Director;
		CaptionHandle = Director->OnCaption.AddUObject(this, &UAshfallUiSubsystem::HandleCaption);
	}

	UAshfallSessionSubsystem* SessionSubsystem = UAshfallSessionSubsystem::Get(World);
	Session = SessionSubsystem;
	if (SessionSubsystem)
	{
		ModalHandle = SessionSubsystem->OnModalChanged.AddUObject(this, &UAshfallUiSubsystem::HandleModalChanged);
		ChangedHandle = SessionSubsystem->OnChanged.AddUObject(this, &UAshfallUiSubsystem::HandleSessionChanged);
		NoticeHandle = SessionSubsystem->OnNotice.AddUObject(this, &UAshfallUiSubsystem::HandleNotice);
		TradeHandle = SessionSubsystem->OnTradeFinished.AddUObject(this, &UAshfallUiSubsystem::HandleTradeFinished);
		QaHandle = SessionSubsystem->QaCommandExtensions.AddUObject(this, &UAshfallUiSubsystem::HandleQaExtension);
		ApplyModal(SessionSubsystem->GetModal());
	}
	else
	{
		// The session is a game-instance subsystem, so it exists before any world; missing means a real fault.
		UE_LOG(LogAshfallGame, Error, TEXT("No session subsystem; dialogue and trade screens are inert."));
	}

	// Start menu: always for players; under --athen-qa only with --athen-menu, so the existing checks start in play.
	if (!FAshfallCommandLine::HasSwitch(TEXT("athen-qa")) || FAshfallCommandLine::HasSwitch(TEXT("athen-menu")))
	{
		System->bHasSave = SessionSubsystem && SessionSubsystem->GetCore().HasSave();
		System->SaveSummary = SessionSubsystem ? SessionSubsystem->GetCore().Summary() : FString();
		System->Open(EAshfallSystemPage::Menu);
		UGameplayStatics::SetGamePaused(World, true);
		ApplyInputBlock();
	}
}

void UAshfallUiSubsystem::Deinitialize()
{
	if (UAshfallSessionSubsystem* SessionSubsystem = Session.Get())
	{
		SessionSubsystem->OnModalChanged.Remove(ModalHandle);
		SessionSubsystem->OnChanged.Remove(ChangedHandle);
		SessionSubsystem->OnNotice.Remove(NoticeHandle);
		SessionSubsystem->OnTradeFinished.Remove(TradeHandle);
		SessionSubsystem->QaCommandExtensions.Remove(QaHandle);
		// A modal left open across a map change would keep the next world blocked.
		if (SessionSubsystem->IsModalOpen())
		{
			SessionSubsystem->CloseModal();
		}
	}
	if (UAshfallBarkDirector* Director = Barks.Get())
	{
		Director->OnCaption.Remove(CaptionHandle);
	}
	if (AAshfallPlayerController* AshfallPC = Cast<AAshfallPlayerController>(OwningPlayer.Get()))
	{
		AshfallPC->OnNumberKeyPressed.Remove(NumberKeyHandle);
		AshfallPC->OnCancelPressed.Remove(CancelHandle);
	}
	if (Stations)
	{
		Stations->Remove();
	}
	Session.Reset();
	OwningPlayer.Reset();
	Super::Deinitialize();
}

void UAshfallUiSubsystem::HandleModalChanged(EAshfallModal Previous, EAshfallModal Current)
{
	ApplyModal(Current);
}

void UAshfallUiSubsystem::ApplyModal(EAshfallModal Modal)
{
	if (!Hud)
	{
		return;
	}
	Dialogue->SetVisibility(Modal == EAshfallModal::Dialogue ? ESlateVisibility::Visible : ESlateVisibility::Collapsed);
	TradeScreen->SetVisibility(Modal == EAshfallModal::Shop ? ESlateVisibility::Visible : ESlateVisibility::Collapsed);
	APlayerController* PC = OwningPlayer.Get();
	const EAshfallSystemPage Page = System->GetPage();
	if (Modal == EAshfallModal::Paused && Page == EAshfallSystemPage::None)
	{
		System->Open(EAshfallSystemPage::Pause);
	}
	else if (Modal != EAshfallModal::Paused && (Page == EAshfallSystemPage::Pause || ((Page == EAshfallSystemPage::Settings || Page == EAshfallSystemPage::Credits) && System->GetSettingsReturn() == EAshfallSystemPage::Pause)))
	{
		System->Open(EAshfallSystemPage::None);
	}
	if (Stations)
	{
		Stations->ApplyModal(Modal, LastModal);
	}
	ApplyInputBlock();
	// A conversation that opens starts without the last one's notice (a gift notice raised while it opens stays).
	if (Modal == EAshfallModal::Dialogue && LastModal != EAshfallModal::Dialogue)
	{
		Dialogue->ShowNotice(FString(), false);
	}
	// Interface cues (Unity CityAudio.Changed): stations and pause open/close with the system cues, other changes
	// (conversation) with the terminal click.
	// The Anchor (Inventory, Journal, Map) plays its own raise / project / app cues.
	const auto Personal = [](EAshfallModal M) { return M == EAshfallModal::Inventory || M == EAshfallModal::Journal || M == EAshfallModal::Map || M == EAshfallModal::Lattice || M == EAshfallModal::Slate; };
	if (Anchor)
	{
		Anchor->ApplyModal(Modal);
	}
	if (Modal != LastModal && (Personal(Modal) || Personal(LastModal)))
	{
		LastModal = Modal;
	}
	if (Modal != LastModal)
	{
		const bool bSystemNow = Modal == EAshfallModal::Shop || Modal == EAshfallModal::Paused;
		const bool bSystemBefore = LastModal == EAshfallModal::Shop || LastModal == EAshfallModal::Paused;
		AshfallInterfaceAudio::Play(Hud, bSystemNow ? EAshfallCue::SystemOpen : (Modal == EAshfallModal::None && bSystemBefore ? EAshfallCue::SystemClose : EAshfallCue::Confirmation));
		LastModal = Modal;
	}
	UpdateHudLayout();

	// Focus after the controller has set its input mode, so keys reach the open screen.
	switch (Modal)
	{
	case EAshfallModal::Dialogue:
		Dialogue->Refresh();
		Dialogue->SetUserFocus(PC);
		break;
	case EAshfallModal::Shop:
		TradeScreen->ResetForOpen();
		TradeScreen->SetUserFocus(PC);
		break;
	case EAshfallModal::Paused:
		System->SetUserFocus(PC);
		break;
	default:
		break;
	}
}

void UAshfallUiSubsystem::HandleSessionChanged()
{
	const UAshfallSessionSubsystem* SessionSubsystem = Session.Get();
	if (!SessionSubsystem || !Hud)
	{
		return;
	}
	if (SessionSubsystem->GetModal() == EAshfallModal::Dialogue)
	{
		Dialogue->Refresh();
	}
	else if (SessionSubsystem->GetModal() == EAshfallModal::Shop)
	{
		TradeScreen->Refresh();
	}
	if (Stations)
	{
		Stations->SessionChanged();
	}
}

void UAshfallUiSubsystem::HandleNotice(const FString& Text, const FString& Speaker)
{
	if (!Hud)
	{
		return;
	}
	const UAshfallSessionSubsystem* SessionSubsystem = Session.Get();
	if (Stations && Stations->ShowNotice(Text))
	{
		return;
	}
	if (SessionSubsystem && SessionSubsystem->GetModal() == EAshfallModal::Shop)
	{
		TradeScreen->ShowNotice(Text, false);
	}
	else if (SessionSubsystem && SessionSubsystem->GetModal() == EAshfallModal::Dialogue)
	{
		Dialogue->ShowNotice(Text, false);
	}
	else if (Anchor && Anchor->IsOpen())
	{
		Anchor->ShowNotice(Text, false);
	}
	else
	{
		Hud->ShowNotice(Text);
	}
}

void UAshfallUiSubsystem::HandleTradeFinished(bool bSucceeded)
{
	if (TradeScreen && Session.IsValid())
	{
		TradeScreen->ShowNotice(Session->GetLastNotice(), !bSucceeded);
		AshfallInterfaceAudio::Play(TradeScreen, bSucceeded ? EAshfallCue::Trade : EAshfallCue::Unavailable);
	}
}

void UAshfallUiSubsystem::CreateScreens(APlayerController* PC)
{
	Hud = CreateWidget<UAshfallHudWidget>(PC, UAshfallHudWidget::StaticClass(), TEXT("AshfallHud"));
	Dialogue = CreateWidget<UAshfallDialogueWidget>(PC, UAshfallDialogueWidget::StaticClass(), TEXT("AshfallDialogue"));
	TradeScreen = CreateWidget<UAshfallTradeWidget>(PC, UAshfallTradeWidget::StaticClass(), TEXT("AshfallTrade"));
	System = CreateWidget<UAshfallSystemWidget>(PC, UAshfallSystemWidget::StaticClass(), TEXT("AshfallSystem"));
	Anchor = CreateWidget<UAshfallAnchorWidget>(PC, UAshfallAnchorWidget::StaticClass(), TEXT("AshfallAnchor"));
	Hud->AddToViewport(0);
	Dialogue->AddToViewport(10);
	TradeScreen->AddToViewport(20);
	System->AddToViewport(30);
	Anchor->AddToViewport(15);
	Dialogue->SetVisibility(ESlateVisibility::Collapsed);
	TradeScreen->SetVisibility(ESlateVisibility::Collapsed);
	System->SetVisibility(ESlateVisibility::Collapsed);
	if (!Stations)
	{
		Stations = NewObject<UAshfallStations>(this);
	}
	Stations->Create(PC);
	TWeakObjectPtr<UAshfallUiSubsystem> Weak(this);
	Stations->SetScreenVisible = [Weak](const FString& Screen, bool bVisible)
	{
		UAshfallUiSubsystem* Self = Weak.Get();
		if (!Self) { return false; }
		const ESlateVisibility V = bVisible ? ESlateVisibility::SelfHitTestInvisible : ESlateVisibility::Collapsed;
		bool bAny = false;
		if (Screen == TEXT("trade") || Screen == TEXT("all")) { Self->TradeScreen->SetRenderOpacity(bVisible ? 1.f : 0.f); bAny = true; }
		if (Screen == TEXT("dialogue") || Screen == TEXT("all")) { Self->Dialogue->SetRenderOpacity(bVisible ? 1.f : 0.f); bAny = true; }
		if (Screen == TEXT("hud") || Screen == TEXT("all")) { Self->Hud->SetVisibility(V); bAny = true; }
		return bAny;
	};
	System->OnStartGame = [Weak](bool bContinue) { if (Weak.IsValid()) { Weak->StartGame(bContinue); } };
	System->OnResume = [Weak]() { if (Weak.IsValid() && Weak->Session.IsValid()) { Weak->Session->CloseModal(); } };
	System->OnRebuildRequested = [Weak]() { if (Weak.IsValid()) { Weak->bRecreatePending = true; Weak->RecreateScreens(); } };
}

void UAshfallUiSubsystem::RecreateScreens()
{
	APlayerController* PC = OwningPlayer.Get();
	if (!PC || !System)
	{
		return;
	}
	bRecreatePending = false;
	// Larger Text changes every type size: build the screens again, keeping the open page.
	const EAshfallSystemPage Page = System->GetPage();
	const EAshfallSystemPage Return = System->GetSettingsReturn();
	const int32 Tab = System->GetSettingsTab();
	const bool bHasSave = System->bHasSave;
	for (UAshfallWidgetBase* Screen : TArray<UAshfallWidgetBase*>{ Hud, Dialogue, TradeScreen, System, Anchor })
	{
		if (Screen)
		{
			Screen->RemoveFromParent();
		}
	}
	if (Stations)
	{
		Stations->Remove();
	}
	CreateScreens(PC);
	System->bHasSave = bHasSave;
	System->SetSettingsReturn(Return);
	System->SetSettingsTab(Tab);
	if (Page != EAshfallSystemPage::None)
	{
		System->Open(Page);
	}
	if (Session.IsValid())
	{
		ApplyModal(Session->GetModal());
	}
	if (Page == EAshfallSystemPage::Menu || (Page != EAshfallSystemPage::None && Return == EAshfallSystemPage::Menu))
	{
		Hud->SetLayout(EAshfallHudLayout::Hidden);
	}
	ApplyInputBlock();
}

void UAshfallUiSubsystem::StartGame(bool bContinue)
{
	if (!System)
	{
		return;
	}
	// The session already continued the save at start-up (or started fresh with --athen-new-game); Continue keeps that,
	// New Game (after the confirmation) starts again and keeps the old save as .previous.json.
	if (UAshfallSessionSubsystem* SessionSubsystem = Session.Get())
	{
		if (bContinue)
		{
			SessionSubsystem->ContinueGame();
		}
		else if (System->bHasSave)
		{
			SessionSubsystem->StartNewGame();
		}
	}
	System->Open(EAshfallSystemPage::None);
	AshfallInterfaceAudio::Play(Hud, EAshfallCue::SystemClose);
	UGameplayStatics::SetGamePaused(GetWorld(), false);
	ApplyInputBlock();
	UpdateHudLayout();
	if (Hud)
	{
		Hud->WakeAll();
	}
}

void UAshfallUiSubsystem::ApplyInputBlock()
{
	const bool bSession = Session.IsValid() && Session->GetModal() != EAshfallModal::None;
	const bool bSystem = System && System->GetPage() != EAshfallSystemPage::None;
	if (AAshfallPlayerController* AshfallPC = Cast<AAshfallPlayerController>(OwningPlayer.Get()))
	{
		AshfallPC->SetModalOpen(bSession || bSystem);
	}
	// A stations page (Lattice Jack grid, photo mode) blocks gameplay like a modal.
	if (Stations && Stations->IsPageOpen())
	{
		if (AAshfallPlayerController* PagePC = Cast<AAshfallPlayerController>(OwningPlayer.Get()))
		{
			PagePC->SetModalOpen(true);
		}
	}
	if (bSystem && System)
	{
		System->SetUserFocus(OwningPlayer.Get());
	}
	if (Hud && bSystem && !bSession)
	{
		Hud->SetLayout(EAshfallHudLayout::Hidden);
	}
}

void UAshfallUiSubsystem::HandleCaption(const FString& Speaker, const FString& Text, int32 Side)
{
	if (Hud)
	{
		Hud->ShowCaption(Speaker, Text, Side);
	}
}

void UAshfallUiSubsystem::UpdateHudLayout()
{
	if (!Hud || !Session.IsValid())
	{
		return;
	}
	if (System && System->GetPage() != EAshfallSystemPage::None && Session->GetModal() == EAshfallModal::None)
	{
		Hud->SetLayout(EAshfallHudLayout::Hidden);
		return;
	}
	if (Stations && Stations->HidesHud())
	{
		Hud->SetLayout(EAshfallHudLayout::Hidden);
		return;
	}
	if (Stations && Stations->IsPageOpen())
	{
		Hud->SetLayout(EAshfallHudLayout::Station);
		return;
	}
	switch (Session->GetModal())
	{
	case EAshfallModal::Dialogue: Hud->SetLayout(EAshfallHudLayout::Dialogue); break;
	case EAshfallModal::Shop: Hud->SetLayout(EAshfallHudLayout::Station); break;
	case EAshfallModal::Loot:
	case EAshfallModal::Stash:
	case EAshfallModal::Rest:
	case EAshfallModal::Fabricator: Hud->SetLayout(EAshfallHudLayout::Station); break;
	case EAshfallModal::Assembly: Hud->SetLayout(EAshfallHudLayout::Hidden); break;
	case EAshfallModal::Paused: Hud->SetLayout(EAshfallHudLayout::Window); break;
	case EAshfallModal::Inventory:
	case EAshfallModal::Journal:
	case EAshfallModal::Map:
	case EAshfallModal::Lattice:
	case EAshfallModal::Slate: Hud->SetLayout(EAshfallHudLayout::Device); break;
	default: Hud->SetLayout(EAshfallHudLayout::Play); break;
	}
}

bool UAshfallUiSubsystem::SelectChoiceByNumber(int32 Number)
{
	return Dialogue && Dialogue->SelectChoiceByNumber(Number);
}

void UAshfallUiSubsystem::HandleCancel()
{
	if (System && System->GetPage() != EAshfallSystemPage::None)
	{
		if (System->Back() || System->GetPage() == EAshfallSystemPage::Menu)
		{
			return;
		}
	}
	if (Stations && Stations->HandleCancel())
	{
		return;
	}
	if (UAshfallSessionSubsystem* SessionSubsystem = Session.Get())
	{
		SessionSubsystem->HandleCancel();
	}
}

void UAshfallUiSubsystem::HandleQaExtension(const FString& Name, const TSharedPtr<FJsonObject>& Args, bool& bHandled, FString& OutError)
{
	if (!bHandled && Name.StartsWith(TEXT("ui.")) && Stations)
	{
		bHandled = Stations->HandleQaCommand(Name, Args, OutError);
	}
}

void UAshfallUiSubsystem::AppendQaLayout(const TSharedRef<FJsonObject>& Layout) const
{
	TArray<TSharedPtr<FJsonValue>> Elements;
	const UAshfallWidgetBase* Screens[] = { System, Dialogue, TradeScreen, Hud };
	for (const UAshfallWidgetBase* Screen : Screens)
	{
		if (Screen)
		{
			Screen->AppendQaElements(Elements);
		}
	}
	if (Stations)
	{
		Stations->AppendQaElements(Elements);
	}
	if (Anchor)
	{
		Anchor->AppendQaAll(Elements);
		TSharedRef<FJsonObject> AnchorState = MakeShared<FJsonObject>();
		Anchor->AppendQaState(AnchorState);
		Layout->SetObjectField(TEXT("anchor"), AnchorState);
	}
	Layout->SetArrayField(TEXT("elements"), Elements);
	Layout->SetStringField(TEXT("units"), TEXT("viewport pixels; the interface is drawn at the UMG DPI scale x Interface Scale"));
	FString Focused;
	for (const UAshfallWidgetBase* Screen : Screens)
	{
		if (Screen && Focused.IsEmpty())
		{
			Focused = Screen->FocusedQaName();
		}
	}
	if (Focused.IsEmpty() && Stations)
	{
		Focused = Stations->FocusedQaName();
	}
	if (Stations)
	{
		TSharedRef<FJsonObject> StationState = MakeShared<FJsonObject>();
		Stations->AppendQaState(StationState);
		Layout->SetObjectField(TEXT("stations"), StationState);
	}
	Layout->SetStringField(TEXT("focused"), Focused);
	Layout->SetBoolField(TEXT("hasSave"), System && System->bHasSave);
	if (Hud)
	{
		TSharedRef<FJsonObject> HudState = MakeShared<FJsonObject>();
		Hud->AppendQaState(HudState);
		Layout->SetObjectField(TEXT("hud"), HudState);
	}
	const FAshfallSettings& S = FAshfallSettings::Get();
	TSharedRef<FJsonObject> Settings = MakeShared<FJsonObject>();
	Settings->SetNumberField(TEXT("master"), S.Master);
	Settings->SetBoolField(TEXT("muted"), S.bMuted);
	Settings->SetNumberField(TEXT("effects"), S.Effects);
	Settings->SetBoolField(TEXT("reducedMotion"), S.bReducedMotion);
	Settings->SetBoolField(TEXT("barkCaptions"), S.bBarkCaptions);
	Settings->SetNumberField(TEXT("sensitivity"), S.Sensitivity);
	Settings->SetBoolField(TEXT("invertY"), S.bInvertY);
	Settings->SetBoolField(TEXT("conversationCamera"), S.bConversationCamera);
	Settings->SetStringField(TEXT("interfaceMode"), S.Mode == EAshfallInterfaceMode::Full ? TEXT("Full") : TEXT("Adaptive"));
	Settings->SetBoolField(TEXT("largerText"), S.bLargerText);
	Settings->SetNumberField(TEXT("interfaceScale"), S.ScalePercent);
	Layout->SetObjectField(TEXT("settings"), Settings);
	TArray<TSharedPtr<FJsonValue>> Cues;
	for (const FString& Cue : AshfallInterfaceAudio::Recent())
	{
		Cues.Add(MakeShared<FJsonValueString>(Cue));
	}
	Layout->SetArrayField(TEXT("cues"), Cues);
	Layout->SetNumberField(TEXT("cuesLoaded"), AshfallInterfaceAudio::LoadedCount());
	Layout->SetBoolField(TEXT("fontsLoaded"), AshfallFonts::AreLoaded());
}
