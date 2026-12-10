#include "UI/AshfallHudWidget.h"

#include "Assembly/AshfallAssemblyBench.h"
#include "Blueprint/WidgetTree.h"
#include "Components/CanvasPanel.h"
#include "Components/CanvasPanelSlot.h"
#include "Components/HorizontalBox.h"
#include "Components/HorizontalBoxSlot.h"
#include "Components/Overlay.h"
#include "Components/OverlaySlot.h"
#include "Components/SizeBox.h"
#include "Components/TextBlock.h"
#include "Components/VerticalBox.h"
#include "Components/VerticalBoxSlot.h"
#include "Core/AshfallUnitySpace.h"
#include "Dom/JsonObject.h"
#include "Dom/JsonValue.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Framework/Application/SlateApplication.h"
#include "Game/AshfallSessionSubsystem.h"
#include "Game/AshfallCharacterModel.h"
#include "Game/AshfallHotbarModel.h"
#include "Game/AshfallQuestJournal.h"
#include "Game/AshfallSurvivalModel.h"
#include "Game/AshfallCarryMounts.h"
#include "Game/AshfallCraftingModel.h"
#include "Game/AshfallJobBoard.h"
#include "Game/AshfallNpc.h"
#include "Game/AshfallWeaponLoadout.h"
#include "Game/AshfallRadioQueue.h"
#include "Game/AshfallLatticeModel.h"
#include "Camera/PlayerCameraManager.h"
#include "Combat/AshfallBurnSubsystem.h"
#include "Combat/AshfallCombatData.h"
#include "Combat/AshfallCombatRules.h"
#include "Combat/AshfallDroid.h"
#include "Combat/AshfallHealthComponent.h"
#include "Combat/AshfallPlayerCombat.h"
#include "Combat/AshfallReconDrone.h"
#include "Companion/AshfallPip.h"
#include "Core/AshfallLandmark.h"
#include "Interact/AshfallBermsWorldData.h"
#include "Interact/AshfallInteractActors.h"
#include "Interact/AshfallInteractHooks.h"
#include "Loot/AshfallSalvageNode.h"
#include "Npc/AshfallPerson.h"
#include "UI/Anchor/AshfallAnchorApp.h"
#include "Vehicles/AshfallGarageActors.h"
#include "Vehicles/AshfallVehicle.h"
#include "Vehicles/AshfallVehicleDirector.h"
#include "UI/Anchor/AshfallAnchorRules.h"
#include "Player/AshfallCharacter.h"
#include "Player/AshfallPlayerController.h"
#include "UI/AshfallInterfaceAudio.h"
#include "UI/AshfallSettings.h"
#include "UI/Anchor/AshfallAnchorDeviceApps.h"
#include "Weather/AshfallWeatherModel.h"
#include "Weather/AshfallWeatherSubsystem.h"
#include "World/AshfallDayCycle.h"
#include "World/AshfallTimeSubsystem.h"

#include UE_INLINE_GENERATED_CPP_BY_NAME(AshfallHudWidget)

using namespace AshfallStyle;
namespace T = AshfallTokens::Type;

namespace AshfallHud
{
	/** Vitality without combat: the character's derived health (Unity VITALITY n / max). */
	float CharacterHealth(const FAshfallSessionCore& Core) { return Core.Character() ? Core.Character()->Stat(TEXT("health")) : 0.f; }
	constexpr float QuietSeconds = 6.f;
	constexpr float FadeIn = 0.2f;
	constexpr float FadeOut = 0.6f;
	constexpr float NoticeSeconds = 5.f;

	/** Unity OcularMarks lens: x from the screen edge for a y in the 1080 frame. */
	float LensOuter(float Y) { return 10.f + (Y - 540.f) * (Y - 540.f) / 6400.f; }
	float LensInner(float Y) { return LensOuter(Y) + 6.f + 5.f * FMath::Clamp(1.f - FMath::Square((Y - 540.f) / 420.f), 0.f, 1.f); }

	FVector2f Cubic(const FVector2f& P0, const FVector2f& P1, const FVector2f& P2, const FVector2f& P3, float T)
	{
		const float U = 1.f - T;
		return P0 * U * U * U + P1 * 3.f * U * U * T + P2 * 3.f * U * T * T + P3 * T * T * T;
	}

	float Smooth(float T) { T = FMath::Clamp(T, 0.f, 1.f); return T * T * (3.f - 2.f * T); }

	const TCHAR* Cardinal(int32 Index)
	{
		static const TCHAR* Names[] = { TEXT("N"), TEXT("NE"), TEXT("E"), TEXT("SE"), TEXT("S"), TEXT("SW"), TEXT("W"), TEXT("NW") };
		return Names[((Index % 8) + 8) % 8];
	}

	FLinearColor ConColour(EAshfallEnemyCon Con)
	{
		switch (Con)
		{
		case EAshfallEnemyCon::Grey:   return FLinearColor(FColor(0x98, 0xA2, 0xA8)); // harmless
		case EAshfallEnemyCon::Green:  return FLinearColor(FColor(0x52, 0xD6, 0x7A)); // same level
		case EAshfallEnemyCon::Orange: return FLinearColor(FColor(0xF5, 0x94, 0x32)); // hard
		default:                       return FLinearColor(FColor(0xF2, 0x44, 0x3D)); // probably kill you
		}
	}

	EAshfallEnemyCon EvaluateDroidCon(const AAshfallDroid* Droid, int32 PlayerLevel, const UAshfallPlayerCombat* CombatComp)
	{
		if (!Droid) return EAshfallEnemyCon::Green;
		float ThreatScore = -1.f;
		if (CombatComp && Droid->Record.IsValid())
		{
			ThreatScore = FAshfallDroidThreat::Estimate(FAshfallDroidProfile::FromRecord(Droid->Record), CombatComp->Profile()).Threat;
		}
		return FAshfallDroidThreat::ConFor(Droid->ThreatLevel, PlayerLevel, ThreatScore);
	}

	void ProgramVisual(const FString& ProgramId, FString& OutIcon, FString& OutLabel)
	{
		if (ProgramId == TEXT("nano_aegis")) { OutIcon = TEXT("shield"); OutLabel = TEXT("Shield"); return; }
		if (ProgramId == TEXT("nano_mend")) { OutIcon = TEXT("regen"); OutLabel = TEXT("Mend"); return; }
		if (ProgramId == TEXT("nano_snare")) { OutIcon = TEXT("threat"); OutLabel = TEXT("Snare"); return; }
		if (ProgramId == TEXT("emp_pulse")) { OutIcon = TEXT("energy"); OutLabel = TEXT("EMP"); return; }
		if (ProgramId == TEXT("nano_overcharge")) { OutIcon = TEXT("critical"); OutLabel = TEXT("Surge"); return; }
		if (ProgramId == TEXT("nano_repair")) { OutIcon = TEXT("heart"); OutLabel = TEXT("Repair"); return; }
		if (ProgramId == TEXT("field_scan_ping")) { OutIcon = TEXT("scan"); OutLabel = TEXT("Scan"); return; }
		if (ProgramId == TEXT("nano_hijack")) { OutIcon = TEXT("threat"); OutLabel = TEXT("Override"); return; }
		if (ProgramId == TEXT("recon_drone")) { OutIcon = TEXT("scan"); OutLabel = TEXT("Drone"); return; }
		OutIcon = TEXT("diagnostics");
		OutLabel = ProgramId;
	}
}

void UAshfallHudWidget::NativeOnInitialized()
{
	Super::NativeOnInitialized();
	SetVisibility(ESlateVisibility::HitTestInvisible);

	Root = WidgetTree->ConstructWidget<UCanvasPanel>(UCanvasPanel::StaticClass(), TEXT("HudRoot"));
	WidgetTree->RootWidget = Root;

	// One full-screen paint layer for the drawn HUD.
	TWeakObjectPtr<UAshfallHudWidget> Weak(this);
	Canvas = MakePaint(FVector2D(1920.0, 1080.0), [Weak](AshfallDraw::FCtx& C, FVector2f S)
	{
		if (const UAshfallHudWidget* Self = Weak.Get())
		{
			Self->PaintHud(C, S);
		}
	});
	UCanvasPanelSlot* CanvasSlot = Root->AddChildToCanvas(Canvas);
	CanvasSlot->SetAnchors(FAnchors(0.f, 0.f, 1.f, 1.f));
	CanvasSlot->SetOffsets(FMargin(0.f));

	// Interaction prompt: [E] label, centred, bottom 150, on the soft lozenge.
	UOverlay* PromptOverlay = WidgetTree->ConstructWidget<UOverlay>(UOverlay::StaticClass());
	PromptBacking = MakePaint(FVector2D(10.0, 32.0), [Weak](AshfallDraw::FCtx& C, FVector2f S)
	{
		const UAshfallHudWidget* Self = Weak.Get();
		if (!Self)
		{
			return;
		}
		const float Pad = FMath::Max(18.f, S.Y * 0.9f);
		AshfallDraw::Texture(C, AshfallDraw::Falloff(AshfallDraw::EFalloff::SoftBacking), FVector2f(-Pad, -5.f), S + FVector2f(2.f * Pad, 10.f),
			WithAlpha(Halo(), FMath::Lerp(0.40f, 0.86f, Self->SunVisibility)), AshfallDraw::SoftBackingMargin());
	});
	PromptOverlay->AddChildToOverlay(PromptBacking)->SetHorizontalAlignment(HAlign_Fill);
	PromptRow = WidgetTree->ConstructWidget<UHorizontalBox>(UHorizontalBox::StaticClass());
	PromptCap = MakePaint(FVector2D(Larger(18.f), Larger(18.f)), [Weak](AshfallDraw::FCtx& C, FVector2f S)
	{
		// Unity SplitPrompt: only a real key in front makes a cap ("Hold E · Cut" reads [E] Hold · Cut).
		const UAshfallHudWidget* Self = Weak.Get();
		if (Self && !Self->PromptKey.IsEmpty())
		{
			const FString DrawnKey = UAshfallWidgetBase::DisplayKeyCap(Self->PromptKey, UAshfallWidgetBase::IsGamepadActive(Self));
			AshfallDraw::KeyCap(C, DrawnKey, FVector2f::ZeroVector, S.Y, WhiteDim(), White(), Larger(10.f));
		}
	});
	UHorizontalBoxSlot* CapSlot = PromptRow->AddChildToHorizontalBox(PromptCap);
	CapSlot->SetVerticalAlignment(VAlign_Center);
	CapSlot->SetPadding(FMargin(0.f, 0.f, 8.f, 0.f));
	PromptText = MakeText(FString(), Font(T::Body), White());
	PromptRow->AddChildToHorizontalBox(PromptText)->SetVerticalAlignment(VAlign_Center);
	UOverlaySlot* RowSlot = PromptOverlay->AddChildToOverlay(PromptRow);
	RowSlot->SetVerticalAlignment(VAlign_Center);
	AddToCanvas(Root, PromptOverlay, FAnchors(0.5f, 1.f), FVector2D(0.5, 1.0), FVector2D(0.0, -150.0));
	NameForQa(PromptText, TEXT("hud-prompt"));

	// Notice plate (right column: right 44, top 300, 330 wide).
	USizeBox* NoticeSize = WidgetTree->ConstructWidget<USizeBox>(USizeBox::StaticClass());
	NoticeSize->SetWidthOverride(Larger(330.f));
	UOverlay* NoticeOverlay = WidgetTree->ConstructWidget<UOverlay>(UOverlay::StaticClass());
	NoticeOverlay->AddChildToOverlay(MakePaint(FVector2D(330.0, 60.0), [](AshfallDraw::FCtx& C, FVector2f S)
	{
		AshfallDraw::CutFrame(C, FVector2f::ZeroVector, S, FVector4f(20.f, 9.f, 10.f, 26.f), WithAlpha(Backing(), 0.75f * AshfallTokens::Alpha::Panel), AmberDim(), LinePlate, true); C.Layer += 1;
	}))->SetHorizontalAlignment(HAlign_Fill);
	NoticeBox = WidgetTree->ConstructWidget<UVerticalBox>(UVerticalBox::StaticClass());
	UHorizontalBox* NoticeHead = WidgetTree->ConstructWidget<UHorizontalBox>(UHorizontalBox::StaticClass());
	NoticeHead->AddChildToHorizontalBox(MakeIcon(TEXT("warning"), Larger(14.f), Amber(), true))->SetVerticalAlignment(VAlign_Center);
	UHorizontalBoxSlot* HeadText = NoticeHead->AddChildToHorizontalBox(MakeLabel(TEXT("Notice"), T::Caption, AmberText()));
	HeadText->SetPadding(FMargin(6.f, 0.f, 0.f, 0.f));
	HeadText->SetVerticalAlignment(VAlign_Center);
	NoticeBox->AddChildToVerticalBox(NoticeHead)->SetPadding(FMargin(0.f, 0.f, 0.f, 4.f));
	NoticeBox->AddChildToVerticalBox(MakePaint(FVector2D(296.0, 1.0), [](AshfallDraw::FCtx& C, FVector2f S)
	{
		AshfallDraw::Rect(C, FVector2f::ZeroVector, S, WithAlpha(AmberDim(), 0.8f));
	}))->SetPadding(FMargin(0.f, 0.f, 0.f, 6.f));
	NoticeText = MakeText(FString(), Font(T::Body), White(), true);
	NoticeBox->AddChildToVerticalBox(NoticeText);
	UOverlaySlot* NoticeBoxSlot = NoticeOverlay->AddChildToOverlay(NoticeBox);
	NoticeBoxSlot->SetPadding(FMargin(20.f, 12.f, 16.f, 14.f));
	NoticeSize->SetContent(NoticeOverlay);
	AddToCanvas(Root, NoticeSize, FAnchors(1.f, 0.f), FVector2D(1.0, 0.0), FVector2D(-44.0, 300.0));
	NoticeSize->SetRenderOpacity(0.f);
	NameForQa(NoticeText, TEXT("hud-notice"));
	NameForQa(NoticeSize, TEXT("hud-notice-plate"));

	// Bark caption: centred, bottom 214, 760 wide, head row (chevron, SPEAKER, chevron) and the line.
	USizeBox* BarkSize = WidgetTree->ConstructWidget<USizeBox>(USizeBox::StaticClass());
	BarkSize->SetWidthOverride(760.f);
	UOverlay* BarkOverlay = WidgetTree->ConstructWidget<UOverlay>(UOverlay::StaticClass());
	BarkOverlay->AddChildToOverlay(MakePaint(FVector2D(760.0, 50.0), [Weak](AshfallDraw::FCtx& C, FVector2f S)
	{
		const UAshfallHudWidget* Self = Weak.Get();
		if (!Self || !Self->bBarkShown)
		{
			return;
		}
		const float W = FMath::Clamp(Self->BarkTextWidth, 40.f, 760.f);
		if (Self->Layout == EAshfallHudLayout::Station)
		{
			// The bench look: an amber-edged plate on bg-panel behind the caption (Unity BenchStationChrome).
			const float PlateW = W + 48.f;
			AshfallDraw::CutFrame(C, FVector2f((760.f - PlateW) * 0.5f, -8.f), FVector2f(PlateW, S.Y + 16.f), FVector4f(8.f, 0.f, 8.f, 0.f), BgPanel(), AmberDim(), 1.5f); C.Layer += 1;
			return;
		}
		// Falloff 200 beyond the line each side, top -52, bottom -46; night factor from the sun.
		const float Inset = (760.f - W) * 0.5f - 200.f;
		const float Factor = FMath::Lerp(0.46f / 0.72f, 1.f, Self->SunVisibility);
		AshfallDraw::Texture(C, AshfallDraw::Falloff(AshfallDraw::EFalloff::Bark), FVector2f(Inset, -52.f), FVector2f(760.f - 2.f * Inset, S.Y + 98.f), WithAlpha(Halo(), Factor));
	}))->SetHorizontalAlignment(HAlign_Fill);
	BarkBox = WidgetTree->ConstructWidget<UVerticalBox>(UVerticalBox::StaticClass());
	UHorizontalBox* BarkHead = WidgetTree->ConstructWidget<UHorizontalBox>(UHorizontalBox::StaticClass());
	BarkLeft = MakeIcon(TEXT("back"), Larger(16.f), AmberText(), true);
	BarkRight = MakeIcon(TEXT("forward"), Larger(16.f), AmberText(), true);
	BarkSpeaker = MakeText(FString(), FontPx(EFace::CapsMedium, 10.f, 1.5f), AmberText());
	BarkHead->AddChildToHorizontalBox(BarkLeft)->SetPadding(FMargin(6.f, 0.f));
	BarkHead->AddChildToHorizontalBox(BarkSpeaker)->SetVerticalAlignment(VAlign_Center);
	BarkHead->AddChildToHorizontalBox(BarkRight)->SetPadding(FMargin(6.f, 0.f));
	BarkBox->AddChildToVerticalBox(BarkHead)->SetHorizontalAlignment(HAlign_Center);
	BarkText = MakeText(FString(), FontPx(EFace::TextMedium, 13.f), White(), true);
	BarkText->SetJustification(ETextJustify::Center);
	UVerticalBoxSlot* BarkTextSlot = BarkBox->AddChildToVerticalBox(BarkText);
	BarkTextSlot->SetHorizontalAlignment(HAlign_Center);
	BarkTextSlot->SetPadding(FMargin(0.f, 2.f, 0.f, 0.f));
	BarkOverlay->AddChildToOverlay(BarkBox)->SetHorizontalAlignment(HAlign_Fill);
	BarkSize->SetContent(BarkOverlay);
	AddToCanvas(Root, BarkSize, FAnchors(0.5f, 1.f), FVector2D(0.5, 1.0), FVector2D(0.0, -214.0));
	BarkSize->SetRenderOpacity(0.f);
	NameForQa(BarkSpeaker, TEXT("hud-bark-speaker"));
	NameForQa(BarkText, TEXT("hud-bark-text"));
	NameForQa(BarkSize, TEXT("hud-bark"));
	NameForQa(Canvas, TEXT("hud"));

	// Radio caption line (#radio-text: centred, under the speaker at top 108, 720 wide, wrapped).
	RadioText = MakeText(FString(), Font(T::Body), White(), false);
	RadioText->SetJustification(ETextJustify::Center);
	RadioText->SetWrapTextAt(720.f);
	AddToCanvas(Root, RadioText, FAnchors(0.5f, 0.f), FVector2D(0.5, 0.0), FVector2D(0.0, 128.0));
	RadioText->SetRenderOpacity(0.f);
	NameForQa(RadioText, TEXT("hud-radio-text"));

	const double Now = FSlateApplication::IsInitialized() ? FSlateApplication::Get().GetCurrentTime() : 0.0;
	for (int32 G = 0; G < GCount; ++G)
	{
		WokeAt[G] = Now;
	}
	PipCaptionHandle = AAshfallPip::OnCaption.AddWeakLambda(this, [this](const FString& Speaker, const FString& Text, float Seconds)
	{
		ShowCaption(Speaker, Text, 0);
		if (!Text.IsEmpty() && Seconds > 0.f && FSlateApplication::IsInitialized())
		{
			CaptionUntil = FSlateApplication::Get().GetCurrentTime() + Seconds;
		}
	});
	if (UAshfallWeatherSubsystem* WeatherSub = GetWorld() ? GetWorld()->GetSubsystem<UAshfallWeatherSubsystem>() : nullptr)
	{
		BoundWeather = WeatherSub;
		WeatherAnnouncementHandle = WeatherSub->OnAnnouncement.AddWeakLambda(this, [this](const FString& Speaker, const FString& Text, const FString&)
		{
			if (Text.IsEmpty()) return;
			WeatherRadioSpeaker = Speaker.IsEmpty() ? FString(TEXT("Warden Ossa")) : Speaker;
			WeatherRadioText = Text;
			WeatherRadioUntil = (FSlateApplication::IsInitialized() ? FSlateApplication::Get().GetCurrentTime() : 0.0) + 7.0;
		});
	}
	CombatNumberHandle = UAshfallHealthComponent::OnCombatNumber().AddUObject(this, &UAshfallHudWidget::HandleCombatNumber);
	AshfallInterfaceAudio::Play(this, EAshfallCue::LatticeSync);
}

void UAshfallHudWidget::NativeDestruct()
{
	if (CombatNumberHandle.IsValid())
	{
		UAshfallHealthComponent::OnCombatNumber().Remove(CombatNumberHandle);
		CombatNumberHandle.Reset();
	}
	if (PipCaptionHandle.IsValid())
	{
		AAshfallPip::OnCaption.Remove(PipCaptionHandle);
		PipCaptionHandle.Reset();
	}
	if (WeatherAnnouncementHandle.IsValid())
	{
		if (UAshfallWeatherSubsystem* WeatherSub = BoundWeather.Get())
		{
			WeatherSub->OnAnnouncement.Remove(WeatherAnnouncementHandle);
		}
		WeatherAnnouncementHandle.Reset();
	}
	BoundWeather.Reset();
	Super::NativeDestruct();
}

void UAshfallHudWidget::SetLayout(EAshfallHudLayout InLayout)
{
	if (Layout != InLayout)
	{
		Layout = InLayout;
		WakeAll();
	}
}

void UAshfallHudWidget::WakeAll()
{
	const double Now = FSlateApplication::IsInitialized() ? FSlateApplication::Get().GetCurrentTime() : 0.0;
	for (int32 G = 0; G < GCount; ++G)
	{
		WokeAt[G] = Now;
	}
}

void UAshfallHudWidget::ShowNotice(const FString& Text)
{
	if (!NoticeText || Text.IsEmpty())
	{
		return;
	}
	// Unity CommsRules.DeveloperNotice: words the development bridge raised never reach the plate.
	if (Text.StartsWith(TEXT("Dev:")) || Text.StartsWith(TEXT("dev.")) || Text.StartsWith(TEXT("survival ")))
	{
		return;
	}
	NoticeText->SetText(FText::FromString(Text));
	NoticeShown = Text;
	NoticeUntil = FSlateApplication::Get().GetCurrentTime() + AshfallHud::NoticeSeconds;
	AshfallInterfaceAudio::Play(this, EAshfallCue::LatticeNotice);
}

void UAshfallHudWidget::ShowCaption(const FString& Speaker, const FString& Text, int32 Side)
{
	if (!BarkText)
	{
		return;
	}
	if (Text.IsEmpty())
	{
		bBarkShown = false;
		BarkAlpha = 0.f; // Hide() cuts instantly (BarkCaptionView)
		CaptionUntil = 0.0;
		return;
	}
	const bool bNew = !bBarkShown || BarkText->GetText().ToString() != Text;
	BarkSpeaker->SetText(FText::FromString(Speaker.ToUpper()));
	BarkText->SetText(FText::FromString(Text));
	BarkSide = FMath::Clamp(Side, -1, 1);
	BarkLeft->SetRenderOpacity(BarkSide < 0 ? 1.f : 0.f);
	BarkRight->SetRenderOpacity(BarkSide > 0 ? 1.f : 0.f);
	BarkTextWidth = FMath::Min(760.f, AshfallDraw::Measure(Text, FontPx(EFace::TextMedium, 13.f)).X);
	if (bNew)
	{
		BarkAlpha = 0.f;
	}
	bBarkShown = true;
	CaptionUntil = 0.0;
}

float UAshfallHudWidget::ComputeGroupTarget(EAshfallHudLayout InLayout, EGroup Group, bool bAdaptive, bool bAwake, bool bAltHeld, bool bArmed, bool bHasLevel, bool bDriving)
{
	const bool bPlay = InLayout == EAshfallHudLayout::Play;
	const bool bDevice = InLayout == EAshfallHudLayout::Device;
	const bool bWindow = InLayout == EAshfallHudLayout::Window;
	switch (InLayout)
	{
	case EAshfallHudLayout::Play:
	case EAshfallHudLayout::Window:
	case EAshfallHudLayout::Device:
		switch (Group)
		{
		case GFrame:
		case GCompass:
		case GStatus:
		case GMission:
		case GVitals:
		case GNeeds:
			return 1.f;
		case GHotbar:
			return (bPlay || bDevice) ? 1.f : 0.f;
		case GWeapon:
			return (bPlay && bArmed) ? 1.f : 0.f;
		case GVehicle:
			return ((bPlay || bWindow) && bDriving) ? 1.f : 0.f;
		case GMissionDetail:
			return (bWindow || bDevice || bAwake) ? 1.f : 0.f;
		case GCompassDetail:
			return (bWindow || bAwake) ? 1.f : 0.f;
		case GHints:
			return (bPlay && (!bAdaptive || bAltHeld)) ? 1.f : 0.f;
		case GActions:
			return (bPlay && bAltHeld) ? 1.f : 0.f;
		case GLevel:
			return bHasLevel ? 1.f : 0.f;
		default:
			return 0.f;
		}
	case EAshfallHudLayout::Station:
		return Group == GFrame ? 1.f : 0.f;
	default:
		return 0.f;
	}
}

void UAshfallHudWidget::UpdateGroups(float Dt)
{
	const double Now = FSlateApplication::Get().GetCurrentTime();
	const bool bAdaptive = FAshfallSettings::Get().Mode == EAshfallInterfaceMode::Adaptive;
	const bool bWindow = Layout == EAshfallHudLayout::Window;
	if (bAltHeld || bWindow)
	{
		WakeAll();
	}
	auto Awake = [&](EGroup G) { return !bAdaptive || Now - WokeAt[G] < AshfallHud::QuietSeconds; };
	float Target[GCount] = {};
	for (int32 G = 0; G < GCount; ++G)
	{
		const EGroup Group = static_cast<EGroup>(G);
		Target[G] = ComputeGroupTarget(Layout, Group, bAdaptive, Awake(Group), bAltHeld, Model.bArmed, Model.bHasLevel, Model.bDrivingVehicle);
	}
	const bool bReduced = ReducedMotion();
	for (int32 G = 0; G < GCount; ++G)
	{
		if (bReduced)
		{
			Alpha[G] = Target[G];
		}
		else
		{
			const float Speed = Target[G] > Alpha[G] ? 1.f / AshfallHud::FadeIn : 1.f / AshfallHud::FadeOut;
			Alpha[G] = FMath::FInterpConstantTo(Alpha[G], Target[G], Dt, Speed);
		}
	}
}

void UAshfallHudWidget::HandleCombatNumber(const FAshfallCombatNumberEvent& Event)
{
	if (Event.World.Get() != GetWorld() || Event.Amount < 0.5f)
	{
		return;
	}
	const int32 Rounded = FMath::Max(1, FMath::RoundToInt(Event.Amount));
	FString Text;
	float Lifetime = 1.0f;
	switch (Event.Kind)
	{
	case EAshfallCombatNumberKind::EnemyCritical:
		Text = FString::Printf(TEXT("-%d!"), Rounded);
		Lifetime = 1.25f;
		break;
	case EAshfallCombatNumberKind::PlayerDamage:
		Text = FString::Printf(TEXT("-%d"), Rounded);
		Lifetime = 1.15f;
		break;
	case EAshfallCombatNumberKind::PlayerHeal:
		Text = FString::Printf(TEXT("+%d"), Rounded);
		Lifetime = 1.2f;
		break;
	default:
		Text = FString::Printf(TEXT("-%d"), Rounded);
		Lifetime = 1.0f;
		break;
	}

	int32 RecentSameActor = 0;
	for (const FFloatingCombatNumber& Existing : FloatingNumbers)
	{
		if (Existing.Age < 0.35f && Existing.TargetActor.Get() == Event.TargetActor.Get())
		{
			++RecentSameActor;
		}
	}

	FFloatingCombatNumber Entry;
	Entry.TargetActor = Event.TargetActor;
	Entry.WorldPos = Event.WorldLocation;
	Entry.LocalOffset = Event.LocalOffset;
	Entry.Text = MoveTemp(Text);
	Entry.Kind = Event.Kind;
	Entry.Age = 0.f;
	Entry.Lifetime = Lifetime;
	Entry.XJitter = FMath::FRandRange(-18.f, 18.f);
	Entry.StackYOffset = float(RecentSameActor % 4) * 18.f;
	if (FloatingNumbers.Num() >= 32)
	{
		FloatingNumbers.RemoveAt(0);
	}
	FloatingNumbers.Add(MoveTemp(Entry));
}

void UAshfallHudWidget::NativeTick(const FGeometry& MyGeometry, float InDeltaTime)
{
	Super::NativeTick(MyGeometry, InDeltaTime);
	const FVector2D Local = MyGeometry.GetLocalSize();
	Width = FMath::Max(1.f, static_cast<float>(Local.X));
	Height = FMath::Max(1.f, static_cast<float>(Local.Y));

	GeoScale = FMath::Max(0.01f, MyGeometry.GetAccumulatedLayoutTransform().GetScale());
	UWorld* World = GetWorld();
	AAshfallPlayerController* PC = Cast<AAshfallPlayerController>(GetOwningPlayer());
	AAshfallCharacter* PlayerCharacter = PC ? PC->GetAshfallCharacter() : nullptr;
	if (PlayerCharacter)
	{
		// GetViewYaw is already the Unity-space yaw (clockwise from +Z; the QA camera.yaw reads it directly).
		Heading = FMath::Fmod(PlayerCharacter->GetViewYaw() + 720.f, 360.f);
		AshfallAnchorRules::SplitPrompt(PlayerCharacter->GetInteractionPromptText().ToString(), PromptKey, Prompt);
		if (PromptKey.IsEmpty() && !Prompt.IsEmpty() && !Prompt.Contains(TEXT(" · ")))
		{
			PromptKey = TEXT("E");   // the slice's prompts are written without the key ("Talk to Mira")
		}
	}
	bAltHeld = PC && PC->IsCursorFreed();
	if (World)
	{
		TActorIterator<AAshfallDayCycle> DayCycle(World);
		if (DayCycle)
		{
			SunVisibility = DayCycle->GetCurrentFrame().SunVisibility;
		}
		if (const UAshfallTimeSubsystem* Time = World->GetSubsystem<UAshfallTimeSubsystem>())
		{
			Hour = Time->GetHour();
		}
		if (const UAshfallWeatherSubsystem* WeatherSub = World->GetSubsystem<UAshfallWeatherSubsystem>())
		{
			Model.Weather = FAshfallWeatherRules::Name(WeatherSub->GetState()).ToUpper();
		}
		else
		{
			Model.Weather = TEXT("CALM");
		}
	}
	HitMarkerTimer = FMath::Max(0.f, HitMarkerTimer - InDeltaTime);
	XpToastTimer = FMath::Max(0.f, XpToastTimer - InDeltaTime);
	TrackedDroidTimer = FMath::Max(0.f, TrackedDroidTimer - InDeltaTime);
	for (int32 I = FloatingNumbers.Num() - 1; I >= 0; --I)
	{
		FFloatingCombatNumber& Entry = FloatingNumbers[I];
		Entry.Age += InDeltaTime;
		if (Entry.Age >= Entry.Lifetime)
		{
			FloatingNumbers.RemoveAtSwap(I);
			continue;
		}
		if (const AActor* Actor = Entry.TargetActor.Get())
		{
			Entry.WorldPos = Actor->GetActorLocation() + Entry.LocalOffset;
		}
	}
	bFirstPersonView = PlayerCharacter && PlayerCharacter->IsFirstPerson();
	bReticleInteract = !Prompt.IsEmpty();
	bReticleArmed = false;
	bReticleAiming = false;
	bReticleHostile = false;
	OverheadBars.Reset();
	PrimaryDroid.Reset();
	SecondaryDroid.Reset();
	UAshfallPlayerCombat* CombatComp = PlayerCharacter ? PlayerCharacter->FindComponentByClass<UAshfallPlayerCombat>() : nullptr;
	if (CombatComp)
	{
		if (CombatComp->IsArmed() && CombatComp->IsAlive())
		{
			bReticleArmed = true;
			bReticleAiming = CombatComp->IsAiming();
			ReticleAimBlend = FMath::FInterpTo(ReticleAimBlend, bReticleAiming ? 1.f : 0.f, InDeltaTime, 12.f);
			const float SpeedNorm = PlayerCharacter ? FMath::Clamp(PlayerCharacter->GetGroundSpeed() / 5.f, 0.f, 1.f) : 0.f;
			const float SinceShot = World ? FMath::Max(0.f, float(World->GetTimeSeconds()) - CombatComp->LastShotTime) : 1.f;
			const float RecoilKick = FMath::Clamp(1.f - SinceShot / 0.22f, 0.f, 1.f);
			ReticleSpread = FMath::Lerp(14.f, 5.f, ReticleAimBlend) + SpeedNorm * (1.f - ReticleAimBlend * 0.6f) * 6.f + RecoilKick * 8.f;
		}
		else
		{
			ReticleAimBlend = FMath::FInterpTo(ReticleAimBlend, 0.f, InDeltaTime, 12.f);
		}
		if (CombatComp->bHasLastHit && CombatComp->LastShotTime > LastSeenShotTime + 1e-4f)
		{
			LastSeenShotTime = CombatComp->LastShotTime;
			if (FAshfallSettings::Get().bHitMarkers)
			{
				bHitMarkerKill = CombatComp->LastHit.bKilled;
				bHitMarkerCrit = CombatComp->LastHit.bCritical || CombatComp->LastHit.bWeakPoint;
				HitMarkerDuration = bHitMarkerKill ? 0.35f : 0.22f;
				HitMarkerTimer = HitMarkerDuration;
			}
		}
		if (CombatComp->ExperienceEarned > LastSeenCombatXp)
		{
			const int32 GainXp = CombatComp->ExperienceEarned - LastSeenCombatXp;
			LastSeenCombatXp = CombatComp->ExperienceEarned;
			if (GainXp > 0)
			{
				XpToastText = FString::Printf(TEXT("+%d XP"), GainXp);
				XpToastTimer = 2.5f;
			}
		}
		if (TrackedDroid.IsValid() && (!TrackedDroid->IsAliveDroid() || TrackedDroidTimer <= 0.f))
		{
			TrackedDroid.Reset();
		}
		if (World && PC && PC->PlayerCameraManager && (CombatComp->IsArmed() || HitMarkerTimer > 0.f))
		{
			const FVector CamLoc = PC->PlayerCameraManager->GetCameraLocation();
			const FVector CamFwd = PC->PlayerCameraManager->GetCameraRotation().Vector();
			AAshfallDroid* BestDroid = nullptr;
			float BestDist = 4500.f;
			float BestDot = 0.f;
			for (TActorIterator<AAshfallDroid> It(World); It; ++It)
			{
				AAshfallDroid* Candidate = *It;
				if (!Candidate || !Candidate->IsAliveDroid() || Candidate->IsHidden() || Candidate->IsParked())
				{
					continue;
				}
				const FVector ToDroid = Candidate->GetActorLocation() + FVector(0.f, 0.f, 90.f) - CamLoc;
				const float Dist = static_cast<float>(ToDroid.Size());
				if (Dist < 10.f || Dist > BestDist)
				{
					continue;
				}
				const float Dot = float(FVector::DotProduct(CamFwd, ToDroid / Dist));
				if (Dot >= 0.9925f)
				{
					BestDist = Dist;
					BestDot = Dot;
					BestDroid = Candidate;
				}
			}
			if (BestDroid)
			{
				TrackedDroid = BestDroid;
				TrackedDroidTimer = 2.2f;
				bReticleHostile = bReticleArmed && BestDot >= 0.9965f;
			}
		}
		PrimaryDroid = CombatComp->GetPrimaryTarget();
		SecondaryDroid = CombatComp->GetSecondaryTarget();
	}
	ReadModel(InDeltaTime);
	Model.CompassHostiles.Reset();
	if (Layout == EAshfallHudLayout::Play && World && PC && PC->PlayerCameraManager)
	{
		const int32 PlayerLevel = FMath::Max(1, Model.bHasLevel ? Model.Level : 1);
		const FVector CamLoc = PC->PlayerCameraManager->GetCameraLocation();
		const FVector CamFwd = PC->PlayerCameraManager->GetCameraRotation().Vector();
		const float WorldTime = float(World->GetTimeSeconds());
		if (PrimaryDroid.IsValid()) PrimaryDroidCon = AshfallHud::EvaluateDroidCon(PrimaryDroid.Get(), PlayerLevel, CombatComp);
		if (SecondaryDroid.IsValid()) SecondaryDroidCon = AshfallHud::EvaluateDroidCon(SecondaryDroid.Get(), PlayerLevel, CombatComp);
		if (TrackedDroid.IsValid()) TrackedDroidCon = AshfallHud::EvaluateDroidCon(TrackedDroid.Get(), PlayerLevel, CombatComp);
		for (TActorIterator<AAshfallDroid> It(World); It; ++It)
		{
			AAshfallDroid* Candidate = *It;
			if (!Candidate || !Candidate->IsAliveDroid() || Candidate->IsHidden() || Candidate->IsParked()) continue;
			const UAshfallHealthComponent* DH = Candidate->GetHealth();
			if (!DH || !DH->Alive() || DH->Max() <= 0.f) continue;
			const bool bIsTagged = Candidate->IsTagged();
			const bool bIsHacked = Candidate->IsHacked();
			const EAshfallEnemyCon ConVal = AshfallHud::EvaluateDroidCon(Candidate, PlayerLevel, CombatComp);
			if (bIsTagged || bIsHacked)
			{
				const FVector Delta = Candidate->GetFeetLocation() - CamLoc;
				Model.CompassHostiles.Add({ AshfallAnchorRules::Bearing(-Delta.X, Delta.Y), ConVal, bIsHacked });
			}
			const bool bIsPri = (Candidate == PrimaryDroid.Get());
			const bool bIsSec = (Candidate == SecondaryDroid.Get());
			const FVector HeadWorld = Candidate->GetFeetLocation() + FVector(0.0, 0.0, Candidate->GetOverheadBarHeightCm());
			const FVector ToHead = HeadWorld - CamLoc;
			const float DistCm = float(ToHead.Size());
			const float MaxDistCm = (bIsPri || bIsSec || bIsTagged || bIsHacked) ? 12000.f : 4500.f;
			if (DistCm < 30.f || DistCm > MaxDistCm) continue;
			if (FVector::DotProduct(CamFwd, ToHead / DistCm) <= 0.1f) continue;
			const bool bRecentlyDamaged = (WorldTime - DH->Health.LastDamageTime()) < 4.f;
			const float AwarenessNow = Candidate->GetAwareness();
			if (!bIsPri && !bIsSec && !bRecentlyDamaged && !bIsTagged && !bIsHacked && AwarenessNow <= 0.05f && !Candidate->WasRecentlyRendered(0.35f)) continue;
			FVector2D Screen;
			if (!PC->ProjectWorldLocationToScreen(HeadWorld, Screen, true)) continue;
			const FVector2f LocalPos = FVector2f(Screen) / FMath::Max(0.01f, GeoScale);
			if (LocalPos.X < 40.f || LocalPos.X > Width - 40.f || LocalPos.Y < 45.f || LocalPos.Y > Height - 70.f) continue;

			FOverheadEnemyBar Bar;
			Bar.ScreenPos = LocalPos;
			Bar.DistanceM = DistCm / 100.f;
			Bar.Name = (Candidate->GetDisplayName().IsEmpty() ? Candidate->GetDroidId() : Candidate->GetDisplayName()).ToUpper();
			Bar.Level = FMath::Max(1, Candidate->ThreatLevel);
			Bar.HpNow = DH->Current();
			Bar.HpMax = DH->Max();
			Bar.HealthFrac = FMath::Clamp(Bar.HpNow / Bar.HpMax, 0.f, 1.f);
			Bar.Con = ConVal;
			Bar.bIsPrimary = bIsPri;
			Bar.bIsSecondary = bIsSec;
			Bar.bStunned = Candidate->IsStunned();
			Bar.StunLeft = Candidate->StunRemaining();
			Bar.StunFrac = Candidate->StunFraction();
			Bar.bSnared = Candidate->IsSnared();
			Bar.SnareLeft = Candidate->SnareRemaining();
			Bar.SnareFrac = Candidate->SnareFraction();
			Bar.Awareness = AwarenessNow;
			Bar.bHostile = Candidate->IsHostileState();
			Bar.bTagged = bIsTagged;
			Bar.bHacked = bIsHacked;
			Bar.HackFrac = Candidate->HackFraction();
			OverheadBars.Add(MoveTemp(Bar));
		}
		OverheadBars.Sort([](const FOverheadEnemyBar& A, const FOverheadEnemyBar& B)
		{
			const bool bTargetA = A.bIsPrimary || A.bIsSecondary;
			const bool bTargetB = B.bIsPrimary || B.bIsSecondary;
			if (bTargetA != bTargetB) return !bTargetA;
			return A.DistanceM > B.DistanceM;
		});
	}
	const int32 HourNow = FMath::FloorToInt(Hour);
	if (HourNow != LastHourShown)
	{
		LastHourShown = HourNow;
		WokeAt[GStatus] = FSlateApplication::Get().GetCurrentTime();
	}
	UpdateGroups(InDeltaTime);
	if (World)
	{
		if (!BoundPip.IsValid())
		{
			TActorIterator<AAshfallPip> It(World);
			if (It) { BoundPip = *It; }
		}
		const bool bCanRadial = Layout == EAshfallHudLayout::Play && PC && !PC->IsModalOpen() && BoundPip.IsValid() && BoundPip->CanCommand();
		const bool bWantRadial = bCanRadial && (PC->IsInputKeyDown(EKeys::Z) || PC->IsInputKeyDown(EKeys::MiddleMouseButton) || PC->IsInputKeyDown(EKeys::Gamepad_DPad_Up));
		if (bWantRadial)
		{
			if (!bPipRadialOpen)
			{
				bPipRadialOpen = true;
				PipRadialSector = -1;
				PipRadialStick = FVector2D::ZeroVector;
				AshfallInterfaceAudio::Play(this, EAshfallCue::SystemOpen);
			}
			const float Rx = PC->GetInputAnalogKeyState(EKeys::Gamepad_RightX);
			const float Ry = PC->GetInputAnalogKeyState(EKeys::Gamepad_RightY);
			if (FMath::Square(Rx) + FMath::Square(Ry) > 0.04f)
			{
				PipRadialStick = FVector2D(Rx, Ry);
			}
			else
			{
				float Mx = 0.f, My = 0.f;
				PC->GetInputMouseDelta(Mx, My);
				PipRadialStick = (PipRadialStick + FVector2D(Mx * 0.12f, -My * 0.12f)).GetClampedToMaxSize(1.5f);
			}
			const int32 RadialCount = FMath::Max(1, AAshfallPip::RadialNames().Num());
			if (RadialCount == 6)
			{
				PipRadialSector = AshfallPipPolicy::Sector(PipRadialStick);
			}
			else if (PipRadialStick.SizeSquared() < 0.25f * 0.25f)
			{
				PipRadialSector = -1;
			}
			else
			{
				const float StepDeg = 360.f / float(RadialCount);
				const float Angle = FMath::Fmod(FMath::RadiansToDegrees(FMath::Atan2(PipRadialStick.X, PipRadialStick.Y)) + StepDeg * 0.5f + 360.f, 360.f);
				PipRadialSector = FMath::FloorToInt(Angle / StepDeg) % RadialCount;
			}
		}
		else if (bPipRadialOpen)
		{
			bPipRadialOpen = false;
			if (bCanRadial && PipRadialSector >= 0)
			{
				BoundPip->CommitCommand(PipRadialSector);
				AshfallInterfaceAudio::Play(this, EAshfallCue::SystemSelect);
			}
			else
			{
				AshfallInterfaceAudio::Play(this, EAshfallCue::SystemClose);
			}
			PipRadialSector = -1;
			PipRadialStick = FVector2D::ZeroVector;
		}
	}

	const bool bReduced = ReducedMotion();
	const float NoticeIn = Seconds(AshfallTokens::Motion::NoticeIn);
	auto Fade = [&](float& A, bool bOn, float InSeconds, float OutSeconds)
	{
		const float S = bOn ? InSeconds : OutSeconds;
		A = (bReduced && S <= 0.f) || S <= 0.f ? (bOn ? 1.f : 0.f) : FMath::FInterpConstantTo(A, bOn ? 1.f : 0.f, InDeltaTime, 1.f / S);
	};

	// Prompt: only in play, and while something answers E.
	const bool bPromptOn = Layout == EAshfallHudLayout::Play && !Prompt.IsEmpty();
	if (bPromptOn && PromptText->GetText().ToString() != Prompt)
	{
		PromptText->SetText(FText::FromString(Prompt));
	}
	Fade(PromptAlpha, bPromptOn, Seconds(AshfallTokens::Motion::Hover), Seconds(AshfallTokens::Motion::Hover));
	if (UWidget* PromptWidget = PromptRow ? PromptRow->GetParent() : nullptr)
	{
		PromptWidget->SetRenderOpacity(PromptAlpha);
		PromptWidget->SetVisibility(PromptAlpha > 0.001f ? ESlateVisibility::HitTestInvisible : ESlateVisibility::Collapsed);
	}

	// Notice: in play and windows over play; never in conversation or at a counter (they show their own).
	const bool bNoticeOn = (Layout == EAshfallHudLayout::Play || Layout == EAshfallHudLayout::Window) && FSlateApplication::Get().GetCurrentTime() < NoticeUntil;
	Fade(NoticeAlpha, bNoticeOn, NoticeIn, Seconds(AshfallTokens::Motion::PanelFold));
	if (UWidget* Plate = NoticeBox ? NoticeBox->GetParent()->GetParent() : nullptr)
	{
		Plate->SetRenderOpacity(NoticeAlpha);
	}

	// Radio caption: in play, windows over play and the Anchor.
	const bool bRadioOn = !Model.RadioText.IsEmpty() && (Layout == EAshfallHudLayout::Play || Layout == EAshfallHudLayout::Window || Layout == EAshfallHudLayout::Device);
	Fade(RadioAlpha, bRadioOn, NoticeIn, Seconds(AshfallTokens::Motion::PanelFold));
	if (RadioText)
	{
		if (bRadioOn && RadioText->GetText().ToString() != Model.RadioText)
		{
			RadioText->SetText(FText::FromString(Model.RadioText));
		}
		RadioText->SetRenderOpacity(RadioAlpha);
	}

	// Bark caption: the Lattice look in play, the bench look (amber plate) at a station (Unity unified #bark-caption).
	if (bBarkShown && CaptionUntil > 0.0 && FSlateApplication::Get().GetCurrentTime() >= CaptionUntil)
	{
		bBarkShown = false;
		CaptionUntil = 0.0;
	}
	const bool bBarkOn = bBarkShown && (Layout == EAshfallHudLayout::Play || Layout == EAshfallHudLayout::Station);
	Fade(BarkAlpha, bBarkOn, NoticeIn, Seconds(AshfallTokens::Motion::PanelFold));
	if (UWidget* Bark = BarkBox ? BarkBox->GetParent()->GetParent() : nullptr)
	{
		Bark->SetRenderOpacity(BarkAlpha);
	}
}

// ---------------------------------------------------------------- painting

void UAshfallHudWidget::PaintHud(AshfallDraw::FCtx& C, FVector2f S) const
{
	if (Layout == EAshfallHudLayout::Hidden || Layout == EAshfallHudLayout::Dialogue)
	{
		return;
	}
	PaintFalloffs(C, S);
	C.Layer += 2;
	PaintFrameLines(C, S, Layout == EAshfallHudLayout::Station);
	if (Layout == EAshfallHudLayout::Station)
	{
		return;
	}
	PaintCompass(C, S);
	PaintStatus(C, S);
	PaintMission(C, S);
	if (Layout == EAshfallHudLayout::Device)
	{
		PaintDevice(C, S);
	}
	else
	{
		PaintVitals(C, S);
	}
	PaintLevel(C, S);
	PaintHotbar(C, S);
	PaintKeyHints(C, S);
	PaintWeapon(C, S);
	PaintVehicle(C, S);
	PaintComms(C, S);
	PaintRadio(C, S);
	PaintWorldMark(C, S);
	PaintCombatFeedback(C, S);
	PaintPipRadial(C, S);
}

void UAshfallHudWidget::PaintFalloffs(AshfallDraw::FCtx& C, FVector2f S) const
{
	using AshfallDraw::EFalloff;
	if (Layout != EAshfallHudLayout::Play && Layout != EAshfallHudLayout::Device)
	{
		return;
	}
	// With the Anchor up the right-hand corners and the right side band go (they would lie on the workspace).
	const bool bDevice = Layout == EAshfallHudLayout::Device;
	const float Corner = FMath::Clamp(FMath::Lerp(0.30f, 0.55f, SunVisibility) * 1.36f, 0.f, 1.f);
	const float Side = FMath::Clamp(Corner * 1.3f, 0.f, 1.f);
	const float Mist = FMath::Lerp(0.25f, 0.95f, SunVisibility);
	const FLinearColor H = Halo();
	AshfallDraw::Texture(C, AshfallDraw::FalloffMatched(EFalloff::Corner, Corner), FVector2f(0.f, 0.f), FVector2f(860.f, 560.f), WithAlpha(H, 1.f));
	if (!bDevice) AshfallDraw::Texture(C, AshfallDraw::FalloffMatched(EFalloff::CornerTR, Corner), FVector2f(S.X - 860.f, 0.f), FVector2f(860.f, 560.f), WithAlpha(H, 1.f));
	AshfallDraw::Texture(C, AshfallDraw::FalloffMatched(EFalloff::CornerBL, Corner), FVector2f(0.f, S.Y - 600.f), FVector2f(760.f, 600.f), WithAlpha(H, 1.f));
	if (!bDevice) AshfallDraw::Texture(C, AshfallDraw::FalloffMatched(EFalloff::CornerBR, Corner), FVector2f(S.X - 860.f, S.Y - 600.f), FVector2f(860.f, 600.f), WithAlpha(H, 1.f));
	AshfallDraw::Texture(C, AshfallDraw::FalloffMatched(EFalloff::Side, Side), FVector2f(0.f, 0.f), FVector2f(340.f, S.Y), WithAlpha(H, 1.f));
	if (!bDevice) AshfallDraw::Texture(C, AshfallDraw::FalloffMatched(EFalloff::SideRight, Side), FVector2f(S.X - 340.f, 0.f), FVector2f(340.f, S.Y), WithAlpha(H, 1.f));
	// Compass mist: the compass box (640 x 40 at top 8) grown 120 each side, 28 up and 44 down.
	AshfallDraw::Texture(C, AshfallDraw::Falloff(EFalloff::CompassMist), FVector2f(S.X * 0.5f - 320.f - 120.f, 8.f - 28.f), FVector2f(880.f, 40.f + 72.f),
		WithAlpha(H, Mist * Alpha[GCompass]));
}

void UAshfallHudWidget::PaintFrameLines(AshfallDraw::FCtx& C, FVector2f S, bool bLens) const
{
	using namespace AshfallHud;
	const float A = Alpha[GFrame];
	if (A <= 0.001f)
	{
		return;
	}
	const float Ys = S.Y / 1080.f;
	const FLinearColor Line = WithAlpha(Cyan(), 0.58f * A);
	for (int32 Mirror = 0; Mirror < 2; ++Mirror)
	{
		auto P = [&](float X, float Y) { return FVector2f(Mirror ? S.X - X : X, Y * Ys); };
		// Main visor: top run, top cubic into the lens, the lens, bottom cubic, bottom run.
		TArray<FVector2f> Pts;
		const float Slope = 2.f * (540.f - 120.f) / 6400.f;
		const FVector2f T0(96.f, 20.f), T1(50.f, 20.f), T2(LensOuter(120.f) + Slope * 46.f, 74.f), T3(LensOuter(120.f), 120.f);
		if (!bLens)
		{
			Pts.Add(P(228.f, 20.f));
		}
		for (int32 I = 0; I <= 14; ++I)
		{
			const FVector2f Q = Cubic(T0, T1, T2, T3, I / 14.f);
			if (!bLens || Q.Y > 60.f)
			{
				Pts.Add(P(Q.X, Q.Y));
			}
		}
		for (int32 I = 1; I <= 48; ++I)
		{
			const float Y = 120.f + (960.f - 120.f) * I / 48.f;
			Pts.Add(P(LensOuter(Y), Y));
		}
		const FVector2f B0(LensOuter(960.f), 960.f), B1(LensOuter(960.f) + Slope * 46.f, 1006.f), B2(50.f, 1054.f), B3(96.f, 1054.f);
		for (int32 I = 1; I <= 14; ++I)
		{
			const FVector2f Q = Cubic(B0, B1, B2, B3, I / 14.f);
			if (!bLens || Q.Y < 1020.f)
			{
				Pts.Add(P(Q.X, Q.Y));
			}
		}
		if (!bLens)
		{
			Pts.Add(P(236.f, 1054.f));
		}
		AshfallDraw::Lines(C, Pts, Line, 1.3f, false, true);

		// Inner echo.
		TArray<FVector2f> Echo;
		for (int32 I = 0; I <= 34; ++I)
		{
			const float Y = 200.f + (880.f - 200.f) * I / 34.f;
			Echo.Add(P(LensInner(Y), Y));
		}
		AshfallDraw::Lines(C, Echo, WithAlpha(CyanDim(), 0.26f * A), 0.9f);

		// Edge ticks every 20 px from y 180 to 900, pointing inward; every fourth is major.
		for (int32 I = 0; I <= 36; ++I)
		{
			const float Y = 180.f + 20.f * I;
			const bool bMajor = I % 4 == 0;
			const float U = (Y - 180.f) / 720.f;
			const float TA = (bMajor ? 0.62f : 0.38f) * (0.35f + 0.65f * FMath::Sin(PI * U)) * A;
			const float X0 = LensOuter(Y) + 1.5f;
			AshfallDraw::Line(C, P(X0, Y), P(X0 + (bMajor ? 8.5f : 4.2f), Y), WithAlpha(bMajor ? Cyan() : CyanDim(), TA), bMajor ? 1.15f : 1.f);
		}

		// Rim highlights on the outer arc.
		for (const FVector2f Range : { FVector2f(118.f, 196.f), FVector2f(852.f, 942.f) })
		{
			TArray<FVector2f> Rim;
			for (int32 I = 0; I <= 10; ++I)
			{
				const float Y = FMath::Lerp(Range.X, Range.Y, I / 10.f);
				Rim.Add(P(LensOuter(Y), Y));
			}
			AshfallDraw::Lines(C, Rim, WithAlpha(Cyan(), 0.16f * A), 4.5f);
			AshfallDraw::Lines(C, Rim, WithAlpha(CyanBright(), 0.9f * A), 1.9f);
		}

		// Amber nodes on the curve.
		for (const float Y : { 180.f, 390.f, 690.f, 900.f })
		{
			const FVector2f N = P(LensOuter(Y), Y);
			AshfallDraw::Diamond(C, N, 8.4f, WithAlpha(Amber(), 0.22f * A), true);
			AshfallDraw::Diamond(C, N, 5.2f, WithAlpha(Halo(), 0.8f * A), true);
			AshfallDraw::Diamond(C, N, 3.6f, WithAlpha(AmberText(), A), true);
		}
		if (!bLens)
		{
			const FVector2f N = P(216.f, 1054.f);
			AshfallDraw::Diamond(C, N, 7.6f, WithAlpha(Halo(), 0.8f * A), true);
			AshfallDraw::Diamond(C, N, 3.4f, WithAlpha(AmberText(), A), true);
			// Amber slash.
			AshfallDraw::Line(C, P(76.f, 1008.f), P(102.f, 976.f), WithAlpha(Amber(), 0.82f * A), 1.4f, true);
			// Header ticks.
			for (int32 I = 0; I < 5; ++I)
			{
				const float X = 134.f + 22.f * I;
				AshfallDraw::Line(C, P(X, 20.f), P(X, I == 2 ? 26.f : 23.5f), WithAlpha(CyanDim(), 0.38f * A), 1.f);
			}
		}
	}
	if (bLens)
	{
		return;
	}
	// Top-centre runs (offset from the centre) and the bottom hairline round the hotbar.
	const float Cx = S.X * 0.5f;
	for (int32 Mirror = 0; Mirror < 2; ++Mirror)
	{
		auto Q = [&](float X, float Y) { const float Dx = X - 960.f; return FVector2f(Cx + (Mirror ? -Dx : Dx), Y); };
		AshfallDraw::Lines(C, { Q(452.f, 8.f), Q(586.f, 8.f), Q(614.f, 42.f), Q(630.f, 42.f) }, WithAlpha(Cyan(), 0.45f * A), 1.1f, false, true);
		AshfallDraw::Lines(C, { Q(396.f, 0.f), Q(416.f, 8.f), Q(452.f, 8.f) }, WithAlpha(CyanDim(), 0.45f * A), 1.f);
		AshfallDraw::Diamond(C, Q(452.f, 8.f), 3.6f, WithAlpha(CyanBright(), A), true);
	}
	const float Squeeze = FMath::Clamp(FMath::Min(Cx - (459.f + 8.f), (S.X - 465.f - 8.f) - Cx) / 486.f, 0.2f, 1.f);
	auto B = [&](float X, float Y) { return FVector2f(Cx + (X - 960.f) * Squeeze, S.Y - (1080.f - Y)); };
	const float HA = Alpha[GHotbar] * A;
	AshfallDraw::Lines(C, { B(484.f, 1054.f), B(512.f, 1044.f), B(566.f, 1044.f), B(592.f, 1054.f), B(1328.f, 1054.f), B(1354.f, 1044.f), B(1408.f, 1044.f), B(1436.f, 1054.f) },
		WithAlpha(Cyan(), 0.45f * HA), 1.2f, false, true);
	AshfallDraw::Line(C, B(948.f, 1054.f), B(972.f, 1054.f), WithAlpha(CyanBright(), 0.85f * HA), 2.f);
}

void UAshfallHudWidget::PaintCompass(AshfallDraw::FCtx& C, FVector2f S) const
{
	using namespace AshfallHud;
	const float A = Alpha[GCompass];
	if (A <= 0.001f)
	{
		return;
	}
	const float Left = S.X * 0.5f - 320.f, Top = 8.f, Wd = 640.f;
	const float PxPerDeg = 2.5f;
	auto EndFade = [&](float X) { return Smooth(FMath::Min(X - Left, Left + Wd - X) / 70.f); };
	// Ruler: baseline at the bottom of the 18-high ruler (top 20), ticks every 15 degrees rising from it.
	const float Base = Top + 20.f + 16.f;
	TArray<FVector2f> BaseLine;
	for (int32 I = 0; I <= 32; ++I)
	{
		BaseLine.Add(FVector2f(Left + Wd * I / 32.f, Base));
	}
	TArray<FLinearColor> Cols;
	for (const FVector2f& P : BaseLine)
	{
		Cols.Add(WithAlpha(Cyan(), A * EndFade(P.X)));
	}
	// Halo under the baseline, then the line with its fading ends.
	AshfallDraw::Lines(C, { FVector2f(Left + 40.f, Base), FVector2f(Left + Wd - 40.f, Base) }, WithAlpha(Halo(), 0.35f * A), LinePlate + 2.f);
	{
		TArray<FVector2f> Pts = BaseLine;
		FSlateDrawElement::MakeLines(C.Out, C.Layer + 1, C.Geo.ToPaintGeometry(), Pts, Cols, ESlateDrawEffect::None, FLinearColor::White, true, LinePlate * C.Scale());
	}
	const float First = FMath::CeilToFloat((Heading - 128.f) / 15.f) * 15.f;
	for (float Deg = First; Deg <= Heading + 128.f; Deg += 15.f)
	{
		const float X = S.X * 0.5f + FMath::FindDeltaAngleDegrees(Heading, Deg) * PxPerDeg;
		const float F = EndFade(X) * A;
		if (F <= 0.01f)
		{
			continue;
		}
		const int32 Index = FMath::RoundToInt(Deg / 15.f);
		const bool bMajor = Index % 3 == 0;
		AshfallDraw::Line(C, FVector2f(X, Base), FVector2f(X, Base - (bMajor ? 12.f : 7.f)), WithAlpha(Cyan(), F), bMajor ? 1.5f : 1.f, true);
		if (bMajor)
		{
			const FString Label = Cardinal(Index / 3);
			const FSlateFontInfo LabelFont = Font(T::Label);
			const FVector2f TS = AshfallDraw::Measure(Label, LabelFont);
			AshfallDraw::Text(C, Label, LabelFont, FVector2f(X - TS.X * 0.5f, Top + (20.f - TS.Y) * 0.5f), WithAlpha(White(), F));
		}
	}
	// Pointer: a triangle with its apex down, centred, over the ruler.
	const float Px = S.X * 0.5f;
	AshfallDraw::FillPoly(C, { FVector2f(Px - 7.f, Top + 19.f), FVector2f(Px + 7.f, Top + 19.f), FVector2f(Px, Top + 28.f) }, WithAlpha(CyanBright(), A));

	// The tracked mission's diamond on the tape, held inside the ends when it is behind (OcularCompass.MarkerX).
	if (Model.bHasTarget)
	{
		bool bOff = false;
		const float Mx = Left + AshfallAnchorRules::MarkerX(AshfallAnchorRules::Delta(Heading, Model.TargetBearing), Wd, bOff);
		AshfallDraw::Diamond(C, FVector2f(Mx, Top + 14.f), 14.f, WithAlpha(Halo(), 0.7f * A), true);
		AshfallDraw::Diamond(C, FVector2f(Mx, Top + 14.f), 11.f, WithAlpha(AmberText(), A * (bOff ? 0.75f : 1.f)), false, 1.8f);
		AshfallDraw::Diamond(C, FVector2f(Mx, Top + 14.f), 4.f, WithAlpha(AmberText(), A), true);
	}
	if (Model.bHasPack)
	{
		bool bOff = false;
		const float Mx = Left + AshfallAnchorRules::MarkerX(AshfallAnchorRules::Delta(Heading, Model.PackBearing), Wd, bOff);
		AshfallDraw::Diamond(C, FVector2f(Mx, Top + 14.f), 12.f, WithAlpha(Halo(), 0.7f * A), true);
		AshfallDraw::Diamond(C, FVector2f(Mx, Top + 14.f), 9.f, WithAlpha(CyanBright(), A * (bOff ? 0.7f : 1.f)), false, 1.6f);
		AshfallDraw::Diamond(C, FVector2f(Mx, Top + 14.f), 3.5f, WithAlpha(CyanBright(), A), true);
	}
	for (const FAshfallHudModel::FCompassHostile& H : Model.CompassHostiles)
	{
		const float Delta = AshfallAnchorRules::Delta(Heading, H.Bearing);
		if (FMath::Abs(Delta) > 125.f) continue;
		const float X = S.X * 0.5f + Delta * PxPerDeg;
		const float F = EndFade(X) * A;
		if (F <= 0.05f) continue;
		const FLinearColor Col = H.bHacked ? Mint() : AshfallHud::ConColour(H.Con);
		AshfallDraw::Diamond(C, FVector2f(X, Base + 2.f), 5.f, WithAlpha(Halo(), 0.75f * F), true);
		AshfallDraw::Diamond(C, FVector2f(X, Base + 2.f), 3.5f, WithAlpha(Col, F), true);
	}
	// Heading readout and the place under it (Ocular.uss .oc-heading top 42, .oc-place top 66, cyan-bright label step).
	const float D = Alpha[GCompassDetail] * A;
	if (D > 0.001f)
	{
		const FString Text = AshfallAnchorRules::HeadingText(Heading);
		const FSlateFontInfo DataFont = Font(T::Data);
		const FVector2f TS = AshfallDraw::Measure(Text, DataFont);
		AshfallDraw::Text(C, Text, DataFont, FVector2f(Px - TS.X * 0.5f, Top + 42.f), WithAlpha(White(), D));
		if (!Model.Place.IsEmpty())
		{
			const FSlateFontInfo PlaceFont = Font(T::Label);
			const FVector2f PS = AshfallDraw::Measure(Model.Place, PlaceFont);
			AshfallDraw::Text(C, Model.Place, PlaceFont, FVector2f(Px - PS.X * 0.5f, Top + (LargerText() ? 80.f : 66.f)), WithAlpha(CyanBright(), D));
		}
	}
}

void UAshfallHudWidget::PaintStatus(AshfallDraw::FCtx& C, FVector2f S) const
{
	const float A = Alpha[GStatus];
	if (A <= 0.001f)
	{
		return;
	}
	const float W = Larger(310.f), H = LargerText() ? 64.f : 48.f;
	const FVector2f P(S.X - 58.f - W, 12.f);
	AshfallDraw::FCtx Ctx(C.Out, C.Layer, C.Geo, C.Opacity * A);
	AshfallDraw::CutFrame(Ctx, P, FVector2f(W, H), FVector4f(10.f, 0.f, 10.f, 0.f), BgPanel(), FLinearColor::Transparent, 0.f); Ctx.Layer += 1;
	AshfallDraw::Brackets(Ctx, P, FVector2f(W, H), 12.f, 1.f, WithAlpha(CyanDim(), 0.85f));
	const bool bDay = SunVisibility > 0.15f;
	AshfallDraw::Icon(Ctx, bDay ? TEXT("sun") : TEXT("moon"), P + FVector2f(14.f, (H - 28.f) * 0.5f), FVector2f(28.f, 28.f), bDay ? AmberText() : WhiteDim());
	AshfallDraw::Rect(Ctx, P + FVector2f(52.f, (H - 28.f) * 0.5f), FVector2f(1.f, 28.f), WithAlpha(CyanDim(), 0.8f));
	const FSlateFontInfo Cap = Font(T::Caption);
	const FSlateFontInfo Lab = Font(T::Label);
	float X = P.X + 66.f;
	const float Y1 = P.Y + H * 0.5f - Larger(15.f);
	const FString Link = Model.bAnchorLinked ? TEXT("ANCHOR LINKED") : TEXT("ANCHOR OFFLINE");
	AshfallDraw::Text(Ctx, Link, Cap, FVector2f(X, Y1), Model.bAnchorLinked ? Mint() : AmberText());
	X += AshfallDraw::Measure(Link, Cap).X + 4.f;
	AshfallDraw::Text(Ctx, TEXT("·"), Cap, FVector2f(X, Y1), Grey());
	X += 10.f;
	AshfallDraw::Text(Ctx, Model.Signal, Cap, FVector2f(X, Y1), WhiteDim());
	const float SafeHour = FMath::IsFinite(Hour) ? FMath::Fmod(FMath::Fmod(Hour, 24.f) + 24.f, 24.f) : 9.f;
	const int32 TotalMins = FMath::FloorToInt(SafeHour * 60.f) % (24 * 60);
	const int32 H24 = TotalMins / 60;
	const int32 Mins = TotalMins % 60;
	const FString Time = FString::Printf(TEXT("%02d:%02d"), H24, Mins);
	const float Y2 = P.Y + H * 0.5f + 1.f;
	X = P.X + 66.f;
	AshfallDraw::Text(Ctx, Time, Lab, FVector2f(X, Y2), White());
	X += AshfallDraw::Measure(Time, Lab).X + 10.f;
	AshfallDraw::Rect(Ctx, FVector2f(X, Y2 + 1.f), FVector2f(1.f, Larger(14.f)), WithAlpha(WhiteDim(), 0.6f));
	X += 11.f;
	AshfallDraw::Text(Ctx, Model.Weather, Lab, FVector2f(X, Y2), White());
	// Signal bars: four, heights 0.4, 0.6, 0.8, 1.0 of 20; lit solid cyan, unlit outlined.
	const FVector2f BarBox(P.X + W - 14.f - 23.f, P.Y + (H - 20.f) * 0.5f);
	for (int32 I = 0; I < 4; ++I)
	{
		const float BH = 20.f * (0.4f + 0.2f * I);
		const FVector2f BP(BarBox.X + I * 6.f, BarBox.Y + 20.f - BH);
		if (I < Model.SignalBars)
		{
			AshfallDraw::Rect(Ctx, BP - FVector2f(1.f, 1.f), FVector2f(6.f, BH + 2.f), WithAlpha(Halo(), 0.5f));
			AshfallDraw::Rect(Ctx, BP, FVector2f(4.f, BH), Cyan());
		}
		else
		{
			AshfallDraw::Lines(Ctx, AshfallDraw::CutRect(BP + FVector2f(0.5f, 0.5f), FVector2f(3.f, BH - 1.f), 0, 0, 0, 0), WithAlpha(CyanDim(), 0.8f), 1.f, true);
		}
	}
}

void UAshfallHudWidget::PaintMission(AshfallDraw::FCtx& C, FVector2f S) const
{
	const float A = Alpha[GMission];
	if (A <= 0.001f)
	{
		return;
	}
	AshfallDraw::FCtx Ctx(C.Out, C.Layer, C.Geo, C.Opacity * A);
	// With the Anchor up the wordmark and the Lattice line take the top-left corner; the mission moves under them.
	const FVector2f P(62.f, Layout == EAshfallHudLayout::Device ? 160.f : 88.f);
	const FSlateFontInfo Lab = Font(T::Label);
	const FSlateFontInfo Body = Font(T::Body);
	AshfallDraw::Lines(Ctx, { P + FVector2f(7.f, 8.f), P + FVector2f(0.f, 8.f), P + FVector2f(0.f, 26.f), P + FVector2f(7.f, 26.f) }, WithAlpha(FLinearColor(FColor(124, 199, 198)), 0.9f), 1.5f, false, true);
	if (Model.MissionTitle.IsEmpty())
	{
		AshfallDraw::Text(Ctx, Model.MissionNow, Body, P + FVector2f(12.f, 10.f), WhiteDim());
		return;
	}
	AshfallDraw::Text(Ctx, TEXT("MISSION  //"), Lab, P + FVector2f(12.f, 10.f), Cyan());
	const float X = 12.f + AshfallDraw::Measure(TEXT("MISSION  //"), Lab).X + 8.f;
	AshfallDraw::Text(Ctx, Model.MissionTitle.ToUpper(), Lab, P + FVector2f(X, 10.f), Cyan());
	AshfallDraw::Rect(Ctx, P + FVector2f(60.f, 30.f), FVector2f(250.f, 1.f), WithAlpha(FLinearColor(FColor(97, 167, 171)), 0.7f));
	AshfallDraw::Diamond(Ctx, P + FVector2f(20.f, 44.f), 12.f, AmberText(), false, 2.f, true);
	AshfallDraw::Text(Ctx, Model.MissionNow, Body, P + FVector2f(34.f, 37.f), White());
	// Detail: steps or checklist rows, optional errands, progress (asleep in Adaptive after the quiet time).
	const float D = Alpha[GMissionDetail] * A;
	if (D <= 0.001f)
	{
		return;
	}
	AshfallDraw::FCtx Dc(C.Out, C.Layer, C.Geo, C.Opacity * D);
	const float RowH = LargerText() ? 22.f : 19.f;
	float Y = P.Y + 58.f;
	for (const FAshfallMissionLineHud& L : Model.MissionLines)
	{
		if (!L.bNote)
		{
			AshfallDraw::Icon(Dc, L.bDone ? TEXT("checkbox-done") : TEXT("checkbox-empty"), FVector2f(P.X + 34.f, Y + 2.f), FVector2f(13.f, 13.f), L.bDone ? Cyan() : (L.bCurrent ? White() : Grey()), true);
		}
		AshfallDraw::Text(Dc, L.Text, Body, FVector2f(P.X + 54.f, Y), L.bDone ? WhiteDim() : White());
		Y += RowH;
	}
	if (Model.MissionMore > 0)
	{
		AshfallDraw::Text(Dc, FString::Printf(TEXT("+ %d more in the journal (J)"), Model.MissionMore), Font(T::Caption), FVector2f(P.X + 54.f, Y + 2.f), WhiteDim());
		Y += RowH;
	}
	if (Model.Errands.Num() > 0)
	{
		Y += 4.f;
		AshfallDraw::Text(Dc, TEXT("OPTIONAL"), Font(T::Caption), FVector2f(P.X + 12.f, Y), Cyan());
		Y += RowH - 3.f;
		for (const FString& E : Model.Errands)
		{
			AshfallDraw::Icon(Dc, TEXT("checkbox-empty"), FVector2f(P.X + 12.f, Y + 2.f), FVector2f(13.f, 13.f), Grey(), true);
			AshfallDraw::Text(Dc, E, Body, FVector2f(P.X + 34.f, Y), White());
			Y += RowH;
		}
	}
	if (!Model.MissionProgress.IsEmpty())
	{
		AshfallDraw::Text(Dc, Model.MissionProgress, Font(T::Caption), FVector2f(P.X + 12.f, Y + 4.f), WhiteDim());
	}
}

void UAshfallHudWidget::PaintVitals(AshfallDraw::FCtx& C, FVector2f S) const
{
	const float A = Alpha[GVitals];
	if (A <= 0.001f)
	{
		return;
	}
	AshfallDraw::FCtx Ctx(C.Out, C.Layer, C.Geo, C.Opacity * A);
	const bool bLarge = LargerText();
	const float PadX = 12.f, PadY = 8.f;
	const float RowH = bLarge ? 28.f : 26.f;
	const float Icon = bLarge ? 20.f : 18.f;
	const float IconGap = 10.f;
	const float MeterH = bLarge ? 7.f : 6.f;
	const float BaseMeterW = bLarge ? 156.f : 136.f;
	const float CarryBarW = bLarge ? 52.f : 46.f;
	const float CarryTextGap = 8.f;

	const FSlateFontInfo DataFont = Font(T::Data);
	const float CarryFrac = Model.CarryMaxKg > 0.f ? Model.CarryKg / Model.CarryMaxKg : 0.f;
	FString KgText;
	FVector2f KgSize = FVector2f::ZeroVector;
	if (Model.bHasCarry)
	{
		KgText = FString::Printf(TEXT("%s%.1f / %.1f kg"), CarryFrac > 1.f ? TEXT("OVER ") : TEXT(""), Model.CarryKg, Model.CarryMaxKg);
		KgSize = AshfallDraw::Measure(KgText, DataFont);
	}

	const float ContentW = Model.bHasCarry ? FMath::Max(BaseMeterW, CarryBarW + CarryTextGap + KgSize.X) : BaseMeterW;
	const int32 RowCount = Model.bHasCarry ? 5 : 4;
	const FVector2f P(62.f, 430.f);
	const float BoxW = PadX + Icon + IconGap + ContentW + PadX;
	const float BoxH = PadY * 2.f + RowCount * RowH;

	AshfallDraw::CutFrame(Ctx, P, FVector2f(BoxW, BoxH), FVector4f(10.f, 0.f, 10.f, 0.f),
		WithAlpha(Backing(), 0.68f), WithAlpha(CyanDim(), 0.45f), 1.f);
	Ctx.Layer += 1;
	AshfallDraw::Brackets(Ctx, P, FVector2f(BoxW, BoxH), 10.f, 1.f, WithAlpha(Cyan(), 0.72f));

	const struct { const TCHAR* Icon; float Value; float Low; } Rows[] = {
		{ TEXT("heart"), Model.Health, 0.35f },
		{ TEXT("energy"), Model.Nano, 0.15f },
		{ TEXT("water"), Model.Water, 0.25f },
		{ TEXT("food"), Model.Food, 0.25f } };
	const FLinearColor Tone = FLinearColor(FColor(0x64, 0xF1, 0xF0));
	const float IconX = P.X + PadX;
	const float ContentX = IconX + Icon + IconGap;
	for (int32 I = 0; I < 4; ++I)
	{
		const float Y = P.Y + PadY + I * RowH;
		const bool bLow = Rows[I].Value <= Rows[I].Low;
		AshfallDraw::Icon(Ctx, Rows[I].Icon, FVector2f(IconX, Y + (RowH - Icon) * 0.5f), FVector2f(Icon, Icon), bLow ? Amber() : CyanBright(), true);
		const FVector2f M(ContentX, Y + (RowH - MeterH) * 0.5f);
		AshfallDraw::Rect(Ctx, M - FVector2f(1.f, 1.f), FVector2f(ContentW + 2.f, MeterH + 2.f), WithAlpha(Halo(), 0.6f));
		AshfallDraw::Rect(Ctx, M, FVector2f(ContentW, MeterH), WithAlpha(CyanFaint(), AshfallTokens::Alpha::Track * 2.f));
		AshfallDraw::Rect(Ctx, M, FVector2f(ContentW * FMath::Clamp(Rows[I].Value, 0.f, 1.f), MeterH), bLow ? Amber() : Tone);
	}
	if (Model.bHasCarry)
	{
		const float Y = P.Y + PadY + 4.f * RowH;
		const bool bWarn = CarryFrac >= 0.85f;
		AshfallDraw::Icon(Ctx, TEXT("carry"), FVector2f(IconX, Y + (RowH - Icon) * 0.5f), FVector2f(Icon, Icon), bWarn ? Amber() : CyanBright(), true);
		const FVector2f CM(ContentX, Y + (RowH - MeterH) * 0.5f);
		AshfallDraw::Rect(Ctx, CM - FVector2f(1.f, 1.f), FVector2f(CarryBarW + 2.f, MeterH + 2.f), WithAlpha(Halo(), 0.6f));
		AshfallDraw::Rect(Ctx, CM, FVector2f(CarryBarW, MeterH), WithAlpha(CyanFaint(), AshfallTokens::Alpha::Track * 2.f));
		AshfallDraw::Rect(Ctx, CM, FVector2f(CarryBarW * FMath::Clamp(CarryFrac, 0.f, 1.f), MeterH), bWarn ? Amber() : Tone);
		AshfallDraw::Text(Ctx, KgText, DataFont, FVector2f(CM.X + CarryBarW + CarryTextGap, Y + (RowH - KgSize.Y) * 0.5f), CarryFrac > 1.f ? AmberText() : White());
	}

	float PillY = P.Y + BoxH + 8.f;
	auto DrawBuff = [&](const TCHAR* IconName, const FString& Label, float Remaining, float MaxDur, const FLinearColor& AccentCol)
	{
		if (Remaining <= 0.05f) return;
		const float PillH = bLarge ? 22.f : 20.f;
		const FVector2f PillPos(P.X, PillY);
		AshfallDraw::CutFrame(Ctx, PillPos, FVector2f(BoxW, PillH), FVector4f(5.f, 0.f, 5.f, 0.f), WithAlpha(Backing(), 0.72f), WithAlpha(AccentCol, 0.75f), 1.f);
		Ctx.Layer += 1;
		AshfallDraw::Icon(Ctx, IconName, FVector2f(PillPos.X + 8.f, PillPos.Y + (PillH - 12.f) * 0.5f), FVector2f(12.f, 12.f), AccentCol, true);
		const FSlateFontInfo Cap = Font(T::Caption);
		const FString SecText = FString::Printf(TEXT("%.0fs"), FMath::CeilToFloat(Remaining));
		const FVector2f SecSz = AshfallDraw::Measure(SecText, DataFont);
		AshfallDraw::Text(Ctx, Label, Cap, FVector2f(PillPos.X + 26.f, PillPos.Y + (PillH - AshfallDraw::Measure(Label, Cap).Y) * 0.5f), AccentCol);
		AshfallDraw::Text(Ctx, SecText, DataFont, FVector2f(PillPos.X + BoxW - 8.f - SecSz.X, PillPos.Y + (PillH - SecSz.Y) * 0.5f), White());
		if (MaxDur > 0.f)
		{
			AshfallDraw::Rect(Ctx, FVector2f(PillPos.X + 2.f, PillPos.Y + PillH - 2.f), FVector2f((BoxW - 4.f) * FMath::Clamp(Remaining / MaxDur, 0.f, 1.f), 2.f), WithAlpha(AccentCol, 0.85f));
		}
		PillY += PillH + 4.f;
	};
	DrawBuff(TEXT("shield"), TEXT("SHIELD"), Model.ShieldRemaining, Model.ShieldDuration, Mint());
	DrawBuff(TEXT("regen"), TEXT("MEND HOT"), Model.HotRemaining, Model.HotDuration, Mint());
	DrawBuff(TEXT("critical"), TEXT("OVERCHARGE"), Model.OverchargeRemaining, Model.OverchargeDuration, CyanBright());
	DrawBuff(TEXT("energy"), TEXT("NANOCLOCK"), Model.OverclockRemaining, 10.f, AmberText());

	auto DrawStatusPill = [&](const TCHAR* IconName, const FString& Label, const FString& TagText, const FLinearColor& AccentCol)
	{
		const float PillH = bLarge ? 22.f : 20.f;
		const FVector2f PillPos(P.X, PillY);
		AshfallDraw::CutFrame(Ctx, PillPos, FVector2f(BoxW, PillH), FVector4f(5.f, 0.f, 5.f, 0.f), WithAlpha(Backing(), 0.72f), WithAlpha(AccentCol, 0.75f), 1.f);
		Ctx.Layer += 1;
		AshfallDraw::Icon(Ctx, IconName, FVector2f(PillPos.X + 8.f, PillPos.Y + (PillH - 12.f) * 0.5f), FVector2f(12.f, 12.f), AccentCol, true);
		const FSlateFontInfo Cap = Font(T::Caption);
		const FVector2f TagSz = AshfallDraw::Measure(TagText, DataFont);
		AshfallDraw::Text(Ctx, Label, Cap, FVector2f(PillPos.X + 26.f, PillPos.Y + (PillH - AshfallDraw::Measure(Label, Cap).Y) * 0.5f), AccentCol);
		AshfallDraw::Text(Ctx, TagText, DataFont, FVector2f(PillPos.X + BoxW - 8.f - TagSz.X, PillPos.Y + (PillH - TagSz.Y) * 0.5f), White());
		PillY += PillH + 4.f;
	};
	if (Model.bCrouching)
	{
		DrawStatusPill(TEXT("diagnostics"), TEXT("STEALTH · CROUCH"), TEXT("LOW PROFILE"), CyanBright());
	}
	if (Model.bInfirmaryClinicActive)
	{
		DrawStatusPill(TEXT("regen"), TEXT("SURGERY CLINIC"), TEXT("+20 MED · MK II/III"), Mint());
	}
}

void UAshfallHudWidget::PaintLevel(AshfallDraw::FCtx& C, FVector2f S) const
{
	const float A = Alpha[GLevel];
	if (A <= 0.001f || !Model.bHasLevel)
	{
		return;
	}
	AshfallDraw::FCtx Ctx(C.Out, C.Layer, C.Geo, C.Opacity * A);
	const FVector2f P(76.f, S.Y - 26.f - 52.f);
	// LEVEL UP · POINTS TO SPEND (Ocular.uss #level-up-badge: left 70, bottom 90; amber on bg-panel, amber-dim border).
	if (Model.bPointsToSpend)
	{
		const FString Badge = TEXT("LEVEL UP  ·  POINTS TO SPEND");
		const FSlateFontInfo Bf = Font(T::Caption);
		const FVector2f BS = AshfallDraw::Measure(Badge, Bf);
		const FVector2f B0(70.f, S.Y - 90.f - BS.Y - 6.f);
		AshfallDraw::CutFrame(Ctx, B0, BS + FVector2f(20.f, 6.f), FVector4f(0.f, 0.f, 0.f, 0.f), BgPanel(), AmberDim(), 1.5f); Ctx.Layer += 1;
		AshfallDraw::Text(Ctx, Badge, Bf, B0 + FVector2f(10.f, 3.f), AmberText());
	}
	AshfallDraw::Text(Ctx, FString::Printf(TEXT("LV %d"), Model.Level), Font(T::Title), P, White());
	const FSlateFontInfo Data = Font(T::Data);
	const FString Xp = FString::Printf(TEXT("%d / %d"), Model.Xp, Model.XpNext);
	const FVector2f XS = AshfallDraw::Measure(Xp, Data);
	AshfallDraw::Text(Ctx, Xp, Data, FVector2f(P.X + 360.f - XS.X, P.Y), WhiteDim());
	AshfallDraw::Text(Ctx, TEXT("XP"), Font(T::Label), FVector2f(P.X + 360.f - XS.X - 26.f, P.Y), WhiteDim());
	const FVector2f M(P.X, P.Y + 26.f);
	AshfallDraw::Rect(Ctx, M, FVector2f(348.f, 2.f), WithAlpha(CyanFaint(), 0.9f));
	AshfallDraw::Rect(Ctx, M, FVector2f(348.f * FMath::Clamp(Model.XpNext > 0 ? float(Model.Xp) / Model.XpNext : 0.f, 0.f, 1.f), 2.f), Cyan());
}

void UAshfallHudWidget::PaintHotbar(AshfallDraw::FCtx& C, FVector2f S) const
{
	const float A = Alpha[GHotbar];
	if (A <= 0.001f)
	{
		return;
	}
	AshfallDraw::FCtx Ctx(C.Out, C.Layer, C.Geo, C.Opacity * A);
	// 696 x 70, centred, bottom 30; weapon slots 1-2 are 82 wide, the rest 62, 4 apart.
	const float Total = 2.f * 82.f + 8.f * 62.f + 9.f * 4.f;
	float X = (S.X - Total) * 0.5f;
	const float Y = S.Y - 30.f - 70.f;
	const FSlateFontInfo Key = Font(T::Count);
	const bool bGamepad = UAshfallWidgetBase::IsGamepadActive(this);
	for (int32 I = 0; I < 10; ++I)
	{
		const FAshfallHudSlot& Cell = Model.Slots[I];
		const float W = I < 2 ? 82.f : 62.f;
		const bool bEmpty = Cell.Icon.IsEmpty() && Cell.Kind.IsEmpty();
		const FLinearColor FillCol = Cell.bSelected ? WithAlpha(CyanFaint(), 0.55f) : (Cell.bBuffActive ? WithAlpha(Mint(), 0.22f) : BgCell());
		const FLinearColor BorderCol = Cell.bSelected ? CyanBright() : (Cell.bBuffActive ? Mint() : (Cell.bProgramOffline ? AmberDim() : WithAlpha(CyanDim(), 0.9f)));
		AshfallDraw::CutFrame(Ctx, FVector2f(X, Y), FVector2f(W, 70.f), FVector4f(3.f, 3.f, 3.f, 3.f), FillCol, BorderCol, (Cell.bSelected || Cell.bBuffActive) ? 1.5f : 1.f); Ctx.Layer += 1;
		const FLinearColor KeyColour = Cell.bSelected ? CyanBright() : (Cell.bBuffActive ? Mint() : ((Cell.bUnmounted || Cell.bProgramOffline) ? Amber() : (bEmpty ? Grey() : WhiteDim())));
		if (bGamepad && I < 2)
		{
			AshfallDraw::KeyCap(Ctx, UAshfallWidgetBase::DisplayKeyCap(TEXT("J"), true), FVector2f(X + 5.f, Y + 3.f), 14.f, KeyColour, White(), 8.f);
		}
		else if (bGamepad && I == 2)
		{
			AshfallDraw::KeyCap(Ctx, TEXT("D↓"), FVector2f(X + 5.f, Y + 3.f), 14.f, KeyColour, White(), 8.f);
		}
		else
		{
			AshfallDraw::Text(Ctx, FString::FromInt((I + 1) % 10), Key, FVector2f(X + 7.f, Y + 3.f), KeyColour);
		}
		if (!bEmpty)
		{
			const float ArtW = Cell.bWeapon ? 74.f : 50.f, ArtH = (Cell.bNamed || Cell.bProgram) ? 30.f : (Cell.bWeapon ? 46.f : 44.f);
			const FVector2f ArtPos(X + (W - ArtW) * 0.5f, Y + (Cell.bNamed ? 4.f : (Cell.bProgram ? 14.f : 16.f)));
			const float Fade = (Cell.bUnmounted || Cell.bProgramOffline) ? 0.4f : 1.f;
			if (UTexture2D* Tex = UAshfallAnchorApp::ItemPicture(Cell.Icon))
			{
				const FBox2f Fit = AshfallAnchorRules::FitRect(FBox2f(ArtPos, ArtPos + FVector2f(ArtW, ArtH)), Cell.Icon == TEXT("rifle-slot-icon") ? 1.f : 1.f);
				AshfallDraw::Texture(Ctx, Tex, Fit.Min, Fit.GetSize(), FLinearColor(1.f, 1.f, 1.f, Fade));
			}
			else
			{
				const float G = Cell.bProgram ? 24.f : FMath::Min(ArtW, ArtH) * 0.7f;
				const FLinearColor IconCol = Cell.bBuffActive ? WithAlpha(Mint(), Fade) : (Cell.bProgramOffline ? WithAlpha(Amber(), Fade) : WithAlpha(Cyan(), Fade));
				AshfallDraw::Icon(Ctx, Cell.Kind, ArtPos + (FVector2f(ArtW, ArtH) - FVector2f(G, G)) * 0.5f, FVector2f(G, G), IconCol);
			}
			if (Cell.CooldownFrac > 0.001f)
			{
				const float CoolH = 70.f * FMath::Clamp(Cell.CooldownFrac, 0.f, 1.f);
				AshfallDraw::Rect(Ctx, FVector2f(X + 1.f, Y + 70.f - CoolH), FVector2f(W - 2.f, CoolH), WithAlpha(BgPanel(), 0.76f));
				const FString CdText = Cell.CooldownSec >= 10.f ? FString::Printf(TEXT("%.0f"), Cell.CooldownSec) : FString::Printf(TEXT("%.1f"), Cell.CooldownSec);
				const FVector2f CdSz = AshfallDraw::Measure(CdText, Key);
				AshfallDraw::Text(Ctx, CdText, Key, FVector2f(X + (W - CdSz.X) * 0.5f, Y + (70.f - CdSz.Y) * 0.5f), AmberText());
			}
			if (Cell.Count >= 0)
			{
				const FString N = FString::FromInt(Cell.Count);
				const FVector2f TS = AshfallDraw::Measure(N, Key);
				const FVector2f At = Cell.bNamed ? FVector2f(X + W - 6.f - TS.X, Y + 3.f) : FVector2f(X + W - 6.f - TS.X, Y + 70.f - 3.f - TS.Y);
				AshfallDraw::Text(Ctx, N, Key, At, Cell.Count == 0 ? Red() : White());
			}
			if (Cell.bNamed || (Cell.bProgram && !Cell.Name.IsEmpty()))
			{
				const FSlateFontInfo Cap = Font(T::Caption);
				FString N = Cell.Name;
				while (N.Len() > 3 && AshfallDraw::Measure(N, Cap).X > W - 6.f) { N = N.LeftChop(1); }
				const FVector2f TS = AshfallDraw::Measure(N, Cap);
				AshfallDraw::Text(Ctx, N, Cap, FVector2f(X + (W - TS.X) * 0.5f, Y + 70.f - 2.f - TS.Y),
					Cell.bBuffActive ? Mint() : (Cell.bProgramOffline ? AmberText() : WhiteDim()));
			}
		}
		X += W + 4.f;
	}
}

void UAshfallHudWidget::PaintKeyHints(AshfallDraw::FCtx& C, FVector2f S) const
{
	// Key hints, bottom right (right 68, bottom 118): Tab Anchor, J Journal, Esc Pause in Full mode or while Left Alt
	// is held; not while a weapon is drawn (Unity UpdateHints: the combat hints take the row).
	const float A = Alpha[GHints];
	if (A > 0.001f && !Model.bArmed)
	{
		AshfallDraw::FCtx Ctx(C.Out, C.Layer, C.Geo, C.Opacity * A);
		const bool bGamepad = UAshfallWidgetBase::IsGamepadActive(this);
		const TArray<TPair<FString, FString>> Hints = bGamepad
			? TArray<TPair<FString, FString>>{ { TEXT("Create"), TEXT("Anchor") }, { TEXT("R3"), TEXT("1st Person") }, { TEXT("Options"), TEXT("Pause") } }
			: TArray<TPair<FString, FString>>{ { TEXT("Ctrl"), TEXT("Crouch") }, { TEXT("F1"), TEXT("Self") }, { TEXT("Tab"), TEXT("Target") }, { TEXT("I"), TEXT("Anchor") }, { TEXT("N"), TEXT("Lattice") }, { TEXT("Z"), TEXT("Pip") }, { TEXT("Esc"), TEXT("Pause") } };
		const float W = HintsWidth(Hints, Larger(10.f), Larger(11.f), Larger(18.f));
		const FVector2f P(S.X - 68.f - W, S.Y - 118.f - 26.f);
		AshfallDraw::Texture(Ctx, AshfallDraw::Falloff(AshfallDraw::EFalloff::SoftBacking), P - FVector2f(22.f, 6.f), FVector2f(W + 44.f, 38.f),
			WithAlpha(Halo(), FMath::Lerp(0.4f, 0.8f, SunVisibility)), AshfallDraw::SoftBackingMargin());
		PaintHints(Ctx, P + FVector2f(0.f, 4.f), Hints, true, Larger(10.f), Larger(11.f), Larger(18.f));
	}
	else if (Layout == EAshfallHudLayout::Play && Model.bArmed && !UAshfallWidgetBase::IsGamepadActive(this))
	{
		AshfallDraw::FCtx Ctx(C.Out, C.Layer, C.Geo, C.Opacity);
		const TArray<TPair<FString, FString>> CombatHints = {
			{ TEXT("Ctrl"), TEXT("Stealth") },
			{ TEXT("F1"), TEXT("Self") },
			{ TEXT("Tab"), TEXT("Target") },
			{ TEXT("Q"), TEXT("EMP") },
			{ TEXT("G"), TEXT("Snare") },
			{ TEXT("X"), TEXT("Surge") },
			{ TEXT("H"), TEXT("Override") },
			{ TEXT("B"), TEXT("Pip Bomb") },
			{ TEXT("Y"), TEXT("Drone") }
		};
		const float W = HintsWidth(CombatHints, Larger(10.f), Larger(11.f), Larger(18.f));
		const FVector2f P(S.X - 68.f - W, S.Y - 118.f - 26.f);
		AshfallDraw::Texture(Ctx, AshfallDraw::Falloff(AshfallDraw::EFalloff::SoftBacking), P - FVector2f(22.f, 6.f), FVector2f(W + 44.f, 38.f),
			WithAlpha(Halo(), FMath::Lerp(0.4f, 0.8f, SunVisibility)), AshfallDraw::SoftBackingMargin());
		PaintHints(Ctx, P + FVector2f(0.f, 4.f), CombatHints, true, Larger(10.f), Larger(11.f), Larger(18.f));
	}
	// Left Alt: the credits (Unity #credits, amber-text data step beside the credits icon).
	const float Act = Alpha[GActions];
	if (Act > 0.001f)
	{
		AshfallDraw::FCtx Ctx(C.Out, C.Layer, C.Geo, C.Opacity * Act);
		const FString Cr = FString::Printf(TEXT("%d cr"), Credits);
		const FSlateFontInfo Data = Font(T::Data);
		const FVector2f TS = AshfallDraw::Measure(Cr, Data);
		const FVector2f P(S.X - 68.f - TS.X - 22.f, S.Y - 156.f - 20.f);
		AshfallDraw::Texture(Ctx, AshfallDraw::Falloff(AshfallDraw::EFalloff::SoftBacking), P - FVector2f(20.f, 6.f), FVector2f(TS.X + 62.f, 32.f),
			WithAlpha(Halo(), 0.7f), AshfallDraw::SoftBackingMargin());
		AshfallDraw::Icon(Ctx, TEXT("credits"), P, FVector2f(18.f, 18.f), AmberText(), true);
		AshfallDraw::Text(Ctx, Cr, Data, P + FVector2f(22.f, (18.f - TS.Y) * 0.5f), AmberText());
	}
}

void UAshfallHudWidget::AppendQaState(const TSharedRef<FJsonObject>& Out) const
{
	static const TCHAR* Names[GCount] = { TEXT("frame"), TEXT("compass"), TEXT("compassDetail"), TEXT("status"), TEXT("vitals"), TEXT("needs"),
		TEXT("hotbar"), TEXT("hints"), TEXT("actions"), TEXT("mission"), TEXT("missionDetail"), TEXT("level"), TEXT("weapon"), TEXT("vehicle") };
	TSharedRef<FJsonObject> Groups = MakeShared<FJsonObject>();
	for (int32 G = 0; G < GCount; ++G)
	{
		Groups->SetNumberField(Names[G], Alpha[G]);
	}
	Out->SetObjectField(TEXT("groups"), Groups);
	TSharedRef<FJsonObject> Veh = MakeShared<FJsonObject>();
	Veh->SetBoolField(TEXT("active"), Model.bDrivingVehicle);
	Veh->SetStringField(TEXT("name"), Model.VehicleName);
	Veh->SetNumberField(TEXT("speedMps"), Model.VehicleSpeedMps);
	Veh->SetNumberField(TEXT("speedKmh"), FMath::RoundToInt(Model.VehicleSpeedMps * 3.6f));
	Veh->SetNumberField(TEXT("maxSpeedMps"), Model.VehicleMaxSpeedMps);
	Veh->SetNumberField(TEXT("armourPct"), Model.VehicleArmourPct);
	Veh->SetNumberField(TEXT("fuelMetres"), Model.VehicleFuelMetres);
	Veh->SetNumberField(TEXT("fuelCapacity"), Model.VehicleFuelCapacity);
	Veh->SetNumberField(TEXT("fuelFrac"), Model.VehicleFuelCapacity > 0.f ? FMath::Clamp(Model.VehicleFuelMetres / Model.VehicleFuelCapacity, 0.f, 1.f) : 0.f);
	Veh->SetNumberField(TEXT("nanoCells"), Model.VehicleNanoCells);
	Out->SetObjectField(TEXT("vehicleHud"), Veh);
	TSharedRef<FJsonObject> Dev = MakeShared<FJsonObject>();
	Dev->SetStringField(TEXT("latticeLine"), Model.LatticeLine);
	Dev->SetNumberField(TEXT("health"), Model.HealthNow);
	Dev->SetNumberField(TEXT("healthMax"), Model.HealthMax);
	Dev->SetNumberField(TEXT("nano"), Model.NanoNow);
	Dev->SetNumberField(TEXT("nanoMax"), Model.NanoMax);
	Dev->SetNumberField(TEXT("weaponNano"), Model.WeaponNanoNow);
	Dev->SetNumberField(TEXT("weaponNanoMax"), Model.WeaponNanoMax);
	Out->SetObjectField(TEXT("device"), Dev);
	static const TCHAR* LayoutNames[] = { TEXT("play"), TEXT("dialogue"), TEXT("station"), TEXT("window"), TEXT("hidden"), TEXT("device") };
	Out->SetStringField(TEXT("layout"), LayoutNames[static_cast<int32>(Layout)]);
	Out->SetNumberField(TEXT("heading"), Heading);
	Out->SetNumberField(TEXT("sunVisibility"), SunVisibility);
	const float SafeHour = FMath::IsFinite(Hour) ? FMath::Fmod(FMath::Fmod(Hour, 24.f) + 24.f, 24.f) : 9.f;
	const int32 TotalMins = FMath::FloorToInt(SafeHour * 60.f) % (24 * 60);
	Out->SetNumberField(TEXT("hour"), Hour);
	Out->SetStringField(TEXT("timeText"), FString::Printf(TEXT("%02d:%02d"), TotalMins / 60, TotalMins % 60));
	Out->SetBoolField(TEXT("barkShown"), bBarkShown);
	Out->SetNumberField(TEXT("barkAlpha"), BarkAlpha);
	Out->SetNumberField(TEXT("barkSide"), BarkSide);
	Out->SetNumberField(TEXT("noticeAlpha"), NoticeAlpha);
	Out->SetNumberField(TEXT("promptAlpha"), PromptAlpha);
	Out->SetBoolField(TEXT("altHeld"), bAltHeld);
	Out->SetStringField(TEXT("promptKey"), PromptKey);
	Out->SetStringField(TEXT("prompt"), Prompt);
	Out->SetStringField(TEXT("place"), Model.Place);
	Out->SetStringField(TEXT("missionTitle"), Model.MissionTitle);
	Out->SetStringField(TEXT("missionNow"), Model.MissionNow);
	Out->SetNumberField(TEXT("missionLines"), Model.MissionLines.Num());
	Out->SetNumberField(TEXT("errands"), Model.Errands.Num());
	Out->SetBoolField(TEXT("hasTarget"), Model.bHasTarget);
	Out->SetStringField(TEXT("targetLabel"), Model.TargetLabel);
	Out->SetNumberField(TEXT("targetDistance"), Model.TargetDistance);
	Out->SetNumberField(TEXT("targetBearing"), Model.TargetBearing);
	Out->SetBoolField(TEXT("targetOnScreen"), bTargetOnScreen);
	Out->SetBoolField(TEXT("armed"), Model.bArmed);
	Out->SetNumberField(TEXT("shots"), Model.Shots);
	Out->SetBoolField(TEXT("selfTargeted"), Model.bSelfTargeted);
	Out->SetBoolField(TEXT("crouching"), Model.bCrouching);
	Out->SetBoolField(TEXT("infirmaryClinicActive"), Model.bInfirmaryClinicActive);
	Out->SetNumberField(TEXT("shieldRemaining"), Model.ShieldRemaining);
	Out->SetNumberField(TEXT("hotRemaining"), Model.HotRemaining);
	Out->SetBoolField(TEXT("pointsToSpend"), Model.bPointsToSpend);
	Out->SetStringField(TEXT("radio"), Model.RadioText);
	Out->SetNumberField(TEXT("radioAlpha"), RadioAlpha);
	Out->SetNumberField(TEXT("pickups"), Pickups);
	Out->SetNumberField(TEXT("levelUps"), LevelUps);
	TArray<TSharedPtr<FJsonValue>> CommsOut, ToastsOut, SlotsOut;
	for (const FComms& L : Comms) CommsOut.Add(MakeShared<FJsonValueString>(AshfallAnchorRules::Counted(L.Text, L.Count)));
	for (const FToast& Tt : Toasts) ToastsOut.Add(MakeShared<FJsonValueString>(Tt.Heading + TEXT(": ") + Tt.Line));
	for (const FAshfallHudSlot& Cell : Model.Slots)
	{
		TSharedRef<FJsonObject> O = MakeShared<FJsonObject>();
		O->SetStringField(TEXT("icon"), Cell.Icon);
		O->SetStringField(TEXT("name"), Cell.Name);
		O->SetNumberField(TEXT("count"), Cell.Count);
		O->SetBoolField(TEXT("selected"), Cell.bSelected);
		O->SetBoolField(TEXT("unmounted"), Cell.bUnmounted);
		SlotsOut.Add(MakeShared<FJsonValueObject>(O));
	}
	Out->SetArrayField(TEXT("comms"), CommsOut);
	Out->SetArrayField(TEXT("toasts"), ToastsOut);
	Out->SetArrayField(TEXT("hotbarSlots"), SlotsOut);
}

void UAshfallHudWidget::TickWorldMap(FAshfallSessionCore& Core, AAshfallCharacter* Ch, float DeltaTime)
{
	FAshfallWorldMap& Map = FAshfallWorldMap::Get();
	if (MapCore != &Core)
	{
		MapCore = &Core;
		// A save loaded before this section existed kept its "map" json as passthrough: apply it now.
		const FAshfallSaveData Saved = Core.Capture();
		if (const TSharedPtr<FJsonValue>* Old = Saved.Sections.Find(TEXT("map")))
		{
			Map.Apply(*Old);
		}
		Core.RegisterSaveSection(TEXT("map"), { []() { return FAshfallWorldMap::Get().Capture(); }, [](const TSharedPtr<FJsonValue>& V) { FAshfallWorldMap::Get().Apply(V); } });
	}
	if (UAshfallPlayerCombat* Combat = UAshfallPlayerCombat::Find(GetWorld()); Combat && MapCombat.Get() != Combat)
	{
		MapCombat = Combat;
		Combat->Downed.AddLambda([]() { FAshfallWorldMap& M = FAshfallWorldMap::Get(); M.bDowned = true; M.DownedAt = M.LastPlayer; });
	}
	MapClock += DeltaTime;
	if (!Ch || MapClock < 0.5f)
	{
		return;
	}
	MapClock = 0.f;
	const FVector U = FAshfallUnitySpace::PositionToUnity(Ch->GetFeetLocation());
	Map.LastPlayer = FVector2f(U.X, U.Z);
	// Implied by progress (WorldMapData.Implied): every waystation checked in at, the depot once the primer is done.
	for (const FString& Flag : Core.GetFlags())
	{
		if (Flag.StartsWith(TEXT("waystation:"))) Map.Found.Add(Flag);
	}
	if (Core.PrimerComplete()) Map.Found.Add(TEXT("site:machine_depot"));
	static const TArray<FString> Steps = { TEXT("Approach"), TEXT("TakePistol"), TEXT("Draw"), TEXT("Targets"), TEXT("FirstContact"), TEXT("Depot"), TEXT("Complete") };
	const TArray<FString> Now = Map.Visit(Map.LastPlayer, Steps.IndexOfByKey(Core.BermsStep) >= 5);
	TArray<FString> Named;
	for (const FString& Id : Now)
	{
		if (const FAshfallWorldMap::FPlace* P = Map.Places.FindByPredicate([&Id](const FAshfallWorldMap::FPlace& X) { return X.Id == Id; }); P && P->Kind != TEXT("Waystation"))
		{
			Named.Add(P->Name);
		}
	}
	if (Named.Num() > 0)
	{
		Core.Notify(FString::Join(Named, TEXT(", ")) + TEXT(" marked on your map · M"), TEXT("Map"));
	}
}

void UAshfallHudWidget::ReadModel(float DeltaTime)
{
	namespace R = AshfallAnchorRules;
	UWorld* World = GetWorld();
	AAshfallPlayerController* PC = Cast<AAshfallPlayerController>(GetOwningPlayer());
	AAshfallCharacter* Ch = PC ? PC->GetAshfallCharacter() : nullptr;
	const double Now = FSlateApplication::Get().GetCurrentTime();
	UAshfallSessionSubsystem* Session = GetSession();
	if (!Session || !Session->GetCore().IsReady())
	{
		return;
	}
	FAshfallSessionCore& Core = Session->GetCore();
	TickWorldMap(Core, Ch, DeltaTime);
	const bool bPlaying = Session->GetModal() == EAshfallModal::None;
	Credits = Session->GetCredits();
	if (const FAshfallSurvivalModel* Survival = Core.Survival())
	{
		Model.Food = FMath::Clamp(Survival->Food() / 100.f, 0.f, 1.f);
		Model.Water = FMath::Clamp(Survival->Water() / 100.f, 0.f, 1.f);
	}
	float Hp = 0.f, HpMax = 0.f;
	if (Core.Hooks.Health && Core.Hooks.Health(Hp, HpMax) && HpMax > 0.f)
	{
		Model.Health = FMath::Clamp(Hp / HpMax, 0.f, 1.f);
		Model.HealthNow = Hp;
		Model.HealthMax = HpMax;
	}
	else if (AshfallHud::CharacterHealth(Core) > 0.f)
	{
		Model.HealthMax = Model.HealthNow = AshfallHud::CharacterHealth(Core);
	}
	if (const FAshfallLatticeModel* Dev = Core.Device())
	{
		const TCHAR* Mode = Dev->Has(EAshfallLatticeCapability::ThreatAnalysis) ? TEXT("TACTICAL") : Dev->Has(EAshfallLatticeCapability::Minimap) ? TEXT("SURVEY") : TEXT("DEGRADED");
		Model.LatticeLine = FString::Printf(TEXT("LATTICE  ·  NCU %d / %d  ·  %s"), Dev->CapacityUsed(), Dev->CapacityMax(), Mode);
	}

	// Character: level, experience, carried weight, unspent points; level-up and experience toasts.
	FAshfallCharacterModel* CharacterModel = Core.Character();
	if (CharacterModel)
	{
		const int32 Lv = CharacterModel->Level(), Xp = CharacterModel->Experience();
		const int32 Per = FMath::Max(1, CharacterModel->Data().ExperiencePerLevel);
		if (!Model.bHasLevel || Lv != Model.Level || Xp != Model.Xp)
		{
			WokeAt[GLevel] = Now;
		}
		if (LastLevel >= 0 && Lv > LastLevel)
		{
			++LevelUps;
			ShowToast(TEXT("LEVEL UP"), FString::Printf(TEXT("Level %d · points to spend on the Anchor (I, Stats)"), Lv), AmberText());
			AshfallInterfaceAudio::Play(this, EAshfallCue::LatticeLevelUp);
		}
		else if (LastXp >= 0 && Xp > LastXp)
		{
			ShowToast(TEXT("EXPERIENCE"), FString::Printf(TEXT("+%d XP"), Xp - LastXp), CyanBright());
		}
		LastLevel = Lv;
		LastXp = Xp;
		Model.bHasLevel = true;
		Model.Level = Lv;
		Model.Xp = Xp % Per;
		Model.XpNext = Per;
		Model.bPointsToSpend = CharacterModel->AttributePoints() + CharacterModel->SkillPoints() > 0;
		const float Kg = CharacterModel->CarriedWeightKg();
		if (!Model.bHasCarry || FMath::Abs(Kg - Model.CarryKg) >= 0.5f)
		{
			WokeAt[GNeeds] = Now;
		}
		Model.bHasCarry = true;
		Model.CarryKg = Kg;
		Model.CarryMaxKg = FMath::Max(1.f, CharacterModel->CarryCapacityKg());
	}

	// Pickups: quantities that rose while in play (not at a counter, bench or in the Anchor) are recovered salvage.
	{
		TMap<FName, int32> Counts;
		for (const TPair<FName, int32>& P : Core.Shop().Carried())
		{
			Counts.Add(P.Key, P.Value);
		}
		if (bCountsPrimed && bPlaying)
		{
			int32 Lines = 0;
			for (const TPair<FName, int32>& P : Counts)
			{
				const int32 Was = LastCounts.FindRef(P.Key);
				if (P.Value > Was && Lines < 3)
				{
					const FAshfallItemSpec* Spec = Core.Shop().Spec(P.Key);
					const FLinearColor Col = !Spec ? White() : Spec->Rarity == EAshfallItemRarity::Rare ? AmberText() : Spec->Rarity == EAshfallItemRarity::Uncommon ? Mint() : White();
					ShowToast(TEXT("RECOVERED"), FString::Printf(TEXT("+%d  %s"), P.Value - Was, Spec ? *Spec->Name : *P.Key.ToString()), Col);
					++Lines;
					++Pickups;
				}
			}
			if (Lines > 0)
			{
				AshfallInterfaceAudio::Play(this, EAshfallCue::LatticeScanLock);
			}
		}
		LastCounts = MoveTemp(Counts);
		bCountsPrimed = true;
	}

	// Tracked mission: title, instruction, steps or checklist, errands, progress; objective and waypoint cues.
	Model.MissionLines.Reset();
	Model.Errands.Reset();
	Model.MissionMore = 0;
	const FAshfallQuestJournal* Journal = Core.Journal();
	const FAshfallMission* Tracked = Journal ? Journal->Tracked() : nullptr;
	Model.MissionTitle = Tracked ? Tracked->Title : FString();
	if (Tracked)
	{
		FString Objective = Tracked->Objective;
		if (Objective.IsEmpty())
		{
			for (const FAshfallMissionStep& St : Tracked->Steps)
			{
				if (St.bCurrent)
				{
					Objective = St.Text;
				}
			}
		}
		TArray<FAshfallMissionLine> Lines;
		Model.MissionNow = R::SplitMission(Objective, Lines, Model.MissionMore);
		for (const FAshfallMissionLine& L : Lines)
		{
			FAshfallMissionLineHud H;
			H.Text = L.Text;
			H.bDone = L.bDone;
			H.bCurrent = !L.bDone && L.bCounted;
			H.bNote = !L.bCounted;
			Model.MissionLines.Add(H);
		}
		const bool bChecklist = Lines.Num() > 0 || Model.MissionMore > 0;
		if (!bChecklist && Tracked->Steps.Num() > 0)
		{
			int32 Cur = Tracked->Steps.IndexOfByPredicate([](const FAshfallMissionStep& S) { return S.bCurrent; });
			if (Cur < 0) Cur = Tracked->Steps.IndexOfByPredicate([](const FAshfallMissionStep& S) { return !S.bDone; });
			if (Cur < 0) Cur = Tracked->Steps.Num() - 1;
			const int32 From = FMath::Clamp(Cur - 1, 0, FMath::Max(0, Tracked->Steps.Num() - 3));
			for (int32 I = From; I < FMath::Min(Tracked->Steps.Num(), From + 3); ++I)
			{
				FAshfallMissionLineHud H;
				H.Text = Tracked->Steps[I].Text;
				H.bDone = Tracked->Steps[I].bDone;
				H.bCurrent = I == Cur;
				Model.MissionLines.Add(H);
			}
		}
		for (const FAshfallMission& E : Journal->Missions())
		{
			if (E.IsActive() && &E != Tracked && E.Id.StartsWith(FAshfallQuestJournal::ErrandPrefix) && Model.Errands.Num() < (bChecklist ? 1 : 2))
			{
				Model.Errands.Add(E.Title);
			}
		}
		Model.MissionProgress = FString::Printf(TEXT("%d / %d  ·  J journal"), Tracked->StepsDone(), Tracked->Steps.Num());
		if (Tracked->Id != LastTracked)
		{
			if (!LastTracked.IsEmpty()) AshfallInterfaceAudio::Play(this, EAshfallCue::LatticeWaypoint);
			WokeAt[GMissionDetail] = Now;
		}
		else if (Objective != LastObjective)
		{
			AshfallInterfaceAudio::Play(this, EAshfallCue::LatticeObjective);
			WokeAt[GMissionDetail] = Now;
		}
		LastTracked = Tracked->Id;
		LastObjective = Objective;
	}
	else
	{
		Model.MissionNow = TEXT("No mission tracked. Press J to open your journal.");
		Model.MissionProgress.Reset();
		LastTracked.Reset();
	}

	// Hotbar: pictures, counts, the drawn weapon, unmounted cells, names where two cells share a picture.
	const UAshfallPlayerCombat* Combat = World ? UAshfallPlayerCombat::Find(World) : nullptr;
	if (const FAshfallHotbarModel* Bar = Core.Quickbar())
	{
		Model.HotbarLabels.SetNum(10);
		const FAshfallCarryReport& Carry = Core.Carry();
		for (int32 S = 1; S <= 10; ++S)
		{
			FAshfallHudSlot& Cell = Model.Slots[S - 1];
			Cell = FAshfallHudSlot();
			Cell.bWeapon = FAshfallHotbarModel::IsWeaponSlot(S);
			const FName Item = Cell.bWeapon ? (CharacterModel ? CharacterModel->Equipped(FAshfallHotbarModel::WeaponSlot(S) == TEXT("sidearm") ? TEXT("secondary") : FAshfallHotbarModel::WeaponSlot(S)) : NAME_None) : Bar->Item(S);
			const FAshfallItemSpec* Spec = Item.IsNone() ? nullptr : Core.Shop().Spec(Item);
			if (Spec)
			{
				Cell.Icon = Spec->Icon == TEXT("rifle-icon") ? FString(TEXT("rifle-slot-icon")) : Spec->Icon;
				Cell.Kind = AshfallAnchorRules::KindIcon(*Spec);
				Cell.Name = Spec->Name;
				Cell.Count = Cell.bWeapon ? -1 : Core.Shop().Quantity(Item);
				Cell.bUnmounted = Cell.bWeapon ? !Carry.WeaponReady(S == 1 ? TEXT("primary") : TEXT("secondary")) : !Carry.HotbarReady(S);
			}
			else if (!Bar->Program(S).IsEmpty())
			{
				const FString& ProgramId = Bar->Program(S);
				const FAshfallLatticeModel* Dev = Core.Device();
				const FAshfallLatticeModule* Mod = Dev ? Dev->Definition(ProgramId) : nullptr;
				Cell.bProgram = true;
				AshfallHud::ProgramVisual(ProgramId, Cell.Kind, Cell.Name);
				Cell.bProgramOffline = !Dev || !Dev->Online(ProgramId);
				if (Combat)
				{
					Cell.bBuffActive = Combat->IsProgramActive(ProgramId);
					Cell.CooldownSec = Combat->ProgramCooldownRemaining(ProgramId);
					Cell.CooldownFrac = Combat->ProgramCooldownFraction(ProgramId);
				}
				Model.HotbarLabels[S - 1] = Mod ? Mod->Label : Cell.Name;
			}
			else
			{
				Model.HotbarLabels[S - 1] = Cell.bWeapon ? FAshfallHotbarModel::WeaponSlot(S).ToUpper() : FString();
			}
			Cell.bSelected = Cell.bWeapon && Combat && Combat->IsArmed() && Combat->ActiveSlot() == (S == 1 ? TEXT("primary") : TEXT("secondary"));
			if (Spec)
			{
				Model.HotbarLabels[S - 1] = Spec->Name;
			}
		}
		for (int32 A = 0; A < 10; ++A)
		{
			for (int32 B = 0; B < 10; ++B)
			{
				if (A != B && !Model.Slots[A].Icon.IsEmpty() && Model.Slots[A].Icon == Model.Slots[B].Icon && Model.Slots[A].Name != Model.Slots[B].Name)
				{
					Model.Slots[A].bNamed = true;
				}
			}
		}
	}

	// The drawn weapon (CombatHud.UpdateWeapon).
	Model.bArmed = false;
	Model.bUsesAmmo = false;
	Model.AmmoCount = -1;
	Model.AmmoLabel.Reset();
	if (Combat && Combat->IsArmed() && CharacterModel && Core.Crafting())
	{
		const FAshfallWeaponStats St = Combat->Stats();
		const float WeaponNano = Combat->GetWeaponNano();
		const float WeaponMax = FMath::Max(1.f, St.NanoMax);
		const float LatticeNano = Combat->GetLatticeNano();
		const float LatticeMax = FMath::Max(1.f, Combat->GetLatticeNanoMax());
		Model.bArmed = true;
		Model.ShotsPer = FMath::Max(1, FMath::FloorToInt(St.NanoMax / FMath::Max(0.01f, St.NanoPerShot)));
		Model.Shots = FMath::Clamp(FMath::FloorToInt(WeaponNano / FMath::Max(0.01f, St.NanoPerShot)), 0, 999);
		Model.Charge = WeaponNano / WeaponMax;
		Model.WeaponNanoNow = WeaponNano;
		Model.WeaponNanoMax = St.NanoMax;
		Model.Nano = FMath::Clamp(LatticeNano / LatticeMax, 0.f, 1.f);
		Model.NanoNow = LatticeNano;
		Model.NanoMax = LatticeMax;
		Model.bAuto = Combat->Automatic();
		Model.bUsesAmmo = Combat->ActiveWeaponUsesAmmo();
		if (Model.bUsesAmmo)
		{
			Model.AmmoCount = Combat->ActiveAmmoCount();
			Model.AmmoLabel = FAshfallBermsBallistics::DisplayName(Combat->ActiveAmmo()).ToUpper();
		}
		const FName Item = CharacterModel->Equipped(Combat->ActiveSlot());
		const FAshfallItemSpec* Spec = Core.Shop().Spec(Item);
		const FAshfallCraftWeapon* W = Core.Crafting()->FindWeapon(Item);
		const FAshfallWeaponLoadout* L = W ? Core.Crafting()->GetLoadout(W->Id) : &Core.Crafting()->Loadout();
		Model.WeaponName = (L ? L->WeaponName() : (Spec ? Spec->Name : FString())).ToUpper();
		Model.WeaponIcon = Spec ? (Spec->Icon == TEXT("rifle-icon") ? FString(TEXT("rifle-slot-icon")) : Spec->Icon) : FString(TEXT("pistol-icon"));
		Model.Condition.Reset();
		Model.ConditionLevel = 0;
		if (L && L->HasCondition())
		{
			const float Cf = L->Durability() / FMath::Max(1.f, L->MaxDurability());
			Model.Condition = L->Jammed() ? FString(TEXT("JAMMED")) : FString::Printf(TEXT("COND %d%%"), FMath::RoundToInt(Cf * 100.f));
			Model.ConditionLevel = L->Jammed() || Cf < 0.15f ? 2 : (Cf < 0.4f ? 1 : 0);
		}
	}
	else if (Combat)
	{
		const float LatticeMax = FMath::Max(1.f, Combat->GetLatticeNanoMax());
		Model.Nano = FMath::Clamp(Combat->GetLatticeNano() / LatticeMax, 0.f, 1.f);
		Model.NanoNow = Combat->GetLatticeNano();
		Model.NanoMax = LatticeMax;
		Model.WeaponNanoNow = Combat->GetWeaponNano();
		Model.WeaponNanoMax = Combat->GetWeaponNanoMax();
	}
	Model.bSelfTargeted = Combat && Combat->IsSelfTargeted();
	Model.bCrouching = Ch && Ch->IsCrouching();
	Model.bInfirmaryClinicActive = Core.IsInfirmaryClinicActive();
	Model.bRemoteControlling = Combat && Combat->IsRemoteControllingDroid();
	if (Model.bRemoteControlling)
	{
		if (const AAshfallDroid* RD = Combat->GetRemoteDroid())
		{
			Model.RemoteDroidName = RD->GetDisplayName().ToUpper();
			Model.RemoteHackRemaining = RD->HackRemainingSeconds();
			Model.RemoteHackFrac = RD->HackFraction();
		}
	}
	else
	{
		Model.RemoteDroidName.Reset();
		Model.RemoteHackRemaining = 0.f;
		Model.RemoteHackFrac = 0.f;
	}
	Model.bReconDroneActive = Combat && Combat->IsPilotingReconDrone();
	if (Model.bReconDroneActive)
	{
		if (const AAshfallReconDrone* Drone = Combat->GetReconDrone())
		{
			Model.DroneAltitudeM = Drone->GetAltitudeM();
			Model.DroneSignalFrac = Drone->GetSignalFraction();
			Model.DroneTaggedCount = Drone->GetTaggedThisFlight();
		}
	}
	else
	{
		Model.DroneAltitudeM = 0.f;
		Model.DroneSignalFrac = 1.f;
		Model.DroneTaggedCount = 0;
	}
	Model.bBreachChargeArmed = BoundPip.IsValid() && BoundPip->IsChargeArmed();
	Model.BreachFuseRemaining = Model.bBreachChargeArmed ? BoundPip->ChargeFuseSeconds() : 0.f;
	Model.ShieldRemaining = Combat ? Combat->ShieldRemaining() : 0.f;
	Model.ShieldDuration = FAshfallCombatVerbs::ShieldDuration;
	Model.HotRemaining = Combat ? Combat->HotRemaining() : 0.f;
	Model.HotDuration = FAshfallCombatVerbs::HotDuration;
	Model.OverchargeRemaining = Combat ? Combat->OverchargeRemaining() : 0.f;
	Model.OverchargeDuration = FAshfallCombatVerbs::OverchargeDuration;
	Model.OverclockRemaining = Combat ? Combat->OverclockRemaining() : 0.f;
	Model.bCastingNano = Combat && Combat->IsCastingNano();
	if (Model.bCastingNano)
	{
		Model.CastingProgramId = Combat->CastingProgramId();
		FString UnusedIcon;
		AshfallHud::ProgramVisual(Model.CastingProgramId, UnusedIcon, Model.CastingProgramLabel);
		Model.NanoCastProgress = Combat->NanoCastProgress();
		Model.NanoCastRemaining = Combat->NanoCastRemaining();
	}
	else
	{
		Model.CastingProgramId.Reset();
		Model.CastingProgramLabel.Reset();
		Model.NanoCastProgress = 0.f;
		Model.NanoCastRemaining = 0.f;
	}

	// Driven vehicle telemetry (Yard Mule / Road Hauler).
	if (const AAshfallVehicle* Driven = AAshfallVehicle::Driven())
	{
		const FAshfallVehicleModel& VModel = Driven->Model();
		const FAshfallVehicleWorld VWorld = Driven->WorldFacts();
		Model.bDrivingVehicle = true;
		Model.bVehicleHasFuel = Driven->IsPrimary();
		Model.VehicleName = Driven->DisplayName.ToUpper();
		Model.VehicleSpeedMps = Driven->SpeedMps();
		Model.VehicleMaxSpeedMps = FMath::Max(1.f, VModel.ForwardSpeedLimit());
		Model.VehicleArmourPct = FMath::Clamp(VModel.Condition(), 0.f, 100.f);
		Model.VehicleFuelMetres = Driven->IsPrimary() ? FMath::Max(0.f, VModel.FuelMetres()) : 0.f;
		Model.VehicleFuelCapacity = FMath::Max(1.f, VModel.FuelCapacity());
		Model.VehicleNanoCells = Core.Shop().Quantity(TEXT("nano_cell"));
		Model.bVehicleParked = Driven->Parked();
		Model.bVehicleAutoBrake = VWorld.bAutoBrakeActive;
	}
	else
	{
		Model.bDrivingVehicle = false;
		Model.bVehicleHasFuel = false;
		Model.VehicleName.Reset();
		Model.VehicleSpeedMps = 0.f;
		Model.VehicleArmourPct = 100.f;
		Model.VehicleFuelMetres = 0.f;
		Model.VehicleFuelCapacity = 240.f;
		Model.VehicleNanoCells = 0;
		Model.bVehicleParked = false;
		Model.bVehicleAutoBrake = false;
	}

	// Radio caption.
	FAshfallRadioQueue& Radio = Core.RadioLine();
	if (Radio.Showing())
	{
		Model.RadioText = Radio.Text();
		Model.RadioSpeaker = Radio.Speaker();
	}
	else if (Now < WeatherRadioUntil && !WeatherRadioText.IsEmpty())
	{
		Model.RadioText = WeatherRadioText;
		Model.RadioSpeaker = WeatherRadioSpeaker;
	}
	else
	{
		Model.RadioText.Reset();
		Model.RadioSpeaker.Reset();
	}

	// Communications feed from the session log (Unity UpdateComms): repeats counted, developer lines left out.
	if (Core.GetLogRevision() != LastLogRevision)
	{
		const TArray<FString>& Log = Core.GetLog();
		const int32 Fresh = LastLogRevision < 0 ? 0 : FMath::Clamp(Core.GetLogRevision() - LastLogRevision, 0, Log.Num());
		LastLogRevision = Core.GetLogRevision();
		for (int32 I = Log.Num() - Fresh; I < Log.Num(); ++I)
		{
			const FString& Line = Log[I];
			if (Line.IsEmpty() || R::Developer(Line))
			{
				continue;
			}
			const int32 Found = Comms.IndexOfByPredicate([&Line](const FComms& X) { return X.Text == Line; });
			if (Found != INDEX_NONE)
			{
				FComms Again = Comms[Found];
				Again.Count++;
				Again.At = Now;
				Comms.RemoveAt(Found);
				Comms.Add(Again);
			}
			else
			{
				Comms.Add({ Line, Now, 1 });
			}
		}
		while (Comms.Num() > 8)
		{
			Comms.RemoveAt(0);
		}
	}
	Comms.RemoveAll([Now](const FComms& X) { return Now - X.At > 9.0; });
	Toasts.RemoveAll([Now](const FToast& X) { return Now - X.At > 5.0; });

	// Tracked target: where the mark points (resolved at most once a second) and the place under the compass.
	Model.bHasTarget = false;
	if (Tracked && Ch && !Tracked->TargetKey.IsEmpty())
	{
		if (Tracked->TargetKey != TargetKeyCached || Now >= NextTargetResolve)
		{
			TargetKeyCached = Tracked->TargetKey;
			NextTargetResolve = Now + 1.0;
			bTargetCached = ResolveTarget(Tracked->TargetKey, Tracked->TargetAt, TargetCached);
		}
		if (bTargetCached)
		{
			Model.bHasTarget = true;
			Model.TargetUnreal = TargetCached;
			Model.TargetLabel = !Tracked->TargetLabel.IsEmpty() ? Tracked->TargetLabel.ToUpper() : Tracked->Title.ToUpper();
			const FVector D = TargetCached - Ch->GetFeetLocation();
			Model.TargetDistance = FVector2D(D.X, D.Y).Size() / 100.f;
			Model.TargetBearing = R::Bearing(-D.X, D.Y);
		}
	}
	if (Ch && Now >= NextPlace)
	{
		NextPlace = Now + 0.5;
		const FString Place = PlaceName(Ch->GetFeetLocation());
		if (Place != Model.Place)
		{
			if (!Model.Place.IsEmpty()) WokeAt[GCompassDetail] = Now;
			Model.Place = Place;
		}
	}
	// World mark on screen (or held at the lens edge on the side to turn).
	bTargetOnScreen = false;
	if (Model.bHasTarget && PC)
	{
		FVector2D Screen;
		const bool bProjected = PC->ProjectWorldLocationToScreen(Model.TargetUnreal + FVector(0.0, 0.0, 180.0), Screen, true);
		const FVector2f Local = FVector2f(Screen) / FMath::Max(0.01f, GeoScale);
		const float Delta = R::Delta(Heading, Model.TargetBearing);
		TargetSide = Delta < 0.f ? -1 : 1;
		if (bProjected && FMath::Abs(Delta) < 80.f && Local.X > 120.f && Local.X < Width - 120.f && Local.Y > 80.f && Local.Y < Height - 120.f)
		{
			bTargetOnScreen = true;
			TargetScreen = Local;
		}
		else
		{
			TargetScreen = FVector2f(TargetSide < 0 ? 168.f : Width - 168.f, TargetSide < 0 ? FMath::Max(Height * 0.53f, 640.f) : Height * 0.53f);
		}
	}
	Model.bHasPack = false;
	bPackOnScreen = false;
	FVector PackU = FVector::ZeroVector;
	if (Ch && FAshfallInteractHooks::PackLocationUnity(World, PackU))
	{
		Model.bHasPack = true;
		Model.PackUnreal = FAshfallUnitySpace::PositionToUnreal(PackU);
		const FVector D = Model.PackUnreal - Ch->GetFeetLocation();
		Model.PackDistance = FVector2D(D.X, D.Y).Size() / 100.f;
		Model.PackBearing = R::Bearing(-D.X, D.Y);
		if (PC)
		{
			FVector2D Screen;
			const bool bProjected = PC->ProjectWorldLocationToScreen(Model.PackUnreal + FVector(0.0, 0.0, 75.0), Screen, true);
			const FVector2f Local = FVector2f(Screen) / FMath::Max(0.01f, GeoScale);
			const float Delta = R::Delta(Heading, Model.PackBearing);
			PackSide = Delta < 0.f ? -1 : 1;
			if (bProjected && FMath::Abs(Delta) < 80.f && Local.X > 120.f && Local.X < Width - 120.f && Local.Y > 80.f && Local.Y < Height - 120.f)
			{
				bPackOnScreen = true;
				PackScreen = Local;
			}
			else
			{
				PackScreen = FVector2f(PackSide < 0 ? 168.f : Width - 168.f, PackSide < 0 ? FMath::Max(Height * 0.62f, 725.f) : Height * 0.62f);
			}
		}
	}
}

bool UAshfallHudWidget::ResolveTarget(const FString& Key, const FVector& UnityAt, FVector& OutUnreal) const
{
	return ResolveGuidanceTarget(GetWorld(), Key, UnityAt, OutUnreal);
}

bool UAshfallHudWidget::ResolveGuidanceTarget(const UWorld* World, const FString& Key, const FVector& UnityAt, FVector& OutUnreal)
{
	if (Key.IsEmpty())
	{
		return false;
	}
	if (Key == TEXT("firing_line"))
	{
		OutUnreal = FAshfallUnitySpace::PositionToUnreal(UnityAt);
		return true;
	}
	if (Key == TEXT("ossa"))
	{
		return ResolveGuidanceTarget(World, TEXT("npc:npc_ossa"), UnityAt, OutUnreal);
	}
	if (Key == TEXT("scavenger_camp"))
	{
		if (World)
		{
			for (TActorIterator<AAshfallSalvageNode> It(World); It; ++It)
			{
				if (It->LootTableId == TEXT("loot_scavenger_camp"))
				{
					OutUnreal = It->GetActorLocation();
					return true;
				}
			}
		}
		const FVector DefaultCampUnity(-160.0, -1.16, 35.0);
		for (const TSharedPtr<FJsonValue>& V : FAshfallCombatData::Get().WorldArray(TEXT("salvageNodes")))
		{
			const TSharedPtr<FJsonObject> O = V.IsValid() ? V->AsObject() : nullptr;
			const TSharedPtr<FJsonObject> Fields = FAshfallCombatData::Obj(O, TEXT("fields"));
			if (FAshfallCombatData::Str(Fields, TEXT("lootTableId")) == TEXT("loot_scavenger_camp"))
			{
				OutUnreal = FAshfallUnitySpace::PositionToUnreal(FAshfallCombatData::Vec3(O, TEXT("position"), DefaultCampUnity));
				return true;
			}
		}
		OutUnreal = FAshfallUnitySpace::PositionToUnreal(DefaultCampUnity);
		return true;
	}
	if (Key == TEXT("job_terminal"))
	{
		if (World)
		{
			if (TActorIterator<AAshfallJobTerminal> It(World); It)
			{
				OutUnreal = It->GetActorLocation() + FVector(0.f, 0.f, 110.f);
				return true;
			}
		}
		OutUnreal = FAshfallUnitySpace::PositionToUnreal(FVector(8.0, 0.25, -13.8));
		return true;
	}
	if (Key.StartsWith(TEXT("job_pickup:")))
	{
		const FString JobId = Key.Mid(11);
		if (World)
		{
			for (TActorIterator<AAshfallJobObjectivePickup> It(World); It; ++It)
			{
				if (It->JobId == JobId)
				{
					OutUnreal = It->GetActorLocation() + FVector(0.f, 0.f, 80.f);
					return true;
				}
			}
			if (const UAshfallSessionSubsystem* S = UAshfallSessionSubsystem::Get(World); S && S->GetCore().IsReady() && S->GetCore().Jobs())
			{
				if (const FAshfallJobDefinition* Def = S->GetCore().Jobs()->Catalog().FindJob(JobId))
				{
					OutUnreal = FAshfallUnitySpace::PositionToUnreal(Def->PickupUnityPos) + FVector(0.f, 0.f, 80.f);
					return true;
				}
			}
		}
		return false;
	}
	if (Key == TEXT("cinder_hounds"))
	{
		OutUnreal = FAshfallUnitySpace::PositionToUnreal(FVector(-153.5, -0.24, -21.83));
		return true;
	}
	if (Key == TEXT("bloom_hounds"))
	{
		OutUnreal = FAshfallUnitySpace::PositionToUnreal(FVector(-326.17, 2.47, -108.33));
		return true;
	}
	if (Key == TEXT("warden_rescue"))
	{
		const FAshfallInteractPose& Pose = FAshfallBermsWorldData::Get().WardenRescue.DistressPost.Pose;
		if (Pose.bValid)
		{
			OutUnreal = Pose.Location();
			return true;
		}
	}
	if (World && Key == TEXT("garage:kess"))
	{
		return ResolveGuidanceTarget(World, TEXT("npc:npc_kess"), UnityAt, OutUnreal);
	}
	if (World && Key == TEXT("garage:growers_drop"))
	{
		return ResolveGuidanceTarget(World, TEXT("cargo:receiver"), UnityAt, OutUnreal);
	}
	if (World && Key == TEXT("garage:bay1"))
	{
		if (AAshfallVehicle* Personal = AAshfallVehicle::FindById(World, TEXT("personal_mule")))
		{
			OutUnreal = Personal->OriginTransform().GetLocation() + FVector(0.f, 0.f, 130.f);
			return true;
		}
		if (TActorIterator<AAshfallGarageBayTerminal> It(World); It)
		{
			OutUnreal = It->GetInteractionLocation();
			return true;
		}
	}
	if (World && Key == TEXT("garage:bench"))
	{
		if (TActorIterator<AAshfallGarageWorkbench> It(World); It)
		{
			OutUnreal = It->GetInteractionLocation();
			return true;
		}
	}
	if (World && (Key.StartsWith(TEXT("cargo:")) || Key == TEXT("mule:motor_post") || Key == TEXT("journey:departure_board")))
	{
		for (TActorIterator<AAshfallVehicleDirector> It(World); It; ++It)
		{
			const AAshfallVehicleDirector* Dir = *It;
			const FAshfallCargoMission* Mission = Dir ? Dir->Mission() : nullptr;
			if (Key == TEXT("cargo:loading"))
			{
				for (const AAshfallVehiclePost* Post : Dir->Posts)
				{
					if (Post && Post->Kind == EAshfallPostKind::Loading) { OutUnreal = Post->GetActorLocation() + FVector(0.f, 0.f, 90.f); return true; }
				}
				if (Dir->Mule) { OutUnreal = Dir->Mule->OriginTransform().GetLocation() + FVector(0.f, 0.f, 120.f); return true; }
			}
			else if (Key == TEXT("cargo:vehicle") && Dir->Mule)
			{
				OutUnreal = Dir->Mule->OriginTransform().GetLocation() + FVector(0.f, 0.f, 140.f);
				return true;
			}
			else if (Key.StartsWith(TEXT("cargo:source:")))
			{
				const int32 Idx = FCString::Atoi(*Key.RightChop(13));
				if (Dir->Crates.IsValidIndex(Idx) && Dir->Crates[Idx])
				{
					OutUnreal = Dir->Crates[Idx]->GetActorLocation() + FVector(0.f, 0.f, 75.f);
					return true;
				}
			}
			else if (Key == TEXT("cargo:receiver"))
			{
				const bool bNeedDrop = Mission && Mission->DeliveredCount() < 3
					&& (Mission->CarryingCrate() || (Mission->World.VehicleAtReceiver && Mission->World.VehicleAtReceiver()));
				if (bNeedDrop && Dir->ReceiverSlots.Num() > 0)
				{
					for (int32 I = 0; I < Dir->ReceiverSlots.Num(); ++I)
					{
						if (!Mission->Progress().Delivered(I))
						{
							OutUnreal = Dir->ReceiverSlots[I].GetLocation() + FVector(0.f, 0.f, 95.f);
							return true;
						}
					}
				}
				for (const AAshfallVehiclePost* Post : Dir->Posts)
				{
					if (Post && Post->Kind == EAshfallPostKind::Receiver) { OutUnreal = Post->GetActorLocation() + FVector(0.f, 0.f, 140.f); return true; }
				}
				if (!Dir->ReceiverBay.IsNearlyZero()) { OutUnreal = Dir->ReceiverBay + FVector(0.f, 0.f, 140.f); return true; }
			}
			else
			{
				const EAshfallPostKind Want = Key == TEXT("cargo:dispatch") ? EAshfallPostKind::Dispatch
					: (Key == TEXT("mule:motor_post") ? EAshfallPostKind::MuleMotor : EAshfallPostKind::DepartureBoard);
				for (const AAshfallVehiclePost* Post : Dir->Posts)
				{
					if (Post && Post->Kind == Want) { OutUnreal = Post->GetActorLocation() + FVector(0.f, 0.f, 140.f); return true; }
				}
			}
		}
	}
	if (World && Key == TEXT("pip:field_seat"))
	{
		if (TActorIterator<AAshfallPip> It(World); It)
		{
			OutUnreal = It->GetActorLocation() + FVector(0.f, 0.f, 90.f);
			return true;
		}
	}
	if (!World)
	{
		return false;
	}
	if (Key.StartsWith(TEXT("npc:")))
	{
		const FString Id = Key.Mid(4);
		for (TActorIterator<AAshfallNpc> It(World); It; ++It)
		{
			if (It->NpcId.ToString() == Id)
			{
				OutUnreal = It->GetActorLocation();
				return true;
			}
		}
		for (TActorIterator<AAshfallPerson> It(World); It; ++It)
		{
			if (It->PersonId == Id || It->PersonId.EndsWith(Id.RightChop(Id.Find(TEXT("_")) + 1)))
			{
				OutUnreal = It->GetActorLocation();
				return true;
			}
		}
		return false;
	}
	if (Key == TEXT("dealer"))
	{
		for (TActorIterator<AAshfallNpc> It(World); It; ++It)
		{
			if (It->NpcId == FName(TEXT("npc_brann")))
			{
				OutUnreal = It->GetActorLocation();
				return true;
			}
		}
		if (const AAshfallLandmark* L = AAshfallLandmark::Find(World, FName(TEXT("salvage_shop"))))
		{
			OutUnreal = L->GetActorLocation();
			return true;
		}
		return false;
	}
	if (Key == TEXT("fabricator"))
	{
		for (TActorIterator<AAshfallAssemblyBench> It(World); It; ++It)
		{
			if (It->InstancePath == TEXT("Steady Hands bench"))
			{
				OutUnreal = It->GetActorLocation();
				return true;
			}
		}
		if (const AAshfallLandmark* L = AAshfallLandmark::Find(World, FName(TEXT("salvage_shop"))))
		{
			OutUnreal = L->GetActorLocation();
			return true;
		}
		return false;
	}
	// Guidance keys the journal writes, then any landmark id (Unity FieldOrders.guidanceTargets are scene points; the
	// port has the QA landmarks at the same places for the city ones).
	FString Landmark = Key;
	if (Key == TEXT("hill")) Landmark = TEXT("hill_tree");
	else if (Key == TEXT("lattice")) Landmark = TEXT("lattice_jack");
	else if (Key == TEXT("depot") || Key == TEXT("foreman")) Landmark = TEXT("depot_yard");
	else if (Key == TEXT("armour_bench") || Key == TEXT("armoury_bench")) Landmark = TEXT("armoury");
	else if (Key == TEXT("fabrication_bench")) Landmark = TEXT("salvage_shop");
	else if (Key == TEXT("caravan")) Landmark = TEXT("berms_caravan");
	else if (Key == TEXT("relay_knoll")) Landmark = TEXT("berms_relay_knoll");
	else if (Key == TEXT("scrapyard")) Landmark = TEXT("berms_scrapyard");
	else if (Key == TEXT("fans_camp")) Landmark = TEXT("nextlevel_ironclad_camp");
	else if (Key == TEXT("reaper_den")) Landmark = TEXT("nextlevel_reaper_den");
	else if (Key == TEXT("post_relay")) Landmark = TEXT("nextlevel_post_relay");
	else if (Key == TEXT("aquifer_derrick")) Landmark = TEXT("berms_derrick");
	else if (Key == TEXT("tube_pylon")) Landmark = TEXT("berms_tube_pylon");
	else if (Key == TEXT("cinderline")) Landmark = TEXT("bz_cinderline_post");
	else if (Key == TEXT("bloomworks")) Landmark = TEXT("bz_bloomworks_post");
	if (const AAshfallLandmark* L = AAshfallLandmark::Find(World, FName(*Landmark)))
	{
		OutUnreal = L->GetActorLocation();
		return true;
	}
	if (Key == TEXT("scrapyard")) { OutUnreal = FAshfallUnitySpace::PositionToUnreal(FVector(-275.6, 2.0, -98.57)); return true; }
	if (Key == TEXT("fans_camp")) { OutUnreal = FAshfallUnitySpace::PositionToUnreal(FVector(-492.0, 5.1, -108.0)); return true; }
	if (Key == TEXT("reaper_den")) { OutUnreal = FAshfallUnitySpace::PositionToUnreal(FVector(-242.0, 0.13, 142.0)); return true; }
	if (Key == TEXT("post_relay")) { OutUnreal = FAshfallUnitySpace::PositionToUnreal(FVector(-432.0, 4.14, 22.0)); return true; }
	if (Key == TEXT("aquifer_derrick")) { OutUnreal = FAshfallUnitySpace::PositionToUnreal(FVector(-302.0, 1.84, 140.0)); return true; }
	if (Key == TEXT("tube_pylon")) { OutUnreal = FAshfallUnitySpace::PositionToUnreal(FVector(-424.0, 3.19, -96.0)); return true; }
	if (Key == TEXT("cinderline")) { OutUnreal = FAshfallUnitySpace::PositionToUnreal(FVector(-119.8, 0.0, 6.9)); return true; }
	if (Key == TEXT("bloomworks")) { OutUnreal = FAshfallUnitySpace::PositionToUnreal(FVector(-313.0, 0.0, -74.3)); return true; }
	return false;
}

FString UAshfallHudWidget::PlaceName(const FVector& FeetUnreal) const
{
	// Unity UpdatePlace: the nearest place the map shows within reach, else the region. The world map's places are not
	// ported; the city's named landmarks stand in for them (port/NOTES-anchor.md).
	struct FPlace { const TCHAR* Landmark; const TCHAR* Name; float Reach; };
	static const FPlace Places[] = {
		{ TEXT("west_gate"), TEXT("East Gate"), 22.f }, { TEXT("basic_general"), TEXT("Basic General"), 14.f }, { TEXT("hill_tree"), TEXT("Hill Tree"), 18.f },
		{ TEXT("vanguard_hall"), TEXT("Vanguard Hall"), 20.f }, { TEXT("salvage_shop"), TEXT("Salvage"), 12.f }, { TEXT("field_supply"), TEXT("Field Supply"), 12.f },
		{ TEXT("lattice_jack"), TEXT("Lattice Jack"), 14.f }, { TEXT("home_door"), TEXT("Container Homes"), 12.f }, { TEXT("armoury"), TEXT("Repairs"), 12.f },
		{ TEXT("residential_court"), TEXT("South Court"), 22.f }, { TEXT("repaircourt_square"), TEXT("Repair Court"), 22.f },
		{ TEXT("cistern_square"), TEXT("Cistern Lane"), 20.f }, { TEXT("seed_court"), TEXT("Seed Court"), 20.f }, { TEXT("karaveen_spine"), TEXT("Karaveen"), 40.f },
		{ TEXT("berms_waystation"), TEXT("Warden Waystation"), 30.f }, { TEXT("checkpoint_firingline"), TEXT("Warden Range"), 30.f } };
	const UWorld* World = GetWorld();
	float Best = TNumericLimits<float>::Max();
	FString Name;
	for (const FPlace& P : Places)
	{
		if (const AAshfallLandmark* L = AAshfallLandmark::Find(World, FName(P.Landmark)))
		{
			const FVector D = L->GetActorLocation() - FeetUnreal;
			const float M = FVector2D(D.X, D.Y).Size() / 100.f;
			if (M < P.Reach && M < Best)
			{
				Best = M;
				Name = P.Name;
			}
		}
	}
	if (Name.IsEmpty())
	{
		Name = -FeetUnreal.X / 100.f < -58.3f ? TEXT("Outer Berms") : TEXT("The Ward");
	}
	return Name.ToUpper();
}

void UAshfallHudWidget::ShowToast(const FString& Head, const FString& Line, const FLinearColor& Colour)
{
	FToast T;
	T.Heading = Head;
	T.Line = Line;
	T.Colour = Colour;
	T.At = FSlateApplication::IsInitialized() ? FSlateApplication::Get().GetCurrentTime() : 0.0;
	Toasts.Add(T);
	while (Toasts.Num() > 4)
	{
		Toasts.RemoveAt(0);
	}
}

void UAshfallHudWidget::PaintWeapon(AshfallDraw::FCtx& C, FVector2f S) const
{
	const float A = Alpha[GWeapon];
	if (A <= 0.001f || !Model.bArmed)
	{
		return;
	}
	AshfallDraw::FCtx Ctx(C.Out, C.Layer, C.Geo, C.Opacity * A);
	// Ocular.uss .oc-weapon: right 64, bottom 156, 440 x 92 (Larger Text 480 x 104, bottom 170).
	const float W = LargerText() ? 480.f : 440.f, H = LargerText() ? 104.f : 92.f;
	const FVector2f P(S.X - 64.f - W, S.Y - (LargerText() ? 170.f : 156.f) - H);
	AshfallDraw::CutFrame(Ctx, P, FVector2f(W, H), FVector4f(12.f, 0.f, 12.f, 0.f), BgPanel(), WithAlpha(CyanDim(), 0.7f), 1.f); Ctx.Layer += 1;
	AshfallDraw::Brackets(Ctx, P, FVector2f(W, H), 10.f, 1.f, Cyan());
	const FBox2f Art(P + FVector2f(26.f, (H - 68.f) * 0.5f), P + FVector2f(26.f + 156.f, (H + 68.f) * 0.5f));
	if (UTexture2D* Tex = UAshfallAnchorApp::ItemPicture(Model.WeaponIcon))
	{
		const FBox2f Fit = AshfallAnchorRules::FitRect(Art, 1.f);
		AshfallDraw::Texture(Ctx, Tex, Fit.Min, Fit.GetSize(), FLinearColor::White);
	}
	else
	{
		AshfallDraw::Icon(Ctx, TEXT("secondary"), Art.Min + FVector2f(40.f, 6.f), FVector2f(56.f, 56.f), Cyan());
	}
	const float X = Art.Max.X + 14.f;
	const FSlateFontInfo Cap = Font(T::Caption);
	AshfallDraw::Text(Ctx, Model.WeaponName, Font(T::Label), FVector2f(X, P.Y + 10.f), WhiteDim());
	const FSlateFontInfo ShotsFont = FontPx(EFace::NumSemiBold, LargerText() ? 34.f / 1.25f : 27.f);
	const FString Shots = FString::FromInt(Model.Shots);
	const FVector2f SS = AshfallDraw::Measure(Shots, ShotsFont);
	AshfallDraw::Text(Ctx, Shots, ShotsFont, FVector2f(X, P.Y + 24.f), Model.Shots == 0 ? Red() : CyanBright());
	AshfallDraw::Text(Ctx, FString::Printf(TEXT("/ %d SHOTS"), Model.ShotsPer), Cap, FVector2f(X + SS.X + 6.f, P.Y + 24.f + SS.Y - 16.f), Grey());
	// Segment meter for the charge.
	const int32 Segs = 20;
	const float SegW = (200.f - (Segs - 1) * 2.f) / Segs;
	for (int32 I = 0; I < Segs; ++I)
	{
		const bool bOn = (I + 0.5f) / Segs <= Model.Charge;
		AshfallDraw::Rect(Ctx, FVector2f(X + I * (SegW + 2.f), P.Y + 60.f), FVector2f(SegW, 6.f), bOn ? (Model.Charge < 0.2f ? Amber() : Cyan()) : WithAlpha(CyanFaint(), 0.7f));
	}
	AshfallDraw::Text(Ctx, Model.bAuto ? TEXT("AUTO") : TEXT("SEMI"), Cap, FVector2f(X, P.Y + 70.f), White());
	if (Model.bUsesAmmo && Model.AmmoCount >= 0)
	{
		const FString AmmoStr = FString::Printf(TEXT("%s · %d"), Model.AmmoLabel.IsEmpty() ? TEXT("AMMO") : *Model.AmmoLabel, Model.AmmoCount);
		AshfallDraw::Text(Ctx, AmmoStr, Cap, FVector2f(X + 46.f, P.Y + 70.f), Model.AmmoCount > 0 ? CyanBright() : AmberText());
	}
	if (!Model.Condition.IsEmpty())
	{
		const FVector2f CS = AshfallDraw::Measure(Model.Condition, Cap);
		AshfallDraw::Text(Ctx, Model.Condition, Cap, FVector2f(X + 210.f - CS.X, P.Y + 70.f), Model.ConditionLevel == 2 ? Red() : (Model.ConditionLevel == 1 ? AmberText() : WhiteDim()));
	}
}

void UAshfallHudWidget::PaintVehicle(AshfallDraw::FCtx& C, FVector2f S) const
{
	const float A = Alpha[GVehicle];
	if (A <= 0.001f || !Model.bDrivingVehicle)
	{
		return;
	}
	AshfallDraw::FCtx Ctx(C.Out, C.Layer, C.Geo, C.Opacity * A);
	const bool bLarge = LargerText();
	const float W = bLarge ? 400.f : 360.f;
	const float H = Model.bVehicleHasFuel ? (bLarge ? 156.f : 140.f) : (bLarge ? 124.f : 110.f);
	const float Bottom = Model.bArmed ? (bLarge ? 286.f : 260.f) : (bLarge ? 170.f : 156.f);
	const FVector2f P(S.X - 64.f - W, S.Y - Bottom - H);

	const float FuelFrac = Model.bVehicleHasFuel ? FMath::Clamp(Model.VehicleFuelMetres / FMath::Max(1.f, Model.VehicleFuelCapacity), 0.f, 1.f) : 1.f;
	const bool bFuelCrit = Model.bVehicleHasFuel && (Model.VehicleFuelMetres <= 0.1f || FuelFrac < 0.10f);
	const bool bFuelLow = Model.bVehicleHasFuel && !bFuelCrit && (Model.VehicleFuelMetres < 25.f || FuelFrac < 0.25f);
	const bool bArmourCrit = Model.VehicleArmourPct <= 15.f;
	const bool bArmourWarn = !bArmourCrit && Model.VehicleArmourPct <= 35.f;

	const FLinearColor FrameBorder = (bFuelCrit || bArmourCrit)
		? Red()
		: ((bFuelLow || bArmourWarn || Model.bVehicleAutoBrake) ? Amber() : WithAlpha(CyanDim(), 0.78f));
	const FLinearColor BracketCol = (bFuelCrit || bArmourCrit)
		? Red()
		: ((bFuelLow || bArmourWarn) ? AmberText() : Cyan());

	AshfallDraw::CutFrame(Ctx, P, FVector2f(W, H), FVector4f(12.f, 0.f, 12.f, 0.f), BgPanel(), FrameBorder, 1.f);
	Ctx.Layer += 1;
	AshfallDraw::Brackets(Ctx, P, FVector2f(W, H), 10.f, 1.f, BracketCol);

	const FSlateFontInfo Lab = Font(T::Label);
	const FSlateFontInfo Cap = Font(T::Caption);
	const FSlateFontInfo Data = Font(T::Data);
	const FSlateFontInfo SpeedFont = FontPx(EFace::NumSemiBold, bLarge ? 27.f : 23.f);

	// Header row: vehicle name + live status badge.
	AshfallDraw::Text(Ctx, Model.VehicleName, Lab, P + FVector2f(14.f, 9.f), CyanBright());
	FString StatusStr = TEXT("DRIVE");
	FLinearColor StatusCol = Mint();
	if (Model.bVehicleAutoBrake)
	{
		StatusStr = TEXT("AEB");
		StatusCol = Red();
	}
	else if (Model.bVehicleHasFuel && Model.VehicleFuelMetres < 25.f)
	{
		StatusStr = TEXT("LOW CHARGE · H");
		StatusCol = AmberText();
	}
	else if (Model.bVehicleParked)
	{
		StatusStr = TEXT("PARKED");
		StatusCol = WhiteDim();
	}
	const FVector2f StatusSz = AshfallDraw::Measure(StatusStr, Cap);
	AshfallDraw::Text(Ctx, StatusStr, Cap, FVector2f(P.X + W - 14.f - StatusSz.X, P.Y + 11.f), StatusCol);
	AshfallDraw::Rect(Ctx, P + FVector2f(14.f, bLarge ? 32.f : 28.f), FVector2f(W - 28.f, 1.f), WithAlpha(CyanDim(), 0.55f));

	// Speed row: numeric km/h readout + 20-segment bar scaled against top speed.
	const float SpeedY = P.Y + (bLarge ? 38.f : 34.f);
	const FString SpeedVal = FString::FromInt(FMath::RoundToInt(Model.VehicleSpeedMps * 3.6f));
	const FVector2f SpeedValSz = AshfallDraw::Measure(SpeedVal, SpeedFont);
	const FVector2f SpeedCapSz = AshfallDraw::Measure(TEXT("SPEED"), Cap);
	const FVector2f UnitSz = AshfallDraw::Measure(TEXT("KM/H"), Cap);
	AshfallDraw::Text(Ctx, TEXT("SPEED"), Cap, FVector2f(P.X + 14.f, SpeedY + (SpeedValSz.Y - SpeedCapSz.Y) * 0.5f), WhiteDim());
	const float NumX = P.X + (bLarge ? 68.f : 60.f);
	AshfallDraw::Text(Ctx, SpeedVal, SpeedFont, FVector2f(NumX, SpeedY), White());
	AshfallDraw::Text(Ctx, TEXT("KM/H"), Cap, FVector2f(NumX + SpeedValSz.X + 5.f, SpeedY + SpeedValSz.Y - UnitSz.Y - 3.f), Grey());

	const float SegBarX = P.X + (bLarge ? 168.f : 152.f);
	const float SegBarW = (P.X + W - 14.f) - SegBarX;
	const float SpeedFrac = FMath::Clamp(Model.VehicleSpeedMps / FMath::Max(1.f, Model.VehicleMaxSpeedMps), 0.f, 1.f);
	const bool bOverLimit = Model.VehicleSpeedMps > Model.VehicleMaxSpeedMps * 1.02f;
	const int32 Segs = 20;
	const float SegGap = 2.f;
	const float SegW = (SegBarW - (Segs - 1) * SegGap) / Segs;
	const float SegY = SpeedY + (SpeedValSz.Y - 7.f) * 0.5f;
	for (int32 I = 0; I < Segs; ++I)
	{
		const bool bLit = (I + 0.5f) / Segs <= SpeedFrac;
		const FLinearColor SegCol = bLit
			? (bOverLimit ? Amber() : (I >= 16 ? CyanBright() : Cyan()))
			: WithAlpha(CyanFaint(), 0.65f);
		AshfallDraw::Rect(Ctx, FVector2f(SegBarX + I * (SegW + SegGap), SegY), FVector2f(SegW, 7.f), SegCol);
	}

	// Armour + Fuel rows with aligned gauge tracks.
	const FString ArmourStr = FString::Printf(TEXT("%d%%"), FMath::RoundToInt(Model.VehicleArmourPct));
	const FVector2f ArmourSz = AshfallDraw::Measure(ArmourStr, Data);
	FString FuelStr;
	FVector2f FuelSz = FVector2f::ZeroVector;
	if (Model.bVehicleHasFuel)
	{
		FuelStr = FString::Printf(TEXT("%.0f / %.0f m · %d %s"),
			Model.VehicleFuelMetres, Model.VehicleFuelCapacity, Model.VehicleNanoCells,
			Model.VehicleNanoCells == 1 ? TEXT("CELL") : TEXT("CELLS"));
		FuelSz = AshfallDraw::Measure(FuelStr, Data);
	}
	const float GaugeX = P.X + (bLarge ? 106.f : 96.f);
	const float MaxReadoutW = FMath::Max(ArmourSz.X, FuelSz.X);
	const float GaugeW = FMath::Max(68.f, (P.X + W - 14.f) - GaugeX - MaxReadoutW - 10.f);
	const float GaugeH = bLarge ? 7.f : 6.f;
	const float IconSize = bLarge ? 16.f : 14.f;
	const float RowH = bLarge ? 34.f : 30.f;

	auto DrawGaugeRow = [&](float RowY, const TCHAR* IconName, const TCHAR* LabelText, float Frac, const FString& Readout, const FVector2f& ReadoutSz, const FLinearColor& FillCol, const FLinearColor& TextCol)
	{
		AshfallDraw::Icon(Ctx, IconName, FVector2f(P.X + 14.f, RowY + (RowH - IconSize) * 0.5f), FVector2f(IconSize, IconSize), FillCol, true);
		const FVector2f LblSz = AshfallDraw::Measure(LabelText, Cap);
		AshfallDraw::Text(Ctx, LabelText, Cap, FVector2f(P.X + 34.f, RowY + (RowH - LblSz.Y) * 0.5f), WhiteDim());
		const FVector2f TrackPos(GaugeX, RowY + (RowH - GaugeH) * 0.5f);
		AshfallDraw::Rect(Ctx, TrackPos - FVector2f(1.f, 1.f), FVector2f(GaugeW + 2.f, GaugeH + 2.f), WithAlpha(Halo(), 0.6f));
		AshfallDraw::Rect(Ctx, TrackPos, FVector2f(GaugeW, GaugeH), WithAlpha(CyanFaint(), AshfallTokens::Alpha::Track * 2.f));
		AshfallDraw::Rect(Ctx, TrackPos, FVector2f(GaugeW * FMath::Clamp(Frac, 0.f, 1.f), GaugeH), FillCol);
		AshfallDraw::Text(Ctx, Readout, Data, FVector2f(P.X + W - 14.f - ReadoutSz.X, RowY + (RowH - ReadoutSz.Y) * 0.5f), TextCol);
	};

	const float ArmourY = P.Y + (bLarge ? 78.f : 70.f);
	const FLinearColor ArmourCol = bArmourCrit ? Red() : (bArmourWarn ? Amber() : CyanBright());
	const FLinearColor ArmourTxtCol = bArmourCrit ? Red() : (bArmourWarn ? AmberText() : White());
	DrawGaugeRow(ArmourY, TEXT("shield"), TEXT("ARMOUR"), Model.VehicleArmourPct / 100.f, ArmourStr, ArmourSz, ArmourCol, ArmourTxtCol);

	if (Model.bVehicleHasFuel)
	{
		const float FuelY = ArmourY + RowH;
		const FLinearColor FuelCol = bFuelCrit ? Red() : (bFuelLow ? Amber() : FLinearColor(FColor(0x64, 0xF1, 0xF0)));
		const FLinearColor FuelTxtCol = bFuelCrit ? Red() : (bFuelLow ? AmberText() : White());
		DrawGaugeRow(FuelY, TEXT("cell"), TEXT("FUEL"), FuelFrac, FuelStr, FuelSz, FuelCol, FuelTxtCol);
	}
}

void UAshfallHudWidget::PaintComms(AshfallDraw::FCtx& C, FVector2f S) const
{
	if (Layout != EAshfallHudLayout::Play && Layout != EAshfallHudLayout::Window)
	{
		return;
	}
	const double Now = FSlateApplication::Get().GetCurrentTime();
	const FSlateFontInfo Body = Font(T::Body);
	const FSlateFontInfo Cap = Font(T::Caption);
	const bool bReduced = ReducedMotion();
	// Communications feed: right 60, top 96, 460 wide, right-aligned; held back while the radio or the notice says it.
	TArray<int32> Shown;
	for (int32 I = 0; I < Comms.Num() && Shown.Num() < 4; ++I)
	{
		const FString& Text = Comms[I].Text;
		if (AshfallAnchorRules::Repeats(Text, Model.RadioText) || (NoticeAlpha > 0.05f && AshfallAnchorRules::Repeats(Text, NoticeShown)))
		{
			continue;
		}
		Shown.Add(I);
	}
	float Y = 96.f;
	const float Right = S.X - 60.f;
	if (Shown.Num() > 0)
	{
		const FVector2f HS = AshfallDraw::Measure(TEXT("COMMS"), Cap);
		AshfallDraw::Texture(C, AshfallDraw::Falloff(AshfallDraw::EFalloff::SoftBacking), FVector2f(Right - 460.f - 20.f, Y - 8.f), FVector2f(480.f + 30.f, 22.f * (Shown.Num() + 1) + 16.f),
			WithAlpha(Halo(), FMath::Lerp(0.40f, 0.80f, SunVisibility)), AshfallDraw::SoftBackingMargin());
		AshfallDraw::Text(C, TEXT("COMMS"), Cap, FVector2f(Right - HS.X, Y), Cyan());
		Y += HS.Y + 4.f;
		for (int32 I : Shown)
		{
			const FComms& L = Comms[I];
			const float Left = 9.f - float(Now - L.At);
			const float A = bReduced ? 1.f : FMath::Clamp(Left / 1.5f, 0.f, 1.f);
			FString Text = AshfallAnchorRules::Counted(L.Text, L.Count);
			while (Text.Len() > 8 && AshfallDraw::Measure(Text, Body).X > 460.f) { Text = Text.LeftChop(2); }
			const FVector2f TS = AshfallDraw::Measure(Text, Body);
			AshfallDraw::Text(C, Text, Body, FVector2f(Right - TS.X, Y), WithAlpha(White(), A));
			Y += TS.Y + 3.f;
		}
	}
	// Toasts under the feed (right 60, top 196 or under the feed).
	Y = FMath::Max(196.f, Y + 10.f);
	FString LastHeading;
	for (const FToast& Toast : Toasts)
	{
		const float Age = float(Now - Toast.At);
		const float A = bReduced ? 1.f : FMath::Clamp((5.f - Age) / 0.8f, 0.f, 1.f) * FMath::Clamp(Age / 0.15f, 0.f, 1.f);
		if (Toast.Heading != LastHeading)
		{
			const FVector2f HS = AshfallDraw::Measure(Toast.Heading, Cap);
			AshfallDraw::Text(C, Toast.Heading, Cap, FVector2f(Right - HS.X, Y), WithAlpha(Cyan(), A));
			Y += HS.Y + 2.f;
			LastHeading = Toast.Heading;
		}
		const FVector2f TS = AshfallDraw::Measure(Toast.Line, Body);
		AshfallDraw::Text(C, Toast.Line, Body, FVector2f(Right - TS.X, Y), WithAlpha(Toast.Colour, A));
		Y += TS.Y + 2.f;
	}
}

void UAshfallHudWidget::PaintRadio(AshfallDraw::FCtx& C, FVector2f S) const
{
	if (RadioAlpha <= 0.001f || (Model.RadioSpeaker.IsEmpty() && Model.RadioText.IsEmpty()))
	{
		return;
	}
	AshfallDraw::FCtx Ctx(C.Out, C.Layer, C.Geo, C.Opacity * RadioAlpha);
	// #radio: centred, top 108, 720 wide: radio icon and speaker (amber caption), then the line (body, wrapped).
	const FSlateFontInfo Cap = Font(T::Caption);
	const FString Speaker = Model.RadioSpeaker.ToUpper();
	const FVector2f SS = AshfallDraw::Measure(Speaker, Cap);
	const float X = S.X * 0.5f - (SS.X + 22.f) * 0.5f;
	AshfallDraw::Texture(Ctx, AshfallDraw::Falloff(AshfallDraw::EFalloff::Bark), FVector2f(S.X * 0.5f - 460.f, 108.f - 30.f), FVector2f(920.f, 110.f),
		WithAlpha(Halo(), FMath::Lerp(0.46f / 0.72f, 1.f, SunVisibility)));
	AshfallDraw::Icon(Ctx, TEXT("radio"), FVector2f(X, 108.f), FVector2f(16.f, 16.f), AmberText(), true);
	AshfallDraw::Text(Ctx, Speaker, Cap, FVector2f(X + 22.f, 109.f), AmberText());
}

void UAshfallHudWidget::PaintWorldMark(AshfallDraw::FCtx& C, FVector2f S) const
{
	if (Layout != EAshfallHudLayout::Play && Layout != EAshfallHudLayout::Window)
	{
		return;
	}
	const FSlateFontInfo Cap = Font(T::Caption);
	const FSlateFontInfo Data = Font(T::Data);
	if (Model.bHasTarget)
	{
		// Ocular.uss .oc-world-mark: the label (amber), the diamond (26), the distance (white); off screen it waits at the
		// lens edge on the side to turn with a chevron (Unity R17: "SCAVENGER'S CAMP  ◀◆  206 m" at the left edge).
		const FVector2f P = TargetScreen;
		const FVector2f LS = AshfallDraw::Measure(Model.TargetLabel, Cap);
		AshfallDraw::Text(C, Model.TargetLabel, Cap, FVector2f(P.X - LS.X * 0.5f, P.Y - 34.f), AmberText());
		AshfallDraw::Diamond(C, P, 18.f, WithAlpha(Halo(), 0.7f), true);
		AshfallDraw::Diamond(C, P, 14.f, AmberText(), false, 2.f, true);
		AshfallDraw::Diamond(C, P, 5.f, AmberText(), true);
		if (!bTargetOnScreen)
		{
			const float Dir = TargetSide < 0 ? -1.f : 1.f;
			const FVector2f Tip = P + FVector2f(Dir * 20.f, 0.f);
			AshfallDraw::FillPoly(C, { Tip, Tip + FVector2f(-Dir * 8.f, -6.f), Tip + FVector2f(-Dir * 8.f, 6.f) }, AmberText());
		}
		const FString Dist = AshfallAnchorRules::Distance(Model.TargetDistance);
		const FVector2f DS = AshfallDraw::Measure(Dist, Data);
		AshfallDraw::Text(C, Dist, Data, FVector2f(P.X - DS.X * 0.5f, P.Y + 14.f), White());
	}
	if (Model.bHasPack)
	{
		const FVector2f P = PackScreen;
		const FVector2f LS = AshfallDraw::Measure(TEXT("PACK"), Cap);
		AshfallDraw::Text(C, TEXT("PACK"), Cap, FVector2f(P.X - LS.X * 0.5f, P.Y - 30.f), CyanBright());
		AshfallDraw::Diamond(C, P, 14.f, WithAlpha(Halo(), 0.7f), true);
		AshfallDraw::Diamond(C, P, 10.f, CyanBright(), false, 1.8f, true);
		AshfallDraw::Diamond(C, P, 4.f, CyanBright(), true);
		if (!bPackOnScreen)
		{
			const float Dir = PackSide < 0 ? -1.f : 1.f;
			const FVector2f Tip = P + FVector2f(Dir * 16.f, 0.f);
			AshfallDraw::FillPoly(C, { Tip, Tip + FVector2f(-Dir * 7.f, -5.f), Tip + FVector2f(-Dir * 7.f, 5.f) }, CyanBright());
		}
		const FString Dist = AshfallAnchorRules::Distance(Model.PackDistance);
		const FVector2f DS = AshfallDraw::Measure(Dist, Data);
		AshfallDraw::Text(C, Dist, Data, FVector2f(P.X - DS.X * 0.5f, P.Y + 12.f), White());
	}
}

void UAshfallHudWidget::PaintCombatFeedback(AshfallDraw::FCtx& C, FVector2f S) const
{
	if (Layout != EAshfallHudLayout::Play && Layout != EAshfallHudLayout::Window)
	{
		return;
	}
	if (Layout == EAshfallHudLayout::Play && (bReticleArmed || bFirstPersonView))
	{
		const FVector2f Center = S * 0.5f;
		const FLinearColor ShadowCol = WithAlpha(Halo(), 0.55f);
		if (bReticleArmed)
		{
			const FLinearColor RetCol = bReticleHostile
				? FLinearColor(0.98f, 0.42f, 0.24f, 0.94f)
				: (bReticleAiming ? WithAlpha(CyanBright(), 0.94f) : WithAlpha(White(), 0.88f));
			const float Gap = FMath::Clamp(ReticleSpread, 4.f, 34.f);
			const float TickLen = FMath::Lerp(7.5f, 6.f, ReticleAimBlend);
			const FVector2f Dirs[4] = { {1.f, 0.f}, {-1.f, 0.f}, {0.f, 1.f}, {0.f, -1.f} };
			for (const FVector2f& D : Dirs)
			{
				AshfallDraw::Line(C, Center + D * Gap, Center + D * (Gap + TickLen), ShadowCol, 3.0f, true);
				AshfallDraw::Line(C, Center + D * Gap, Center + D * (Gap + TickLen), RetCol, 1.6f, true);
			}
			AshfallDraw::Rect(C, Center - FVector2f(1.8f, 1.8f), FVector2f(3.6f, 3.6f), ShadowCol);
			AshfallDraw::Rect(C, Center - FVector2f(1.0f, 1.0f), FVector2f(2.0f, 2.0f), RetCol);
		}
		else
		{
			const FLinearColor DotCol = bReticleInteract ? WithAlpha(CyanBright(), 0.92f) : WithAlpha(White(), 0.72f);
			const float R = bReticleInteract ? 2.6f : 2.0f;
			AshfallDraw::Rect(C, Center - FVector2f(R + 1.f, R + 1.f), FVector2f((R + 1.f) * 2.f, (R + 1.f) * 2.f), ShadowCol);
			AshfallDraw::Rect(C, Center - FVector2f(R, R), FVector2f(R * 2.f, R * 2.f), DotCol);
		}
	}
	if (Layout == EAshfallHudLayout::Play && HitMarkerTimer > 0.001f && FAshfallSettings::Get().bHitMarkers)
	{
		const float A = FMath::Clamp(HitMarkerTimer / FMath::Max(0.01f, HitMarkerDuration), 0.f, 1.f);
		const float Gap = 6.f;
		const float Len = bHitMarkerKill ? 13.f : (bHitMarkerCrit ? 11.f : 8.f);
		const float Thick = bHitMarkerKill ? 2.5f : 2.f;
		const FLinearColor BaseCol = bHitMarkerKill ? FLinearColor(0.98f, 0.32f, 0.24f, 1.f) : (bHitMarkerCrit ? AmberText() : White());
		const FLinearColor Col = WithAlpha(BaseCol, A);
		const FVector2f Center = S * 0.5f;
		for (int32 Sx : { -1, 1 })
		{
			for (int32 Sy : { -1, 1 })
			{
				const FVector2f D(static_cast<float>(Sx), static_cast<float>(Sy));
				AshfallDraw::Line(C, Center + D * Gap, Center + D * (Gap + Len), Col, Thick, true);
			}
		}
	}
	if (Layout == EAshfallHudLayout::Play)
	{
		const FSlateFontInfo Cap = FontPx(EFace::CapsSemiBold, 10.f, 0.5f);
		for (const FOverheadEnemyBar& Bar : OverheadBars)
		{
			const bool bTargeted = Bar.bIsPrimary || Bar.bIsSecondary;
			const float W = bTargeted ? 112.f : 84.f;
			const float H = bTargeted ? 8.f : 6.f;
			const float DistAlpha = (bTargeted || Bar.bTagged || Bar.bHacked) ? 0.95f : FMath::Clamp(1.f - (Bar.DistanceM - 28.f) / 18.f, 0.45f, 1.f);
			const FLinearColor ConCol = Bar.bHacked ? Mint() : AshfallHud::ConColour(Bar.Con);
			const FVector2f TopLeft(Bar.ScreenPos.X - W * 0.5f, Bar.ScreenPos.Y - H * 0.5f);
			AshfallDraw::FCtx EC(C.Out, C.Layer, C.Geo, C.Opacity * DistAlpha);

			// Dark halo/backing + border + con-colored health fill
			AshfallDraw::Rect(EC, TopLeft - FVector2f(2.f, 2.f), FVector2f(W + 4.f, H + 4.f), WithAlpha(Halo(), 0.78f));
			AshfallDraw::Rect(EC, TopLeft, FVector2f(W, H), WithAlpha(BgPanel(), 0.92f));
			AshfallDraw::Rect(EC, TopLeft + FVector2f(1.f, 1.f), FVector2f(FMath::Max(0.f, (W - 2.f) * Bar.HealthFrac), H - 2.f), ConCol);
			AshfallDraw::Lines(EC, { TopLeft, TopLeft + FVector2f(W, 0.f), TopLeft + FVector2f(W, H), TopLeft + FVector2f(0.f, H), TopLeft },
				WithAlpha(bTargeted ? (Bar.bIsSecondary && !Bar.bIsPrimary ? CyanBright() : AmberText()) : ConCol, bTargeted ? 0.95f : 0.75f), bTargeted ? 1.4f : 1.f);

			if (Bar.bIsPrimary)
			{
				AshfallDraw::Brackets(EC, TopLeft - FVector2f(4.f, 4.f), FVector2f(W + 8.f, H + 8.f), 5.f, 1.5f, AmberText());
			}
			if (Bar.bIsSecondary)
			{
				AshfallDraw::Diamond(EC, FVector2f(TopLeft.X - 8.f, TopLeft.Y + H * 0.5f), 5.5f, CyanBright(), true);
			}

			// Level / name / tag above the bar
			FString Head = (bTargeted || Bar.bTagged || Bar.bHacked || Bar.DistanceM < 26.f)
				? FString::Printf(TEXT("LV %d · %s"), Bar.Level, *Bar.Name)
				: FString::Printf(TEXT("LV %d"), Bar.Level);
			if (Bar.bHacked) Head = TEXT("[ALLY] ") + Head;
			else if (Bar.bIsPrimary && Bar.bIsSecondary) Head = TEXT("[PRI·NANO] ") + Head;
			else if (Bar.bIsPrimary) Head = TEXT("[PRI] ") + Head;
			else if (Bar.bIsSecondary) Head = TEXT("[NANO] ") + Head;
			else if (Bar.bTagged) Head = TEXT("[TAG] ") + Head;
			const FVector2f HS = AshfallDraw::Measure(Head, Cap);
			const float HeadY = TopLeft.Y - HS.Y - 3.f;
			AshfallDraw::Text(EC, Head, Cap, FVector2f(Bar.ScreenPos.X - HS.X * 0.5f, HeadY), ConCol);

			if (!Bar.bHostile && Bar.Awareness > 0.05f)
			{
				const float AwarePct = FMath::Clamp(Bar.Awareness, 0.f, 1.f);
				const FLinearColor AwareCol = FMath::Lerp(AmberText(), Red(), AwarePct);
				const float AW = FMath::Max(W, 88.f);
				const float AH = 4.f;
				const FVector2f AwarePos(Bar.ScreenPos.X - AW * 0.5f, HeadY - AH - 4.f);
				AshfallDraw::Rect(EC, AwarePos - FVector2f(1.f, 1.f), FVector2f(AW + 2.f, AH + 2.f), WithAlpha(BgPanel(), 0.88f));
				AshfallDraw::Rect(EC, AwarePos, FVector2f(AW * AwarePct, AH), AwareCol);
				const FString AwareTxt = FString::Printf(TEXT("DETECTING %d%%"), FMath::RoundToInt(AwarePct * 100.f));
				const FVector2f ATS = AshfallDraw::Measure(AwareTxt, Cap);
				AshfallDraw::Text(EC, AwareTxt, Cap, FVector2f(Bar.ScreenPos.X - ATS.X * 0.5f, AwarePos.Y - ATS.Y - 2.f), AwareCol);
			}

			// Snare timer bar matching the health bar directly underneath, plus compact status readout
			float BelowY = TopLeft.Y + H + 3.f;
			if (Bar.bSnared)
			{
				const float SH = bTargeted ? 6.f : 5.f;
				const FVector2f SnareTopLeft(TopLeft.X, TopLeft.Y + H + 4.f);
				AshfallDraw::Rect(EC, SnareTopLeft - FVector2f(2.f, 2.f), FVector2f(W + 4.f, SH + 4.f), WithAlpha(Halo(), 0.78f));
				AshfallDraw::Rect(EC, SnareTopLeft, FVector2f(W, SH), WithAlpha(BgPanel(), 0.92f));
				AshfallDraw::Rect(EC, SnareTopLeft + FVector2f(1.f, 1.f), FVector2f(FMath::Max(0.f, (W - 2.f) * Bar.SnareFrac), SH - 2.f), Mint());
				AshfallDraw::Lines(EC, { SnareTopLeft, SnareTopLeft + FVector2f(W, 0.f), SnareTopLeft + FVector2f(W, SH), SnareTopLeft + FVector2f(0.f, SH), SnareTopLeft },
					WithAlpha(Mint(), 0.90f), 1.f);
				BelowY = SnareTopLeft.Y + SH + 3.f;
			}
			if (Bar.bStunned || Bar.bSnared)
			{
				TArray<FString> States;
				if (Bar.bStunned) States.Add(FString::Printf(TEXT("STUN %.1fs"), Bar.StunLeft));
				if (Bar.bSnared) States.Add(FString::Printf(TEXT("SNARE %.1fs"), Bar.SnareLeft));
				const FString StatusText = FString::Join(States, TEXT(" · "));
				const FVector2f SS = AshfallDraw::Measure(StatusText, Cap);
				AshfallDraw::Text(EC, StatusText, Cap, FVector2f(Bar.ScreenPos.X - SS.X * 0.5f, BelowY), Bar.bStunned ? CyanBright() : Mint());
			}
		}
		auto DrawTacticalBanner = [&](const FString& Title, const FString& Controls, float FillFrac, const FLinearColor& Accent)
		{
			const float BW = 540.f, BH = 48.f;
			const FVector2f BPos(S.X * 0.5f - BW * 0.5f, 108.f);
			AshfallDraw::FCtx TC(C.Out, C.Layer + 2, C.Geo, C.Opacity);
			AshfallDraw::CutFrame(TC, BPos, FVector2f(BW, BH), FVector4f(8.f, 0.f, 8.f, 0.f), WithAlpha(BgPanel(), 0.88f), Accent, 1.3f);
			TC.Layer += 1;
			const FSlateFontInfo TF = FontPx(EFace::CapsSemiBold, 11.f, 0.5f, false);
			const FSlateFontInfo CF = FontPx(EFace::CapsMedium, 9.5f, 0.3f, false);
			const FVector2f TS = AshfallDraw::Measure(Title, TF);
			const FVector2f CS = AshfallDraw::Measure(Controls, CF);
			AshfallDraw::Text(TC, Title, TF, FVector2f(BPos.X + (BW - TS.X) * 0.5f, BPos.Y + 7.f), Accent);
			AshfallDraw::Text(TC, Controls, CF, FVector2f(BPos.X + (BW - CS.X) * 0.5f, BPos.Y + 25.f), WhiteDim());
			AshfallDraw::Rect(TC, FVector2f(BPos.X + 8.f, BPos.Y + BH - 4.f), FVector2f((BW - 16.f) * FMath::Clamp(FillFrac, 0.f, 1.f), 2.5f), Accent);
		};
		if (Model.bRemoteControlling)
		{
			DrawTacticalBanner(
				FString::Printf(TEXT("OVERRIDE LINK · %s · %.0fs"), *Model.RemoteDroidName, FMath::CeilToFloat(Model.RemoteHackRemaining)),
				TEXT("[WASD] DRIVE  ·  [LMB] ATTACK  ·  [E] OVERLOAD BLAST  ·  [H / ESC] RELEASE"),
				Model.RemoteHackFrac, Mint());
		}
		else if (Model.bReconDroneActive)
		{
			DrawTacticalBanner(
				FString::Printf(TEXT("RECON DRONE · ALT %.0fm · SIG %d%% · TAGGED %d"), Model.DroneAltitudeM, FMath::RoundToInt(Model.DroneSignalFrac * 100.f), Model.DroneTaggedCount),
				TEXT("[WASD / SPACE / CTRL] FLY  ·  [LMB] ACOUSTIC LURE  ·  [B] PIP BOMB  ·  [Y / ESC] RECALL"),
				Model.DroneSignalFrac, CyanBright());
		}
		else if (Model.bBreachChargeArmed)
		{
			DrawTacticalBanner(
				FString::Printf(TEXT("PIP BREACH CHARGE ARMED · DETONATION IN %.1fs"), Model.BreachFuseRemaining),
				TEXT("[B] DETONATE NOW"),
				FMath::Clamp(Model.BreachFuseRemaining / FAshfallTacticalRules::SabotageFuseSeconds, 0.f, 1.f), AmberText());
		}

		if (FloatingNumbers.Num() > 0)
		{
			const APlayerController* HudPC = GetOwningPlayer();
			const APawn* PlayerPawn = HudPC ? HudPC->GetPawn() : nullptr;
			const FSlateFontInfo NormalNumFont = FontPx(EFace::NumSemiBold, 16.f, 0.4f);
			const FSlateFontInfo CritNumFont = FontPx(EFace::NumSemiBold, 20.f, 0.5f);
			for (const FFloatingCombatNumber& Entry : FloatingNumbers)
			{
				const float Progress = FMath::Clamp(Entry.Age / FMath::Max(0.05f, Entry.Lifetime), 0.f, 1.f);
				const float FadeOutAlpha = Progress > 0.62f ? FMath::Clamp(1.f - (Progress - 0.62f) / 0.38f, 0.f, 1.f) : 1.f;
				const float FadeInAlpha = FMath::Clamp(Entry.Age / 0.07f, 0.f, 1.f);
				const float AlphaVal = FadeOutAlpha * FadeInAlpha;
				if (AlphaVal <= 0.01f)
				{
					continue;
				}
				const float FloatUp = Progress * 46.f + Entry.StackYOffset;
				const bool bSelfEntry = Entry.Kind == EAshfallCombatNumberKind::PlayerDamage || Entry.Kind == EAshfallCombatNumberKind::PlayerHeal;
				FVector2f ScreenPos(S.X * 0.5f, S.Y * 0.42f);
				bool bHavePos = false;
				if (HudPC && !(bFirstPersonView && bSelfEntry && Entry.TargetActor.Get() == PlayerPawn))
				{
					FVector2D Projected;
					if (HudPC->ProjectWorldLocationToScreen(Entry.WorldPos, Projected, true))
					{
						const FVector2f LocalPos = FVector2f(Projected) / FMath::Max(0.01f, GeoScale);
						if (LocalPos.X >= 20.f && LocalPos.X <= S.X - 20.f && LocalPos.Y >= 20.f && LocalPos.Y <= S.Y - 20.f)
						{
							ScreenPos = LocalPos;
							bHavePos = true;
						}
					}
				}
				if (!bHavePos && bSelfEntry)
				{
					const float SideX = (Entry.Kind == EAshfallCombatNumberKind::PlayerHeal) ? -86.f : 86.f;
					ScreenPos = FVector2f(S.X * 0.5f + SideX, S.Y * 0.44f);
					bHavePos = true;
				}
				if (!bHavePos)
				{
					continue;
				}

				const bool bCrit = Entry.Kind == EAshfallCombatNumberKind::EnemyCritical;
				const FSlateFontInfo& NumFont = bCrit ? CritNumFont : NormalNumFont;
				FLinearColor Col = White();
				if (bCrit) Col = AmberText();
				else if (Entry.Kind == EAshfallCombatNumberKind::PlayerDamage) Col = Red();
				else if (Entry.Kind == EAshfallCombatNumberKind::PlayerHeal) Col = Mint();

				const FVector2f TS = AshfallDraw::Measure(Entry.Text, NumFont);
				const FVector2f DrawPos(ScreenPos.X + Entry.XJitter - TS.X * 0.5f, ScreenPos.Y - FloatUp - TS.Y * 0.5f);
				AshfallDraw::FCtx NC(C.Out, C.Layer + 3, C.Geo, C.Opacity * AlphaVal);
				AshfallDraw::Text(NC, Entry.Text, NumFont, DrawPos + FVector2f(1.2f, 1.5f), WithAlpha(Halo(), 0.9f));
				AshfallDraw::Text(NC, Entry.Text, NumFont, DrawPos, Col);
			}
		}

		// Top-center Target Frame(s): Primary target (or reticle fallback) and distinct Secondary/Nano target.
		auto DrawTargetCard = [&](const AAshfallDroid* Droid, EAshfallEnemyCon Con, const FVector2f& Pos, float W, float H, float Fade, const TCHAR* RoleTag, const FLinearColor& AccentCol)
		{
			if (!Droid) return;
			const UAshfallHealthComponent* DroidHealth = Droid->GetHealth();
			if (!DroidHealth || !DroidHealth->Alive() || DroidHealth->Max() <= 0.f) return;
			const FLinearColor ConCol = AshfallHud::ConColour(Con);
			AshfallDraw::FCtx BC(C.Out, C.Layer, C.Geo, C.Opacity * Fade);
			AshfallDraw::CutFrame(BC, Pos, FVector2f(W, H), FVector4f(8.f, 0.f, 8.f, 0.f), BgPanel(), WithAlpha(AccentCol, 0.85f), 1.2f); BC.Layer += 1;
			const FSlateFontInfo Cap = Font(T::Caption);
			const FString Name = (Droid->GetDisplayName().IsEmpty() ? Droid->GetDroidId() : Droid->GetDisplayName()).ToUpper();
			const FString Label = RoleTag[0] ? FString::Printf(TEXT("%s · LV %d %s"), RoleTag, FMath::Max(1, Droid->ThreatLevel), *Name)
				: FString::Printf(TEXT("LV %d %s"), FMath::Max(1, Droid->ThreatLevel), *Name);
			const FString HpText = FString::Printf(TEXT("%d / %d"), FMath::CeilToInt(DroidHealth->Current()), FMath::CeilToInt(DroidHealth->Max()));
			AshfallDraw::Text(BC, Label, Cap, Pos + FVector2f(10.f, 5.f), ConCol);
			const FVector2f HS = AshfallDraw::Measure(HpText, Cap);
			AshfallDraw::Text(BC, HpText, Cap, Pos + FVector2f(W - 10.f - HS.X, 5.f), WhiteDim());
			const float Frac = FMath::Clamp(DroidHealth->Current() / DroidHealth->Max(), 0.f, 1.f);
			AshfallDraw::Rect(BC, Pos + FVector2f(10.f, 22.f), FVector2f(W - 20.f, 5.f), WithAlpha(BgCell(), 0.9f));
			AshfallDraw::Rect(BC, Pos + FVector2f(10.f, 22.f), FVector2f((W - 20.f) * Frac, 5.f), ConCol);
			if (Droid->IsSnared())
			{
				const FVector2f SnarePos = Pos + FVector2f(10.f, 30.f);
				const FVector2f SnareSize(W - 20.f, 5.f);
				AshfallDraw::Rect(BC, SnarePos, SnareSize, WithAlpha(BgCell(), 0.9f));
				AshfallDraw::Rect(BC, SnarePos, FVector2f(SnareSize.X * Droid->SnareFraction(), SnareSize.Y), Mint());
				AshfallDraw::Lines(BC, { SnarePos, SnarePos + FVector2f(SnareSize.X, 0.f), SnarePos + SnareSize, SnarePos + FVector2f(0.f, SnareSize.Y), SnarePos },
					WithAlpha(Mint(), 0.75f), 0.9f);
			}
			if (Droid->IsStunned() || Droid->IsSnared())
			{
				TArray<FString> Debuffs;
				if (Droid->IsStunned()) Debuffs.Add(FString::Printf(TEXT("STUNNED %.1fs"), Droid->StunRemaining()));
				if (Droid->IsSnared()) Debuffs.Add(FString::Printf(TEXT("SNARED %.1fs"), Droid->SnareRemaining()));
				AshfallDraw::Text(BC, FString::Join(Debuffs, TEXT(" · ")), Cap, Pos + FVector2f(10.f, H - 14.f), Droid->IsStunned() ? CyanBright() : Mint());
			}
		};

		const AAshfallDroid* Pri = PrimaryDroid.Get();
		const AAshfallDroid* Sec = SecondaryDroid.Get();
		const bool bHasPri = Pri && Pri->IsAliveDroid();
		const bool bHasSec = Sec && Sec->IsAliveDroid();
		const bool bBothDistinct = bHasPri && bHasSec && Pri != Sec;
		const bool bHasSelf = Model.bSelfTargeted;
		auto TargetCardHeight = [](const AAshfallDroid* D) -> float
		{
			if (!D) return 34.f;
			if (D->IsSnared()) return 54.f;
			if (D->IsStunned()) return 46.f;
			return 34.f;
		};
		auto DrawSelfCard = [&](const FVector2f& Pos, float W)
		{
			TArray<FString> Buffs;
			if (Model.ShieldRemaining > 0.05f) Buffs.Add(FString::Printf(TEXT("SHIELD %.0fs"), FMath::CeilToFloat(Model.ShieldRemaining)));
			if (Model.HotRemaining > 0.05f) Buffs.Add(FString::Printf(TEXT("MEND %.0fs"), FMath::CeilToFloat(Model.HotRemaining)));
			if (Model.OverchargeRemaining > 0.05f) Buffs.Add(FString::Printf(TEXT("SURGE %.0fs"), FMath::CeilToFloat(Model.OverchargeRemaining)));
			const float H = Buffs.Num() > 0 ? 48.f : 38.f;
			AshfallDraw::FCtx BC(C.Out, C.Layer, C.Geo, C.Opacity);
			AshfallDraw::CutFrame(BC, Pos, FVector2f(W, H), FVector4f(8.f, 0.f, 8.f, 0.f), BgPanel(), WithAlpha(Mint(), 0.9f), 1.3f);
			BC.Layer += 1;
			const FSlateFontInfo Cap = Font(T::Caption);
			AshfallDraw::Text(BC, TEXT("F1 · SELF"), Cap, Pos + FVector2f(10.f, 5.f), Mint());
			const FString StatText = FString::Printf(TEXT("%d HP · %d NANO"), FMath::CeilToInt(Model.HealthNow), FMath::FloorToInt(Model.NanoNow));
			const FVector2f SS = AshfallDraw::Measure(StatText, Cap);
			AshfallDraw::Text(BC, StatText, Cap, Pos + FVector2f(W - 10.f - SS.X, 5.f), WhiteDim());
			const float BarW = W - 20.f;
			AshfallDraw::Rect(BC, Pos + FVector2f(10.f, 21.f), FVector2f(BarW, 4.f), WithAlpha(BgCell(), 0.9f));
			AshfallDraw::Rect(BC, Pos + FVector2f(10.f, 21.f), FVector2f(BarW * FMath::Clamp(Model.Health, 0.f, 1.f), 4.f), Mint());
			AshfallDraw::Rect(BC, Pos + FVector2f(10.f, 27.f), FVector2f(BarW, 3.f), WithAlpha(BgCell(), 0.9f));
			AshfallDraw::Rect(BC, Pos + FVector2f(10.f, 27.f), FVector2f(BarW * FMath::Clamp(Model.Nano, 0.f, 1.f), 3.f), CyanBright());
			if (Buffs.Num() > 0)
			{
				AshfallDraw::Text(BC, FString::Join(Buffs, TEXT(" · ")), Cap, Pos + FVector2f(10.f, H - 14.f), Mint());
			}
		};
		if (bHasSelf && bBothDistinct)
		{
			const float W = 216.f, H = FMath::Max(TargetCardHeight(Pri), TargetCardHeight(Sec));
			DrawSelfCard(FVector2f(S.X * 0.5f - W * 1.5f - 8.f, 82.f), W);
			DrawTargetCard(Pri, PrimaryDroidCon, FVector2f(S.X * 0.5f - W * 0.5f, 82.f), W, H, 1.f, TEXT("PRI"), AmberText());
			DrawTargetCard(Sec, SecondaryDroidCon, FVector2f(S.X * 0.5f + W * 0.5f + 8.f, 82.f), W, H, 1.f, TEXT("TAB·NANO"), CyanBright());
		}
		else if (bBothDistinct)
		{
			const float W = 236.f, H = FMath::Max(TargetCardHeight(Pri), TargetCardHeight(Sec));
			DrawTargetCard(Pri, PrimaryDroidCon, FVector2f(S.X * 0.5f - W - 8.f, 82.f), W, H, 1.f, TEXT("PRI"), AmberText());
			DrawTargetCard(Sec, SecondaryDroidCon, FVector2f(S.X * 0.5f + 8.f, 82.f), W, H, 1.f, TEXT("TAB·NANO"), CyanBright());
		}
		else if (bHasSelf && (bHasPri || bHasSec))
		{
			const float W = 236.f;
			DrawSelfCard(FVector2f(S.X * 0.5f - W - 8.f, 82.f), W);
			const AAshfallDroid* Target = bHasPri ? Pri : Sec;
			const EAshfallEnemyCon Con = bHasPri ? PrimaryDroidCon : SecondaryDroidCon;
			const float H = TargetCardHeight(Target);
			const TCHAR* Role = bHasPri ? (bHasSec ? TEXT("PRI·NANO") : TEXT("PRI")) : TEXT("TAB·NANO");
			DrawTargetCard(Target, Con, FVector2f(S.X * 0.5f + 8.f, 82.f), W, H, 1.f, Role, bHasPri ? AmberText() : CyanBright());
		}
		else if (bHasSelf)
		{
			DrawSelfCard(FVector2f(S.X * 0.5f - 130.f, 82.f), 260.f);
		}
		else if (bHasPri)
		{
			const float W = 260.f, H = TargetCardHeight(Pri);
			DrawTargetCard(Pri, PrimaryDroidCon, FVector2f(S.X * 0.5f - W * 0.5f, 82.f), W, H, 1.f, bHasSec ? TEXT("PRI·NANO") : TEXT("PRI"), AmberText());
		}
		else if (bHasSec)
		{
			const float W = 260.f, H = TargetCardHeight(Sec);
			DrawTargetCard(Sec, SecondaryDroidCon, FVector2f(S.X * 0.5f - W * 0.5f, 82.f), W, H, 1.f, TEXT("TAB·NANO"), CyanBright());
		}
		else if (TrackedDroid.IsValid() && TrackedDroidTimer > 0.001f)
		{
			const float Fade = FMath::Clamp(TrackedDroidTimer / 0.4f, 0.f, 1.f);
			const float H = TargetCardHeight(TrackedDroid.Get());
			DrawTargetCard(TrackedDroid.Get(), TrackedDroidCon, FVector2f(S.X * 0.5f - 125.f, 82.f), 250.f, H, Fade, TEXT(""), AshfallHud::ConColour(TrackedDroidCon));
		}

		// Nano warmup cast bar centered below crosshair
		if (Model.bCastingNano)
		{
			const float W = 216.f, H = 28.f;
			const FVector2f Pos(S.X * 0.5f - W * 0.5f, S.Y * 0.5f + 56.f);
			const FLinearColor Accent = (Model.CastingProgramId == TEXT("nano_overcharge"))
				? AmberText()
				: ((Model.CastingProgramId == TEXT("emp_pulse") || Model.CastingProgramId == TEXT("nano_aegis")) ? CyanBright() : Mint());
			AshfallDraw::FCtx CC(C.Out, C.Layer + 2, C.Geo, C.Opacity);
			AshfallDraw::CutFrame(CC, Pos, FVector2f(W, H), FVector4f(6.f, 0.f, 6.f, 0.f), BgPanel(), WithAlpha(Accent, 0.90f), 1.2f);
			CC.Layer += 1;
			const FSlateFontInfo CastCap = Font(T::Caption);
			const FString LeftTxt = FString::Printf(TEXT("CAST · %s"), *Model.CastingProgramLabel.ToUpper());
			const FString RightTxt = FString::Printf(TEXT("%.1fs"), Model.NanoCastRemaining);
			AshfallDraw::Text(CC, LeftTxt, CastCap, Pos + FVector2f(10.f, 4.f), Accent);
			const FVector2f RS = AshfallDraw::Measure(RightTxt, CastCap);
			AshfallDraw::Text(CC, RightTxt, CastCap, Pos + FVector2f(W - 10.f - RS.X, 4.f), WhiteDim());
			const float BarW = W - 20.f;
			AshfallDraw::Rect(CC, Pos + FVector2f(10.f, 19.f), FVector2f(BarW, 4.f), WithAlpha(BgCell(), 0.92f));
			AshfallDraw::Rect(CC, Pos + FVector2f(10.f, 19.f), FVector2f(BarW * FMath::Clamp(Model.NanoCastProgress, 0.f, 1.f), 4.f), Accent);
		}
	}
	if (XpToastTimer > 0.001f && !XpToastText.IsEmpty())
	{
		const float Fade = FMath::Clamp(XpToastTimer / 0.5f, 0.f, 1.f);
		const FSlateFontInfo Lab = Font(T::Label);
		const FVector2f TS = AshfallDraw::Measure(XpToastText, Lab);
		const float PW = TS.X + 24.f, PH = 24.f;
		const FVector2f Pos(S.X * 0.5f - PW * 0.5f, S.Y - 128.f);
		AshfallDraw::FCtx TC(C.Out, C.Layer, C.Geo, C.Opacity * Fade);
		AshfallDraw::CutFrame(TC, Pos, FVector2f(PW, PH), FVector4f(6.f, 0.f, 6.f, 0.f), BgPanel(), WithAlpha(AmberDim(), 0.8f), 1.f); TC.Layer += 1;
		AshfallDraw::Text(TC, XpToastText, Lab, Pos + FVector2f(12.f, (PH - TS.Y) * 0.5f), AmberText());
	}
	if (Layout == EAshfallHudLayout::Play)
	{
		const UAshfallBurnSubsystem* Burn = GetWorld() ? GetWorld()->GetSubsystem<UAshfallBurnSubsystem>() : nullptr;
		if (Burn && (Burn->GetHeat() > 1.f || Burn->GetDose() > 1.f || Burn->IsBurning() || Burn->GetBand() > 0))
		{
			const float W = 236.f, H = 54.f;
			const FVector2f Pos(24.f, S.Y - 126.f);
			const int32 HeatPct = FMath::Clamp(FMath::RoundToInt(Burn->GetHeat()), 0, 100);
			const int32 DosePct = FMath::Clamp(FMath::RoundToInt(Burn->GetDose()), 0, 100);
			const FLinearColor Border = (Burn->IsBurning() || Burn->GetHeat() >= 70.f || Burn->GetBand() >= 3)
				? Red() : (Burn->GetHeat() > 1.f ? Amber() : Cyan());
			AshfallDraw::FCtx BC(C.Out, C.Layer, C.Geo, C.Opacity);
			AshfallDraw::CutFrame(BC, Pos, FVector2f(W, H), FVector4f(8.f, 0.f, 8.f, 0.f), BgPanel(), WithAlpha(Border, 0.8f), 1.f);
			BC.Layer += 1;
			const FSlateFontInfo Cap = Font(T::Caption);
			const FString Head = Burn->IsBurning() ? FString(TEXT("BURNING"))
				: (Burn->GetBand() > 0 ? FString::Printf(TEXT("NANITE BAND %d"), Burn->GetBand()) : FString(TEXT("BURN HEAT")));
			const FString Readout = FString::Printf(TEXT("HEAT %d%% · DOSE %d%%"), HeatPct, DosePct);
			AshfallDraw::Text(BC, Head, Cap, Pos + FVector2f(10.f, 6.f), Border);
			const FVector2f RS = AshfallDraw::Measure(Readout, Cap);
			AshfallDraw::Text(BC, Readout, Cap, Pos + FVector2f(W - 10.f - RS.X, 6.f), WhiteDim());
			AshfallDraw::Rect(BC, Pos + FVector2f(10.f, 26.f), FVector2f(W - 20.f, 5.f), WithAlpha(BgCell(), 0.9f));
			AshfallDraw::Rect(BC, Pos + FVector2f(10.f, 26.f), FVector2f((W - 20.f) * FMath::Clamp(Burn->GetHeat() / 100.f, 0.f, 1.f), 5.f),
				Burn->GetHeat() >= 70.f ? Red() : Amber());
			AshfallDraw::Rect(BC, Pos + FVector2f(10.f, 38.f), FVector2f(W - 20.f, 5.f), WithAlpha(BgCell(), 0.9f));
			AshfallDraw::Rect(BC, Pos + FVector2f(10.f, 38.f), FVector2f((W - 20.f) * FMath::Clamp(Burn->GetDose() / 100.f, 0.f, 1.f), 5.f), Cyan());
		}
	}
}

void UAshfallHudWidget::PaintDevice(AshfallDraw::FCtx& C, FVector2f S) const
{
	// Top left: the ASHFALL wordmark, TIR // THE WARD under its right end, the Lattice line (Unity w4 Device frames:
	// wordmark 85-375 x 20-46, the line at y 78).
	AshfallDraw::FCtx Ctx(C.Out, C.Layer, C.Geo, C.Opacity * Alpha[GFrame]);
	AshfallDraw::Wordmark(Ctx, FVector2f(86.f, 20.f), FVector2f(290.f, 26.f), White(), Amber());
	const FSlateFontInfo Cap = Font(T::Caption);
	const FString Sector = TEXT("TIR  //  THE WARD");
	AshfallDraw::Text(Ctx, Sector, Cap, FVector2f(378.f - AshfallDraw::Measure(Sector, Cap).X, 52.f), WhiteDim());
	if (!Model.LatticeLine.IsEmpty())
	{
		AshfallDraw::Icon(Ctx, TEXT("diagnostics"), FVector2f(86.f, 71.f), FVector2f(14.f, 14.f), Cyan(), true);
		AshfallDraw::Text(Ctx, Model.LatticeLine, Cap, FVector2f(106.f, 72.f), WhiteDim());
	}
	// Unified left hero stats box: VITALS (figure tile, VITALITY, NANO) and HYDRATION / NUTRITION / CARRY.
	const float Av = Alpha[GVitals];
	if (Av <= 0.001f)
	{
		return;
	}
	AshfallDraw::FCtx Vc(C.Out, C.Layer, C.Geo, C.Opacity * Av);
	const bool bLarge = LargerText();
	const float NeedRowH = bLarge ? 40.f : 36.f;
	const float BoxH = 120.f + 3.f * NeedRowH + 10.f;
	const FVector2f V(64.f, 386.f), VS(436.f, BoxH);
	AshfallDraw::CutFrame(Vc, V, VS, FVector4f(0.f, 18.f, 0.f, 0.f), WithAlpha(Backing(), 0.55f), WithAlpha(CyanDim(), 0.8f), 1.f); Vc.Layer += 1;
	AshfallDraw::CutFrame(Vc, V + FVector2f(8.f, 8.f), FVector2f(68.f, 94.f), FVector4f(6.f, 0.f, 6.f, 0.f), BgCell(), WithAlpha(Cyan(), 0.7f), 1.f); Vc.Layer += 1;
	AshfallDraw::Icon(Vc, TEXT("vitals-figure"), V + FVector2f(16.f, 25.f), FVector2f(52.f, 52.f), CyanBright(), true);
	AshfallDraw::Text(Vc, TEXT("VITALS"), Cap, V + FVector2f(90.f, 10.f), Cyan());
	const FSlateFontInfo Row = Font(T::Label);
	const FSlateFontInfo Big = FontPx(EFace::NumSemiBold, 20.f);
	const FSlateFontInfo Small = Font(T::Data);
	struct FRow { const TCHAR* Icon; const TCHAR* Name; float Now, Max; };
	const FRow Rows[] = { { TEXT("heart"), TEXT("VITALITY"), Model.HealthNow, Model.HealthMax }, { TEXT("energy"), TEXT("NANO"), Model.NanoNow, Model.NanoMax } };
	for (int32 I = 0; I < 2; ++I)
	{
		const float Y = V.Y + 34.f + I * 30.f;
		AshfallDraw::Icon(Vc, Rows[I].Icon, FVector2f(V.X + 90.f, Y + 2.f), FVector2f(15.f, 15.f), CyanBright(), true);
		AshfallDraw::Text(Vc, Rows[I].Name, Row, FVector2f(V.X + 114.f, Y + 2.f), White());
		const FString N = FString::FromInt(FMath::RoundToInt(Rows[I].Now));
		AshfallDraw::Text(Vc, N, Big, FVector2f(V.X + 204.f, Y - 4.f), White());
		const FString M = FString::Printf(TEXT("/ %d"), FMath::RoundToInt(Rows[I].Max));
		AshfallDraw::Text(Vc, M, Small, FVector2f(V.X + 206.f + AshfallDraw::Measure(N, Big).X + 4.f, Y + 3.f), WhiteDim());
		const float F = Rows[I].Max > 0.f ? FMath::Clamp(Rows[I].Now / Rows[I].Max, 0.f, 1.f) : 0.f;
		for (int32 Sg = 0; Sg < 4; ++Sg)
		{
			const bool bOn = (Sg + 0.5f) / 4.f <= F;
			AshfallDraw::Rect(Vc, FVector2f(V.X + 296.f + Sg * 30.f, Y + 6.f), FVector2f(27.f, 6.f), bOn ? Cyan() : WithAlpha(CyanFaint(), 0.7f));
		}
	}
	AshfallDraw::Rect(Vc, FVector2f(V.X + 12.f, V.Y + 110.f), FVector2f(VS.X - 24.f, 1.f), WithAlpha(CyanDim(), 0.55f));
	const float CarryFrac = Model.CarryMaxKg > 0.f ? Model.CarryKg / Model.CarryMaxKg : 0.f;
	const struct { const TCHAR* Icon; const TCHAR* Name; float F; FString Value; } Needs[] = {
		{ TEXT("water"), TEXT("HYDRATION"), Model.Water, FString::Printf(TEXT("%d%%"), FMath::CeilToInt(Model.Water * 100.f)) },
		{ TEXT("food"), TEXT("NUTRITION"), Model.Food, FString::Printf(TEXT("%d%%"), FMath::CeilToInt(Model.Food * 100.f)) },
		{ TEXT("carry"), TEXT("CARRY"), CarryFrac,
			FString::Printf(TEXT("%s%.1f / %.1f kg"), CarryFrac > 1.f ? TEXT("OVER ") : TEXT(""), Model.CarryKg, Model.CarryMaxKg) } };
	const FSlateFontInfo NeedFont = FontPx(EFace::CapsSemiBold, 14.f, 0.5f);
	const FSlateFontInfo ValFont = FontPx(EFace::NumSemiBold, 14.f);
	for (int32 I = 0; I < 3; ++I)
	{
		const float Y = V.Y + 120.f + I * NeedRowH;
		const bool bWarn = I == 2 ? Needs[I].F >= 0.85f : Needs[I].F <= 0.25f;
		const bool bOver = I == 2 && Needs[I].F > 1.f;
		AshfallDraw::Icon(Vc, Needs[I].Icon, FVector2f(V.X + 16.f, Y), FVector2f(16.f, 16.f), bWarn ? Amber() : CyanBright(), true);
		AshfallDraw::Text(Vc, Needs[I].Name, NeedFont, FVector2f(V.X + 42.f, Y), bOver ? AmberText() : White());
		const FVector2f VSz = AshfallDraw::Measure(Needs[I].Value, ValFont);
		AshfallDraw::Text(Vc, Needs[I].Value, ValFont, FVector2f(V.X + VS.X - 16.f - VSz.X, Y), bWarn ? AmberText() : White());
		const FVector2f M(V.X + 42.f, Y + (bLarge ? 23.f : 21.f));
		AshfallDraw::Rect(Vc, M, FVector2f(VS.X - 58.f, 3.f), WithAlpha(CyanFaint(), 0.8f));
		AshfallDraw::Rect(Vc, M, FVector2f((VS.X - 58.f) * FMath::Clamp(Needs[I].F, 0.f, 1.f), 3.f), bWarn ? Amber() : Cyan());
	}
}

void UAshfallHudWidget::PaintPipRadial(AshfallDraw::FCtx& C, FVector2f Size) const
{
	if (!bPipRadialOpen)
	{
		return;
	}
	const FVector2f Centre = Size * 0.5f;
	const float R = 148.f;
	AshfallDraw::CutFrame(C, Centre - FVector2f(76.f, 22.f), FVector2f(152.f, 44.f), FVector4f(8.f, 0.f, 8.f, 0.f),
		WithAlpha(BgPanel(), 0.92f), PipRadialSector < 0 ? Amber() : Cyan(), LineRegular);
	C.Layer += 1;
	const FSlateFontInfo Lab = FontPx(EFace::CapsSemiBold, 11.f, 0.8f, false);
	const FString Mid = PipRadialSector < 0 ? FString(TEXT("PIP · CANCEL")) : FString(TEXT("PIP ORDER"));
	const FVector2f MS = AshfallDraw::Measure(Mid, Lab);
	AshfallDraw::Text(C, Mid, Lab, Centre - MS * 0.5f, PipRadialSector < 0 ? WhiteDim() : CyanBright());

	const TArray<FString> Names = AAshfallPip::RadialNames();
	const FSlateFontInfo OptFont = FontPx(EFace::TextMedium, 12.f, 0.f, false);
	const float StepDeg = 360.f / float(FMath::Max(1, Names.Num()));
	const float RUse = Names.Num() > 6 ? 172.f : R;
	for (int32 I = 0; I < Names.Num(); ++I)
	{
		// Clockwise from North across all radial entries.
		const float Deg = -90.f + I * StepDeg;
		const float Rad = FMath::DegreesToRadians(Deg);
		const FVector2f P = Centre + FVector2f(FMath::Cos(Rad), FMath::Sin(Rad)) * RUse;
		const bool bSel = PipRadialSector == I;
		const FVector2f BoxS(136.f, 32.f);
		AshfallDraw::CutFrame(C, P - BoxS * 0.5f, BoxS, FVector4f(6.f, 0.f, 6.f, 0.f),
			bSel ? WithAlpha(CyanFaint(), 0.85f) : WithAlpha(BgPanel(), 0.88f),
			bSel ? CyanBright() : CyanDim(), bSel ? LineFocus : LineRegular);
		C.Layer += 1;
		const FString Label = Names[I];
		const FVector2f TS = AshfallDraw::Measure(Label, OptFont);
		AshfallDraw::Text(C, Label, OptFont, P - TS * 0.5f, bSel ? White() : WhiteDim());
	}
	const TArray<TPair<FString, FString>> Hints = { { TEXT("Z"), TEXT("Cancel centre") }, { TEXT("Esc"), TEXT("Release to order") } };
	const float HW = HintsWidth(Hints, 10.f, 11.f, 18.f);
	PaintHints(C, Centre + FVector2f(-HW * 0.5f, RUse + 46.f), Hints, true, 10.f, 11.f, 18.f);
}
