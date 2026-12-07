#include "UI/Stations/AshfallStations.h"

#include "Blueprint/UserWidget.h"
#include "Dom/JsonObject.h"
#include "Dom/JsonValue.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"
#include "Kismet/GameplayStatics.h"
#include "Game/AshfallCraftingModel.h"
#include "Loot/AshfallLootDrops.h"
#include "Loot/AshfallSalvageCache.h"
#include "Player/AshfallPlayerController.h"
#include "UI/AshfallUiSubsystem.h"
#include "UI/Stations/AshfallBenchHudWidget.h"
#include "UI/Stations/AshfallFabricatorWidget.h"
#include "UI/Stations/AshfallGarageModalWidget.h"
#include "UI/Stations/AshfallGridWidget.h"
#include "UI/Stations/AshfallJobTerminalWidget.h"
#include "Vehicles/AshfallVehicle.h"
#include "UI/Stations/AshfallLockerWidget.h"
#include "UI/Stations/AshfallLootWidget.h"
#include "UI/Stations/AshfallOverlayWidgets.h"
#include "UI/Stations/AshfallRestWidget.h"

#include UE_INLINE_GENERATED_CPP_BY_NAME(AshfallStations)

UAshfallStations* UAshfallStations::Get(const UObject* WorldContext)
{
	const UAshfallUiSubsystem* Ui = UAshfallUiSubsystem::Get(WorldContext);
	return Ui ? Ui->GetStations() : nullptr;
}

UAshfallSessionSubsystem* UAshfallStations::Session() const
{
	return UAshfallSessionSubsystem::Get(Owner.Get());
}

TArray<UAshfallWidgetBase*> UAshfallStations::Screens() const
{
	return { Loot, Locker, RestScreen, Fabricator, GarageBay, JobTerminal, Grid, Photo, BenchHud, Knockdown };
}

void UAshfallStations::Create(APlayerController* PC)
{
	Owner = PC;
	Loot = CreateWidget<UAshfallLootWidget>(PC, UAshfallLootWidget::StaticClass(), TEXT("AshfallLoot"));
	Locker = CreateWidget<UAshfallLockerWidget>(PC, UAshfallLockerWidget::StaticClass(), TEXT("AshfallLocker"));
	RestScreen = CreateWidget<UAshfallRestWidget>(PC, UAshfallRestWidget::StaticClass(), TEXT("AshfallRest"));
	Fabricator = CreateWidget<UAshfallFabricatorWidget>(PC, UAshfallFabricatorWidget::StaticClass(), TEXT("AshfallFabricator"));
	GarageBay = CreateWidget<UAshfallGarageModalWidget>(PC, UAshfallGarageModalWidget::StaticClass(), TEXT("AshfallGarageBay"));
	JobTerminal = CreateWidget<UAshfallJobTerminalWidget>(PC, UAshfallJobTerminalWidget::StaticClass(), TEXT("AshfallJobTerminal"));
	Grid = CreateWidget<UAshfallGridWidget>(PC, UAshfallGridWidget::StaticClass(), TEXT("AshfallGrid"));
	BenchHud = CreateWidget<UAshfallBenchHudWidget>(PC, UAshfallBenchHudWidget::StaticClass(), TEXT("AshfallBenchHud"));
	Knockdown = CreateWidget<UAshfallKnockdownWidget>(PC, UAshfallKnockdownWidget::StaticClass(), TEXT("AshfallKnockdown"));
	Photo = CreateWidget<UAshfallPhotoWidget>(PC, UAshfallPhotoWidget::StaticClass(), TEXT("AshfallPhoto"));
	BenchHud->AddToViewport(4);
	Knockdown->AddToViewport(6);
	for (UUserWidget* W : TArray<UUserWidget*>{ Loot, Locker, RestScreen, Fabricator })
	{
		W->AddToViewport(22);
		W->SetVisibility(ESlateVisibility::Collapsed);
	}
	GarageBay->AddToViewport(24);
	GarageBay->SetVisibility(ESlateVisibility::Collapsed);
	JobTerminal->AddToViewport(24);
	JobTerminal->SetVisibility(ESlateVisibility::Collapsed);
	Grid->AddToViewport(24);
	Grid->SetVisibility(ESlateVisibility::Collapsed);
	Photo->AddToViewport(28);
	Photo->SetVisibility(ESlateVisibility::Collapsed);
	BenchHud->SetVisibility(ESlateVisibility::Collapsed);
	Knockdown->SetVisibility(ESlateVisibility::HitTestInvisible);
	TWeakObjectPtr<UAshfallStations> Weak(this);
	GarageBay->OnClose = [Weak]() { if (Weak.IsValid()) { Weak->CloseGarageBay(); } };
	JobTerminal->OnClose = [Weak]() { if (Weak.IsValid()) { Weak->CloseJobTerminal(); } };
	Grid->OnClose = [Weak]() { if (Weak.IsValid()) { Weak->CloseGrid(); } };
	Photo->OnExit = [Weak]() { if (Weak.IsValid()) { Weak->ClosePhoto(); } };

	// Combat's salvage caches open the loot window from now on (Loot/AshfallLootDrops: the interface's switch).
	FAshfallLootDrops::bLootWindow = true;
	FAshfallLootDrops::OpenLootWindow = [](AAshfallSalvageCache* Cache)
	{
		UAshfallStations* Stations = Cache ? UAshfallStations::Get(Cache) : nullptr;
		if (!Stations || !Cache->Contents())
		{
			return false;
		}
		TWeakObjectPtr<AAshfallSalvageCache> WeakCache(Cache);
		return Stations->OpenLoot(Cache->Source(), Cache->Contents(),
			[WeakCache](FName Id, int32 Count, FString& OutReason) { return WeakCache.IsValid() ? WeakCache->Take(Id, Count, OutReason) : 0; },
			[WeakCache]() { return WeakCache.IsValid() ? WeakCache->TakeAll() : 0; });
	};
}

void UAshfallStations::Remove()
{
	for (UAshfallWidgetBase* W : Screens())
	{
		if (W) { W->RemoveFromParent(); }
	}
	if (FAshfallLootDrops::OpenLootWindow)
	{
		FAshfallLootDrops::OpenLootWindow = nullptr;
		FAshfallLootDrops::bLootWindow = false;
	}
}

bool UAshfallStations::ApplyModal(EAshfallModal Modal, EAshfallModal Previous)
{
	if (!Loot)
	{
		return false;
	}
	APlayerController* PC = Owner.Get();
	struct FPair { EAshfallModal Modal; UAshfallStationWidget* Screen; };
	const FPair Pairs[] = { { EAshfallModal::Loot, Loot }, { EAshfallModal::Stash, Locker }, { EAshfallModal::Rest, RestScreen }, { EAshfallModal::Fabricator, Fabricator } };
	bool bStation = false;
	for (const FPair& P : Pairs)
	{
		const bool bOn = P.Modal == Modal;
		const bool bWasOn = P.Screen->IsVisible();
		P.Screen->SetVisibility(bOn ? ESlateVisibility::Visible : ESlateVisibility::Collapsed);
		if (bOn)
		{
			bStation = true;
			if (!bWasOn || Previous != Modal)
			{
				P.Screen->Opened();
			}
			P.Screen->SetUserFocus(PC);
		}
	}
	if (Previous == EAshfallModal::Fabricator && Modal != EAshfallModal::Fabricator)
	{
		Fabricator->LeftBench();
	}
	BenchHud->SetVisibility(Modal == EAshfallModal::Assembly ? ESlateVisibility::HitTestInvisible : ESlateVisibility::Collapsed);
	return bStation;
}

void UAshfallStations::SessionChanged()
{
	for (UAshfallStationWidget* W : TArray<UAshfallStationWidget*>{ Loot, Locker, RestScreen, Fabricator, GarageBay, JobTerminal, Grid })
	{
		if (W && W->IsVisible()) { W->Refresh(); }
	}
}

bool UAshfallStations::ShowNotice(const FString& Text)
{
	for (UAshfallStationWidget* W : TArray<UAshfallStationWidget*>{ Loot, Locker, RestScreen, Fabricator, GarageBay, JobTerminal, Grid })
	{
		if (W && W->IsVisible())
		{
			W->ShowNotice(Text);
			return true;
		}
	}
	return false;
}

bool UAshfallStations::IsPageOpen() const
{
	return bGridOpen || bGarageOpen || bJobTerminalOpen || bPhotoOpen;
}

bool UAshfallStations::HidesHud() const
{
	return (bPhotoOpen && Photo && !Photo->Controls.bHudVisible) || (BenchHud && BenchHud->IsVisible());
}

bool UAshfallStations::HandleCancel()
{
	if (bPhotoOpen) { ClosePhoto(); return true; }
	if (bGarageOpen) { CloseGarageBay(); return true; }
	if (bJobTerminalOpen) { CloseJobTerminal(); return true; }
	if (bGridOpen) { Grid->CloseStation(); return true; }
	return false;
}

void UAshfallStations::ApplyInput()
{
	if (UAshfallUiSubsystem* Ui = UAshfallUiSubsystem::Get(Owner.Get()))
	{
		Ui->RefreshInputBlock();
	}
}

bool UAshfallStations::OpenLoot(const FString& Source, FAshfallSalvageContents* Contents, TFunction<int32(FName, int32, FString&)> TakeHook, TFunction<int32()> TakeAllHook, TSharedPtr<FAshfallSalvageContents> Owned)
{
	UAshfallSessionSubsystem* S = Session();
	if (!S || !Loot || (!Contents && !Owned.IsValid()))
	{
		return false;
	}
	AshfallStations::FAshfallLootWindow Window;
	Window.Source = Source;
	Window.Contents = Contents;
	Window.Shop = &S->GetCore().Shop();
	Window.TakeHook = MoveTemp(TakeHook);
	Window.TakeAllHook = MoveTemp(TakeAllHook);
	Loot->SetSource(Window, Owned);
	return S->OpenStationModal(EAshfallModal::Loot);
}

bool UAshfallStations::OpenFabricator(const FString& StationId, const FString& Title, const FString& Subtitle)
{
	UAshfallSessionSubsystem* S = Session();
	if (!S || !Fabricator)
	{
		return false;
	}
	if (!StationId.IsEmpty()) { Fabricator->StationId = StationId; }
	if (!Title.IsEmpty()) { Fabricator->StationTitle = Title; }
	if (!Subtitle.IsEmpty()) { Fabricator->StationSubtitle = Subtitle; }
	return S->OpenStationModal(EAshfallModal::Fabricator);
}

bool UAshfallStations::OpenGarageBay(AAshfallVehicle* Vehicle, uint8 InitialSlot)
{
	UAshfallSessionSubsystem* S = Session();
	if (!GarageBay || !Vehicle || bGarageOpen || (S && S->IsModalOpen()))
	{
		return false;
	}
	bGarageOpen = true;
	GarageBay->SetTargetVehicle(Vehicle, EAshfallMuleSlot(FMath::Min<uint8>(InitialSlot, uint8(EAshfallMuleSlot::Count) - 1)));
	GarageBay->SetVisibility(ESlateVisibility::Visible);
	GarageBay->Opened();
	GarageBay->SetUserFocus(Owner.Get());
	ApplyInput();
	return true;
}

void UAshfallStations::CloseGarageBay()
{
	if (!bGarageOpen)
	{
		return;
	}
	bGarageOpen = false;
	GarageBay->SetVisibility(ESlateVisibility::Collapsed);
	AshfallInterfaceAudio::Play(GarageBay, EAshfallCue::SystemClose);
	ApplyInput();
}

bool UAshfallStations::OpenJobTerminal(const FString& TerminalId, const FString& TerminalLabel)
{
	UAshfallSessionSubsystem* S = Session();
	if (!JobTerminal || bJobTerminalOpen || bGridOpen || bGarageOpen || bPhotoOpen || (S && S->IsModalOpen()))
	{
		return false;
	}
	bJobTerminalOpen = true;
	JobTerminal->SetTerminalContext(TerminalId, TerminalLabel);
	JobTerminal->SetVisibility(ESlateVisibility::Visible);
	JobTerminal->Opened();
	JobTerminal->SetUserFocus(Owner.Get());
	ApplyInput();
	return true;
}

void UAshfallStations::CloseJobTerminal()
{
	if (!bJobTerminalOpen)
	{
		return;
	}
	bJobTerminalOpen = false;
	JobTerminal->SetVisibility(ESlateVisibility::Collapsed);
	AshfallInterfaceAudio::Play(JobTerminal, EAshfallCue::SystemClose);
	ApplyInput();
}

bool UAshfallStations::OpenGrid()
{
	UAshfallSessionSubsystem* S = Session();
	if (!Grid || bGridOpen || (S && S->IsModalOpen()))
	{
		return false;
	}
	bGridOpen = true;
	Grid->SetVisibility(ESlateVisibility::Visible);
	Grid->Opened();
	Grid->SetUserFocus(Owner.Get());
	ApplyInput();
	return true;
}

void UAshfallStations::CloseGrid()
{
	if (!bGridOpen)
	{
		return;
	}
	bGridOpen = false;
	Grid->SetVisibility(ESlateVisibility::Collapsed);
	Grid->Grid().CancelTravel();
	AshfallInterfaceAudio::Play(Grid, EAshfallCue::SystemClose);
	ApplyInput();
}

bool UAshfallStations::OpenPhoto()
{
	UAshfallSessionSubsystem* S = Session();
	if (!Photo || bPhotoOpen || (S && S->IsModalOpen()) || bGridOpen)
	{
		return false;
	}
	bPhotoOpen = true;
	Photo->SetVisibility(ESlateVisibility::Visible);
	Photo->Opened();
	if (UWorld* World = Owner.IsValid() ? Owner->GetWorld() : nullptr)
	{
		bPausedForPhoto = !UGameplayStatics::IsGamePaused(World);
		UGameplayStatics::SetGamePaused(World, true);
	}
	Photo->SetUserFocus(Owner.Get());
	ApplyInput();
	return true;
}

void UAshfallStations::ClosePhoto()
{
	if (!bPhotoOpen)
	{
		return;
	}
	bPhotoOpen = false;
	Photo->SetVisibility(ESlateVisibility::Collapsed);
	if (UWorld* World = Owner.IsValid() ? Owner->GetWorld() : nullptr)
	{
		if (bPausedForPhoto) { UGameplayStatics::SetGamePaused(World, false); }
	}
	bPausedForPhoto = false;
	ApplyInput();
}

void UAshfallStations::ShowKnockdown(const AshfallStations::FKnockdown& Down)
{
	if (Knockdown)
	{
		Knockdown->Show(Down);
	}
}

void UAshfallStations::SetBunkOnScreen(TFunction<bool(FVector2D& OutMin, FVector2D& OutMax)> Fn)
{
	if (RestScreen)
	{
		RestScreen->BunkOnScreen = MoveTemp(Fn);
	}
}

void UAshfallStations::AppendQaElements(TArray<TSharedPtr<FJsonValue>>& Out) const
{
	for (const UAshfallWidgetBase* W : Screens())
	{
		if (W) { W->AppendQaElements(Out); }
	}
}

FString UAshfallStations::FocusedQaName() const
{
	for (const UAshfallWidgetBase* W : Screens())
	{
		const FString N = W ? W->FocusedQaName() : FString();
		if (!N.IsEmpty()) { return N; }
	}
	return FString();
}

void UAshfallStations::AppendQaState(const TSharedRef<FJsonObject>& Out) const
{
	auto Add = [&Out](const TCHAR* Name, bool bOpen, TFunction<void(const TSharedRef<FJsonObject>&)> Fill)
	{
		TSharedRef<FJsonObject> O = MakeShared<FJsonObject>();
		O->SetBoolField(TEXT("open"), bOpen);
		if (Fill) { Fill(O); }
		Out->SetObjectField(Name, O);
	};
	if (!Loot) { return; }
	Add(TEXT("loot"), Loot->IsVisible(), [this](const TSharedRef<FJsonObject>& O) { Loot->AppendQaState(O); });
	Add(TEXT("stash"), Locker->IsVisible(), [this](const TSharedRef<FJsonObject>& O) { Locker->AppendQaState(O); });
	Add(TEXT("rest"), RestScreen->IsVisible(), nullptr);
	Add(TEXT("fabricator"), Fabricator->IsVisible(), [this](const TSharedRef<FJsonObject>& O) { Fabricator->AppendQaState(O); });
	Add(TEXT("garageBay"), bGarageOpen, [this](const TSharedRef<FJsonObject>& O) { if (GarageBay) GarageBay->AppendQaState(O); });
	Add(TEXT("jobTerminal"), bJobTerminalOpen, [this](const TSharedRef<FJsonObject>& O) { if (JobTerminal) JobTerminal->AppendQaState(O); });
	Add(TEXT("grid"), bGridOpen, [this](const TSharedRef<FJsonObject>& O) { Grid->AppendQaState(O); });
	Add(TEXT("photo"), bPhotoOpen, [this](const TSharedRef<FJsonObject>& O) { Photo->AppendQaState(O); });
	Add(TEXT("bench"), BenchHud->IsVisible(), [this](const TSharedRef<FJsonObject>& O) { BenchHud->AppendQaState(O); });
	Add(TEXT("knockdown"), Knockdown->IsShowing(), [this](const TSharedRef<FJsonObject>& O) { Knockdown->AppendQaState(O); });
}

bool UAshfallStations::HandleQaCommand(const FString& Action, const TSharedPtr<FJsonObject>& Args, FString& OutError)
{
	OutError.Reset();
	FString Screen;
	if (Args.IsValid()) { Args->TryGetStringField(TEXT("screen"), Screen); }
	UAshfallSessionSubsystem* S = Session();
	auto Stacks = [&Args](const TCHAR* Field)
	{
		TArray<FAshfallItemStack> Out;
		const TArray<TSharedPtr<FJsonValue>>* Items = nullptr;
		if (Args.IsValid() && Args->TryGetArrayField(Field, Items))
		{
			for (const TSharedPtr<FJsonValue>& V : *Items)
			{
				const TSharedPtr<FJsonObject>* O = nullptr;
				if (V.IsValid() && V->TryGetObject(O))
				{
					Out.Add(FAshfallItemStack(FName(*(*O)->GetStringField(TEXT("id"))), FMath::Max(1, int32((*O)->GetNumberField(TEXT("quantity"))))));
				}
			}
		}
		return Out;
	};
	if (Action == TEXT("ui.open"))
	{
		bool bOk = false;
		if (Screen == TEXT("loot"))
		{
			TArray<FAshfallItemStack> Items = Stacks(TEXT("items"));
			if (Items.Num() == 0)
			{
				Items = { FAshfallItemStack(TEXT("micro_capacitor"), 1), FAshfallItemStack(TEXT("copper_filament"), 2), FAshfallItemStack(TEXT("nanite_residue"), 1), FAshfallItemStack(TEXT("scrap_alloy"), 2) };
			}
			TSharedPtr<FAshfallSalvageContents> Owned = MakeShared<FAshfallSalvageContents>(Items);
			FString Source = TEXT("Scrap heap");
			if (Args.IsValid()) { Args->TryGetStringField(TEXT("source"), Source); }
			bOk = OpenLoot(Source, nullptr, nullptr, nullptr, Owned);
		}
		else if (Screen == TEXT("stash")) { bOk = S && S->OpenStash(); }
		else if (Screen == TEXT("rest")) { bOk = S && S->OpenRest(); }
		else if (Screen == TEXT("fabricator"))
		{
			FString Station, Title, Sub;
			if (Args.IsValid()) { Args->TryGetStringField(TEXT("station"), Station); Args->TryGetStringField(TEXT("title"), Title); Args->TryGetStringField(TEXT("subtitle"), Sub); }
			bOk = OpenFabricator(Station, Title, Sub);
			FString Recipe;
			if (bOk && Args.IsValid() && Args->TryGetStringField(TEXT("recipe"), Recipe)) { Fabricator->SelectRecipe(Recipe); }
		}
		else if (Screen == TEXT("grid")) { bOk = OpenGrid(); }
		else if (Screen == TEXT("garageBay")) { bOk = OpenGarageBay(AAshfallVehicle::FindById(Owner.IsValid() ? Owner->GetWorld() : nullptr, TEXT("personal_mule"))); }
		else if (Screen == TEXT("jobTerminal")) { bOk = OpenJobTerminal(); }
		else if (Screen == TEXT("photo")) { bOk = OpenPhoto(); }
		else if (Screen == TEXT("knockdown"))
		{
			AshfallStations::FKnockdown Down;
			Down.Lost = Stacks(TEXT("lost"));
			const TArray<TSharedPtr<FJsonValue>>* Back = nullptr;
			if (Args.IsValid() && Args->TryGetArrayField(TEXT("returning"), Back))
			{
				for (const TSharedPtr<FJsonValue>& V : *Back) { Down.Returning.Add(FName(*V->AsString())); }
			}
			ShowKnockdown(Down);
			bOk = true;
		}
		else
		{
			OutError = FString::Printf(TEXT("invalid_args: unknown screen '%s' (loot, stash, rest, fabricator, grid, photo, knockdown)"), *Screen);
			return true;
		}
		if (!bOk)
		{
			OutError = FString::Printf(TEXT("refused: %s did not open (%s)"), *Screen, S ? *S->GetLastNotice() : TEXT("no session"));
		}
		return true;
	}
	if (Action == TEXT("ui.close"))
	{
		if (!HandleCancel() && S && S->IsModalOpen()) { S->CloseModal(); }
		return true;
	}
	if (Action == TEXT("ui.hide") || Action == TEXT("ui.show"))
	{
		if (!SetScreenVisible || !SetScreenVisible(Screen, Action == TEXT("ui.show")))
		{
			OutError = FString::Printf(TEXT("invalid_args: unknown screen '%s' (trade, dialogue, hud, stations, all)"), *Screen);
		}
		return true;
	}
	// QA set-up only (development builds): the leased home and a known schematic, as the check scripts need them.
	if (Action == TEXT("ui.dev.lease"))
	{
		if (!S) { OutError = TEXT("invalid_state: no session"); return true; }
		S->GetCore().SetFlag(FAshfallSessionCore::LeasedFlag);
		return true;
	}
	if (Action == TEXT("ui.dev.recipe"))
	{
		FString Id;
		if (!S || !S->GetCore().Crafting() || !Args.IsValid() || !Args->TryGetStringField(TEXT("recipe"), Id)) { OutError = TEXT("invalid_args: recipe"); return true; }
		S->GetCore().Crafting()->Unlock(Id);
		if (!S->GetCore().Crafting()->Knows(Id)) { OutError = TEXT("unknown_recipe: ") + Id; }
		return true;
	}
	if (Action == TEXT("ui.grid.select") && bGridOpen)
	{
		Grid->SelectNode(Args.IsValid() ? int32(Args->GetNumberField(TEXT("index"))) : 0);
		return true;
	}
	return false;
}
