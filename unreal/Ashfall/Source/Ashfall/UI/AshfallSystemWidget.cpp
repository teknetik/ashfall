#include "UI/AshfallSystemWidget.h"

#include "Blueprint/WidgetTree.h"
#include "Components/CanvasPanel.h"
#include "Components/CanvasPanelSlot.h"
#include "Components/HorizontalBox.h"
#include "Components/HorizontalBoxSlot.h"
#include "Components/Overlay.h"
#include "Components/OverlaySlot.h"
#include "Components/ScrollBox.h"
#include "Components/ScrollBoxSlot.h"
#include "Components/SizeBox.h"
#include "Components/TextBlock.h"
#include "Components/VerticalBox.h"
#include "Components/VerticalBoxSlot.h"
#include "Brushes/SlateColorBrush.h"
#include "Engine/Texture2D.h"
#include "Framework/Application/SlateApplication.h"
#include "InputCoreTypes.h"
#include "Kismet/KismetSystemLibrary.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "UI/AshfallSettings.h"

#include UE_INLINE_GENERATED_CPP_BY_NAME(AshfallSystemWidget)

using namespace AshfallStyle;
namespace T = AshfallTokens::Type;

namespace AshfallSystem
{
	enum class ERowKind : uint8 { Slider, Toggle, Choice, Info };

	struct FRow
	{
		FString Name;
		FString Label;
		ERowKind Kind = ERowKind::Toggle;
		TFunction<float()> Get;          // slider: 0..1 of [Min, Max]; toggle: 0/1; choice: index
		TFunction<void(float)> Set;
		float Min = 0.f, Max = 1.f, Step = 0.05f;
		TArray<FString> Choices;
		TFunction<FString()> Value;      // the value column ("100%", "On")
		bool bRebuild = false;           // Larger Text: the screens are rebuilt
	};

	struct FGroup
	{
		FString Heading;
		TArray<FRow> Rows;
		FString Note;
	};

	UTexture2D* MenuArt()
	{
		static TWeakObjectPtr<UTexture2D> Art;
		if (!Art.IsValid())
		{
			Art = LoadObject<UTexture2D>(nullptr, TEXT("/Game/Ashfall/UI/Textures/T_MenuArt.T_MenuArt"), nullptr, LOAD_NoWarn | LOAD_Quiet);
			if (Art.IsValid())
			{
				Art->AddToRoot();
			}
		}
		return Art.Get();
	}

	FString Percent(float V) { return FString::Printf(TEXT("%d%%"), FMath::RoundToInt(V * 100.f)); }
	FString OnOff(bool b) { return b ? TEXT("On") : TEXT("Off"); }

	TArray<FGroup> Groups(int32 Tab)
	{
		FAshfallSettings& S = FAshfallSettings::Get();
		TArray<FGroup> Out;
		auto Slider = [](const TCHAR* Name, const TCHAR* Label, float* V, float Min = 0.f, float Max = 1.f, float Step = 0.05f)
		{
			FRow R;
			R.Name = Name; R.Label = Label; R.Kind = ERowKind::Slider; R.Min = Min; R.Max = Max; R.Step = Step;
			R.Get = [V, Min, Max]() { return (*V - Min) / (Max - Min); };
			R.Set = [V, Min, Max](float F) { *V = FMath::Clamp(Min + F * (Max - Min), Min, Max); };
			R.Value = [V]() { return Percent(*V); };
			return R;
		};
		auto Toggle = [](const TCHAR* Name, const TCHAR* Label, bool* V)
		{
			FRow R;
			R.Name = Name; R.Label = Label; R.Kind = ERowKind::Toggle;
			R.Get = [V]() { return *V ? 1.f : 0.f; };
			R.Set = [V](float F) { *V = F > 0.5f; };
			R.Value = [V]() { return OnOff(*V); };
			return R;
		};
		auto Choice = [](const TCHAR* Name, const TCHAR* Label, TArray<FString> Choices, TFunction<int32()> Get, TFunction<void(int32)> Set)
		{
			FRow R;
			R.Name = Name; R.Label = Label; R.Kind = ERowKind::Choice; R.Choices = Choices;
			R.Get = [Get]() { return static_cast<float>(Get()); };
			R.Set = [Set](float F) { Set(FMath::RoundToInt(F)); };
			R.Value = []() { return FString(); };
			return R;
		};
		if (Tab == 0)
		{
			FGroup Volume{ TEXT("VOLUME") };
			Volume.Rows.Add(Slider(TEXT("master-volume"), TEXT("Master"), &S.Master));
			Volume.Rows.Add(Toggle(TEXT("mute-all"), TEXT("Mute all audio"), &S.bMuted));
			Volume.Rows.Add(Slider(TEXT("music-volume"), TEXT("Music"), &S.Music));
			Volume.Rows.Add(Slider(TEXT("ambience-volume"), TEXT("Ambience"), &S.Ambience));
			Volume.Rows.Add(Slider(TEXT("effects-volume"), TEXT("Effects"), &S.Effects));
			Volume.Note = TEXT("Ambience includes wind, market voices and terminal hums. Effects includes footsteps and interface sounds.");
			Out.Add(Volume);
			FGroup Access{ TEXT("ACCESSIBILITY") };
			Access.Rows.Add(Toggle(TEXT("settings-reduced-motion"), TEXT("Reduced motion"), &S.bReducedMotion));
			Access.Rows.Add(Toggle(TEXT("bark-captions"), TEXT("Bark captions"), &S.bBarkCaptions));
			Access.Note = TEXT("Bark captions subtitle what colonists say as you pass. Conversations always show their text.");
			Out.Add(Access);
		}
		else if (Tab == 1)
		{
			static const FIntPoint Sizes[] = { FIntPoint(1280, 720), FIntPoint(1600, 900), FIntPoint(1920, 1080), FIntPoint(2560, 1440) };
			FGroup Display{ TEXT("DISPLAY") };
			Display.Rows.Add(Choice(TEXT("resolution"), TEXT("Resolution"), { TEXT("1280 × 720"), TEXT("1600 × 900"), TEXT("1920 × 1080"), TEXT("2560 × 1440") },
				[&S]() { for (int32 I = 0; I < 4; ++I) { if (S.Resolution == Sizes[I]) { return I; } } return 2; },
				[&S](int32 I) { S.Resolution = Sizes[FMath::Clamp(I, 0, 3)]; }));
			Display.Rows.Add(Choice(TEXT("window-mode"), TEXT("Window mode"), { TEXT("Windowed"), TEXT("Fullscreen (borderless)") },
				[&S]() { return S.bFullscreen ? 1 : 0; }, [&S](int32 I) { S.bFullscreen = I == 1; }));
			Display.Note = TEXT("Video changes take effect with Apply video.");
			Out.Add(Display);
			FGroup Quality{ TEXT("GRAPHICS QUALITY") };
			Quality.Rows.Add(Choice(TEXT("quality-preset"), TEXT("Preset"), { TEXT("Low"), TEXT("Medium"), TEXT("High"), TEXT("Custom") },
				[&S]() { return S.Preset; }, [&S](int32 I) { S.Preset = FMath::Clamp(I, 0, 3); }));
			{
				FRow R;
				R.Name = TEXT("render-scale"); R.Label = TEXT("Render scale"); R.Kind = ERowKind::Slider; R.Step = 0.1f;
				R.Get = [&S]() { return (S.RenderScale - 50) / 50.f; };
				R.Set = [&S](float F) { S.RenderScale = FMath::Clamp(50 + FMath::RoundToInt(F * 50.f), 50, 100); S.Preset = 3; };
				R.Value = [&S]() { return FString::Printf(TEXT("%d%%"), S.RenderScale); };
				Quality.Rows.Add(R);
			}
			Quality.Rows.Add(Choice(TEXT("shadows"), TEXT("Shadows"), { TEXT("Off"), TEXT("Low"), TEXT("Medium"), TEXT("High") },
				[&S]() { return S.Shadows; }, [&S](int32 I) { S.Shadows = FMath::Clamp(I, 0, 3); S.Preset = 3; }));
			Quality.Rows.Add(Choice(TEXT("anti-aliasing"), TEXT("Anti-aliasing"), { TEXT("Off"), TEXT("FXAA"), TEXT("Temporal (TSR)") },
				[&S]() { return S.AntiAliasing; }, [&S](int32 I) { S.AntiAliasing = FMath::Clamp(I, 0, 2); S.Preset = 3; }));
			Quality.Rows.Add(Choice(TEXT("textures"), TEXT("Textures"), { TEXT("Full resolution"), TEXT("Half resolution"), TEXT("Quarter resolution") },
				[&S]() { return S.Textures; }, [&S](int32 I) { S.Textures = FMath::Clamp(I, 0, 2); S.Preset = 3; }));
			Quality.Rows.Add(Toggle(TEXT("post-processing"), TEXT("Post-processing"), &S.bPostProcessing));
			Out.Add(Quality);
			FGroup Rate{ TEXT("FRAME RATE") };
			Rate.Rows.Add(Toggle(TEXT("vsync"), TEXT("VSync"), &S.bVSync));
			Rate.Rows.Add(Choice(TEXT("frame-limit"), TEXT("Frame limit"), { TEXT("Unlimited"), TEXT("30 fps"), TEXT("60 fps"), TEXT("90 fps"), TEXT("120 fps"), TEXT("144 fps"), TEXT("165 fps"), TEXT("240 fps") },
				[&S]() { for (int32 I = 0; I < 8; ++I) { if (FAshfallSettings::FrameLimitChoices[I] == S.FrameLimit) { return I; } } return 2; },
				[&S](int32 I) { S.FrameLimit = FAshfallSettings::FrameLimitChoices[FMath::Clamp(I, 0, 7)]; }));
			Rate.Note = TEXT("VSync follows your monitor's refresh rate and takes priority over the frame limit.");
			Out.Add(Rate);
		}
		else
		{
			FGroup Mouse{ TEXT("MOUSE") };
			Mouse.Rows.Add(Slider(TEXT("mouse-sensitivity"), TEXT("Look sensitivity"), &S.Sensitivity, 0.25f, 3.f, 0.05f / 2.75f));
			Mouse.Rows.Add(Toggle(TEXT("invert-mouse-y"), TEXT("Invert look up/down"), &S.bInvertY));
			Out.Add(Mouse);
			FGroup Cam{ TEXT("CAMERA AND INTERFACE") };
			Cam.Rows.Add(Toggle(TEXT("conversation-camera"), TEXT("Conversation camera"), &S.bConversationCamera));
			Cam.Rows.Add(Choice(TEXT("interface-mode"), TEXT("Interface"), { TEXT("Full"), TEXT("Adaptive") },
				[&S]() { return S.Mode == EAshfallInterfaceMode::Full ? 0 : 1; }, [&S](int32 I) { S.Mode = I == 0 ? EAshfallInterfaceMode::Full : EAshfallInterfaceMode::Adaptive; }));
			FRow Text = Choice(TEXT("interface-text-size"), TEXT("Interface text"), { TEXT("Compact"), TEXT("Larger") },
				[&S]() { return S.bLargerText ? 1 : 0; }, [&S](int32 I) { S.bLargerText = I == 1; });
			Text.bRebuild = true;
			Cam.Rows.Add(Text);
			Cam.Rows.Add(Choice(TEXT("interface-scale"), TEXT("Interface scale"), { TEXT("90%"), TEXT("100%"), TEXT("110%"), TEXT("125%") },
				[&S]() { for (int32 I = 0; I < 4; ++I) { if (FAshfallSettings::ScaleChoices[I] == S.ScalePercent) { return I; } } return 1; },
				[&S](int32 I) { S.ScalePercent = FAshfallSettings::ScaleChoices[FMath::Clamp(I, 0, 3)]; }));
			Cam.Note = TEXT("Adaptive fades the quiet parts of the HUD after six seconds; Full keeps them up. Hold Left Alt to see everything.");
			Out.Add(Cam);
			FGroup Combat{ TEXT("COMBAT FEEDBACK") };
			Combat.Rows.Add(Slider(TEXT("camera-shake"), TEXT("Camera shake"), &S.CameraShake));
			Combat.Rows.Add(Toggle(TEXT("hit-markers"), TEXT("Hit markers and ticks"), &S.bHitMarkers));
			Combat.Note = FString();
			Out.Add(Combat);
		}
		return Out;
	}
}

void UAshfallSystemWidget::NativeOnInitialized()
{
	Super::NativeOnInitialized();
	SetIsFocusable(true);
	PageRoot = WidgetTree->ConstructWidget<UCanvasPanel>(UCanvasPanel::StaticClass(), TEXT("SystemRoot"));
	WidgetTree->RootWidget = PageRoot;
}

void UAshfallSystemWidget::Open(EAshfallSystemPage InPage)
{
	if (InPage == EAshfallSystemPage::Settings && Page != EAshfallSystemPage::Settings && Page != EAshfallSystemPage::None)
	{
		SettingsReturn = Page;
	}
	const bool bWasOpen = Page != EAshfallSystemPage::None;
	Page = InPage;
	if (Page == EAshfallSystemPage::None)
	{
		SetVisibility(ESlateVisibility::Collapsed);
		return;
	}
	if (!bWasOpen)
	{
		OpenAlpha = 0.f;
		Cue(EAshfallCue::SystemOpen);
	}
	SetVisibility(ESlateVisibility::Visible);
	OpenedAt = FSlateApplication::Get().GetCurrentTime();
	bBuildPending = true;
	Build();
}

bool UAshfallSystemWidget::Back()
{
	if (PopupRoot)
	{
		ClosePopup(true);
		return true;
	}
	if (Page == EAshfallSystemPage::Settings && VideoPreview.Previewing())
	{
		RevertVideo();
		return true;
	}
	if (Page == EAshfallSystemPage::Settings)
	{
		// Unity EndEdit: unapplied video edits are dropped.
		if (VideoOf(FAshfallSettings::Get()) != VideoPreview.Confirmed)
		{
			SetVideo(FAshfallSettings::Get(), VideoPreview.Confirmed);
		}
		bVideoEditing = false;
		StatusLine.Reset();
	}
	switch (Page)
	{
	case EAshfallSystemPage::Settings:
	case EAshfallSystemPage::Credits:
		Cue(EAshfallCue::SystemClose);
		Open(SettingsReturn == EAshfallSystemPage::Pause ? EAshfallSystemPage::Pause : EAshfallSystemPage::Menu);
		return true;
	case EAshfallSystemPage::ConfirmNew:
		Open(EAshfallSystemPage::Menu);
		return true;
	default:
		return false;
	}
}

void UAshfallSystemWidget::Build()
{
	if (!PageRoot)
	{
		return;
	}
	PageRoot->ClearChildren();
	ForgetQaNames(TEXT(""));
	DefaultFocus = nullptr;
	LastFocused = nullptr;
	StatusText = nullptr;
	switch (Page)
	{
	case EAshfallSystemPage::Menu: BuildMenu(PageRoot); break;
	case EAshfallSystemPage::ConfirmNew: BuildConfirm(PageRoot); break;
	case EAshfallSystemPage::Pause: BuildPause(PageRoot); break;
	case EAshfallSystemPage::Settings: BuildSettings(PageRoot); break;
	case EAshfallSystemPage::Credits: BuildCredits(PageRoot); break;
	default: break;
	}
	FillOverlayPaints();
}

UAshfallButton* UAshfallSystemWidget::AddCommand(UVerticalBox* Column, const FString& Label, const FString& QaName, TFunction<void()> OnClick, float Height, const FSlateFontInfo& InFont)
{
	TWeakObjectPtr<UAshfallSystemWidget> Weak(this);
	UAshfallButton* Button = MakeTextButton(Label, InFont, EAshfallLook::SystemCommand, [Weak, OnClick]()
	{
		if (Weak.IsValid())
		{
			Weak->Cue(EAshfallCue::SystemSelect);
			OnClick();
		}
	}, FVector2D(352.0, Height));
	Column->AddChildToVerticalBox(Button)->SetPadding(FMargin(0.f, 0.f, 0.f, 6.f));
	NameForQa(Button, QaName);
	if (!DefaultFocus.IsValid())
	{
		DefaultFocus = Button;
	}
	return Button;
}

void UAshfallSystemWidget::BuildMenu(UCanvasPanel* Root)
{
	TWeakObjectPtr<UAshfallSystemWidget> Weak(this);
	// Backdrop: the Ward dusk art scaled to cover, drifting slowly (off under Reduced Motion), and the left/bottom shade.
	UAshfallPaint* Backdrop = MakePaint(FVector2D(10.0, 10.0), [Weak](AshfallDraw::FCtx& C, FVector2f S)
	{
		AshfallDraw::Rect(C, FVector2f::ZeroVector, S, Halo());
		if (UTexture2D* Art = AshfallSystem::MenuArt())
		{
			const float T = Weak.IsValid() && !ReducedMotion() ? static_cast<float>(FSlateApplication::Get().GetCurrentTime() - Weak->OpenedAt) : 0.f;
			const float Scale = 1.025f + 0.012f * FMath::Sin(2.f * PI * T / 67.f);
			const float Aspect = 2560.f / 1440.f;
			FVector2f Size = S.X / S.Y > Aspect ? FVector2f(S.X, S.X / Aspect) : FVector2f(S.Y * Aspect, S.Y);
			Size *= Scale;
			const FVector2f Drift(10.f * FMath::Sin(2.f * PI * T / 83.f), 4.f * FMath::Sin(2.f * PI * T / 59.f + 1.f));
			AshfallDraw::Texture(C, Art, (S - Size) * 0.5f + Drift, Size, FLinearColor::White);
		}
		AshfallDraw::Texture(C, AshfallDraw::Falloff(AshfallDraw::EFalloff::MenuShade), FVector2f::ZeroVector, S, Halo());
	});
	UCanvasPanelSlot* BackSlot = Root->AddChildToCanvas(Backdrop);
	BackSlot->SetAnchors(FAnchors(0.f, 0.f, 1.f, 1.f));
	BackSlot->SetOffsets(FMargin(0.f));

	UVerticalBox* Column = WidgetTree->ConstructWidget<UVerticalBox>(UVerticalBox::StaticClass());
	AddToCanvas(Root, Column, FAnchors(0.f, 0.f), FVector2D(0.0, 0.0), FVector2D(128.0, LargerText() ? 300.0 : 320.0));
	UAshfallPaint* Mark = MakePaint(FVector2D(440.0, 48.8), [](AshfallDraw::FCtx& C, FVector2f S)
	{
		AshfallDraw::Wordmark(C, FVector2f::ZeroVector, S, FLinearColor(FColor(0xE9, 0xEC, 0xEA)), FLinearColor(FColor(0xA9, 0xDC, 0xE0)));
	});
	Column->AddChildToVerticalBox(Mark);
	NameForQa(Mark, TEXT("menu-wordmark"));
	Column->AddChildToVerticalBox(MakeText(TEXT("TIR  //  THE WARD"), FontPx(EFace::CapsMedium, MenuType::Caption, 4.f), WhiteDim()))->SetPadding(FMargin(0.f, 16.f, 0.f, 48.f));
	const FSlateFontInfo CommandFont = FontPx(EFace::CapsSemiBold, MenuType::Heading, 2.f);
	if (bHasSave)
	{
		AddCommand(Column, TEXT("CONTINUE"), TEXT("continue-game"), [Weak]() { if (Weak.IsValid() && Weak->OnStartGame) { Weak->OnStartGame(true); } }, 38.f, CommandFont);
		if (!SaveSummary.IsEmpty())
		{
			Column->AddChildToVerticalBox(MakeText(SaveSummary, FontPx(EFace::TextRegular, MenuType::Count), Grey(), true))->SetPadding(FMargin(0.f, -4.f, 0.f, 14.f));
		}
	}
	AddCommand(Column, bHasSave ? TEXT("NEW GAME") : TEXT("START GAME"), TEXT("start-game"), [Weak]()
	{
		if (!Weak.IsValid()) { return; }
		if (Weak->bHasSave) { Weak->Open(EAshfallSystemPage::ConfirmNew); }
		else if (Weak->OnStartGame) { Weak->OnStartGame(false); }
	}, 38.f, CommandFont);
	AddCommand(Column, TEXT("SETTINGS"), TEXT("menu-settings"), [Weak]() { if (Weak.IsValid()) { Weak->SettingsReturn = EAshfallSystemPage::Menu; Weak->Open(EAshfallSystemPage::Settings); } }, 38.f, CommandFont);
	AddCommand(Column, TEXT("CREDITS"), TEXT("menu-credits"), [Weak]() { if (Weak.IsValid()) { Weak->SettingsReturn = EAshfallSystemPage::Menu; Weak->Open(EAshfallSystemPage::Credits); } }, 38.f, CommandFont);
	AddCommand(Column, TEXT("QUIT"), TEXT("menu-quit"), [Weak]() { if (Weak.IsValid()) { UKismetSystemLibrary::QuitGame(Weak.Get(), Weak->GetOwningPlayer(), EQuitPreference::Quit, false); } }, 38.f, CommandFont);

	UAshfallPaint* Hints = MakeHints({ { TEXT("Tab"), TEXT("Select") }, { TEXT("Enter"), TEXT("Confirm") } }, false, MenuType::Caption, MenuType::Count, 22.f);
	AddToCanvas(Root, Hints, FAnchors(0.f, 1.f), FVector2D(0.0, 1.0), FVector2D(128.0, -48.0));
	UTextBlock* BuildLabel = MakeText(TEXT("BUILD 0.1.0  ·  UNREAL PORT"), FontPx(EFace::CapsMedium, MenuType::Caption, 4.f), WithAlpha(Grey(), 0.8f));
	AddToCanvas(Root, BuildLabel, FAnchors(1.f, 1.f), FVector2D(1.0, 1.0), FVector2D(-64.0, -48.0));
}

void UAshfallSystemWidget::BuildConfirm(UCanvasPanel* Root)
{
	BuildMenu(Root);
	// Replace the commands with the confirmation in place: rebuild a column over the menu's.
	TWeakObjectPtr<UAshfallSystemWidget> Weak(this);
	ForgetQaNames(TEXT(""));
	if (Root->GetChildrenCount() > 1)
	{
		Root->GetChildAt(1)->SetVisibility(ESlateVisibility::Collapsed);
	}
	DefaultFocus = nullptr;
	UVerticalBox* Column = WidgetTree->ConstructWidget<UVerticalBox>(UVerticalBox::StaticClass());
	AddToCanvas(Root, Column, FAnchors(0.f, 0.f), FVector2D(0.0, 0.0), FVector2D(128.0, 430.0));
	Column->AddChildToVerticalBox(MakePaint(FVector2D(28.0, 2.0), [](AshfallDraw::FCtx& C, FVector2f S) { AshfallDraw::Rect(C, FVector2f::ZeroVector, S, Amber()); }))->SetPadding(FMargin(0.f, 0.f, 0.f, 12.f));
	Column->AddChildToVerticalBox(MakeText(TEXT("START A NEW GAME?"), FontPx(EFace::CapsSemiBold, MenuType::Heading, 2.f), AmberText()));
	UTextBlock* Body = MakeText(TEXT("Your saved progress will be replaced. A copy of the old save is kept beside it."), FontPx(EFace::TextRegular, MenuType::Body), WhiteDim(), true);
	Column->AddChildToVerticalBox(Body)->SetPadding(FMargin(0.f, 10.f, 0.f, 24.f));
	const FSlateFontInfo CommandFont = FontPx(EFace::CapsSemiBold, MenuType::Heading, 2.f);
	AddCommand(Column, TEXT("KEEP MY SAVE"), TEXT("cancel-new-game"), [Weak]() { if (Weak.IsValid()) { Weak->Open(EAshfallSystemPage::Menu); } }, 38.f, CommandFont);
	AddCommand(Column, TEXT("START NEW GAME"), TEXT("confirm-new-game"), [Weak]() { if (Weak.IsValid() && Weak->OnStartGame) { Weak->OnStartGame(false); } }, 38.f, CommandFont);
}

void UAshfallSystemWidget::BuildPause(UCanvasPanel* Root)
{
	TWeakObjectPtr<UAshfallSystemWidget> Weak(this);
	UAshfallPaint* Shade = MakePaint(FVector2D(10.0, 10.0), [](AshfallDraw::FCtx& C, FVector2f S)
	{
		AshfallDraw::Rect(C, FVector2f::ZeroVector, S, WithAlpha(Halo(), 0.85f));
	});
	UCanvasPanelSlot* ShadeSlot = Root->AddChildToCanvas(Shade);
	ShadeSlot->SetAnchors(FAnchors(0.f, 0.f, 1.f, 1.f));
	ShadeSlot->SetOffsets(FMargin(0.f));

	UVerticalBox* Column = WidgetTree->ConstructWidget<UVerticalBox>(UVerticalBox::StaticClass());
	AddToCanvas(Root, Column, FAnchors(0.f, 0.f), FVector2D(0.0, 0.0), FVector2D(128.0, LargerText() ? 200.0 : 232.0));
	Column->AddChildToVerticalBox(MakeText(TEXT("PAUSED"), FontPx(EFace::CapsSemiBold, 23.f, 3.f), White()));
	Column->AddChildToVerticalBox(MakeText(TEXT("TIR  //  THE WARD"), FontPx(EFace::CapsMedium, 10.f, 4.f), WhiteDim()))->SetPadding(FMargin(0.f, 6.f, 0.f, 40.f));
	const FSlateFontInfo CommandFont = FontPx(EFace::CapsSemiBold, 16.f, 2.f);
	UAshfallButton* Resume = AddCommand(Column, TEXT("RESUME"), TEXT("pause-resume"), [Weak]() { if (Weak.IsValid() && Weak->OnResume) { Weak->OnResume(); } }, 44.f, CommandFont);
	DefaultFocus = Resume;
	Column->AddChildToVerticalBox(MakePaint(FVector2D(1.0, 12.0), [](AshfallDraw::FCtx&, FVector2f) {}));
	AddCommand(Column, TEXT("SETTINGS"), TEXT("pause-settings"), [Weak]() { if (Weak.IsValid()) { Weak->SettingsReturn = EAshfallSystemPage::Pause; Weak->Open(EAshfallSystemPage::Settings); } }, 44.f, CommandFont);
	AddCommand(Column, TEXT("CREDITS AND LICENCES"), TEXT("pause-credits"), [Weak]() { if (Weak.IsValid()) { Weak->SettingsReturn = EAshfallSystemPage::Pause; Weak->Open(EAshfallSystemPage::Credits); } }, 44.f, CommandFont);
	AddCommand(Column, TEXT("QUIT GAME"), TEXT("pause-quit"), [Weak]() { if (Weak.IsValid()) { UKismetSystemLibrary::QuitGame(Weak.Get(), Weak->GetOwningPlayer(), EQuitPreference::Quit, false); } }, 44.f, CommandFont);

	// KEYS reference (the keys the port answers).
	UVerticalBox* Keys = WidgetTree->ConstructWidget<UVerticalBox>(UVerticalBox::StaticClass());
	AddToCanvas(Root, Keys, FAnchors(0.f, 0.f), FVector2D(0.0, 0.0), FVector2D(LargerText() ? 760.0 : 620.0, 352.0));
	Keys->AddChildToVerticalBox(MakeLabel(TEXT("Keys"), T::Caption, Cyan()))->SetPadding(FMargin(0.f, 0.f, 0.f, 10.f));
	const TArray<TPair<FString, FString>> Rows = {
		{ TEXT("W A S D"), TEXT("Move") }, { TEXT("Shift"), TEXT("Run") }, { TEXT("Space"), TEXT("Jump") },
		{ TEXT("Mouse"), TEXT("Look (hold Left Alt for a pointer)") }, { TEXT("Wheel"), TEXT("Zoom / first person") },
		{ TEXT("E"), TEXT("Interact") }, { TEXT("1 – 9"), TEXT("Choose a reply") }, { TEXT("Esc"), TEXT("Pause / close") } };
	for (const TPair<FString, FString>& Row : Rows)
	{
		const FString Caps = Row.Key;
		const FString Word = Row.Value;
		Keys->AddChildToVerticalBox(MakePaint(FVector2D(600.0, 30.0), [Caps, Word](AshfallDraw::FCtx& C, FVector2f S)
		{
			TArray<FString> Parts;
			Caps.ParseIntoArray(Parts, TEXT(" "));
			float X = 0.f;
			for (const FString& Part : Parts)
			{
				if (Part == TEXT("–"))
				{
					AshfallDraw::Text(C, Part, AshfallFonts::Make(EFace::TextRegular, Larger(11.f)), FVector2f(X, 6.f), WhiteDim());
					X += 12.f;
					continue;
				}
				X += AshfallDraw::KeyCap(C, Part, FVector2f(X, 6.f), Larger(18.f), WhiteDim(), White(), Larger(10.f)) + 4.f;
			}
			const FSlateFontInfo F = FontPx(EFace::TextRegular, 11.f);
			AshfallDraw::Text(C, Word, F, FVector2f(250.f, 6.f + (Larger(18.f) - AshfallDraw::Measure(Word, F).Y) * 0.5f), WhiteDim());
		}));
	}
	UAshfallPaint* Hints = MakeHints({ { TEXT("Tab"), TEXT("Select") }, { TEXT("Enter"), TEXT("Confirm") }, { TEXT("Esc"), TEXT("Resume") } }, false);
	AddToCanvas(Root, Hints, FAnchors(0.f, 1.f), FVector2D(0.0, 1.0), FVector2D(128.0, -48.0));
}

void UAshfallSystemWidget::SettingChanged(bool bNeedsRebuild)
{
	FAshfallSettings& S = FAshfallSettings::Get();
	S.Save();
	S.Apply(GetWorld());
	FAshfallSettings::Changed();
	if (bNeedsRebuild && OnRebuildRequested)
	{
		OnRebuildRequested();
	}
}

void UAshfallSystemWidget::FillSettingsRows(UVerticalBox* Body)
{
	TWeakObjectPtr<UAshfallSystemWidget> Weak(this);
	const FSlateFontInfo LabelFont = FontPx(EFace::TextRegular, 12.f, 0.f, false);
	const FSlateFontInfo ValueFont = AshfallFonts::Make(EFace::NumSemiBold, Larger(12.f));
	const FSlateFontInfo ChoiceFont = FontPx(EFace::TextRegular, 12.f, 0.f, false);
	bool bFirstGroup = true;
	for (const AshfallSystem::FGroup& Group : AshfallSystem::Groups(SettingsTab))
	{
		Body->AddChildToVerticalBox(MakeText(Group.Heading, FontPx(EFace::CapsMedium, 10.f, 1.4f, false), Cyan()))->SetPadding(FMargin(12.f, bFirstGroup ? 12.f : 18.f, 0.f, 8.f));
		bFirstGroup = false;
		for (const AshfallSystem::FRow& Row : Group.Rows)
		{
			UAshfallButton* Button = WidgetTree->ConstructWidget<UAshfallButton>(UAshfallButton::StaticClass());
			Button->MinSize = FVector2D(776.0, Larger(40.f));
			Button->bHoverMovesFocus = true;
			const bool bWired = FAshfallSettings::IsWired(Row.Name);
			Button->Look = [Row, LabelFont, ValueFont, ChoiceFont, bWired](AshfallDraw::FCtx& C, FVector2f S, const FAshfallButtonState& St)
			{
				const float F = St.FocusAlpha;
				AshfallDraw::Rect(C, FVector2f(0.f, S.Y - 1.f), FVector2f(S.X, 1.f), FLinearColor(FColor(35, 68, 74)).CopyWithNewOpacity(0.55f));
				AshfallDraw::Rect(C, FVector2f(4.f, (S.Y - 16.f) * 0.5f), FVector2f(3.f, 16.f), WithAlpha(CyanBright(), F));
				const FVector2f LS = AshfallDraw::Measure(Row.Label, LabelFont);
				AshfallDraw::Text(C, Row.Label, LabelFont, FVector2f(12.f, (S.Y - LS.Y) * 0.5f), F > 0.5f ? White() : WhiteDim());
				if (!bWired)
				{
					AshfallDraw::Icon(C, TEXT("lock"), FVector2f(12.f + LS.X + 8.f, (S.Y - 12.f) * 0.5f), FVector2f(12.f, 12.f), WithAlpha(Grey(), 0.8f));
				}
				const float X0 = 312.f, W = 320.f;
				const float V = Row.Get ? Row.Get() : 0.f;
				switch (Row.Kind)
				{
				case AshfallSystem::ERowKind::Slider:
				{
					const float Cy = S.Y * 0.5f;
					AshfallDraw::Rect(C, FVector2f(X0, Cy - 2.f), FVector2f(W, 4.f), CyanFaint());
					AshfallDraw::Rect(C, FVector2f(X0, Cy - 2.f), FVector2f(W * FMath::Clamp(V, 0.f, 1.f), 4.f), Cyan());
					const FVector2f Drag = F > 0.5f ? FVector2f(8.f, 22.f) : FVector2f(6.f, 20.f);
					AshfallDraw::Rect(C, FVector2f(X0 + W * FMath::Clamp(V, 0.f, 1.f) - Drag.X * 0.5f, Cy - Drag.Y * 0.5f), Drag, F > 0.5f ? CyanBright() : WhiteDim());
					break;
				}
				case AshfallSystem::ERowKind::Toggle:
				{
					const bool bOn = V > 0.5f;
					const FVector2f P(X0, (S.Y - 22.f) * 0.5f);
					AshfallDraw::CutFrame(C, P, FVector2f(44.f, 22.f), FVector4f(4.f, 0.f, 4.f, 0.f), bOn ? BgRaised() : BgCell(), F > 0.5f ? Cyan() : CyanDim(), LineRegular);
					C.Layer += 1;
					AshfallDraw::Rect(C, P + FVector2f(bOn ? 25.f : 5.f, 5.f), FVector2f(14.f, 12.f), bOn ? CyanBright() : Grey());
					break;
				}
				case AshfallSystem::ERowKind::Choice:
				{
					const FVector2f P(X0, (S.Y - 30.f) * 0.5f);
					AshfallDraw::CutFrame(C, P, FVector2f(W, 30.f), FVector4f(4.f, 0.f, 4.f, 0.f), BgCell(), F > 0.5f ? Cyan() : CyanDim(), LineRegular);
					C.Layer += 1;
					const int32 Index = FMath::Clamp(FMath::RoundToInt(V), 0, FMath::Max(0, Row.Choices.Num() - 1));
					const FString Text = Row.Choices.IsValidIndex(Index) ? Row.Choices[Index] : FString();
					const FVector2f TS = AshfallDraw::Measure(Text, ChoiceFont);
					AshfallDraw::Text(C, Text, ChoiceFont, P + FVector2f(12.f, (30.f - TS.Y) * 0.5f), White());
					// Unity DropdownField: one chevron; Enter or a click opens the list, Left / Right still step.
					AshfallDraw::Icon(C, TEXT("down"), P + FVector2f(W - 26.f, 7.f), FVector2f(16.f, 16.f), F > 0.5f ? CyanBright() : WhiteDim());
					break;
				}
				default:
					break;
				}
				const FString Value = Row.Value ? Row.Value() : FString();
				const FVector2f VS = AshfallDraw::Measure(Value, ValueFont);
				AshfallDraw::Text(C, Value, ValueFont, FVector2f(X0 + W + 16.f + 72.f - VS.X, (S.Y - VS.Y) * 0.5f), WhiteDim());
			};
			const AshfallSystem::FRow Captured = Row;
			Button->OnAdjust = [Weak, Captured](int32 Dir)
			{
				UAshfallSystemWidget* Self = Weak.Get();
				if (!Self || !Captured.Get || !Captured.Set)
				{
					return false;
				}
				const float V = Captured.Get();
				if (Captured.Kind == AshfallSystem::ERowKind::Slider)
				{
					Captured.Set(FMath::Clamp(V + Dir * Captured.Step, 0.f, 1.f));
					Self->Cue(EAshfallCue::SystemSlider);
				}
				else if (Captured.Kind == AshfallSystem::ERowKind::Choice)
				{
					const int32 N = Captured.Choices.Num();
					Captured.Set(static_cast<float>((FMath::RoundToInt(V) + Dir + N) % FMath::Max(1, N)));
					Self->Cue(EAshfallCue::SystemSelect);
				}
				else if (Captured.Kind == AshfallSystem::ERowKind::Toggle)
				{
					Captured.Set(Dir > 0 ? 1.f : 0.f);
					Self->Cue(EAshfallCue::SystemToggle);
				}
				if (Self->SettingsTab != 1)
				{
					Self->SettingChanged(Captured.bRebuild);
				}
				return true;
			};
			Button->OnClicked = [Weak, Captured]()
			{
				UAshfallSystemWidget* Self = Weak.Get();
				if (!Self || !Captured.Get || !Captured.Set || Captured.Kind == AshfallSystem::ERowKind::Slider)
				{
					return;
				}
				if (Captured.Kind == AshfallSystem::ERowKind::Toggle)
				{
					Captured.Set(Captured.Get() > 0.5f ? 0.f : 1.f);
					Self->Cue(EAshfallCue::SystemToggle);
				}
				else
				{
					// A choice opens its list (Unity DropdownField); the list applies the pick.
					UAshfallButton* RowButton = nullptr;
					for (const TPair<FString, TWeakObjectPtr<UAshfallButton>>& Known : Self->RowButtons) { if (Known.Key == Captured.Name) { RowButton = Known.Value.Get(); } }
					const AshfallSystem::FRow Row2 = Captured;
					TWeakObjectPtr<UAshfallSystemWidget> WeakSelf(Self);
					Self->OpenPopup(RowButton, Captured.Name, Captured.Choices, FMath::RoundToInt(Captured.Get()), [WeakSelf, Row2](int32 Index)
					{
						Row2.Set(static_cast<float>(Index));
						if (UAshfallSystemWidget* S2 = WeakSelf.Get())
						{
							S2->Cue(EAshfallCue::SystemSelect);
							if (S2->SettingsTab != 1) { S2->SettingChanged(Row2.bRebuild); }
							else { S2->StatusLine.Reset(); S2->VideoPreview.Message.Reset(); }
						}
					});
					return;
				}
				if (Self->SettingsTab != 1)
				{
					Self->SettingChanged(Captured.bRebuild);
				}
			};
			if (Row.Kind == AshfallSystem::ERowKind::Slider)
			{
				Button->DragRange = FVector2D(312.0, 632.0);
				Button->OnDrag = [Weak, Captured](float Fraction)
				{
					if (UAshfallSystemWidget* Self = Weak.Get())
					{
						Captured.Set(Fraction);
						Self->Cue(EAshfallCue::SystemSlider);
						if (Self->SettingsTab != 1)
						{
							Self->SettingChanged(false);
						}
					}
				};
			}
			TWeakObjectPtr<UAshfallButton> WeakButton(Button);
			Button->OnFocused = [Weak, WeakButton]()
			{
				if (UAshfallSystemWidget* Self = Weak.Get())
				{
					if (Self->LastFocused.IsValid() && Self->LastFocused.Get() != WeakButton.Get())
					{
						Self->Cue(EAshfallCue::SystemMove);
					}
					Self->RememberFocus(WeakButton.Get());
				}
			};
			Body->AddChildToVerticalBox(Button);
			NameForQa(Button, Row.Name);
			RowButtons.Add(TPair<FString, TWeakObjectPtr<UAshfallButton>>(Row.Name, Button));
			if (!DefaultFocus.IsValid())
			{
				DefaultFocus = Button;
			}
		}
		if (!Group.Note.IsEmpty())
		{
			Body->AddChildToVerticalBox(MakeText(Group.Note, FontPx(EFace::TextRegular, 11.f, 0.f, false), Grey(), true))->SetPadding(FMargin(12.f, 8.f, 12.f, 0.f));
		}
	}
}

void UAshfallSystemWidget::BuildSettings(UCanvasPanel* Root)
{
	if (!bVideoEditing)
	{
		// Unity BeginEdit: the saved video settings are the last confirmed ones.
		bVideoEditing = true;
		VideoPreview.Confirmed = VideoOf(FAshfallSettings::Get());
		VideoPreview.Draft = VideoPreview.Confirmed;
		VideoPreview.Message.Reset();
	}
	RowButtons.Reset();
	PopupRoot = nullptr;
	PopupButtons.Reset();
	TWeakObjectPtr<UAshfallSystemWidget> Weak(this);
	const bool bFromMenu = SettingsReturn == EAshfallSystemPage::Menu;
	UAshfallPaint* Shade = MakePaint(FVector2D(10.0, 10.0), [Weak, bFromMenu](AshfallDraw::FCtx& C, FVector2f S)
	{
		if (bFromMenu)
		{
			AshfallDraw::Rect(C, FVector2f::ZeroVector, S, Halo());
			if (UTexture2D* Art = AshfallSystem::MenuArt())
			{
				const float Aspect = 2560.f / 1440.f;
				const FVector2f Size = (S.X / S.Y > Aspect ? FVector2f(S.X, S.X / Aspect) : FVector2f(S.Y * Aspect, S.Y)) * 1.025f;
				AshfallDraw::Texture(C, Art, (S - Size) * 0.5f, Size, FLinearColor::White);
			}
			AshfallDraw::Rect(C, FVector2f::ZeroVector, S, WithAlpha(Halo(), 0.55f));
		}
		else
		{
			AshfallDraw::Rect(C, FVector2f::ZeroVector, S, WithAlpha(Halo(), 0.85f));
		}
	});
	UCanvasPanelSlot* ShadeSlot = Root->AddChildToCanvas(Shade);
	ShadeSlot->SetAnchors(FAnchors(0.f, 0.f, 1.f, 1.f));
	ShadeSlot->SetOffsets(FMargin(0.f));

	const float FrameW = LargerText() ? 940.f : 840.f;
	USizeBox* Frame = WidgetTree->ConstructWidget<USizeBox>(USizeBox::StaticClass());
	Frame->SetWidthOverride(FrameW);
	Frame->SetMaxDesiredHeight(776.f);
	AddToCanvas(Root, Frame, FAnchors(0.f, 0.f), FVector2D(0.0, 0.0), FVector2D(128.0, 120.0));
	UOverlay* Overlay = WidgetTree->ConstructWidget<UOverlay>(UOverlay::StaticClass());
	Frame->SetContent(Overlay);
	Overlay->AddChildToOverlay(MakePaint(FVector2D(10.0, 10.0), [](AshfallDraw::FCtx& C, FVector2f S)
	{
		AshfallDraw::CutFrame(C, FVector2f::ZeroVector, S, FVector4f(12.f, 0.f, 12.f, 0.f), BgPanelDeep(), CyanDim(), LineRegular);
		C.Layer += 1;
		AshfallDraw::Rect(C, FVector2f(12.f, -1.f), FVector2f(120.f, 2.f), Cyan());
		AshfallDraw::Rect(C, FVector2f(32.f, 64.f), FVector2f(S.X - 64.f, 1.f), CyanFaint());
	}))->SetHorizontalAlignment(HAlign_Fill);
	UVerticalBox* Column = WidgetTree->ConstructWidget<UVerticalBox>(UVerticalBox::StaticClass());
	UOverlaySlot* ColumnSlot = Overlay->AddChildToOverlay(Column);
	ColumnSlot->SetPadding(FMargin(32.f, 0.f, 32.f, 12.f));

	UHorizontalBox* Header = WidgetTree->ConstructWidget<UHorizontalBox>(UHorizontalBox::StaticClass());
	Header->AddChildToHorizontalBox(MakeText(TEXT("SETTINGS"), FontPx(EFace::CapsSemiBold, 16.f, 1.3f), White()))->SetVerticalAlignment(VAlign_Center);
	UHorizontalBoxSlot* Sep = Header->AddChildToHorizontalBox(MakePaint(FVector2D(1.0, 22.0), [](AshfallDraw::FCtx& C, FVector2f S) { AshfallDraw::Rect(C, FVector2f::ZeroVector, S, CyanFaint()); }));
	Sep->SetPadding(FMargin(18.f, 0.f));
	Sep->SetVerticalAlignment(VAlign_Center);
	const TCHAR* TabNames[] = { TEXT("SOUND"), TEXT("VIDEO"), TEXT("CONTROLS") };
	const TCHAR* TabQa[] = { TEXT("sound-tab"), TEXT("video-tab"), TEXT("controls-tab") };
	for (int32 I = 0; I < 3; ++I)
	{
		const int32 Tab = I;
		UAshfallButton* TabButton = MakeTextButton(TabNames[I], FontPx(EFace::CapsSemiBold, 12.f, 1.3f, false), EAshfallLook::SystemTab, [Weak, Tab]()
		{
			if (UAshfallSystemWidget* Self = Weak.Get())
			{
				Self->SettingsTab = Tab;
				Self->Cue(EAshfallCue::SystemSelect);
				Self->Build();
			}
		}, FVector2D(AshfallDraw::Measure(TabNames[I], FontPx(EFace::CapsSemiBold, 12.f, 1.3f, false)).X + 20.0, 34.0));
		TabButton->Look = LookFor(EAshfallLook::SystemTab, TabNames[I], FontPx(EFace::CapsSemiBold, 12.f, 1.3f, false), FString(), FString(), [Weak, Tab]() { return Weak.IsValid() && Weak->SettingsTab == Tab; });
		Header->AddChildToHorizontalBox(TabButton)->SetVerticalAlignment(VAlign_Center);
		NameForQa(TabButton, TabQa[I]);
	}
	Header->AddChildToHorizontalBox(MakePaint(FVector2D(1.0, 1.0), [](AshfallDraw::FCtx&, FVector2f) {}))->SetSize(FSlateChildSize(ESlateSizeRule::Fill));
	UAshfallButton* Close = MakeTextButton(TEXT("Back"), FontPx(EFace::TextRegular, 11.f), EAshfallLook::SystemRow, [Weak]() { if (Weak.IsValid()) { Weak->Back(); } }, FVector2D(0.0, 26.0), FString(), TEXT("Esc"));
	Header->AddChildToHorizontalBox(Close)->SetVerticalAlignment(VAlign_Center);
	NameForQa(Close, TEXT("close"));
	USizeBox* HeaderSize = WidgetTree->ConstructWidget<USizeBox>(USizeBox::StaticClass());
	HeaderSize->SetHeightOverride(64.f);
	HeaderSize->SetContent(Header);
	Column->AddChildToVerticalBox(HeaderSize);

	UScrollBox* Scroll = WidgetTree->ConstructWidget<UScrollBox>(UScrollBox::StaticClass());
	Scroll->SetScrollbarThickness(FVector2D(3.0, 3.0));
	Scroll->SetNavigationDestination(EDescendantScrollDestination::IntoView);
	FScrollBarStyle Bar = Scroll->GetWidgetBarStyle();
	Bar.SetVerticalBackgroundImage(FSlateColorBrush(CyanFaint()));
	Bar.SetNormalThumbImage(FSlateColorBrush(CyanDim()));
	Bar.SetHoveredThumbImage(FSlateColorBrush(Cyan()));
	Bar.SetDraggedThumbImage(FSlateColorBrush(Cyan()));
	Scroll->SetWidgetBarStyle(Bar);
	UVerticalBox* Body = WidgetTree->ConstructWidget<UVerticalBox>(UVerticalBox::StaticClass());
	Scroll->AddChild(Body);
	USizeBox* BodySize = WidgetTree->ConstructWidget<USizeBox>(USizeBox::StaticClass());
	BodySize->SetMaxDesiredHeight(600.f);
	BodySize->SetContent(Scroll);
	Column->AddChildToVerticalBox(BodySize);
	FillSettingsRows(Body);

	// Footer: status line; the Video tab applies on demand (Apply video).
	UHorizontalBox* Footer = WidgetTree->ConstructWidget<UHorizontalBox>(UHorizontalBox::StaticClass());
	StatusText = MakeText(StatusLine.IsEmpty() ? FString(TEXT("Changes save as you make them.")) : StatusLine, FontPx(EFace::TextRegular, 11.f), WhiteDim(), true);
	Footer->AddChildToHorizontalBox(StatusText)->SetSize(FSlateChildSize(ESlateSizeRule::Fill));
	if (SettingsTab == 1 && VideoPreview.Previewing())
	{
		// Keep or revert (Unity: clock, "Keep these video settings? Reverting in N seconds.", amber meter, REVERT [Esc], KEEP CHANGES).
		StatusText->SetVisibility(ESlateVisibility::Collapsed);
		UAshfallPaint* Countdown = MakePaint(FVector2D(420.0, 40.0), [Weak](AshfallDraw::FCtx& C, FVector2f S)
		{
			const UAshfallSystemWidget* Self = Weak.Get();
			if (!Self) { return; }
			const double Now = FSlateApplication::Get().GetCurrentTime();
			const FString Line = FString::Printf(TEXT("Keep these video settings? Reverting in %d seconds."), Self->VideoPreview.SecondsRemaining(Now));
			AshfallDraw::Icon(C, TEXT("clock"), FVector2f(0.f, 2.f), FVector2f(16.f, 16.f), AmberText());
			AshfallDraw::Text(C, Line, FontPx(EFace::TextMedium, 12.f, 0.f, false), FVector2f(24.f, 1.f), AmberText());
			const float F = ReducedMotion() ? Self->VideoPreview.SecondsRemaining(Now) / AshfallStations::FAshfallVideoPreview::PreviewSeconds : Self->VideoPreview.Fraction(Now);
			AshfallDraw::Rect(C, FVector2f(0.f, 30.f), FVector2f(S.X, 3.f), CyanFaint());
			AshfallDraw::Rect(C, FVector2f(0.f, 30.f), FVector2f(S.X * FMath::Clamp(F, 0.f, 1.f), 3.f), Amber());
		});
		Footer->AddChildToHorizontalBox(Countdown)->SetVerticalAlignment(VAlign_Center);
		NameForQa(Countdown, TEXT("video-countdown"));
		UAshfallButton* Revert = MakeTextButton(TEXT("REVERT"), FontPx(EFace::CapsSemiBold, 11.f, 1.4f, false), EAshfallLook::SystemButton, [Weak]() { if (Weak.IsValid()) { Weak->RevertVideo(); } }, FVector2D(120.0, 36.0), FString(), TEXT("Esc"));
		UAshfallButton* Keep = MakeTextButton(TEXT("KEEP CHANGES"), FontPx(EFace::CapsSemiBold, 11.f, 1.4f, false), EAshfallLook::SystemButton, [Weak]() { if (Weak.IsValid()) { Weak->KeepVideo(); } }, FVector2D(150.0, 36.0));
		Keep->Look = LookFor(EAshfallLook::SystemButton, TEXT("KEEP CHANGES"), FontPx(EFace::CapsSemiBold, 11.f, 1.4f, false), FString(), FString(), []() { return true; });
		Footer->AddChildToHorizontalBox(MakePaint(FVector2D(1.0, 1.0), [](AshfallDraw::FCtx&, FVector2f) {}))->SetSize(FSlateChildSize(ESlateSizeRule::Fill));
		Footer->AddChildToHorizontalBox(Revert)->SetVerticalAlignment(VAlign_Center);
		Footer->AddChildToHorizontalBox(Keep)->SetPadding(FMargin(12.f, 0.f, 0.f, 0.f));
		NameForQa(Revert, TEXT("revert-video"));
		NameForQa(Keep, TEXT("keep-video"));
		DefaultFocus = Keep;
	}
	else if (SettingsTab == 1)
	{
		VideoPreview.Draft = VideoOf(FAshfallSettings::Get());
		StatusText->SetText(FText::FromString(!StatusLine.IsEmpty() ? StatusLine : (VideoPreview.HasChanges() ? FString(TEXT("Unapplied changes · Apply to try them for 15 seconds.")) :
			(VideoPreview.Message.IsEmpty() ? FString(TEXT("Video settings are up to date.")) : VideoPreview.Message))));
		UAshfallButton* Discard = MakeTextButton(TEXT("DISCARD"), FontPx(EFace::CapsSemiBold, 11.f, 1.4f, false), EAshfallLook::SystemButton, [Weak]() { if (Weak.IsValid()) { Weak->DiscardVideo(); } }, FVector2D(110.0, 36.0));
		Footer->AddChildToHorizontalBox(Discard)->SetVerticalAlignment(VAlign_Center);
		NameForQa(Discard, TEXT("discard-video"));
		UAshfallButton* Apply = MakeTextButton(TEXT("APPLY VIDEO"), FontPx(EFace::CapsSemiBold, 11.f, 1.4f, false), EAshfallLook::SystemButton, [Weak]() { if (Weak.IsValid()) { Weak->ApplyVideoPreview(); } }, FVector2D(140.0, 36.0));
		Apply->Look = LookFor(EAshfallLook::SystemButton, TEXT("APPLY VIDEO"), FontPx(EFace::CapsSemiBold, 11.f, 1.4f, false), FString(), FString(), []() { return true; });
		Footer->AddChildToHorizontalBox(Apply)->SetPadding(FMargin(12.f, 0.f, 0.f, 0.f));
		NameForQa(Apply, TEXT("apply-video"));
	}
	else
	{
		UAshfallButton* Reset = MakeTextButton(SettingsTab == 0 ? TEXT("RESET SOUND") : TEXT("RESET CONTROLS AND INTERFACE"), FontPx(EFace::CapsSemiBold, 11.f, 1.4f, false), EAshfallLook::SystemButton, [Weak]()
		{
			if (UAshfallSystemWidget* Self = Weak.Get())
			{
				FAshfallSettings& S = FAshfallSettings::Get();
				const FAshfallSettings D = FAshfallSettings::Defaults();
				const bool bText = S.bLargerText;
				if (Self->SettingsTab == 0)
				{
					S.Master = D.Master; S.bMuted = D.bMuted; S.Music = D.Music; S.Ambience = D.Ambience; S.Effects = D.Effects;
					S.bReducedMotion = D.bReducedMotion; S.bBarkCaptions = D.bBarkCaptions;
				}
				else
				{
					S.Sensitivity = D.Sensitivity; S.bInvertY = D.bInvertY; S.CameraShake = D.CameraShake; S.bHitMarkers = D.bHitMarkers;
					S.bConversationCamera = D.bConversationCamera; S.Mode = D.Mode; S.bLargerText = D.bLargerText; S.ScalePercent = D.ScalePercent;
				}
				Self->Cue(EAshfallCue::SystemSelect);
				Self->SettingChanged(bText != S.bLargerText);
				Self->Build();
			}
		}, FVector2D(0.0, 36.0));
		Footer->AddChildToHorizontalBox(Reset)->SetVerticalAlignment(VAlign_Center);
		NameForQa(Reset, TEXT("reset-settings"));
	}
	USizeBox* FooterSize = WidgetTree->ConstructWidget<USizeBox>(USizeBox::StaticClass());
	FooterSize->SetMinDesiredHeight(64.f);
	FooterSize->SetContent(Footer);
	Column->AddChildToVerticalBox(FooterSize)->SetPadding(FMargin(0.f, 8.f, 0.f, 0.f));
	NameForQa(StatusText, TEXT("settings-status"));

	UAshfallPaint* Hints = MakeHints({ { TEXT("Tab"), TEXT("Select") }, { TEXT("← →"), TEXT("Change") }, { TEXT("Enter"), TEXT("Confirm") } }, false);
	AddToCanvas(Root, Hints, FAnchors(0.f, 1.f), FVector2D(0.0, 1.0), FVector2D(128.0, -48.0));
}

void UAshfallSystemWidget::BuildCredits(UCanvasPanel* Root)
{
	TWeakObjectPtr<UAshfallSystemWidget> Weak(this);
	UAshfallPaint* Shade = MakePaint(FVector2D(10.0, 10.0), [](AshfallDraw::FCtx& C, FVector2f S) { AshfallDraw::Rect(C, FVector2f::ZeroVector, S, WithAlpha(Halo(), 0.85f)); });
	UCanvasPanelSlot* ShadeSlot = Root->AddChildToCanvas(Shade);
	ShadeSlot->SetAnchors(FAnchors(0.f, 0.f, 1.f, 1.f));
	ShadeSlot->SetOffsets(FMargin(0.f));
	USizeBox* Frame = WidgetTree->ConstructWidget<USizeBox>(USizeBox::StaticClass());
	Frame->SetWidthOverride(LargerText() ? 940.f : 840.f);
	Frame->SetHeightOverride(776.f);
	AddToCanvas(Root, Frame, FAnchors(0.f, 0.f), FVector2D(0.0, 0.0), FVector2D(128.0, 120.0));
	UOverlay* Overlay = WidgetTree->ConstructWidget<UOverlay>(UOverlay::StaticClass());
	Frame->SetContent(Overlay);
	Overlay->AddChildToOverlay(MakePaint(FVector2D(10.0, 10.0), [](AshfallDraw::FCtx& C, FVector2f S)
	{
		AshfallDraw::CutFrame(C, FVector2f::ZeroVector, S, FVector4f(12.f, 0.f, 12.f, 0.f), BgPanelDeep(), CyanDim(), LineRegular);
		C.Layer += 1;
		AshfallDraw::Rect(C, FVector2f(12.f, -1.f), FVector2f(120.f, 2.f), Cyan());
		AshfallDraw::Rect(C, FVector2f(32.f, 64.f), FVector2f(S.X - 64.f, 1.f), CyanFaint());
	}))->SetHorizontalAlignment(HAlign_Fill);
	UVerticalBox* Column = WidgetTree->ConstructWidget<UVerticalBox>(UVerticalBox::StaticClass());
	UOverlaySlot* ColumnSlot = Overlay->AddChildToOverlay(Column);
	ColumnSlot->SetPadding(FMargin(32.f, 0.f, 32.f, 16.f));
	UHorizontalBox* Header = WidgetTree->ConstructWidget<UHorizontalBox>(UHorizontalBox::StaticClass());
	Header->AddChildToHorizontalBox(MakeText(TEXT("CREDITS AND LICENCES"), FontPx(EFace::CapsSemiBold, 16.f, 1.3f), White()))->SetVerticalAlignment(VAlign_Center);
	Header->AddChildToHorizontalBox(MakePaint(FVector2D(1.0, 1.0), [](AshfallDraw::FCtx&, FVector2f) {}))->SetSize(FSlateChildSize(ESlateSizeRule::Fill));
	UAshfallButton* Close = MakeTextButton(TEXT("Close"), FontPx(EFace::TextRegular, 11.f), EAshfallLook::SystemRow, [Weak]() { if (Weak.IsValid()) { Weak->Back(); } }, FVector2D(0.0, 26.0), FString(), TEXT("Esc"));
	Header->AddChildToHorizontalBox(Close)->SetVerticalAlignment(VAlign_Center);
	NameForQa(Close, TEXT("close"));
	DefaultFocus = Close;
	USizeBox* HeaderSize = WidgetTree->ConstructWidget<USizeBox>(USizeBox::StaticClass());
	HeaderSize->SetHeightOverride(64.f);
	HeaderSize->SetContent(Header);
	Column->AddChildToVerticalBox(HeaderSize);

	UScrollBox* Scroll = WidgetTree->ConstructWidget<UScrollBox>(UScrollBox::StaticClass());
	Scroll->SetScrollbarThickness(FVector2D(3.0, 3.0));
	Scroll->SetConsumeMouseWheel(EConsumeMouseWheel::Always);
	Column->AddChildToVerticalBox(Scroll)->SetSize(FSlateChildSize(ESlateSizeRule::Fill));
	FString Text;
	TArray<FString> Lines;
	if (FFileHelper::LoadFileToString(Text, *(FPaths::ProjectContentDir() / TEXT("Ashfall/Data/Json/UI/credits.txt"))))
	{
		Text.ParseIntoArrayLines(Lines, false);
	}
	else
	{
		Lines.Add(TEXT("Credits unavailable."));
	}
	int32 Shown = 0;
	FString Paragraph;
	auto AddPara = [&](const FString& Para)
	{
		if (Para.IsEmpty()) { return; }
		Scroll->AddChild(MakeText(Para, FontPx(EFace::TextRegular, 12.f, 0.f, false), WhiteDim(), true));
		if (UScrollBoxSlot* S = Cast<UScrollBoxSlot>(Scroll->GetChildAt(Scroll->GetChildrenCount() - 1)->Slot)) { S->SetPadding(FMargin(12.f, 0.f, 12.f, 8.f)); }
		++Shown;
	};
	for (FString Line : Lines)
	{
		Line.ReplaceInline(TEXT("**"), TEXT(""));
		Line.ReplaceInline(TEXT("`"), TEXT(""));
		Line.TrimEndInline();
		if (Line.IsEmpty()) { AddPara(Paragraph); Paragraph.Reset(); continue; }
		if (Line.StartsWith(TEXT("## ")) || Line.StartsWith(TEXT("# ")))
		{
			AddPara(Paragraph); Paragraph.Reset();
			const bool bH1 = Line.StartsWith(TEXT("# "));
			UTextBlock* H = MakeText(Line.Mid(bH1 ? 2 : 3).ToUpper(), bH1 ? FontPx(EFace::CapsSemiBold, 13.f, 0.9f, false) : FontPx(EFace::CapsMedium, 10.f, 1.4f, false), bH1 ? White() : Cyan(), true);
			Scroll->AddChild(H);
			if (UScrollBoxSlot* S = Cast<UScrollBoxSlot>(H->Slot)) { S->SetPadding(FMargin(12.f, bH1 ? 8.f : 14.f, 12.f, 6.f)); }
			continue;
		}
		if (Line.StartsWith(TEXT("- ")))
		{
			AddPara(Paragraph); Paragraph.Reset();
			UTextBlock* Item = MakeText(TEXT("• ") + Line.Mid(2), FontPx(EFace::TextRegular, 12.f, 0.f, false), WhiteDim(), true);
			Scroll->AddChild(Item);
			if (UScrollBoxSlot* S = Cast<UScrollBoxSlot>(Item->Slot)) { S->SetPadding(FMargin(28.f, 0.f, 12.f, 4.f)); }
			++Shown;
			continue;
		}
		Paragraph += (Paragraph.IsEmpty() ? TEXT("") : TEXT(" ")) + Line;
	}
	AddPara(Paragraph);
	UTextBlock* Count = MakeText(FString::Printf(TEXT("%d entries"), Shown), Font(T::Caption, false), Grey());
	NameForQa(Count, TEXT("credits-count"));
	UAshfallPaint* Hints = MakeHints({ { TEXT("Wheel"), TEXT("Scroll") }, { TEXT("Enter"), TEXT("Confirm") } }, false);
	AddToCanvas(Root, Hints, FAnchors(0.f, 1.f), FVector2D(0.0, 1.0), FVector2D(128.0, -48.0));
	AddToCanvas(Root, Count, FAnchors(0.f, 0.f), FVector2D(0.0, 0.0), FVector2D(-1000.0, -1000.0));
}

void UAshfallSystemWidget::NativeTick(const FGeometry& MyGeometry, float InDeltaTime)
{
	Super::NativeTick(MyGeometry, InDeltaTime);
	if (Page == EAshfallSystemPage::None)
	{
		return;
	}
	if (VideoPreview.Previewing() && VideoPreview.Tick(FSlateApplication::Get().GetCurrentTime()))
	{
		SetVideo(FAshfallSettings::Get(), VideoPreview.Confirmed);
		FAshfallSettings::Get().ApplyVideo();
		StatusLine = VideoPreview.Message;
		Build();
		return;
	}
	if (Page == EAshfallSystemPage::Settings && SettingsTab == 1 && !VideoPreview.Previewing() && StatusText && StatusLine.IsEmpty())
	{
		VideoPreview.Draft = VideoOf(FAshfallSettings::Get());
		StatusText->SetText(FText::FromString(VideoPreview.HasChanges() ? FString(TEXT("Unapplied changes · Apply to try them for 15 seconds.")) :
			(VideoPreview.Message.IsEmpty() ? FString(TEXT("Video settings are up to date.")) : VideoPreview.Message)));
	}
	if (PopupRoot && bPopupFocusPending && PopupButtons.IsValidIndex(PopupFocusIndex) && PopupButtons[PopupFocusIndex]->GetCachedWidget().IsValid())
	{
		bPopupFocusPending = false;
		PopupButtons[PopupFocusIndex]->Focus(GetOwningPlayer());
	}
	const float S = Seconds(AshfallTokens::Motion::PanelUnfold);
	OpenAlpha = S <= 0.f ? 1.f : FMath::FInterpConstantTo(OpenAlpha, 1.f, InDeltaTime, 1.f / S);
	SetRenderOpacity(OpenAlpha);
	if (bBuildPending)
	{
		bBuildPending = false;
		if (UAshfallButton* First = DefaultFocus.Get())
		{
			LastFocused = First;
			First->Focus(GetOwningPlayer());
		}
		return;
	}
	KeepFocus(DefaultFocus.Get());
}

FReply UAshfallSystemWidget::NativeOnKeyDown(const FGeometry& InGeometry, const FKeyEvent& InKeyEvent)
{
	if (InKeyEvent.GetKey() == EKeys::Escape)
	{
		if (!Back() && Page == EAshfallSystemPage::Pause && OnResume)
		{
			OnResume();
		}
		return FReply::Handled();
	}
	return Super::NativeOnKeyDown(InGeometry, InKeyEvent);
}

AshfallStations::FVideoValues UAshfallSystemWidget::VideoOf(const FAshfallSettings& S)
{
	AshfallStations::FVideoValues V;
	V.Resolution = S.Resolution; V.bFullscreen = S.bFullscreen; V.Preset = S.Preset; V.RenderScale = S.RenderScale; V.Shadows = S.Shadows;
	V.AntiAliasing = S.AntiAliasing; V.Textures = S.Textures; V.FrameLimit = S.FrameLimit; V.bPostProcessing = S.bPostProcessing; V.bVSync = S.bVSync;
	return V;
}

void UAshfallSystemWidget::SetVideo(FAshfallSettings& S, const AshfallStations::FVideoValues& V)
{
	S.Resolution = V.Resolution; S.bFullscreen = V.bFullscreen; S.Preset = V.Preset; S.RenderScale = V.RenderScale; S.Shadows = V.Shadows;
	S.AntiAliasing = V.AntiAliasing; S.Textures = V.Textures; S.FrameLimit = V.FrameLimit; S.bPostProcessing = V.bPostProcessing; S.bVSync = V.bVSync;
	FAshfallSettings::Changed();
}

void UAshfallSystemWidget::ApplyVideoPreview()
{
	VideoPreview.Draft = VideoOf(FAshfallSettings::Get());
	if (!VideoPreview.Apply(FSlateApplication::Get().GetCurrentTime()))
	{
		Cue(EAshfallCue::Unavailable);
		return;
	}
	// Tried, not saved: the settings file keeps the last confirmed values until Keep.
	FAshfallSettings::Get().ApplyVideo();
	StatusLine.Reset();
	Cue(EAshfallCue::SystemSelect);
	Build();
}

void UAshfallSystemWidget::KeepVideo()
{
	if (VideoPreview.Keep())
	{
		FAshfallSettings::Get().Save();
		StatusLine = VideoPreview.Message;
		Cue(EAshfallCue::SystemSelect);
		Build();
	}
}

void UAshfallSystemWidget::RevertVideo(bool bRebuild)
{
	if (VideoPreview.Revert())
	{
		SetVideo(FAshfallSettings::Get(), VideoPreview.Confirmed);
		FAshfallSettings::Get().ApplyVideo();
		StatusLine = VideoPreview.Message;
		Cue(EAshfallCue::SystemClose);
		if (bRebuild)
		{
			Build();
		}
	}
}

void UAshfallSystemWidget::DiscardVideo()
{
	VideoPreview.Draft = VideoOf(FAshfallSettings::Get());
	VideoPreview.Discard();
	SetVideo(FAshfallSettings::Get(), VideoPreview.Confirmed);
	StatusLine = VideoPreview.Message;
	Cue(EAshfallCue::SystemSelect);
	Build();
}

void UAshfallSystemWidget::OpenPopup(UAshfallButton* Row, const FString& RowName, const TArray<FString>& Choices, int32 Current, TFunction<void(int32)> Choose)
{
	ClosePopup(false);
	if (!PageRoot || Choices.Num() == 0)
	{
		return;
	}
	TWeakObjectPtr<UAshfallSystemWidget> Weak(this);
	PopupOwner = Row;
	UVerticalBox* ListBox = WidgetTree->ConstructWidget<UVerticalBox>(UVerticalBox::StaticClass());
	UOverlay* Box = WidgetTree->ConstructWidget<UOverlay>(UOverlay::StaticClass());
	Box->AddChildToOverlay(MakePaint(FVector2D(10.0, 10.0), [](AshfallDraw::FCtx& C, FVector2f S)
	{
		AshfallDraw::CutFrame(C, FVector2f::ZeroVector, S, FVector4f(0.f, 0.f, 6.f, 0.f), WithAlpha(Backing(), 0.97f), Cyan(), LineRegular);
		C.Layer += 1;
	}))->SetHorizontalAlignment(HAlign_Fill);
	UOverlaySlot* ListSlot = Box->AddChildToOverlay(ListBox);
	ListSlot->SetPadding(FMargin(4.f));
	const FSlateFontInfo F = FontPx(EFace::TextRegular, 12.f, 0.f, false);
	ForgetQaNames(TEXT("popup-"));
	for (int32 I = 0; I < Choices.Num(); ++I)
	{
		const FString Label = Choices[I];
		const bool bCurrent = I == Current;
		UAshfallButton* B = WidgetTree->ConstructWidget<UAshfallButton>(UAshfallButton::StaticClass());
		B->MinSize = FVector2D(312.0, Larger(30.f));
		B->bHoverMovesFocus = true;
		B->Look = [Label, bCurrent, F](AshfallDraw::FCtx& C, FVector2f S, const FAshfallButtonState& St)
		{
			const float Fa = St.FocusAlpha;
			if (Fa > 0.01f)
			{
				AshfallDraw::Rect(C, FVector2f::ZeroVector, S, WithAlpha(BgRaised(), BgRaised().A * Fa));
				AshfallDraw::Rect(C, FVector2f(4.f, (S.Y - 16.f) * 0.5f), FVector2f(3.f, 16.f), WithAlpha(CyanBright(), Fa));
			}
			const FVector2f TS = AshfallDraw::Measure(Label, F);
			AshfallDraw::Text(C, Label, F, FVector2f(16.f, (S.Y - TS.Y) * 0.5f), Fa > 0.5f ? White() : WhiteDim());
			if (bCurrent)
			{
				AshfallDraw::Icon(C, TEXT("check"), FVector2f(S.X - 26.f, (S.Y - 14.f) * 0.5f), FVector2f(14.f, 14.f), Cyan());
			}
		};
		const int32 Index = I;
		B->OnClicked = [Weak, Index, Choose]()
		{
			if (UAshfallSystemWidget* Self = Weak.Get())
			{
				Self->ClosePopup(false);
				Choose(Index);
			}
		};
		B->OnFocused = [Weak]() { if (Weak.IsValid()) { Weak->Cue(EAshfallCue::SystemMove); } };
		ListBox->AddChildToVerticalBox(B);
		PopupButtons.Add(B);
		NameForQa(B, FString::Printf(TEXT("popup-%s-%d"), *RowName, I));
	}
	// Under the row's value box (x 312 within the row).
	FVector2D Pos(440.0, 300.0);
	if (Row && Row->GetCachedWidget().IsValid() && PageRoot->GetCachedWidget().IsValid())
	{
		const FGeometry RowGeo = Row->GetCachedGeometry();
		const FVector2D Abs = RowGeo.LocalToAbsolute(FVector2D(312.0, RowGeo.GetLocalSize().Y));
		Pos = PageRoot->GetCachedGeometry().AbsoluteToLocal(Abs);
	}
	PopupRoot = Box;
	AddToCanvas(PageRoot, Box, FAnchors(0.f, 0.f), FVector2D(0.0, 0.0), Pos);
	FillOverlayPaints();
	bPopupFocusPending = true;
	PopupFocusIndex = PopupButtons.IsValidIndex(Current) ? Current : 0;
	Cue(EAshfallCue::SystemSelect);
}

void UAshfallSystemWidget::ClosePopup(bool bRefocusRow)
{
	if (PopupRoot)
	{
		PopupRoot->RemoveFromParent();
		PopupRoot = nullptr;
		PopupButtons.Reset();
		ForgetQaNames(TEXT("popup-"));
		if (bRefocusRow && PopupOwner.IsValid())
		{
			LastFocused = PopupOwner.Get();
			PopupOwner->Focus(GetOwningPlayer());
		}
	}
}
