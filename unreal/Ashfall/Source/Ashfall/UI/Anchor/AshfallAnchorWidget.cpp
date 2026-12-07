#include "UI/Anchor/AshfallAnchorWidget.h"

#include "Blueprint/WidgetTree.h"
#include "Combat/AshfallPlayerCombat.h"
#include "Components/CanvasPanel.h"
#include "Components/CanvasPanelSlot.h"
#include "Components/SizeBox.h"
#include "Components/TextBlock.h"
#include "Dom/JsonObject.h"
#include "Dom/JsonValue.h"
#include "EnhancedInputComponent.h"
#include "EnhancedInputSubsystems.h"
#include "Engine/LocalPlayer.h"
#include "Engine/World.h"
#include "Framework/Application/SlateApplication.h"
#include "Game/AshfallCharacterModel.h"
#include "Game/AshfallSessionCore.h"
#include "InputAction.h"
#include "InputMappingContext.h"
#include "Player/AshfallCharacter.h"
#include "Player/AshfallPlayerController.h"
#include "UI/Anchor/AshfallAnchorApp.h"
#include "UI/Anchor/AshfallAnchorCharacterApps.h"
#include "UI/Anchor/AshfallAnchorInventoryApp.h"
#include "UI/Anchor/AshfallAnchorJournalApp.h"
#include "UI/Anchor/AshfallAnchorDeviceApps.h"
#include "UI/Anchor/AshfallAnchorWristRig.h"
#include "UI/AshfallUiSubsystem.h"
#include "World/AshfallTimeSubsystem.h"

#include UE_INLINE_GENERATED_CPP_BY_NAME(AshfallAnchorWidget)

using namespace AshfallStyle;
namespace R = AshfallAnchorRules;

namespace AshfallAnchor
{
	// At 1080p: the 1080 x 620 workspace panel sits cleanly right-of-centre above the wrist emitter.
	constexpr float ShotScale = 1.0f, ShotCentreX = 1270.f, ShotTop = 78.f;
	constexpr float HeaderTop = 5.f, BarTop = 41.f, BarH = 56.f, NoticeTop = 98.f, BodyTop = 118.f, FooterTop = 583.f, FooterH = 33.f;
	constexpr float FooterLeft = 280.f;
	constexpr float NoticeSeconds = 6.f;
	const FLinearColor PanelBacking() { return FLinearColor(FColor(0x10, 0x28, 0x32)); }

	TMap<EAshfallAnchorApp, TSubclassOf<UAshfallAnchorApp>>& Registry()
	{
		static TMap<EAshfallAnchorApp, TSubclassOf<UAshfallAnchorApp>> Map;
		return Map;
	}

	/** One hint: caps (or mouse glyphs) with their joins, then the word. Returns the width. */
	float PaintHint(AshfallDraw::FCtx* C, const FAshfallAnchorHint& H, FVector2f Pos, float CapH)
	{
		const float Glyph = Larger(11.f);
		const FSlateFontInfo Word = FontPx(EFace::TextMedium, 14.f, 0.f, false);
		const FSlateFontInfo Join = FontPx(EFace::TextRegular, 13.f, 0.f, false);
		float X = Pos.X;
		for (int32 I = 0; I < H.Keys.Num(); ++I)
		{
			if (I > 0)
			{
				const FString J = H.Joins.IsValidIndex(I - 1) ? H.Joins[I - 1] : FString();
				if (!J.IsEmpty())
				{
					const FVector2f TS = AshfallDraw::Measure(J, Join);
					if (C) AshfallDraw::Text(*C, J, Join, FVector2f(X + 2.f, Pos.Y + (CapH - TS.Y) * 0.5f), WhiteDim());
					X += TS.X + 4.f;
				}
				else
				{
					X += 3.f;
				}
			}
			const bool bGamepad = UAshfallWidgetBase::IsGamepadActive();
			const FString& RawK = H.Keys[I];
			const FString K = UAshfallWidgetBase::DisplayKeyCap(RawK, bGamepad);
			if (!bGamepad && RawK.StartsWith(TEXT("mouse-")))
			{
				if (C) AshfallDraw::Icon(*C, K, FVector2f(X, Pos.Y), FVector2f(CapH, CapH), White());
				X += CapH;
			}
			else
			{
				const float W = AshfallDraw::KeyCapWidth(K, CapH, Glyph);
				if (C) AshfallDraw::KeyCap(*C, K, FVector2f(X, Pos.Y), CapH, WhiteDim(), White(), Glyph);
				X += W;
			}
		}
		if (!H.Label.IsEmpty())
		{
			X += H.Keys.Num() > 0 ? 6.f : 0.f;
			const FVector2f TS = AshfallDraw::Measure(H.Label, Word);
			if (C) AshfallDraw::Text(*C, H.Label, Word, FVector2f(X, Pos.Y + (CapH - TS.Y) * 0.5f), White());
			X += TS.X;
		}
		return X - Pos.X;
	}
}

EAshfallModal UAshfallAnchorWidget::ModalOf(EAshfallAnchorApp App)
{
	switch (App)
	{
	case EAshfallAnchorApp::Journal: return EAshfallModal::Journal;
	case EAshfallAnchorApp::Map: return EAshfallModal::Map;
	case EAshfallAnchorApp::Diagnostics: return EAshfallModal::Lattice;
	case EAshfallAnchorApp::Assistant: return EAshfallModal::Slate;
	default: return EAshfallModal::Inventory;
	}
}

// ---------------------------------------------------------------- construction

void UAshfallAnchorWidget::NativeOnInitialized()
{
	Super::NativeOnInitialized();
	SetIsFocusable(true);
	// All seven apps; another area can replace one with RegisterApp.
	TMap<EAshfallAnchorApp, TSubclassOf<UAshfallAnchorApp>>& Reg = AshfallAnchor::Registry();
	if (!Reg.Contains(EAshfallAnchorApp::Inventory)) Reg.Add(EAshfallAnchorApp::Inventory, UAshfallAnchorInventoryApp::StaticClass());
	if (!Reg.Contains(EAshfallAnchorApp::Stats)) Reg.Add(EAshfallAnchorApp::Stats, UAshfallAnchorStatsApp::StaticClass());
	if (!Reg.Contains(EAshfallAnchorApp::Journal)) Reg.Add(EAshfallAnchorApp::Journal, UAshfallAnchorJournalApp::StaticClass());
	if (!Reg.Contains(EAshfallAnchorApp::Craft)) Reg.Add(EAshfallAnchorApp::Craft, UAshfallAnchorCraftApp::StaticClass());
	if (!Reg.Contains(EAshfallAnchorApp::Map)) Reg.Add(EAshfallAnchorApp::Map, UAshfallAnchorMapApp::StaticClass());
	if (!Reg.Contains(EAshfallAnchorApp::Diagnostics)) Reg.Add(EAshfallAnchorApp::Diagnostics, UAshfallAnchorDiagnosticsApp::StaticClass());
	if (!Reg.Contains(EAshfallAnchorApp::Assistant)) Reg.Add(EAshfallAnchorApp::Assistant, UAshfallAnchorSlateApp::StaticClass());

	Root = WidgetTree->ConstructWidget<UCanvasPanel>(UCanvasPanel::StaticClass(), TEXT("AnchorRoot"));
	WidgetTree->RootWidget = Root;
	TWeakObjectPtr<UAshfallAnchorWidget> Weak(this);
	BeamPaint = MakePaint(FVector2D(1920.0, 1080.0), [Weak](AshfallDraw::FCtx& C, FVector2f S) { if (Weak.IsValid()) Weak->PaintBeam(C, S); });
	UCanvasPanelSlot* BeamSlot = Root->AddChildToCanvas(BeamPaint);
	BeamSlot->SetAnchors(FAnchors(0.f, 0.f, 1.f, 1.f));
	BeamSlot->SetOffsets(FMargin(0.f));
	BuildPanel();
	SetVisibility(ESlateVisibility::Collapsed);
}

void UAshfallAnchorWidget::BuildPanel()
{
	using namespace AshfallAnchor;
	TWeakObjectPtr<UAshfallAnchorWidget> Weak(this);
	Panel = WidgetTree->ConstructWidget<USizeBox>(USizeBox::StaticClass(), TEXT("AnchorPanel"));
	Panel->SetWidthOverride(PanelW);
	Panel->SetHeightOverride(PanelH);
	UCanvasPanelSlot* PanelSlot = Root->AddChildToCanvas(Panel);
	PanelSlot->SetAutoSize(false);
	PanelSlot->SetSize(FVector2D(PanelW, PanelH));
	Panel->SetRenderTransformPivot(FVector2D(0.0, 1.0));
	NameForQa(Panel, TEXT("anchor-panel"));

	PanelCanvas = WidgetTree->ConstructWidget<UCanvasPanel>(UCanvasPanel::StaticClass(), TEXT("AnchorPanelCanvas"));
	Panel->SetContent(PanelCanvas);
	auto Full = [this](UWidget* W)
	{
		UCanvasPanelSlot* S = PanelCanvas->AddChildToCanvas(W);
		S->SetAnchors(FAnchors(0.f, 0.f, 1.f, 1.f));
		S->SetOffsets(FMargin(0.f));
	};
	Full(MakePaint(FVector2D(PanelW, PanelH), [Weak](AshfallDraw::FCtx& C, FVector2f S)
	{
		if (const UAshfallAnchorWidget* Self = Weak.Get())
		{
			Self->PaintFrame(C, S);
			C.Layer += 2;
			Self->PaintHeader(C, S);
			Self->PaintFooter(C, S);
		}
	}));

	// Application bar: seven equal entries across 16 .. PanelW - 16.
	const TArray<EAshfallAnchorApp>& BarApps = R::Bar();
	const float BarW = PanelW - 32.f, EntryW = BarW / float(BarApps.Num());
	for (int32 I = 0; I < BarApps.Num(); ++I)
	{
		const EAshfallAnchorApp App = BarApps[I];
		UAshfallButton* B = WidgetTree->ConstructWidget<UAshfallButton>(UAshfallButton::StaticClass());
		B->MinSize = FVector2D(EntryW - 2.f, BarH - 6.f);
		B->OnClicked = [Weak, App]() { if (Weak.IsValid()) Weak->OpenApp(App); };
		TWeakObjectPtr<UAshfallButton> WeakB(B);
		B->OnFocused = [Weak, WeakB]() { if (Weak.IsValid()) Weak->RememberFocus(WeakB.Get()); };
		B->Look = [Weak, App](AshfallDraw::FCtx& C, FVector2f S, const FAshfallButtonState& St)
		{
			const UAshfallAnchorWidget* Self = Weak.Get();
			const bool bActive = Self && Self->Current == App;
			const bool bIcons = Self && Self->bBarIcons;
			if (bActive)
			{
				AshfallDraw::CutFrame(C, FVector2f(1.f, 1.f), S - FVector2f(2.f, 2.f), FVector4f(6.f, 0.f, 6.f, 0.f), WithAlpha(CyanFaint(), 0.72f), Cyan(), 1.5f); C.Layer += 1;
				AshfallDraw::Rect(C, FVector2f(8.f, S.Y - 3.f), FVector2f(S.X - 16.f, 2.f), CyanBright());
				AshfallDraw::Rect(C, FVector2f(12.f, S.Y - 8.f), FVector2f(S.X - 24.f, 6.f), WithAlpha(Cyan(), 0.16f));
			}
			else if (St.HoverAlpha > 0.01f)
			{
				AshfallDraw::CutFrame(C, FVector2f(1.f, 1.f), S - FVector2f(2.f, 2.f), FVector4f(6.f, 0.f, 6.f, 0.f), WithAlpha(CyanFaint(), 0.25f * St.HoverAlpha), WithAlpha(CyanDim(), 0.85f * St.HoverAlpha), 1.f); C.Layer += 1;
			}
			if (St.FocusAlpha > 0.01f)
			{
				AshfallDraw::CutFrame(C, FVector2f(0.f, 0.f), S, FVector4f(6.f, 0.f, 6.f, 0.f), FLinearColor::Transparent, WithAlpha(White(), St.FocusAlpha), 2.5f); C.Layer += 1;
			}
			const bool bLabel = bActive || !bIcons;
			const float IconPx = 22.f;
			const float IconY = bLabel ? 6.f : (S.Y - IconPx) * 0.5f;
			AshfallDraw::Icon(C, R::Icon(App), FVector2f((S.X - IconPx) * 0.5f, IconY), FVector2f(IconPx, IconPx), bActive ? CyanBright() : Cyan(), false);
			if (bLabel)
			{
				const FSlateFontInfo F = FontPx(EFace::CapsSemiBold, 12.f, 0.f, false);
				const FString L = R::Label(App).ToUpper();
				const FVector2f TS = AshfallDraw::Measure(L, F);
				AshfallDraw::Text(C, L, F, FVector2f((S.X - TS.X) * 0.5f, S.Y - TS.Y - 4.f), bActive ? White() : WhiteDim());
			}
			// a divider between inactive entries (concept 1)
			if (!bActive)
			{
				AshfallDraw::Rect(C, FVector2f(S.X - 0.5f, 12.f), FVector2f(1.f, S.Y - 24.f), WithAlpha(CyanDim(), 0.35f));
			}
		};
		UCanvasPanelSlot* S = PanelCanvas->AddChildToCanvas(B);
		S->SetPosition(FVector2D(16.f + EntryW * I + 1.f, BarTop + 3.f));
		S->SetAutoSize(false);
		S->SetSize(FVector2D(EntryW - 2.f, BarH - 6.f));
		NameForQa(B, R::ElementName(App));
		BarButtons.Add(B);
	}

	// Close box (top right, 36 x 36).
	CloseBox = WidgetTree->ConstructWidget<UAshfallButton>(UAshfallButton::StaticClass());
	CloseBox->MinSize = FVector2D(32.0, 30.0);
	CloseBox->OnClicked = [Weak]() { if (Weak.IsValid()) Weak->CloseWorkspace(); };
	CloseBox->Look = [](AshfallDraw::FCtx& C, FVector2f S, const FAshfallButtonState& St)
	{
		AshfallDraw::CutFrame(C, FVector2f::ZeroVector, S, FVector4f(0.f, 6.f, 0.f, 6.f), BgPanel(), St.FocusAlpha > 0.01f ? White() : (St.bHovered ? Cyan() : WithAlpha(CyanDim(), 0.8f)), St.FocusAlpha > 0.01f ? 2.5f : 1.f); C.Layer += 1;
		AshfallDraw::Icon(C, TEXT("close"), (S - FVector2f(16.f, 16.f)) * 0.5f, FVector2f(16.f, 16.f), White());
	};
	{
		UCanvasPanelSlot* S = PanelCanvas->AddChildToCanvas(CloseBox);
		S->SetPosition(FVector2D(PanelW - 16.f - 32.f, 4.f));
		S->SetAutoSize(false);
		S->SetSize(FVector2D(32.0, 30.0));
		NameForQa(CloseBox, TEXT("anchor-close"));
	}

	// Notice line (98 .. 113).
	NoticeText = MakeText(FString(), FontPx(EFace::TextMedium, 13.f, 0.f, false), White());
	{
		UCanvasPanelSlot* S = PanelCanvas->AddChildToCanvas(NoticeText);
		S->SetPosition(FVector2D(18.0, NoticeTop - 1.f));
		S->SetAutoSize(false);
		S->SetSize(FVector2D(PanelW - 36.f, 18.0));
		NameForQa(NoticeText, TEXT("anchor-notice"));
	}

	// Body: one app per registered entry.
	Body = WidgetTree->ConstructWidget<UCanvasPanel>(UCanvasPanel::StaticClass(), TEXT("AnchorBody"));
	{
		UCanvasPanelSlot* S = PanelCanvas->AddChildToCanvas(Body);
		S->SetPosition(FVector2D(16.0, BodyTop));
		S->SetAutoSize(false);
		S->SetSize(FVector2D(UAshfallAnchorApp::BodyW, UAshfallAnchorApp::BodyH));
	}
	Apps.SetNum(static_cast<int32>(EAshfallAnchorApp::Count));
	for (const TPair<EAshfallAnchorApp, TSubclassOf<UAshfallAnchorApp>>& Entry : Registry())
	{
		if (!Entry.Value)
		{
			continue;
		}
		UAshfallAnchorApp* A = CreateWidget<UAshfallAnchorApp>(this, Entry.Value);
		if (!A)
		{
			continue;
		}
		A->App = Entry.Key;
		A->Notice = [Weak](const FString& Text, bool bRefused) { if (Weak.IsValid()) Weak->ShowNotice(Text, bRefused); };
		UCanvasPanelSlot* S = Body->AddChildToCanvas(A);
		S->SetAnchors(FAnchors(0.f, 0.f, 1.f, 1.f));
		S->SetOffsets(FMargin(0.f));
		A->SetVisibility(ESlateVisibility::Collapsed);
		Apps[static_cast<int32>(Entry.Key)] = A;
	}

	// Close hint (footer's right end): [Tab] [Esc] Close, a control (RULES 1.1: the way out is a control).
	CloseHint = WidgetTree->ConstructWidget<UAshfallButton>(UAshfallButton::StaticClass());
	CloseHint->OnClicked = [Weak]() { if (Weak.IsValid()) Weak->CloseWorkspace(); };
	CloseHint->MinSize = FVector2D(116.0, 24.0);
	CloseHint->Look = [Weak](AshfallDraw::FCtx& C, FVector2f S, const FAshfallButtonState& St)
	{
		const UAshfallAnchorWidget* Self = Weak.Get();
		FAshfallAnchorHint H;
		const FString Key = Self ? R::CloseKey(Self->Current) : FString(TEXT("Tab"));
		if (!Key.IsEmpty()) { H.Keys.Add(Key); }
		H.Keys.Add(TEXT("Esc"));
		if (H.Keys.Num() > 1) { H.Joins.Add(FString()); }
		H.Label = TEXT("Close");
		const float W = AshfallAnchor::PaintHint(nullptr, H, FVector2f::ZeroVector, 20.f);
		AshfallAnchor::PaintHint(&C, H, FVector2f(S.X - W - 4.f, (S.Y - 20.f) * 0.5f), 20.f);
		if (St.FocusAlpha > 0.01f || St.bHovered)
		{
			AshfallDraw::Brackets(C, FVector2f(S.X - W - 8.f, 0.f), FVector2f(W + 8.f, S.Y), 6.f, St.FocusAlpha > 0.01f ? 2.f : 1.f, St.FocusAlpha > 0.01f ? White() : Cyan());
		}
	};
	{
		UCanvasPanelSlot* S = PanelCanvas->AddChildToCanvas(CloseHint);
		S->SetPosition(FVector2D(PanelW - 16.f - 120.f, FooterTop + 4.f));
		S->SetAutoSize(false);
		S->SetSize(FVector2D(120.0, 25.0));
		NameForQa(CloseHint, TEXT("anchor-close-hint"));
	}
	NameForQa(Body, TEXT("anchor-body"));
}

void UAshfallAnchorWidget::NativeConstruct()
{
	Super::NativeConstruct();
	BindPlayInput();
	if (UAshfallSessionSubsystem* S = GetSession())
	{
		QaCommandHandle = S->QaCommandExtensions.AddUObject(this, &UAshfallAnchorWidget::HandleQaCommand);
		QaSnapshotHandle = S->QaSnapshotExtensions.AddUObject(this, &UAshfallAnchorWidget::HandleQaSnapshot);
		ChangedHandle = S->OnChanged.AddUObject(this, &UAshfallAnchorWidget::HandleSessionChanged);
		ApplyModal(S->GetModal());
	}
}

void UAshfallAnchorWidget::NativeDestruct()
{
	if (UAshfallAnchorApp* A = AppWidget(Current))
	{
		A->OnAppHidden();
	}
	if (UAshfallAnchorWristRig* Rig = EnsureWristRig(false))
	{
		Rig->SetOpen(false);
	}
	UnbindPlayInput();
	if (UAshfallSessionSubsystem* S = GetSession())
	{
		S->QaCommandExtensions.Remove(QaCommandHandle);
		S->QaSnapshotExtensions.Remove(QaSnapshotHandle);
		S->OnChanged.Remove(ChangedHandle);
	}
	Super::NativeDestruct();
}

UAshfallAnchorApp* UAshfallAnchorWidget::AppWidget(EAshfallAnchorApp App) const
{
	const int32 I = static_cast<int32>(App);
	return Apps.IsValidIndex(I) ? Apps[I].Get() : nullptr;
}

// ---------------------------------------------------------------- state

bool UAshfallAnchorWidget::Usable(EAshfallAnchorApp App) const
{
	if (!AppWidget(App))
	{
		return false;
	}
	const UAshfallSessionSubsystem* S = GetSession();
	if (!S || !S->GetCore().IsReady())
	{
		return false;
	}
	if (App == EAshfallAnchorApp::Stats && !S->GetCore().Character())
	{
		return false;
	}
	if ((App == EAshfallAnchorApp::Craft && !S->GetCore().Crafting()) || (App == EAshfallAnchorApp::Diagnostics && !S->GetCore().Device()))
	{
		return false;
	}
	const EAshfallModal M = ModalOf(App);
	return M == EAshfallModal::Inventory || M == EAshfallModal::Journal || M == EAshfallModal::Map || M == EAshfallModal::Lattice || M == EAshfallModal::Slate;
}

UAshfallAnchorWristRig* UAshfallAnchorWidget::EnsureWristRig(bool bCreate) const
{
	if (WristRig.IsValid())
	{
		return WristRig.Get();
	}
	AAshfallPlayerController* PC = Cast<AAshfallPlayerController>(GetOwningPlayer());
	AAshfallCharacter* Ch = PC ? PC->GetAshfallCharacter() : nullptr;
	if (!Ch)
	{
		return nullptr;
	}
	UAshfallAnchorWristRig* Rig = Ch->FindComponentByClass<UAshfallAnchorWristRig>();
	if (!Rig && bCreate)
	{
		Rig = NewObject<UAshfallAnchorWristRig>(Ch, NAME_None, RF_Transient);
		Rig->Setup(Ch);
		Rig->RegisterComponent();
	}
	else if (Rig)
	{
		Rig->Setup(Ch);
	}
	WristRig = Rig;
	return Rig;
}

void UAshfallAnchorWidget::ApplyModal(EAshfallModal Modal)
{
	EAshfallAnchorApp Want = Current;
	bool bWant = false;
	if (Modal == EAshfallModal::Inventory)
	{
		bWant = true;
		Want = R::IsPackPage(Current) && bOpen ? Current : LastPackApp;
	}
	else if (Modal == EAshfallModal::Journal)
	{
		bWant = true;
		Want = EAshfallAnchorApp::Journal;
	}
	else if (Modal == EAshfallModal::Map || Modal == EAshfallModal::Lattice || Modal == EAshfallModal::Slate)
	{
		bWant = true;
		Want = Modal == EAshfallModal::Map ? EAshfallAnchorApp::Map : Modal == EAshfallModal::Lattice ? EAshfallAnchorApp::Diagnostics : EAshfallAnchorApp::Assistant;
	}
	if (bWant && !AppWidget(Want))
	{
		Want = EAshfallAnchorApp::Inventory;
	}
	if (bWant && !bOpen)
	{
		bOpen = true;
		++Opens;
		OpenedAt = FSlateApplication::Get().GetCurrentTime();
		Unfold = ReducedMotion() ? 1.f : 0.f;
		SetVisibility(ESlateVisibility::Visible);
		if (UAshfallAnchorWristRig* Rig = EnsureWristRig(true))
		{
			Rig->SetOpen(true);
		}
		Cue(EAshfallCue::AnchorRaise);
		Cue(EAshfallCue::AnchorProjectOn);
		ShowApp(Want, true);
	}
	else if (bWant)
	{
		if (UAshfallAnchorWristRig* Rig = EnsureWristRig(true))
		{
			Rig->SetOpen(true);
		}
		if (Want != Current)
		{
			ShowApp(Want, true);
		}
	}
	else if (bOpen)
	{
		if (UAshfallAnchorApp* A = AppWidget(Current))
		{
			A->OnAppHidden();
		}
		bOpen = false;
		if (UAshfallAnchorWristRig* Rig = EnsureWristRig(false))
		{
			Rig->SetOpen(false);
		}
		Cue(EAshfallCue::AnchorProjectOff);
		Cue(EAshfallCue::AnchorLower);
		SetVisibility(ESlateVisibility::Collapsed);
		NoticeUntil = 0.0;
	}
}

void UAshfallAnchorWidget::ShowApp(EAshfallAnchorApp App, bool bFocus)
{
	const bool bChanged = App != Current;
	if (bChanged)
	{
		if (UAshfallAnchorApp* Prev = AppWidget(Current))
		{
			Prev->OnAppHidden();
		}
	}
	Current = App;
	if (R::IsPackPage(App))
	{
		LastPackApp = App;
	}
	for (int32 I = 0; I < Apps.Num(); ++I)
	{
		if (Apps[I])
		{
			Apps[I]->SetVisibility(I == static_cast<int32>(App) ? ESlateVisibility::SelfHitTestInvisible : ESlateVisibility::Collapsed);
		}
	}
	if (UAshfallAnchorApp* A = AppWidget(App))
	{
		A->SetVisibility(ESlateVisibility::Visible);
		A->Refresh();
		bFocusPending = bFocus;
	}
	if (bChanged)
	{
		++Switches;
		SwitchedAt = FSlateApplication::Get().GetCurrentTime();
		Cue(EAshfallCue::AnchorApp);
		NoticeUntil = 0.0;   // a refusal is cleared on a page change (Unity 10.2 P3)
	}
	RefreshHints();
}

bool UAshfallAnchorWidget::OpenApp(EAshfallAnchorApp App)
{
	UAshfallSessionSubsystem* S = GetSession();
	if (!S || !Usable(App))
	{
		Cue(EAshfallCue::AnchorError);
		ShowNotice(AppWidget(App) ? FString::Printf(TEXT("%s is not available now."), *R::Label(App)) : FString::Printf(TEXT("%s is not on this Anchor yet."), *R::Label(App)), true);
		return false;
	}
	const EAshfallModal Want = ModalOf(App);
	if (R::IsPackPage(App))
	{
		LastPackApp = App;
	}
	if (S->GetModal() != Want)
	{
		S->TogglePersonalWindow(Want);
		if (S->GetModal() != Want)
		{
			return false;
		}
		ApplyModal(Want);
		if (Current != App)
		{
			ShowApp(App, true);
		}
		return true;
	}
	ShowApp(App, true);
	return true;
}

void UAshfallAnchorWidget::Step(int32 Dir)
{
	const EAshfallAnchorApp Next = R::Step(Current, Dir, [this](EAshfallAnchorApp A) { return Usable(A); });
	if (Next != Current)
	{
		OpenApp(Next);
	}
}

void UAshfallAnchorWidget::CloseWorkspace()
{
	if (UAshfallSessionSubsystem* S = GetSession())
	{
		const EAshfallModal M = S->GetModal();
		if (M == EAshfallModal::Inventory || M == EAshfallModal::Journal || M == EAshfallModal::Map || M == EAshfallModal::Lattice || M == EAshfallModal::Slate)
		{
			S->CloseModal();
		}
	}
}

void UAshfallAnchorWidget::ShowNotice(const FString& Text, bool bRefused)
{
	if (!NoticeText)
	{
		return;
	}
	NoticeText->SetText(FText::FromString(Text));
	NoticeText->SetColorAndOpacity(FSlateColor(bRefused ? AmberText() : White()));
	bNoticeRefused = bRefused;
	NoticeUntil = Text.IsEmpty() ? 0.0 : FSlateApplication::Get().GetCurrentTime() + AshfallAnchor::NoticeSeconds;
}

void UAshfallAnchorWidget::HandleSessionChanged()
{
	if (!bOpen)
	{
		return;
	}
	if (UAshfallAnchorApp* A = AppWidget(Current))
	{
		A->Refresh();
	}
}

void UAshfallAnchorWidget::RefreshHints()
{
	FooterHints.Reset();
	if (const UAshfallAnchorApp* A = AppWidget(Current))
	{
		A->AppendHints(FooterHints);
	}
	FooterHints.RemoveAll([](const FAshfallAnchorHint& H) { return R::IsCloseHint(H); });
	FAshfallAnchorHint Switch;
	Switch.Keys = { TEXT("Ctrl"), TEXT("←"), TEXT("→") };
	Switch.Joins = { TEXT("+"), FString() };
	Switch.Label = TEXT("Application");
	Switch.Class = EAshfallHintClass::Nav;
	FooterHints.Add(Switch);
	// Fit between the carried weight and the close hint (RULES 1.3 class order).
	TArray<float> Widths;
	TArray<int32> Classes;
	for (const FAshfallAnchorHint& H : FooterHints)
	{
		Widths.Add(AshfallAnchor::PaintHint(nullptr, H, FVector2f::ZeroVector, 20.f));
		Classes.Add(static_cast<int32>(H.Class));
	}
	// Room between the carried weight and the close hint (the same strings PaintFooter draws).
	float Used = AshfallAnchor::FooterLeft + 16.f + 24.f;
	if (const UAshfallSessionSubsystem* Session = GetSession(); Session && Session->GetCore().IsReady())
	{
		const FAshfallSessionCore& Core = Session->GetCore();
		Used += AshfallDraw::Measure(FString::FromInt(Core.Shop().GetCredits()), FontPx(EFace::NumSemiBold, 15.f, 0.f, false)).X + 18.f;
		if (const FAshfallCharacterModel* Ch = Core.Character())
		{
			const bool bOver = Ch->CarriedWeightKg() > Ch->CarryCapacityKg() + 0.05f;
			Used += AshfallDraw::Measure(FString::Printf(TEXT("%sCARRY %.1f / %.0f kg"), bOver ? TEXT("OVER  ") : TEXT(""), Ch->CarriedWeightKg(), Ch->CarryCapacityKg()), FontPx(EFace::CapsSemiBold, 14.f, 0.3f, false)).X;
		}
	}
	const float Available = PanelW - 16.f - 120.f - 6.f - Used - 12.f;
	R::FitByClass(Widths, Classes, Available, 14.f, FooterKept);
}

// ---------------------------------------------------------------- frame, tick, layout

void UAshfallAnchorWidget::LayoutPanel(const FGeometry& G)
{
	using namespace AshfallAnchor;
	const FVector2f Local(G.GetLocalSize());
	const float GeoScale = FMath::Max(0.01f, G.GetAccumulatedLayoutTransform().GetScale());
	const FVector2f Vp = Local * GeoScale;
	// RULES 6: the Interface Scale does not apply to the Anchor; it is sized from the view (SHOT-v2) alone.
	const float PxPerUnit = Vp.Y / 1080.f * ShotScale;
	float Left = Vp.X * 0.5f + (ShotCentreX - 960.f) * Vp.Y / 1080.f - PanelW * PxPerUnit * 0.5f;
	Left = FMath::Min(Left, Vp.X - 16.f * Vp.Y / 1080.f - PanelW * PxPerUnit);
	Left = FMath::Max(Left, 16.f);
	const float Top = ShotTop * Vp.Y / 1080.f;
	PanelScale = PxPerUnit / GeoScale;
	PanelPos = FVector2f(Left, Top) / GeoScale;
	if (UCanvasPanelSlot* S = Cast<UCanvasPanelSlot>(Panel->Slot))
	{
		// The pivot is the bottom-left corner (where the beam meets the panel); position the unscaled box so the scaled
		// one's top-left lands at PanelPos.
		S->SetPosition(FVector2D(PanelPos.X, PanelPos.Y + PanelH * PanelScale - PanelH));
	}
	const float U = Unfold;
	const float Ease = U * U * (3.f - 2.f * U);
	// Tilted holographic projection canted off the wrist emitter (pivoted at the bottom-left cut where the beam lands).
	Panel->SetRenderTransform(FWidgetTransform(
		FVector2D::ZeroVector,
		FVector2D(PanelScale, PanelScale * (0.9f + 0.1f * Ease)),
		FVector2D(-2.2f * Ease, 1.4f * Ease),
		PanelTiltDeg()));
	Panel->SetRenderOpacity(FMath::Clamp(0.2f + 0.8f * Ease, 0.f, 1.f));
}

void UAshfallAnchorWidget::NativeTick(const FGeometry& G, float Dt)
{
	Super::NativeTick(G, Dt);
	if (!bOpen)
	{
		return;
	}
	Unfold = ReducedMotion() ? 1.f : FMath::Min(1.f, Unfold + Dt / 0.22f);
	LayoutPanel(G);
	// Bar: icons only for the inactive entries when a label could not be whole (Larger Text).
	float Widest = 0.f;
	for (EAshfallAnchorApp App : R::Bar())
	{
		Widest = FMath::Max(Widest, AshfallDraw::Measure(R::Label(App).ToUpper(), FontPx(EFace::CapsSemiBold, 12.f, 0.f, false)).X);
	}
	const TArray<EAshfallAnchorApp>& BarApps = R::Bar();
	bBarIcons = R::BarNeedsIcons(Widest, PanelW - 32.f, BarApps.Num(), 8.f);
	for (int32 I = 0; I < BarButtons.Num() && I < BarApps.Num(); ++I)
	{
		const EAshfallAnchorApp App = BarApps[I];
		BarButtons[I]->SetIsEnabled(Usable(App) || App == Current);
	}
	// Notice line fade.
	const double Now = FSlateApplication::Get().GetCurrentTime();
	NoticeText->SetRenderOpacity(Now < NoticeUntil ? FMath::Clamp(float(NoticeUntil - Now) / 0.6f, 0.f, 1.f) : 0.f);
	// Telemetry: link, region, clock.
	FString Region = TEXT("WARD");
	if (const AAshfallPlayerController* PC = Cast<AAshfallPlayerController>(GetOwningPlayer()))
	{
		if (const AAshfallCharacter* Ch = PC->GetAshfallCharacter())
		{
			// Unity x = -(Unreal x) / 100; the city edge is Unity x -58.3.
			Region = -Ch->GetActorLocation().X / 100.f < -58.3f ? TEXT("OUTER BERMS") : TEXT("WARD");
		}
	}
	float Hour = 12.f;
	if (const UWorld* W = GetWorld())
	{
		if (const UAshfallTimeSubsystem* T = W->GetSubsystem<UAshfallTimeSubsystem>())
		{
			Hour = T->GetHour();
		}
	}
	Telemetry = FString::Printf(TEXT("LINK NOMINAL  ·  %s  ·  %02d:%02d"), *Region, FMath::FloorToInt(Hour) % 24, FMath::FloorToInt(FMath::Frac(Hour) * 60.f));
	if (bFocusPending && Unfold > 0.f)
	{
		bFocusPending = false;
		if (UAshfallAnchorApp* A = AppWidget(Current))
		{
			A->FocusContent();
		}
	}
	RefreshHints();
	const int32 CurBarIdx = BarApps.IndexOfByKey(Current);
	KeepFocus(BarButtons.IsValidIndex(CurBarIdx) ? BarButtons[CurBarIdx].Get() : CloseBox.Get());
}

void UAshfallAnchorWidget::PaintBeam(AshfallDraw::FCtx& C, FVector2f S) const
{
	if (!bOpen)
	{
		return;
	}
	const float K = PanelScale;
	const float A = Unfold;
	const double Now = FSlateApplication::Get().GetCurrentTime();
	const bool bReduced = ReducedMotion();

	// Feathered dark atmospheric halo behind the projected slate so cyan holography stays legible against sunlit sand.
	if (UTexture2D* Soft = AshfallDraw::FalloffMatched(AshfallDraw::EFalloff::SoftBacking, 0.42f * A))
	{
		const FVector2f HaloPad(28.f * K, 22.f * K);
		AshfallDraw::Texture(C, Soft, PanelPos - HaloPad, FVector2f(PanelW, PanelH) * K + HaloPad * 2.f,
			FLinearColor::White, AshfallDraw::SoftBackingMargin());
		C.Layer += 1;
	}

	// Holographic light cone rising from the wrist device's live emitter nozzle into the panel's bottom-left cut.
	const FVector2f Cut0 = PanelPos + FVector2f(18.f, PanelH - 4.f) * K;
	const FVector2f Cut1 = PanelPos + FVector2f(244.f, PanelH - 4.f) * K;
	const FVector2f CutMid = (Cut0 + Cut1) * 0.5f;
	FVector2f Base = FVector2f(PanelPos.X + 128.f * K, S.Y - 24.f);
	bool bHaveLiveEmitter = false;
	if (const UAshfallAnchorWristRig* Rig = EnsureWristRig(false))
	{
		FVector2f EmitterPx = FVector2f::ZeroVector;
		if (const AAshfallPlayerController* PC = Cast<AAshfallPlayerController>(GetOwningPlayer());
			PC && Rig->ProjectEmitterToViewport(PC, EmitterPx))
		{
			const float GeoScale = FMath::Max(0.01f, C.Geo.GetAccumulatedLayoutTransform().GetScale());
			const FVector2f Candidate = EmitterPx / GeoScale;
			if (Candidate.X > -S.X * 0.2f && Candidate.X < S.X * 1.2f && Candidate.Y > Cut0.Y + 8.f && Candidate.Y < S.Y * 1.25f)
			{
				Base = Candidate;
				bHaveLiveEmitter = true;
			}
		}
	}

	const float Half = (bHaveLiveEmitter ? 16.f : 32.f) * K;
	const float OuterHalf = Half * 1.85f;
	const FVector2f OuterCut0 = Cut0 - FVector2f(18.f * K, 0.f);
	const FVector2f OuterCut1 = Cut1 + FVector2f(26.f * K, 0.f);

	// 24-band volumetric fan: wide soft outer veil + concentrated bright inner core.
	constexpr int32 Bands = 24;
	for (int32 I = 0; I < Bands; ++I)
	{
		const float T0 = float(I) / Bands, T1 = float(I + 1) / Bands;
		const float Tm = (T0 + T1) * 0.5f;
		auto AtOuter = [&](float T, bool bRight)
		{
			return FMath::Lerp(bRight ? OuterCut1 : OuterCut0, Base + FVector2f(bRight ? OuterHalf : -OuterHalf, 0.f), T);
		};
		auto AtInner = [&](float T, bool bRight)
		{
			return FMath::Lerp(bRight ? Cut1 : Cut0, Base + FVector2f(bRight ? Half * 0.72f : -Half * 0.72f, 0.f), T);
		};
		const float OuterAlpha = (0.10f + 0.14f * Tm * Tm) * A;
		const float InnerAlpha = (0.14f + 0.22f * FMath::Pow(Tm, 1.4f)) * A;
		AshfallDraw::FillPoly(C, { AtOuter(T0, false), AtOuter(T0, true), AtOuter(T1, true), AtOuter(T1, false) }, WithAlpha(CyanDim(), OuterAlpha));
		AshfallDraw::FillPoly(C, { AtInner(T0, false), AtInner(T0, true), AtInner(T1, true), AtInner(T1, false) }, WithAlpha(Cyan(), InnerAlpha));
	}

	// 7 luminous projection ray streaks fanning from the emitter lens to the panel aperture.
	for (int32 R = 0; R < 7; ++R)
	{
		const float U = float(R) / 6.f;
		const FVector2f TopPt = FMath::Lerp(Cut0, Cut1, U);
		const FVector2f BotPt = Base + FVector2f((U - 0.5f) * 2.f * Half, 0.f);
		const float EdgeFade = 1.f - FMath::Abs(U - 0.5f) * 1.15f;
		const float StreakPulse = bReduced ? 1.f : (0.78f + 0.22f * FMath::Sin(float(Now * 2.4) + R * 1.1f));
		const float RayAlpha = (R == 0 || R == 6 ? 0.44f : 0.26f * EdgeFade) * StreakPulse * A;
		AshfallDraw::Line(C, BotPt, TopPt, WithAlpha(R == 3 ? CyanBright() : Cyan(), RayAlpha), (R == 3 || R == 0 || R == 6) ? 1.4f : 1.0f);
	}

	// 18 rising holographic dust/data motes drifting smoothly along the beam.
	if (!bReduced)
	{
		for (int32 M = 0; M < 18; ++M)
		{
			const float Seed = float(M) * 0.6180339f;
			const float Life = FMath::Frac(float(Now * (0.28 + 0.14 * FMath::Frac(Seed * 3.1f))) + Seed);
			const float U = FMath::Frac(Seed * 7.37f);
			const FVector2f TopPt = FMath::Lerp(Cut0 + FVector2f(8.f * K, 0.f), Cut1 - FVector2f(8.f * K, 0.f), U);
			const FVector2f BotPt = Base + FVector2f((U - 0.5f) * 1.6f * Half, 0.f);
			const FVector2f MotePos = FMath::Lerp(BotPt, TopPt, Life) + FVector2f(FMath::Sin(float(Now * 2.0) + M) * 3.f * K, 0.f);
			const float Fade = FMath::Sin(Life * PI) * A;
			AshfallDraw::Diamond(C, MotePos, (2.4f + 1.8f * FMath::Frac(Seed * 5.f)) * K, WithAlpha(CyanBright(), 0.72f * Fade), true);
		}
	}

	// Multi-layered emitter origin flare + anamorphic lens streak.
	if (bHaveLiveEmitter)
	{
		AshfallDraw::Diamond(C, Base, 22.f * K, WithAlpha(Cyan(), 0.24f * A), true);
		AshfallDraw::Diamond(C, Base, 13.f * K, WithAlpha(CyanBright(), 0.48f * A), false, 1.3f);
		AshfallDraw::Diamond(C, Base, 8.f * K, WithAlpha(CyanBright(), 0.92f * A), true);
		AshfallDraw::Line(C, Base - FVector2f(22.f * K, 0.f), Base + FVector2f(22.f * K, 0.f), WithAlpha(CyanBright(), 0.55f * A), 1.4f);
	}
	AshfallDraw::Line(C, Cut0, Cut1, WithAlpha(CyanBright(), 0.95f * A), 2.4f);
	AshfallDraw::Line(C, CutMid - FVector2f(95.f * K, 1.5f * K), CutMid + FVector2f(95.f * K, -1.5f * K), WithAlpha(White(), 0.55f * A), 1.2f);
}

void UAshfallAnchorWidget::PaintFrame(AshfallDraw::FCtx& C, FVector2f S) const
{
	using namespace AshfallAnchor;
	const double Now = FSlateApplication::Get().GetCurrentTime();
	const bool bReduced = ReducedMotion();
	const float Pulse = bReduced ? 0.f : FMath::Clamp(1.f - float(Now - SwitchedAt) / 0.35f, 0.f, 1.f);
	const float OpenSweep = bReduced ? 0.f : FMath::Clamp(1.f - float(Now - OpenedAt) / 0.45f, 0.f, 1.f);

	// Frosted holographic slate backing (#0E2630 at 0.88) + subtle cyan caustic glow rising from bottom-left projector cut.
	const TArray<FVector2f> Outline = AshfallDraw::CutRect(FVector2f(1.f, 1.f), S - FVector2f(2.f, 2.f), 22.f, 0.f, 22.f, 0.f);
	AshfallDraw::CutFrame(C, FVector2f(1.f, 1.f), S - FVector2f(2.f, 2.f), FVector4f(22.f, 0.f, 22.f, 0.f), WithAlpha(PanelBacking(), 0.88f), FLinearColor::Transparent, 0.f); C.Layer += 1;
	AshfallDraw::HGradient(C, FVector2f(14.f, S.Y - 120.f), FVector2f(S.X - 28.f, 114.f),
		{ { 0.f, WithAlpha(Cyan(), 0.0f) }, { 0.72f, WithAlpha(Cyan(), 0.04f) }, { 1.f, WithAlpha(Cyan(), 0.14f) } });

	// Fine holographic scanlines + depth grid lines across the slate plane.
	const int32 ScanLines = FMath::CeilToInt((S.Y - 40.f) / 19.f);
	for (int32 I = 0; I < ScanLines; ++I)
	{
		const float LineY = 22.f + float(I) * 19.f;
		AshfallDraw::Rect(C, FVector2f(14.f, LineY), FVector2f(S.X - 28.f, 1.f), WithAlpha(Cyan(), (I % 2 == 0) ? 0.048f : 0.020f));
	}
	// Animated holographic scan sweep on open/app switch.
	if (!bReduced && (Pulse > 0.01f || OpenSweep > 0.01f))
	{
		const float T = OpenSweep > 0.01f ? (1.f - OpenSweep) : (1.f - Pulse);
		const float SweepY = FMath::Lerp(S.Y - 30.f, 16.f, T);
		AshfallDraw::Rect(C, FVector2f(16.f, SweepY), FVector2f(S.X - 32.f, 3.f), WithAlpha(CyanBright(), 0.34f * FMath::Max(Pulse, OpenSweep)));
	}

	// Glowing cyan outer bezel + inner hairline + corner registration brackets.
	AshfallDraw::Lines(C, Outline, WithAlpha(Cyan(), 0.24f + 0.32f * Pulse), 6.5f, true);
	AshfallDraw::Lines(C, Outline, WithAlpha(CyanBright(), 0.90f), 1.6f, true);
	AshfallDraw::Lines(C, AshfallDraw::CutRect(FVector2f(7.f, 7.f), S - FVector2f(14.f, 14.f), 18.f, 0.f, 18.f, 0.f), WithAlpha(CyanDim(), 0.38f), 1.f, true);
	AshfallDraw::Brackets(C, FVector2f(8.f, 8.f), S - FVector2f(16.f, 16.f), 14.f, 1.4f, WithAlpha(CyanBright(), 0.55f));

	// Header rule, app bar band, and footer band.
	AshfallDraw::Rect(C, FVector2f(16.f, 38.f), FVector2f(S.X - 32.f, 1.f), WithAlpha(CyanDim(), 0.68f));
	AshfallDraw::CutFrame(C, FVector2f(16.f, BarTop), FVector2f(S.X - 32.f, BarH), FVector4f(8.f, 0.f, 8.f, 0.f), BgPanel(), WithAlpha(CyanDim(), 0.55f), 1.f); C.Layer += 1;
	AshfallDraw::CutFrame(C, FVector2f(FooterLeft, FooterTop), FVector2f(S.X - 16.f - FooterLeft, FooterH), FVector4f(10.f, 0.f, 0.f, 0.f), BgPanel(), WithAlpha(CyanDim(), 0.55f), 1.f); C.Layer += 1;
}

void UAshfallAnchorWidget::PaintHeader(AshfallDraw::FCtx& C, FVector2f S) const
{
	using namespace AshfallAnchor;
	// Plate with the key chip, the Anchor mark, ANCHOR // APPLICATION.
	const FSlateFontInfo Brand = FontPx(EFace::CapsSemiBold, 17.f, 0.6f, false);
	const FSlateFontInfo Name = FontPx(EFace::CapsSemiBold, 19.f, 0.3f, false);
	float X = 40.f;
	const float Y = HeaderTop;
	// The A of the wordmark, upright.
	AshfallDraw::Lines(C, { FVector2f(X, Y + 26.f), FVector2f(X + 10.f, Y + 4.f), FVector2f(X + 20.f, Y + 26.f) }, CyanBright(), 3.f);
	AshfallDraw::FillPoly(C, { FVector2f(X + 10.f, Y + 15.f), FVector2f(X + 13.5f, Y + 21.f), FVector2f(X + 6.5f, Y + 21.f) }, Amber());
	X += 30.f;
	const FString Key = R::Key(Current).IsEmpty() ? R::CloseKey(Current) : R::Key(Current);
	if (!Key.IsEmpty())
	{
		const FSlateFontInfo KF = FontPx(EFace::CapsSemiBold, 12.f, 0.f, false);
		const float W = AshfallDraw::Measure(Key, KF).X + 12.f;
		AshfallDraw::CutFrame(C, FVector2f(X, Y + 5.f), FVector2f(W, 20.f), FVector4f(0.f, 0.f, 0.f, 0.f), WithAlpha(CyanDim(), 0.8f), FLinearColor::Transparent, 0.f); C.Layer += 1;
		AshfallDraw::Text(C, Key, KF, FVector2f(X + 6.f, Y + 7.f), White());
		X += W + 8.f;
	}
	AshfallDraw::Text(C, TEXT("//"), Brand, FVector2f(X, Y + 6.f), CyanDim());
	X += AshfallDraw::Measure(TEXT("//"), Brand).X + 8.f;
	AshfallDraw::Text(C, TEXT("ANCHOR"), Brand, FVector2f(X, Y + 6.f), Cyan());
	X += AshfallDraw::Measure(TEXT("ANCHOR"), Brand).X + 8.f;
	const FString AppTitle = R::Label(Current).ToUpper();
	AshfallDraw::Text(C, AppTitle, Name, FVector2f(X, Y + 4.f), White());
	const float TitleEnd = X + AshfallDraw::Measure(AppTitle, Name).X + 16.f;

	// Telemetry at the right, before the close box, with pulsing status LED; compacts under Larger Text if needed.
	const FSlateFontInfo Tel = FontPx(EFace::CapsMedium, 12.f, 0.3f, false);
	const float TelRight = S.X - 16.f - 32.f - 14.f;
	FString ShownTel = Telemetry;
	if (TelRight - AshfallDraw::Measure(ShownTel, Tel).X - 16.f < TitleEnd)
	{
		ShownTel.ReplaceInline(TEXT("LINK NOMINAL  ·  "), TEXT(""));
	}
	const FVector2f TS = AshfallDraw::Measure(ShownTel, Tel);
	const float TelX = TelRight - TS.X;
	if (TelX - 14.f >= TitleEnd)
	{
		const float LedPulse = ReducedMotion() ? 1.f : (0.55f + 0.45f * FMath::Sin(float(FSlateApplication::Get().GetCurrentTime() * 3.2)));
		AshfallDraw::Diamond(C, FVector2f(TelX - 10.f, Y + 16.f), 6.f, WithAlpha(Mint(), LedPulse), true);
		AshfallDraw::Text(C, ShownTel, Tel, FVector2f(TelX, Y + 9.f), WhiteDim());
	}
}

void UAshfallAnchorWidget::PaintFooter(AshfallDraw::FCtx& C, FVector2f S) const
{
	using namespace AshfallAnchor;
	const UAshfallSessionSubsystem* Session = GetSession();
	if (!Session || !Session->GetCore().IsReady())
	{
		return;
	}
	const FAshfallSessionCore& Core = Session->GetCore();
	const float Y = FooterTop + (FooterH - 18.f) * 0.5f;
	float X = FooterLeft + 16.f;
	const FSlateFontInfo Num = FontPx(EFace::NumSemiBold, 15.f, 0.f, false);
	const FSlateFontInfo Lab = FontPx(EFace::CapsSemiBold, 14.f, 0.3f, false);
	AshfallDraw::Icon(C, TEXT("credits"), FVector2f(X, Y), FVector2f(18.f, 18.f), AmberText());
	X += 24.f;
	const FString Cr = FString::FromInt(Core.Shop().GetCredits());
	AshfallDraw::Text(C, Cr, Num, FVector2f(X, Y), AmberText());
	X += AshfallDraw::Measure(Cr, Num).X + 18.f;
	if (const FAshfallCharacterModel* Ch = Core.Character())
	{
		const float Kg = Ch->CarriedWeightKg(), Cap = Ch->CarryCapacityKg();
		const bool bOver = Kg > Cap + 0.05f;
		const FString Carry = FString::Printf(TEXT("%sCARRY %.1f / %.0f kg"), bOver ? TEXT("OVER  ") : TEXT(""), Kg, Cap);
		AshfallDraw::Text(C, Carry, Lab, FVector2f(X, Y + 1.f), bOver ? AmberText() : White());
	}
	// Hints, right-aligned before the close hint, the kept ones in order.
	float Total = 0.f;
	int32 Count = 0;
	for (int32 I = 0; I < FooterHints.Num(); ++I)
	{
		if (FooterKept.IsValidIndex(I) && FooterKept[I])
		{
			Total += AshfallAnchor::PaintHint(nullptr, FooterHints[I], FVector2f::ZeroVector, 20.f) + (Count++ > 0 ? 14.f : 0.f);
		}
	}
	float HX = S.X - 16.f - 120.f - 6.f - Total;
	Count = 0;
	for (int32 I = 0; I < FooterHints.Num(); ++I)
	{
		if (FooterKept.IsValidIndex(I) && FooterKept[I])
		{
			HX += Count++ > 0 ? 14.f : 0.f;
			HX += AshfallAnchor::PaintHint(&C, FooterHints[I], FVector2f(HX, FooterTop + (FooterH - 20.f) * 0.5f), 20.f);
		}
	}
}

// ---------------------------------------------------------------- keys

FReply UAshfallAnchorWidget::NativeOnPreviewKeyDown(const FGeometry& G, const FKeyEvent& K)
{
	const FKey Key = K.GetKey();
	if (bOpen && K.IsControlDown() && (Key == EKeys::Left || Key == EKeys::Right))
	{
		Step(Key == EKeys::Left ? -1 : 1);
		return FReply::Handled();
	}
	return Super::NativeOnPreviewKeyDown(G, K);
}

FReply UAshfallAnchorWidget::NativeOnKeyDown(const FGeometry& G, const FKeyEvent& K)
{
	const FKey Key = K.GetKey();
	if (!bOpen)
	{
		return Super::NativeOnKeyDown(G, K);
	}
	if (Key == EKeys::Escape || Key == EKeys::Gamepad_FaceButton_Right || Key == EKeys::Gamepad_Special_Left)
	{
		CloseWorkspace();
		return FReply::Handled();
	}
	if ((K.IsControlDown() && (Key == EKeys::Left || Key == EKeys::Right))
		|| Key == EKeys::Gamepad_LeftShoulder || Key == EKeys::Gamepad_RightShoulder)
	{
		Step((Key == EKeys::Left || Key == EKeys::Gamepad_LeftShoulder) ? -1 : 1);
		return FReply::Handled();
	}
	if (Key == EKeys::Tab && !K.IsControlDown() && !K.IsAltDown())
	{
		if (R::IsPackPage(Current))
		{
			CloseWorkspace();
			return FReply::Handled();
		}
		return Super::NativeOnKeyDown(G, K);   // Unity: inside Journal and the device apps Tab moves focus
	}
	// Each device key toggles its own application (J, M, N, L), as Unity's GameSession; typing in a search field wins.
	const TSharedPtr<SWidget> Typed = FSlateApplication::Get().GetKeyboardFocusedWidget();
	const bool bTyping = Typed.IsValid() && (Typed->GetType() == FName(TEXT("SEditableText")) || Typed->GetType() == FName(TEXT("SMultiLineEditableText")));
	if (Key == EKeys::I && !K.IsControlDown() && !K.IsAltDown() && !bTyping)
	{
		CloseWorkspace();
		return FReply::Handled();
	}
	for (const EAshfallAnchorApp App : { EAshfallAnchorApp::Journal, EAshfallAnchorApp::Map, EAshfallAnchorApp::Diagnostics, EAshfallAnchorApp::Assistant })
	{
		const FString Want = R::Key(App);
		if (!K.IsControlDown() && Key.GetDisplayName().ToString() == Want && !(bTyping && Want.Len() == 1))
		{
			if (Current == App) CloseWorkspace(); else OpenApp(App);
			return FReply::Handled();
		}
	}
	// Bar keyboard: Left / Right along the bar while it has focus, Down into the app.
	const TArray<EAshfallAnchorApp>& BarApps = R::Bar();
	for (int32 I = 0; I < BarButtons.Num() && I < BarApps.Num(); ++I)
	{
		if (BarButtons[I]->HasFocus())
		{
			if (Key == EKeys::Left || Key == EKeys::Right)
			{
				const EAshfallAnchorApp Next = R::Step(BarApps[I], Key == EKeys::Left ? -1 : 1, [this](EAshfallAnchorApp A) { return Usable(A); });
				const int32 NextIdx = BarApps.IndexOfByKey(Next);
				if (BarButtons.IsValidIndex(NextIdx))
				{
					BarButtons[NextIdx]->Focus(GetOwningPlayer());
				}
				return FReply::Handled();
			}
			if (Key == EKeys::Down)
			{
				if (UAshfallAnchorApp* A = AppWidget(Current))
				{
					A->FocusContent();
					return FReply::Handled();
				}
			}
		}
	}
	return Super::NativeOnKeyDown(G, K);
}

FReply UAshfallAnchorWidget::NativeOnMouseButtonDown(const FGeometry& InGeometry, const FPointerEvent& InMouseEvent)
{
	return Super::NativeOnMouseButtonDown(InGeometry, InMouseEvent);
}

// ---------------------------------------------------------------- input in play

void UAshfallAnchorWidget::BindPlayInput()
{
	APlayerController* PC = GetOwningPlayer();
	ULocalPlayer* LP = PC ? PC->GetLocalPlayer() : nullptr;
	UEnhancedInputLocalPlayerSubsystem* Sub = LP ? LP->GetSubsystem<UEnhancedInputLocalPlayerSubsystem>() : nullptr;
	if (!Sub || PlayInput)
	{
		return;
	}
	auto Make = [this](const TCHAR* Name)
	{
		UInputAction* A = NewObject<UInputAction>(this, FName(Name), RF_Transient);
		A->ValueType = EInputActionValueType::Boolean;
		A->bConsumeInput = false;
		return A;
	};
	PlayContext = NewObject<UInputMappingContext>(this, TEXT("IMC_Anchor"), RF_Transient);
	TabAction = Make(TEXT("IA_Anchor"));
	InventoryAction = Make(TEXT("IA_AnchorInventory"));
	JournalAction = Make(TEXT("IA_Journal"));
	PlayContext->MapKey(TabAction, EKeys::Tab);
	PlayContext->MapKey(InventoryAction, EKeys::I);
	PlayContext->MapKey(InventoryAction, EKeys::Gamepad_Special_Left);
	PlayContext->MapKey(JournalAction, EKeys::J);
	CommsAction = Make(TEXT("IA_Comms"));
	PlayContext->MapKey(CommsAction, EKeys::K);
	MapAction = Make(TEXT("IA_Map"));
	DiagnosticsAction = Make(TEXT("IA_Diagnostics"));
	SlateAction = Make(TEXT("IA_Slate"));
	SelfTargetAction = Make(TEXT("IA_SelfTarget"));
	CycleTargetAction = Make(TEXT("IA_CycleTarget"));
	PlayContext->MapKey(MapAction, EKeys::M);
	PlayContext->MapKey(DiagnosticsAction, EKeys::N);
	PlayContext->MapKey(SlateAction, EKeys::L);
	PlayContext->MapKey(SelfTargetAction, EKeys::F1);
	PlayContext->MapKey(CycleTargetAction, EKeys::F2);
	// Hotbar 7, 8, 9, 0 (1-6 already reach the session through the controller's number keys and the combat area).
	const FKey Keys[] = { EKeys::Seven, EKeys::Eight, EKeys::Nine, EKeys::Zero };
	for (int32 I = 0; I < 4; ++I)
	{
		UInputAction* A = Make(*FString::Printf(TEXT("IA_Hotbar%d"), 7 + I));
		PlayContext->MapKey(A, Keys[I]);
		HotbarActions.Add(A);
	}
	PlayInput = NewObject<UEnhancedInputComponent>(PC, TEXT("AnchorPlayInput"), RF_Transient);
	PlayInput->BindAction(TabAction.Get(), ETriggerEvent::Started, this, &UAshfallAnchorWidget::OnTabAction);
	PlayInput->BindAction(InventoryAction.Get(), ETriggerEvent::Started, this, &UAshfallAnchorWidget::OnInventoryAction);
	PlayInput->BindAction(JournalAction.Get(), ETriggerEvent::Started, this, &UAshfallAnchorWidget::OnJournalAction);
	PlayInput->BindAction(CommsAction.Get(), ETriggerEvent::Started, this, &UAshfallAnchorWidget::OnCommsAction);
	PlayInput->BindAction(MapAction.Get(), ETriggerEvent::Started, this, &UAshfallAnchorWidget::OnDeviceAction, int32(EAshfallModal::Map));
	PlayInput->BindAction(DiagnosticsAction.Get(), ETriggerEvent::Started, this, &UAshfallAnchorWidget::OnDeviceAction, int32(EAshfallModal::Lattice));
	PlayInput->BindAction(SlateAction.Get(), ETriggerEvent::Started, this, &UAshfallAnchorWidget::OnDeviceAction, int32(EAshfallModal::Slate));
	PlayInput->BindAction(SelfTargetAction.Get(), ETriggerEvent::Started, this, &UAshfallAnchorWidget::OnSelfTargetAction);
	PlayInput->BindAction(CycleTargetAction.Get(), ETriggerEvent::Started, this, &UAshfallAnchorWidget::OnCycleTargetAction);
	for (int32 I = 0; I < HotbarActions.Num(); ++I)
	{
		PlayInput->BindAction(HotbarActions[I].Get(), ETriggerEvent::Started, this, &UAshfallAnchorWidget::OnHotbarAction, I < 3 ? 7 + I : 10);
	}
	PC->PushInputComponent(PlayInput);
	Sub->AddMappingContext(PlayContext, 2);
}

void UAshfallAnchorWidget::UnbindPlayInput()
{
	APlayerController* PC = GetOwningPlayer();
	if (PC && PlayInput)
	{
		PC->PopInputComponent(PlayInput);
	}
	ULocalPlayer* LP = PC ? PC->GetLocalPlayer() : nullptr;
	if (UEnhancedInputLocalPlayerSubsystem* Sub = LP ? LP->GetSubsystem<UEnhancedInputLocalPlayerSubsystem>() : nullptr)
	{
		if (PlayContext)
		{
			Sub->RemoveMappingContext(PlayContext);
		}
	}
	PlayInput = nullptr;
	PlayContext = nullptr;
	SelfTargetAction = nullptr;
	CycleTargetAction = nullptr;
	HotbarActions.Reset();
}

void UAshfallAnchorWidget::OnTabAction(const FInputActionValue& V)
{
	UAshfallSessionSubsystem* S = GetSession();
	if (!S || !S->GetCore().IsReady())
	{
		return;
	}
	// Tab opens the Inventory / Anchor workspace from play (whether armed or unarmed), or closes it.
	if (S->GetModal() == EAshfallModal::None || S->GetModal() == EAshfallModal::Inventory)
	{
		S->TogglePersonalWindow(EAshfallModal::Inventory);
	}
}

void UAshfallAnchorWidget::OnInventoryAction(const FInputActionValue& V)
{
	UAshfallSessionSubsystem* S = GetSession();
	if (!S || !S->GetCore().IsReady())
	{
		return;
	}
	if (S->GetModal() == EAshfallModal::None || S->GetModal() == EAshfallModal::Inventory)
	{
		S->TogglePersonalWindow(EAshfallModal::Inventory);
	}
}

void UAshfallAnchorWidget::OnJournalAction(const FInputActionValue& V)
{
	UAshfallSessionSubsystem* S = GetSession();
	if (S && S->GetCore().IsReady() && (S->GetModal() == EAshfallModal::None || S->GetModal() == EAshfallModal::Journal))
	{
		S->TogglePersonalWindow(EAshfallModal::Journal);
	}
}

void UAshfallAnchorWidget::OnCommsAction(const FInputActionValue& V)
{
	if (bOpen)
	{
		return;
	}
	if (UAshfallUiSubsystem* Ui = UAshfallUiSubsystem::Get(GetWorld()))
	{
		Ui->ToggleLatticeComms();
	}
}

void UAshfallAnchorWidget::OnDeviceAction(const FInputActionValue& V, int32 ModalValue)
{
	UAshfallSessionSubsystem* S = GetSession();
	const EAshfallModal M = static_cast<EAshfallModal>(ModalValue);
	if (S && S->GetCore().IsReady() && (S->GetModal() == EAshfallModal::None || S->GetModal() == M))
	{
		S->TogglePersonalWindow(M);
	}
}

void UAshfallAnchorWidget::OnHotbarAction(const FInputActionValue& V, int32 SlotNo)
{
	if (UAshfallSessionSubsystem* S = GetSession())
	{
		S->UseHotbar(SlotNo);   // only in play (the session checks)
	}
}

void UAshfallAnchorWidget::OnSelfTargetAction(const FInputActionValue& V)
{
	UAshfallSessionSubsystem* S = GetSession();
	if (!S || !S->GetCore().IsReady() || S->GetModal() != EAshfallModal::None)
	{
		return;
	}
	if (UAshfallPlayerCombat* Combat = UAshfallPlayerCombat::Find(GetWorld()))
	{
		Combat->SelectSelfTarget();
	}
}

void UAshfallAnchorWidget::OnCycleTargetAction(const FInputActionValue& V)
{
	UAshfallSessionSubsystem* S = GetSession();
	if (!S || !S->GetCore().IsReady() || S->GetModal() != EAshfallModal::None)
	{
		return;
	}
	if (UAshfallPlayerCombat* Combat = UAshfallPlayerCombat::Find(GetWorld()))
	{
		Combat->CycleSecondaryTarget();
	}
}

// ---------------------------------------------------------------- QA

void UAshfallAnchorWidget::HandleQaCommand(const FString& Name, const TSharedPtr<FJsonObject>& Args, bool& bHandled, FString& OutError)
{
	if (bHandled || !Name.StartsWith(TEXT("ui.anchor.")))
	{
		return;
	}
	bHandled = true;
	const FString Verb = Name.Mid(10);
	if (Verb == TEXT("open"))
	{
		FString Id;
		EAshfallAnchorApp App = EAshfallAnchorApp::Inventory;
		bool bRouteToEquipment = false;
		bool bRouteToImplants = false;
		if (Args.IsValid() && Args->TryGetStringField(TEXT("app"), Id))
		{
			bRouteToEquipment = Id.Equals(TEXT("equipment"), ESearchCase::IgnoreCase) || Id.Equals(TEXT("lattice-app-equipment"), ESearchCase::IgnoreCase);
			bRouteToImplants = Id.Equals(TEXT("implants"), ESearchCase::IgnoreCase) || Id.Equals(TEXT("lattice-app-implants"), ESearchCase::IgnoreCase);
			if (bRouteToEquipment || bRouteToImplants)
			{
				App = EAshfallAnchorApp::Inventory;
			}
			else if (!R::TryParse(Id, App))
			{
				OutError = FString::Printf(TEXT("bad_app: no Anchor application '%s'"), *Id);
				return;
			}
		}
		if (!OpenApp(App))
		{
			OutError = FString::Printf(TEXT("refused: %s cannot open now"), *R::Label(App));
		}
		else if (bRouteToEquipment || bRouteToImplants)
		{
			if (UAshfallAnchorInventoryApp* Inv = Cast<UAshfallAnchorInventoryApp>(AppWidget(EAshfallAnchorApp::Inventory)))
			{
				Inv->SetStageTab(bRouteToImplants ? EAshfallInventoryStageTab::Implants : EAshfallInventoryStageTab::Equipment);
			}
		}
		return;
	}
	if (Verb == TEXT("close"))
	{
		CloseWorkspace();
		return;
	}
	if (UAshfallAnchorApp* A = AppWidget(Current))
	{
		if (bOpen && A->HandleQa(Verb, Args, OutError))
		{
			return;
		}
	}
	OutError = FString::Printf(TEXT("unknown: %s (open the application first)"), *Name);
}

void UAshfallAnchorWidget::HandleQaSnapshot(const TSharedRef<FJsonObject>& Snapshot)
{
	TSharedRef<FJsonObject> A = MakeShared<FJsonObject>();
	AppendQaState(A);
	Snapshot->SetObjectField(TEXT("anchor"), A);
}

void UAshfallAnchorWidget::AppendQaState(const TSharedRef<FJsonObject>& Out) const
{
	Out->SetBoolField(TEXT("open"), bOpen);
	Out->SetStringField(TEXT("app"), R::Id(Current));
	Out->SetStringField(TEXT("appLabel"), R::Label(Current));
	Out->SetNumberField(TEXT("unfold"), Unfold);
	Out->SetNumberField(TEXT("panelScale"), PanelScale);
	Out->SetNumberField(TEXT("panelTiltDeg"), PanelTiltDeg());
	Out->SetBoolField(TEXT("hologramFigure"), Current == EAshfallAnchorApp::Inventory);
	const UAshfallAnchorWristRig* Rig = EnsureWristRig(false);
	Out->SetBoolField(TEXT("wristVisible"), Rig && Rig->IsVisible());
	Out->SetNumberField(TEXT("wristRaise"), Rig ? Rig->GetRaiseBlend() : 0.f);
	Out->SetBoolField(TEXT("deviceMeshLoaded"), Rig && Rig->HasDeviceMesh());
	Out->SetNumberField(TEXT("opens"), Opens);
	Out->SetNumberField(TEXT("switches"), Switches);
	Out->SetBoolField(TEXT("barIcons"), bBarIcons);
	Out->SetStringField(TEXT("notice"), NoticeText && FSlateApplication::Get().GetCurrentTime() < NoticeUntil ? NoticeText->GetText().ToString() : FString());
	TArray<TSharedPtr<FJsonValue>> Usables, Hints;
	for (EAshfallAnchorApp App : R::Bar())
	{
		if (Usable(App))
		{
			Usables.Add(MakeShared<FJsonValueString>(R::Id(App)));
		}
	}
	Out->SetArrayField(TEXT("usable"), Usables);
	for (int32 I = 0; I < FooterHints.Num(); ++I)
	{
		if (FooterKept.IsValidIndex(I) && FooterKept[I])
		{
			Hints.Add(MakeShared<FJsonValueString>(FString::Join(FooterHints[I].Keys, TEXT(" ")) + TEXT(" · ") + FooterHints[I].Label));
		}
	}
	Out->SetArrayField(TEXT("hints"), Hints);
	if (const UAshfallAnchorApp* A = AppWidget(Current))
	{
		TSharedRef<FJsonObject> State = MakeShared<FJsonObject>();
		A->AppendStateQa(State);
		Out->SetObjectField(TEXT("state"), State);
	}
}

void UAshfallAnchorWidget::AppendQaAll(TArray<TSharedPtr<FJsonValue>>& OutElements) const
{
	AppendQaElements(OutElements);
	for (const TObjectPtr<UAshfallAnchorApp>& A : Apps)
	{
		if (A && bOpen && A->GetVisibility() != ESlateVisibility::Collapsed)
		{
			A->AppendQaElements(OutElements);
			A->AppendCellsQa(OutElements);
		}
	}
}
