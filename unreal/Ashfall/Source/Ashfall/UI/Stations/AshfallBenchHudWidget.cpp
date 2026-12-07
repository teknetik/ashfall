#include "UI/Stations/AshfallBenchHudWidget.h"

#include "Assembly/AshfallAssemblyBench.h"
#include "Assembly/AshfallAssemblySession.h"
#include "Assembly/AshfallBenchSubsystem.h"
#include "Blueprint/WidgetTree.h"
#include "Components/CanvasPanel.h"
#include "Components/CanvasPanelSlot.h"
#include "Dom/JsonObject.h"
#include "Engine/World.h"
#include "Framework/Application/SlateApplication.h"
#include "Game/AshfallCraftingModel.h"
#include "Game/AshfallSessionSubsystem.h"
#include "UI/AshfallSettings.h"
#include "UI/Stations/AshfallStationWidget.h"

#include UE_INLINE_GENERATED_CPP_BY_NAME(AshfallBenchHudWidget)

using namespace AshfallStyle;
namespace T = AshfallTokens::Type;

void UAshfallBenchHudWidget::NativeOnInitialized()
{
	Super::NativeOnInitialized();
	SetIsFocusable(false);
	SetVisibility(ESlateVisibility::Collapsed);
	UCanvasPanel* Root = WidgetTree->ConstructWidget<UCanvasPanel>(UCanvasPanel::StaticClass(), TEXT("BenchHudRoot"));
	WidgetTree->RootWidget = Root;
	TWeakObjectPtr<UAshfallBenchHudWidget> Weak(this);
	UAshfallPaint* Layer = MakePaint(FVector2D(10.0, 10.0), [Weak](AshfallDraw::FCtx& C, FVector2f S) { if (Weak.IsValid()) { Weak->Paint(C, S); } });
	UCanvasPanelSlot* LayerSlot = Root->AddChildToCanvas(Layer);
	LayerSlot->SetAnchors(FAnchors(0.f, 0.f, 1.f, 1.f));
	LayerSlot->SetOffsets(FMargin(0.f));
	NameForQa(Layer, TEXT("bench-hud"));
}

AAshfallAssemblyBench* UAshfallBenchHudWidget::LiveBench() const
{
	const UWorld* World = GetWorld();
	const UAshfallBenchSubsystem* Benches = World ? World->GetSubsystem<UAshfallBenchSubsystem>() : nullptr;
	return Benches ? Benches->OpenBench() : nullptr;
}

void UAshfallBenchHudWidget::Bind(AAshfallAssemblyBench* Bench)
{
	if (Bound.Get() == Bench)
	{
		return;
	}
	if (Bound.IsValid() && LineHandle.IsValid())
	{
		if (FAshfallAssemblySession* OldSession = Bound->GetSession())
		{
			OldSession->OnLine.Remove(LineHandle);
		}
		LineHandle.Reset();
	}
	Bound = Bench;
	if (FAshfallAssemblySession* Session = Bench ? Bench->GetSession() : nullptr)
	{
		LineHandle = Session->OnLine.AddWeakLambda(this, [this](const FAshfallBenchLine& Line) { ShowCaption(Line.Speaker, Line.Text); });
	}
}

void UAshfallBenchHudWidget::ShowCaption(const FString& Speaker, const FString& Text)
{
	FString Display = Speaker;
	if (Display.StartsWith(TEXT("npc_")))
	{
		if (const UAshfallSessionSubsystem* Session = GetSession(); Session && Session->GetCore().Hooks.NpcName)
		{
			const FString Resolved = Session->GetCore().Hooks.NpcName(Display);
			if (!Resolved.IsEmpty()) Display = Resolved;
		}
		if (Display.StartsWith(TEXT("npc_"))) Display = Display.Mid(4);
	}
	CaptionSpeaker = Display;
	CaptionText = Text;
	CaptionUntil = FSlateApplication::Get().GetCurrentTime() + FMath::Clamp(2.5 + Text.Len() * 0.06, 3.0, 9.0);
}

void UAshfallBenchHudWidget::NativeTick(const FGeometry& MyGeometry, float InDeltaTime)
{
	Super::NativeTick(MyGeometry, InDeltaTime);
	GeoScale = FMath::Max(0.01f, MyGeometry.GetAccumulatedLayoutTransform().GetScale());
	if (StandIn.IsSet())
	{
		Hud = StandIn.GetValue();
		Overlay = FAshfallBenchHudOverlay();
		return;
	}
	AAshfallAssemblyBench* Bench = LiveBench();
	Bind(Bench);
	if (!Bench || !Bench->GetSession())
	{
		Overlay = FAshfallBenchHudOverlay();
		return;
	}
	Hud = AshfallStations::BenchHud(*Bench->GetSession(), Bench->ActionLine());
	Overlay = Bench->GetHudOverlay();
	CueLine = Bench->CueText();
	Gauge = Bench->Gauge();
	if (!Bench->HeldTool().IsEmpty())
	{
		Hud.Tool = Bench->HeldTool();
	}
}

void UAshfallBenchHudWidget::Paint(AshfallDraw::FCtx& C, FVector2f S) const
{
	using AshfallStations::EStepLook;
	auto Plate = [&C](FVector2f P, FVector2f Size, bool bAmber)
	{
		AshfallDraw::CutFrame(C, P, Size, FVector4f(0.f, 8.f, 0.f, 8.f), BgPanel(), bAmber ? AmberDim() : CyanDim(), LineRegular);
		C.Layer += 1;
	};
	const FSlateFontInfo Body = FontPx(EFace::TextMedium, 13.f, 0.f, false);
	const FSlateFontInfo Small = FontPx(EFace::TextRegular, 11.f, 0.f, false);
	const FSlateFontInfo Caps = FontPx(EFace::CapsMedium, 10.f, 1.f, false);

	// World-projected reticles and drop-zone markers for the current bench action.
	const double NowSec = FSlateApplication::IsInitialized() ? FSlateApplication::Get().GetCurrentTime() : 0.0;
	auto ToLocal = [this](const FVector2D& Screen) { return FVector2f(Screen) / FMath::Max(0.01f, GeoScale); };
	auto DrawReticle = [&](FVector2f Center, const FString& Tag, const FLinearColor& Color, float Radius, bool bProminent, bool bPulse)
	{
		const float R = Radius + (bPulse ? float(FMath::Sin(NowSec * 5.0)) * 3.5f : 0.f);
		constexpr int32 Segs = 24;
		TArray<FVector2f> Ring;
		Ring.Reserve(Segs);
		for (int32 i = 0; i < Segs; ++i)
		{
			const float A = (2.f * PI * i) / Segs;
			Ring.Add(Center + FVector2f(FMath::Cos(A) * R, FMath::Sin(A) * R));
		}
		AshfallDraw::Lines(C, Ring, Color, bProminent ? 2.0f : 1.4f, true, true);
		const float Tick = bProminent ? 7.f : 5.f;
		AshfallDraw::Line(C, Center - FVector2f(R + Tick, 0.f), Center - FVector2f(R - 3.f, 0.f), Color, 1.5f, true);
		AshfallDraw::Line(C, Center + FVector2f(R - 3.f, 0.f), Center + FVector2f(R + Tick, 0.f), Color, 1.5f, true);
		AshfallDraw::Line(C, Center - FVector2f(0.f, R + Tick), Center - FVector2f(0.f, R - 3.f), Color, 1.5f, true);
		AshfallDraw::Line(C, Center + FVector2f(0.f, R - 3.f), Center + FVector2f(0.f, R + Tick), Color, 1.5f, true);
		if (!Tag.IsEmpty())
		{
			const FVector2f TS = AshfallDraw::Measure(Tag, Caps);
			const FVector2f BoxSize(TS.X + 16.f, 20.f);
			const float TagY = Center.Y - R - 28.f > 18.f ? Center.Y - R - 28.f : Center.Y + R + 10.f;
			const FVector2f BoxPos(FMath::Clamp(Center.X - BoxSize.X * 0.5f, 12.f, S.X - BoxSize.X - 12.f), TagY);
			AshfallDraw::CutFrame(C, BoxPos, BoxSize, FVector4f(0.f, 5.f, 0.f, 5.f), BgPanel(), WithAlpha(Color, 0.7f), 1.f);
			C.Layer += 1;
			AshfallDraw::Text(C, Tag, Caps, BoxPos + FVector2f(8.f, 4.f), Color);
		}
	};
	if (Overlay.bCarrying && Overlay.Source.bValid && Overlay.Target.bValid)
	{
		const FVector2f SrcP = ToLocal(Overlay.Source.Screen);
		const FVector2f DstP = ToLocal(Overlay.Target.Screen);
		AshfallDraw::Line(C, SrcP, DstP, WithAlpha(AmberText(), 0.7f), 1.5f, true);
		DrawReticle(DstP, Overlay.Target.Label, AmberText(), 24.f, true, true);
		C.Layer += 1;
	}
	else
	{
		if (Overlay.Target.bValid)
		{
			DrawReticle(ToLocal(Overlay.Target.Screen), Overlay.Target.Label, WithAlpha(Cyan(), 0.65f), 20.f, false, Overlay.Target.bPulse);
			C.Layer += 1;
		}
		if (Overlay.Source.bValid)
		{
			const FLinearColor Col = Overlay.Source.bPulse ? AmberText() : CyanBright();
			DrawReticle(ToLocal(Overlay.Source.Screen), Overlay.Source.Label, Col, 22.f, true, Overlay.Source.bPulse);
			C.Layer += 1;
		}
	}
	if (Overlay.Focus.bValid)
	{
		AshfallDraw::Diamond(C, ToLocal(Overlay.Focus.Screen), 12.f, White(), false, 1.8f, true);
		C.Layer += 1;
	}

	// Stage line.
	if (!Hud.Stage.IsEmpty())
	{
		AshfallDraw::Text(C, Hud.Title, Caps, FVector2f(30.f, 24.f), Cyan());
		AshfallDraw::Text(C, Hud.Stage, Small, FVector2f(30.f, 40.f), WhiteDim());
	}
	// Action line: the next thing to do.
	const FString Prompt = !Hud.Waiting.IsEmpty() ? Hud.Waiting : Hud.Prompt;
	if (!Prompt.IsEmpty())
	{
		const FVector2f P(28.f, 66.f), Size(552.f, 56.f);
		Plate(P, Size, !Hud.Waiting.IsEmpty());
		C.Layer += 1;
		AshfallDraw::Rect(C, P + FVector2f(0.f, 8.f), FVector2f(LineFocus, Size.Y - 16.f), Hud.Waiting.IsEmpty() ? Cyan() : Amber());
		AshfallDraw::Icon(C, Hud.Waiting.IsEmpty() ? TEXT("mouse-left") : TEXT("clock"), P + FVector2f(16.f, 10.f), FVector2f(16.f, 16.f), White());
		AshfallDraw::Text(C, Prompt.Left(70), Body, P + FVector2f(42.f, 9.f), White());
		if (!Hud.Tool.IsEmpty())
		{
			AshfallDraw::Text(C, TEXT("Tool: ") + Hud.Tool.Replace(TEXT("_"), TEXT(" ")), Small, P + FVector2f(42.f, 32.f), Cyan());
		}
	}
	// Steps of this stage.
	float Y = 136.f;
	for (const AshfallStations::FBenchStep& Step : Hud.Steps)
	{
		const bool bActive = Step.Look == EStepLook::Active;
		FString Icon = TEXT("checkbox-empty");
		FLinearColor Tone = WhiteDim();
		switch (Step.Look)
		{
		case EStepLook::Done: Icon = TEXT("checkbox-done"); Tone = Mint(); break;
		case EStepLook::Active: Icon = TEXT("forward"); Tone = CyanBright(); break;
		case EStepLook::Recovery: Icon = TEXT("warning"); Tone = AmberText(); break;
		case EStepLook::Locked: Icon = TEXT("lock"); Tone = Grey(); break;
		default: break;
		}
		AshfallDraw::Texture(C, AshfallDraw::FalloffMatched(AshfallDraw::EFalloff::SoftBacking, 0.55f), FVector2f(16.f, Y - 3.f), FVector2f(420.f, 26.f), WithAlpha(Halo(), 1.f), AshfallDraw::SoftBackingMargin());
		AshfallDraw::Icon(C, Icon, FVector2f(30.f, Y + 2.f), FVector2f(14.f, 14.f), Tone, true);
		const FString Label = Step.Total > 1 ? FString::Printf(TEXT("%s  %d/%d"), *Step.Label, Step.Done, Step.Total) : Step.Label;
		AshfallDraw::Text(C, Label.Left(52), bActive ? Body : Small, FVector2f(52.f, Y), bActive ? White() : Tone);
		if (Step.Faults > 0)
		{
			const FString F = FString::Printf(TEXT("%d fault%s"), Step.Faults, Step.Faults == 1 ? TEXT("") : TEXT("s"));
			AshfallDraw::Text(C, F, Small, FVector2f(380.f, Y + 1.f), AmberText());
		}
		Y += 24.f;
		if (Y > 430.f) { break; }
	}
	// Brann's caption (tutor).
	if (!CaptionText.IsEmpty() && FSlateApplication::Get().GetCurrentTime() < CaptionUntil)
	{
		const FSlateFontInfo Speaker = FontPx(EFace::CapsSemiBold, 11.f, 1.f, false);
		const FVector2f TS = AshfallDraw::Measure(CaptionText, Body);
		const float W = FMath::Clamp(TS.X + 60.f, 300.f, 760.f);
		const FVector2f P((S.X - W) * 0.5f, 68.f);
		Plate(P, FVector2f(W, 60.f), false);
		C.Layer += 1;
		const FString Who = CaptionSpeaker.ToUpper();
		const FVector2f WS = AshfallDraw::Measure(Who, Speaker);
		AshfallDraw::Text(C, Who, Speaker, FVector2f(P.X + (W - WS.X) * 0.5f, P.Y + 8.f), AmberText());
		AshfallDraw::Text(C, CaptionText, Body, FVector2f(P.X + (W - FMath::Min(TS.X, W - 30.f)) * 0.5f, P.Y + 28.f), White());
	}
	// Grade and faults (top right, under Field Notes' place).
	if (!Hud.Grade.IsEmpty())
	{
		const FVector2f P(S.X - 300.f, 164.f), Size(272.f, 56.f);
		Plate(P, Size, Hud.Faults > 0);
		C.Layer += 1;
		AshfallDraw::Text(C, TEXT("GRADE"), Caps, P + FVector2f(16.f, 10.f), Cyan());
		AshfallDraw::Text(C, Hud.Grade, FontPx(EFace::CapsSemiBold, 14.f, 0.8f, false), P + FVector2f(16.f, 26.f), Hud.Grade == TEXT("ROUGH") ? AmberText() : (Hud.Grade == TEXT("FINE") ? Mint() : White()));
		AshfallDraw::Text(C, TEXT("FAULTS"), Caps, P + FVector2f(150.f, 10.f), Cyan());
		AshfallDraw::Text(C, FString::FromInt(Hud.Faults), AshfallFonts::Make(EFace::NumSemiBold, Larger(14.f)), P + FVector2f(150.f, 26.f), Hud.Faults > 0 ? AmberText() : White());
	}
	if (FAshfallSettings::Get().bBenchGuidance)
	{
		const FVector2f P(S.X - 300.f, 232.f), Size(272.f, 146.f);
		Plate(P, Size, false);
		C.Layer += 1;
		AshfallDraw::Text(C, TEXT("AT THE BENCH"), Caps, P + FVector2f(16.f, 10.f), Cyan());
		const TPair<const TCHAR*, const TCHAR*> Rows[] = {
			{ TEXT("LMB"), TEXT("Take tool, place or work") },
			{ TEXT("RMB drag"), TEXT("Look around bench") },
			{ TEXT("Wheel / Q E"), TEXT("Rotate carried part") },
			{ TEXT("R"), TEXT("Flip part or swap bit") },
			{ TEXT("V / G / H"), TEXT("Turn vise · Reset · Hint") },
		};
		for (int32 I = 0; I < UE_ARRAY_COUNT(Rows); ++I)
		{
			const float RY = P.Y + 30.f + I * 21.f;
			AshfallDraw::Text(C, Rows[I].Key, Small, FVector2f(P.X + 16.f, RY), CyanBright());
			AshfallDraw::Text(C, Rows[I].Value, Small, FVector2f(P.X + 104.f, RY), WhiteDim());
		}
	}
	// Verb card: MOUSE / KEYS for the next action.
	if (!Hud.Verb.IsEmpty())
	{
		const FVector2f P(S.X - 520.f, S.Y * 0.47f), Size(460.f, 110.f);
		Plate(P, Size, false);
		C.Layer += 1;
		AshfallDraw::Icon(C, TEXT("mouse-left"), P + FVector2f(16.f, 16.f), FVector2f(16.f, 16.f), White());
		AshfallDraw::Text(C, TEXT("MOUSE"), Caps, P + FVector2f(40.f, 18.f), WhiteDim());
		AshfallDraw::Text(C, Hud.Verb.Left(58), Small, P + FVector2f(100.f, 16.f), White());
		AshfallDraw::Text(C, TEXT("KEYS"), Caps, P + FVector2f(40.f, 64.f), WhiteDim());
		AshfallDraw::Text(C, Hud.Keys.Left(58), Small, P + FVector2f(100.f, 62.f), White());
	}
	// Cue line and gauge.
	if (!CueLine.IsEmpty() || Gauge >= 0.f)
	{
		const FVector2f P(1000.f, S.Y - 76.f);
		AshfallDraw::Text(C, CueLine, Body, P, White());
		if (Gauge >= 0.f)
		{
			UAshfallStationWidget::PaintMeter(C, P + FVector2f(0.f, 26.f), FVector2f(560.f, 4.f), Gauge, Cyan());
		}
	}
	// The way out, the pin and pack-it-in.
	const float By = S.Y - 54.f;
	AshfallDraw::Texture(C, AshfallDraw::FalloffMatched(AshfallDraw::EFalloff::SoftBacking, 0.7f), FVector2f(16.f, By - 8.f), FVector2f(940.f, 44.f), WithAlpha(Halo(), 1.f), AshfallDraw::SoftBackingMargin());
	PaintHints(C, FVector2f(40.f, By), { { TEXT("A E"), TEXT("Side-step") }, { TEXT("V"), TEXT("Turn vise") }, { TEXT("G"), TEXT("Reset view") }, { TEXT("H"), TEXT("Hint") }, { TEXT("Esc"), TEXT("Step back") } }, true, 10.f, 11.f, 18.f);
	const UAshfallSessionSubsystem* Session = GetSession();
	const FAshfallCraftingModel* M = Session ? Session->GetCore().Crafting() : nullptr;
	const bool bPinned = M && Bound.IsValid() && !M->PinnedRecipeId().IsEmpty() && M->PinnedRecipeId() == Bound->RecipeCraftId();
	PaintHints(C, FVector2f(800.f, By), { { TEXT("K"), bPinned ? TEXT("Unpin recipe") : TEXT("Pin recipe") } }, true, 10.f, 11.f, 18.f);
	PaintHints(C, FVector2f(S.X - 310.f, By), { { TEXT("Backspace"), TEXT("Hold · Pack it in") } }, true, 10.f, 11.f, 18.f);
}

void UAshfallBenchHudWidget::AppendQaState(const TSharedRef<FJsonObject>& Out) const
{
	Out->SetStringField(TEXT("title"), Hud.Title);
	Out->SetStringField(TEXT("stage"), Hud.Stage);
	Out->SetStringField(TEXT("prompt"), Hud.Prompt);
	Out->SetStringField(TEXT("verb"), Hud.Verb);
	Out->SetNumberField(TEXT("steps"), Hud.Steps.Num());
	Out->SetNumberField(TEXT("faults"), Hud.Faults);
	Out->SetStringField(TEXT("grade"), Hud.Grade);
	Out->SetStringField(TEXT("caption"), CaptionText);
	Out->SetBoolField(TEXT("live"), Bound.IsValid() && !StandIn.IsSet());
}
