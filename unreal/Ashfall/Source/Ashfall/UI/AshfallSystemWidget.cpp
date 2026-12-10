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
#include "EngineUtils.h"
#include "Framework/Application/SlateApplication.h"
#include "GameFramework/PlayerController.h"
#include "InputCoreTypes.h"
#include "Kismet/KismetSystemLibrary.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Npc/AshfallPerson.h"
#include "Player/AshfallCharacter.h"
#include "Camera/AshfallSequenceDirector.h"
#include "Game/AshfallSessionSubsystem.h"
#include "UI/AshfallDebugInspectorWidget.h"
#include "UI/AshfallDiegeticPanel.h"
#include "UI/AshfallSettings.h"
#include "UI/AshfallUiSubsystem.h"
#include "Weather/AshfallWeatherModel.h"
#include "Weather/AshfallWeatherSubsystem.h"
#include "World/AshfallDayCycle.h"
#include "World/AshfallTimeSubsystem.h"

#include UE_INLINE_GENERATED_CPP_BY_NAME(AshfallSystemWidget)

using namespace AshfallStyle;
namespace T = AshfallTokens::Type;

namespace AshfallSystem
{
	enum class ERowKind : uint8 { Slider, Toggle, Choice, Action, Info };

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
		FString ActionText;              // Action button label (e.g. "DUMP JSON", "PULSE", "PLAY BEAT")
		TFunction<FString()> ActionStatus;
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

	UTexture2D* DualSenseArt()
	{
		static TWeakObjectPtr<UTexture2D> Art;
		if (!Art.IsValid())
		{
			Art = LoadObject<UTexture2D>(nullptr, TEXT("/Game/Ashfall/UI/Textures/T_DualSenseController.T_DualSenseController"), nullptr, LOAD_NoWarn | LOAD_Quiet);
			if (Art.IsValid())
			{
				Art->AddToRoot();
			}
		}
		return Art.Get();
	}

	FString Percent(float V) { return FString::Printf(TEXT("%d%%"), FMath::RoundToInt(V * 100.f)); }
	FString OnOff(bool b) { return b ? TEXT("On") : TEXT("Off"); }

	AAshfallCharacter* FindPlayerCharacter(UWorld* World)
	{
		if (!World)
		{
			return nullptr;
		}
		if (APlayerController* PC = World->GetFirstPlayerController())
		{
			if (AAshfallCharacter* Char = Cast<AAshfallCharacter>(PC->GetPawn()))
			{
				return Char;
			}
		}
		if (TActorIterator<AAshfallCharacter> It(World); It)
		{
			return *It;
		}
		return nullptr;
	}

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
				[&S]() { return S.Preset; }, [&S](int32 I)
				{
					S.Preset = FMath::Clamp(I, 0, 3);
					if (S.Preset == 0) { S.Shadows = 1; S.LumenQuality = 0; S.EffectsQuality = 0; S.Textures = 1; S.RenderScale = 67; }
					else if (S.Preset == 1) { S.Shadows = 2; S.LumenQuality = 1; S.EffectsQuality = 1; S.Textures = 0; S.RenderScale = 73; }
					else if (S.Preset == 2) { S.Shadows = 3; S.LumenQuality = 2; S.EffectsQuality = 2; S.Textures = 0; S.RenderScale = 100; }
				}));
			{
				FRow R;
				R.Name = TEXT("render-scale"); R.Label = TEXT("TSR render scale"); R.Kind = ERowKind::Slider; R.Step = 0.02f;
				R.Get = [&S]() { return (S.RenderScale - 50) / 50.f; };
				R.Set = [&S](float F) { S.RenderScale = FMath::Clamp(50 + FMath::RoundToInt(F * 50.f), 50, 100); S.Preset = 3; };
				R.Value = [&S]()
				{
					if (S.RenderScale == 73) { return FString(TEXT("73% TSR")); }
					if (S.RenderScale == 100) { return FString(TEXT("100% Native")); }
					return FString::Printf(TEXT("%d%%"), S.RenderScale);
				};
				Quality.Rows.Add(R);
			}
			Quality.Rows.Add(Choice(TEXT("shadows"), TEXT("Shadows"), { TEXT("Off"), TEXT("Low"), TEXT("Medium"), TEXT("High") },
				[&S]() { return S.Shadows; }, [&S](int32 I) { S.Shadows = FMath::Clamp(I, 0, 3); S.Preset = 3; }));
			Quality.Rows.Add(Choice(TEXT("lumen-quality"), TEXT("Lumen GI & reflections"), { TEXT("Low"), TEXT("Medium"), TEXT("High"), TEXT("Epic") },
				[&S]() { return S.LumenQuality; }, [&S](int32 I) { S.LumenQuality = FMath::Clamp(I, 0, 3); S.Preset = 3; }));
			Quality.Rows.Add(Choice(TEXT("effects-quality"), TEXT("Effects"), { TEXT("Low"), TEXT("Medium"), TEXT("High"), TEXT("Epic") },
				[&S]() { return S.EffectsQuality; }, [&S](int32 I) { S.EffectsQuality = FMath::Clamp(I, 0, 3); S.Preset = 3; }));
			Quality.Rows.Add(Choice(TEXT("anti-aliasing"), TEXT("Anti-aliasing"), { TEXT("Off"), TEXT("FXAA"), TEXT("Temporal (TSR)") },
				[&S]() { return S.AntiAliasing; }, [&S](int32 I) { S.AntiAliasing = FMath::Clamp(I, 0, 2); S.Preset = 3; }));
			Quality.Rows.Add(Choice(TEXT("textures"), TEXT("Textures"), { TEXT("Full resolution"), TEXT("Half resolution"), TEXT("Quarter resolution") },
				[&S]() { return S.Textures; }, [&S](int32 I) { S.Textures = FMath::Clamp(I, 0, 2); S.Preset = 3; }));
			Quality.Rows.Add(Toggle(TEXT("post-processing"), TEXT("Post-processing"), &S.bPostProcessing));
			Quality.Note = TEXT("73% TSR matches the port8 RTX 3060 60 fps balance; 100% renders native resolution.");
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

	TArray<FGroup> DevGroups(int32 Tab, UWorld* World, FString* OutStatus = nullptr)
	{
		TArray<FGroup> Out;
		auto FloatSlider = [](const TCHAR* Name, const TCHAR* Label, float Min, float Max, float Step,
			TFunction<float()> Read, TFunction<void(float)> Write, TFunction<FString(float)> Format)
		{
			FRow R;
			R.Name = Name; R.Label = Label; R.Kind = ERowKind::Slider; R.Min = Min; R.Max = Max; R.Step = Step;
			R.Get = [Min, Max, Read]() { return FMath::Clamp((Read() - Min) / FMath::Max(1e-4f, Max - Min), 0.f, 1.f); };
			R.Set = [Min, Max, Write](float F) { Write(FMath::Clamp(Min + F * (Max - Min), Min, Max)); };
			R.Value = [Read, Format]() { return Format(Read()); };
			return R;
		};
		auto BoolToggle = [](const TCHAR* Name, const TCHAR* Label, TFunction<bool()> Read, TFunction<void(bool)> Write)
		{
			FRow R;
			R.Name = Name; R.Label = Label; R.Kind = ERowKind::Toggle;
			R.Get = [Read]() { return Read() ? 1.f : 0.f; };
			R.Set = [Write](float F) { Write(F > 0.5f); };
			R.Value = [Read]() { return OnOff(Read()); };
			return R;
		};

		UAshfallTimeSubsystem* Time = World ? World->GetSubsystem<UAshfallTimeSubsystem>() : nullptr;
		AAshfallDayCycle* Day = AAshfallDayCycle::Find(World);
		UAshfallUiSubsystem* Ui = UAshfallUiSubsystem::Get(World);
		UAshfallWeatherSubsystem* Weather = UAshfallWeatherSubsystem::Get(World);
		UAshfallSessionSubsystem* Session = UAshfallSessionSubsystem::Get(World);

		if (Tab == 0)
		{
			FGroup Clock{ TEXT("TIME OF DAY") };
			auto ApplyDay = [Day]() { if (Day) { Day->ApplyNow(true); } };
			Clock.Rows.Add(FloatSlider(TEXT("dev-hour"), TEXT("Time of day"), 0.f, 24.f, 0.25f / 24.f,
				[Time]() { return Time ? Time->GetHour() : 9.f; },
				[Time, ApplyDay](float H) { if (Time) { Time->SetHour(H); ApplyDay(); } },
				[](float H)
				{
					const int32 TotalMin = FMath::RoundToInt(FAshfallClockMath::Wrap(H) * 60.f) % (24 * 60);
					return FString::Printf(TEXT("%02d:%02d"), TotalMin / 60, TotalMin % 60);
				}));
			{
				static const float PresetHours[] = { 6.5f, 12.f, 17.5f, 21.f, 0.f };
				FRow Preset;
				Preset.Name = TEXT("dev-time-preset");
				Preset.Label = TEXT("Quick jump");
				Preset.Kind = ERowKind::Choice;
				Preset.Choices = { TEXT("Dawn (06:30)"), TEXT("Noon (12:00)"), TEXT("Dusk (17:30)"), TEXT("Night (21:00)"), TEXT("Midnight (00:00)") };
				Preset.Get = [Time]()
				{
					if (!Time) { return 2.f; }
					const float H = Time->GetHour();
					int32 Best = 0; float BestD = 99.f;
					for (int32 I = 0; I < 5; ++I)
					{
						const float D = FAshfallClockMath::HourDistance(H, PresetHours[I]);
						if (D < BestD) { BestD = D; Best = I; }
					}
					return float(Best);
				};
				Preset.Set = [Time, ApplyDay](float F)
				{
					if (Time)
					{
						const int32 Idx = FMath::Clamp(FMath::RoundToInt(F), 0, 4);
						Time->SetHour(PresetHours[Idx]);
						ApplyDay();
					}
				};
				Preset.Value = []() { return FString(); };
				Clock.Rows.Add(Preset);
			}
			Clock.Rows.Add(BoolToggle(TEXT("dev-clock-paused"), TEXT("Pause clock"),
				[Time]() { return Time ? Time->IsPaused() : true; },
				[Time](bool B) { if (Time) { Time->SetPaused(B); } }));
			Out.Add(Clock);

			if (Day)
			{
				auto DaySlider = [&](const TCHAR* Name, const TCHAR* Label, float AAshfallDayCycle::* Field, float Min, float Max, float Step, int32 Decimals = 2, bool bSigned = false)
				{
					return FloatSlider(Name, Label, Min, Max, Step / FMath::Max(1e-4f, Max - Min),
						[Day, Field]() { return Day->*Field; },
						[Day, Field](float V) { Day->*Field = V; Day->ApplyNow(true); },
						[Decimals, bSigned](float V)
						{
							if (bSigned) { return FString::Printf(TEXT("%+.2f"), V); }
							return Decimals == 3 ? FString::Printf(TEXT("%.3f"), V) : FString::Printf(TEXT("%.2f"), V);
						});
				};
				FGroup Lights{ TEXT("SKY & NIGHT LIGHTING") };
				Lights.Rows.Add(DaySlider(TEXT("dev-moon-lux"), TEXT("Moon lux factor"), &AAshfallDayCycle::MoonLuxPerUnityUnit, 0.f, 5.f, 0.05f));
				Lights.Rows.Add(DaySlider(TEXT("dev-sun-lux"), TEXT("Sun lux factor"), &AAshfallDayCycle::SunLuxPerUnityUnit, 0.f, 15.f, 0.25f));
				Lights.Rows.Add(DaySlider(TEXT("dev-skylight-min"), TEXT("Night SkyLight floor"), &AAshfallDayCycle::SkyLightMinIntensity, 0.f, 1.f, 0.02f));
				Lights.Rows.Add(DaySlider(TEXT("dev-skylight-peak"), TEXT("Day SkyLight peak"), &AAshfallDayCycle::SkyLightPeakIntensity, 0.f, 3.f, 0.05f));
				Lights.Rows.Add(DaySlider(TEXT("dev-night-ev"), TEXT("Night EV boost"), &AAshfallDayCycle::NightExposureBoost, -1.f, 2.f, 0.05f, 2, true));
				Lights.Rows.Add(DaySlider(TEXT("dev-exp-scale"), TEXT("Exposure bias scale"), &AAshfallDayCycle::ExposureBiasScale, 0.f, 2.5f, 0.05f));
				Lights.Rows.Add(DaySlider(TEXT("dev-lamp-mult"), TEXT("Lamp multiplier"), &AAshfallDayCycle::LampCircuitMultiplier, 0.f, 2.5f, 0.05f));
				Out.Add(Lights);

				FGroup Grade{ TEXT("POST PROCESS & ATMOSPHERE") };
				Grade.Rows.Add(DaySlider(TEXT("dev-sky-leak"), TEXT("Night sky leak"), &AAshfallDayCycle::NightSkylightLeaking, 0.f, 0.25f, 0.005f, 3, false));
				Grade.Rows.Add(DaySlider(TEXT("dev-film-toe"), TEXT("Shadow toe"), &AAshfallDayCycle::FilmToe, 0.1f, 0.9f, 0.02f));
				Grade.Rows.Add(DaySlider(TEXT("dev-contrast"), TEXT("Contrast"), &AAshfallDayCycle::FilmContrast, 0.8f, 1.3f, 0.01f));
				Grade.Rows.Add(DaySlider(TEXT("dev-bloom"), TEXT("Bloom"), &AAshfallDayCycle::BloomIntensity, 0.f, 1.f, 0.02f));
				Grade.Rows.Add(DaySlider(TEXT("dev-vignette"), TEXT("Vignette"), &AAshfallDayCycle::VignetteIntensity, 0.f, 0.8f, 0.02f));
				Grade.Rows.Add(DaySlider(TEXT("dev-fog"), TEXT("Fog density"), &AAshfallDayCycle::FogDensity, 0.f, 0.08f, 0.002f, 3, false));
				Grade.Note = TEXT("Sliders update live. Use SAVE TUNING to persist to Saved/Config/DevLighting.json.");
				Out.Add(Grade);
			}
			else if (OutStatus)
			{
				*OutStatus = TEXT("No AAshfallDayCycle active in this world.");
			}
		}
		else if (Tab == 1)
		{
			FGroup Atmosphere{ TEXT("WEATHER & ATMOSPHERE") };
			{
				static const TCHAR* WeatherCmds[] = { nullptr, TEXT("calm"), TEXT("breezy"), TEXT("gusting"), TEXT("buildup"), TEXT("peak"), TEXT("clearing"), TEXT("front") };
				FRow StateRow;
				StateRow.Name = TEXT("dev-weather-state");
				StateRow.Label = TEXT("Weather state");
				StateRow.Kind = ERowKind::Choice;
				StateRow.Choices = {
					TEXT("Auto (Schedule)"),
					TEXT("Calm"),
					TEXT("Breezy"),
					TEXT("Gusting"),
					TEXT("Front Build-Up"),
					TEXT("Front Peak"),
					TEXT("Front Clearing"),
					TEXT("Run Dust Front")
				};
				StateRow.Get = [Weather]()
				{
					if (!Weather || (!Weather->IsHeld() && !Weather->IsForcedRun()))
					{
						return 0.f;
					}
					if (Weather->IsForcedRun())
					{
						return 7.f;
					}
					switch (Weather->GetState())
					{
					case EAshfallWeatherKind::Calm: return 1.f;
					case EAshfallWeatherKind::Breezy: return 2.f;
					case EAshfallWeatherKind::Gusting: return 3.f;
					case EAshfallWeatherKind::FrontBuildUp: return 4.f;
					case EAshfallWeatherKind::FrontPeak: return 5.f;
					case EAshfallWeatherKind::FrontClearing: return 6.f;
					default: return 0.f;
					}
				};
				StateRow.Set = [Weather](float F)
				{
					if (!Weather)
					{
						return;
					}
					const int32 Idx = FMath::Clamp(FMath::RoundToInt(F), 0, 7);
					if (Idx == 0)
					{
						Weather->ResumeSchedule();
						Weather->ApplyNow();
					}
					else
					{
						FString Err;
						Weather->DevSet(WeatherCmds[Idx], Idx != 7, Err);
						Weather->ApplyNow();
					}
				};
				StateRow.Value = [Weather]()
				{
					return Weather ? FAshfallWeatherRules::Name(Weather->GetState()).ToUpper() : FString(TEXT("N/A"));
				};
				Atmosphere.Rows.Add(StateRow);
			}
			Atmosphere.Rows.Add(FloatSlider(TEXT("dev-weather-clouds"), TEXT("Cloud coverage"), 0.f, 1.f, 0.05f,
				[Weather]() { return Weather ? Weather->GetEffectiveCloudCoverage() : 0.34f; },
				[Weather](float V) { if (Weather) { Weather->SetCloudCoverageOverride(V); Weather->ApplyNow(); } },
				[Weather](float V)
				{
					return (Weather && !Weather->HasCloudCoverageOverride())
						? FString::Printf(TEXT("%d%% auto"), FMath::RoundToInt(V * 100.f))
						: Percent(V);
				}));
			Atmosphere.Rows.Add(FloatSlider(TEXT("dev-weather-rain"), TEXT("Rain strength"), 0.f, 1.f, 0.05f,
				[Weather]() { return Weather ? Weather->GetRainStrength() : 0.f; },
				[Weather](float V) { if (Weather) { Weather->SetRainStrength(V); Weather->ApplyNow(); } },
				[](float V) { return Percent(V); }));
			Atmosphere.Rows.Add(FloatSlider(TEXT("dev-weather-wind"), TEXT("Wind strength"), 0.f, 3.f, 0.1f / 3.f,
				[Weather]() { return Weather ? FMath::Clamp(Weather->GetEffectiveWindStrength(), 0.f, 3.f) : 1.f; },
				[Weather](float V) { if (Weather) { Weather->SetWindStrengthOverride(V); Weather->ApplyNow(); } },
				[Weather](float V)
				{
					return (Weather && !Weather->HasWindStrengthOverride())
						? FString::Printf(TEXT("%.2fx auto"), V)
						: FString::Printf(TEXT("%.2fx"), V);
				}));
			{
				FRow ResetWeather;
				ResetWeather.Name = TEXT("dev-weather-reset");
				ResetWeather.Label = TEXT("Return to auto schedule");
				ResetWeather.Kind = ERowKind::Action;
				ResetWeather.ActionText = TEXT("RESET AUTO");
				ResetWeather.Get = []() { return 0.f; };
				ResetWeather.Set = [Weather](float)
				{
					if (Weather)
					{
						Weather->ResetToCalm(true);
						Weather->ApplyNow();
					}
				};
				ResetWeather.Value = [Weather]()
				{
					return (Weather && Weather->HasAnyDevOverride()) ? FString(TEXT("Overridden")) : FString(TEXT("Auto"));
				};
				ResetWeather.ActionStatus = [Weather]()
				{
					return Weather
						? FString(TEXT("Weather returned to automatic schedule."))
						: FString(TEXT("No UAshfallWeatherSubsystem in world."));
				};
				Atmosphere.Rows.Add(ResetWeather);
			}
			Atmosphere.Note = TEXT("Changes apply live (even while paused). F10 console: ashfall.weather, ashfall.clouds, ashfall.rain, ashfall.wind.");
			Out.Add(Atmosphere);
			if (!Weather && OutStatus)
			{
				*OutStatus = TEXT("No UAshfallWeatherSubsystem active in this world.");
			}
		}
		else
		{
			{
				TWeakObjectPtr<AAshfallCharacter> WeakChar(FindPlayerCharacter(World));
				FGroup Fly{ TEXT("FLY MODE & SCREENSHOTS") };
				Fly.Rows.Add(BoolToggle(TEXT("dev-fly-mode"), TEXT("Fly mode (noclip)"),
					[WeakChar]() { return WeakChar.IsValid() && WeakChar->IsGhostMode(); },
					[WeakChar](bool B) { if (WeakChar.IsValid()) { WeakChar->SetGhostMode(B); } }));
				Fly.Rows.Add(FloatSlider(TEXT("dev-fly-speed"), TEXT("Fly speed"),
					AAshfallCharacter::MinGhostSpeed / 100.f,
					AAshfallCharacter::MaxGhostSpeed / 100.f,
					1.f / ((AAshfallCharacter::MaxGhostSpeed - AAshfallCharacter::MinGhostSpeed) / 100.f),
					[WeakChar]() { return (WeakChar.IsValid() ? WeakChar->GetFlySpeedCms() : AAshfallCharacter::DefaultGhostSpeed) / 100.f; },
					[WeakChar](float M) { if (WeakChar.IsValid()) { WeakChar->SetFlySpeedCms(M * 100.f); } },
					[](float M) { return FString::Printf(TEXT("%.0f m/s"), M); }));
				Fly.Rows.Add(BoolToggle(TEXT("dev-hide-player"), TEXT("Hide player body"),
					[WeakChar]() { return WeakChar.IsValid() && WeakChar->IsDevHidePlayer(); },
					[WeakChar](bool B) { if (WeakChar.IsValid()) { WeakChar->SetDevHidePlayer(B); } }));
				Fly.Rows.Add(BoolToggle(TEXT("dev-hide-hud"), TEXT("Hide HUD (F7)"),
					[Ui]() { return Ui && Ui->IsDevHudHidden(); },
					[Ui](bool B) { if (Ui) { Ui->SetDevHudHidden(B); } }));
				{
					FRow OpenPhoto;
					OpenPhoto.Name = TEXT("dev-open-photo");
					OpenPhoto.Label = TEXT("Photo Mode (free lens + F12)");
					OpenPhoto.Kind = ERowKind::Action;
					OpenPhoto.ActionText = TEXT("PHOTO MODE");
					OpenPhoto.Get = []() { return 0.f; };
					OpenPhoto.Set = [Ui](float) { if (Ui) { Ui->OpenPhotoModeFromDeveloper(); } };
					OpenPhoto.Value = []() { return FString(TEXT("P")); };
					OpenPhoto.ActionStatus = [Session]()
					{
						if (!Session || !Session->GetCore().bStarted)
						{
							return FString(TEXT("Start or continue a game first to open Photo Mode."));
						}
						return FString(TEXT("Opened Photo Mode (F12 captures 1x + 2x supersampled PNG)."));
					};
					Fly.Rows.Add(OpenPhoto);
				}
				{
					FRow LandSafely;
					LandSafely.Name = TEXT("dev-fly-unstuck");
					LandSafely.Label = TEXT("Exit fly & land safely");
					LandSafely.Kind = ERowKind::Action;
					LandSafely.ActionText = TEXT("LAND SAFELY");
					LandSafely.Get = []() { return 0.f; };
					LandSafely.Set = [WeakChar](float)
					{
						if (WeakChar.IsValid())
						{
							FString Msg;
							WeakChar->TryUnstuck(Msg);
						}
					};
					LandSafely.Value = [WeakChar]()
					{
						return (WeakChar.IsValid() && WeakChar->IsGhostMode()) ? FString(TEXT("Flying")) : FString(TEXT("Grounded"));
					};
					LandSafely.ActionStatus = [WeakChar]()
					{
						return WeakChar.IsValid()
							? FString(TEXT("Landed on nearest clear ground (fly mode OFF)."))
							: FString(TEXT("No active player character."));
					};
					Fly.Rows.Add(LandSafely);
				}
				Fly.Note = TEXT("Fly controls: WASD move along view, Space up, Ctrl/C down, Shift boost. While Fly mode is ON, Photo Mode (P) also flies freely anywhere for F12 2x screenshots. Console: fly / ghost / walk.");
				Out.Add(Fly);
			}

			{
				FGroup HeroCredits{ TEXT("HERO CREDITS") };
				auto CreditGrantAction = [Session](const TCHAR* Name, const TCHAR* Label, const TCHAR* ButtonText, int32 Delta)
				{
					FRow R;
					R.Name = Name;
					R.Label = Label;
					R.Kind = ERowKind::Action;
					R.ActionText = ButtonText;
					R.Get = []() { return 0.f; };
					R.Set = [Session, Delta](float)
					{
						if (Session)
						{
							FString Msg;
							Session->DevGrantCredits(Delta, Msg, true);
						}
					};
					R.Value = [Session]()
					{
						return (Session && Session->GetCore().IsReady())
							? FString::Printf(TEXT("%d cr"), Session->GetCredits())
							: FString(TEXT("N/A"));
					};
					R.ActionStatus = [Session, Delta]()
					{
						if (!Session || !Session->GetCore().IsReady())
						{
							return FString(TEXT("Session not ready (start or continue a game first)."));
						}
						return FString::Printf(TEXT("Gave +%d cr (balance: %d cr)."), Delta, Session->GetCredits());
					};
					return R;
				};
				HeroCredits.Rows.Add(CreditGrantAction(TEXT("dev-credits-add-100"), TEXT("Give +100 credits"), TEXT("+100"), 100));
				HeroCredits.Rows.Add(CreditGrantAction(TEXT("dev-credits-add-500"), TEXT("Give +500 credits"), TEXT("+500"), 500));
				HeroCredits.Rows.Add(CreditGrantAction(TEXT("dev-credits-add-1000"), TEXT("Give +1,000 credits"), TEXT("+1,000"), 1000));
				HeroCredits.Rows.Add(CreditGrantAction(TEXT("dev-credits-add-10000"), TEXT("Give +10,000 credits"), TEXT("+10,000"), 10000));
				HeroCredits.Rows.Add(FloatSlider(TEXT("dev-credits-set"), TEXT("Set credits"), 0.f, 10000.f, 100.f / 10000.f,
					[Session]() { return (Session && Session->GetCore().IsReady()) ? float(FMath::Clamp(Session->GetCredits(), 0, 10000)) : 0.f; },
					[Session](float V)
					{
						if (Session && Session->GetCore().IsReady())
						{
							const int32 Target = FMath::Clamp(FMath::RoundToInt(V / 100.f) * 100, 0, 10000);
							if (Target != Session->GetCredits())
							{
								FString Msg;
								Session->DevSetCredits(Target, Msg, false);
							}
						}
					},
					[Session](float)
					{
						return (Session && Session->GetCore().IsReady())
							? FString::Printf(TEXT("%d cr"), Session->GetCredits())
							: FString(TEXT("N/A"));
					}));
				HeroCredits.Note = TEXT("Credits update HUD, Anchor, and save immediately. F10 console: ashfall.credits <amount> | ashfall.credits.set <amount>.");
				Out.Add(HeroCredits);
			}

			{
				FGroup Npc{ TEXT("NPCS & CROWD") };
				Npc.Rows.Add(FloatSlider(TEXT("dev-npc-speed"), TEXT("NPC walk speed"), 0.5f, 2.0f, 0.05f / 1.5f,
					[]() { return AAshfallPerson::GlobalWalkSpeedScale; },
					[](float V) { AAshfallPerson::GlobalWalkSpeedScale = V; },
					[](float V) { return FString::Printf(TEXT("%.2fx"), V); }));
				Npc.Rows.Add(BoolToggle(TEXT("dev-npc-bumps"), TEXT("Bump reactions"),
					[]() { return AAshfallPerson::bBumpReactionsEnabled; },
					[](bool B) { AAshfallPerson::bBumpReactionsEnabled = B; }));
				Npc.Rows.Add(BoolToggle(TEXT("dev-npc-freeze"), TEXT("Freeze NPCs"),
					[]() { return AAshfallPerson::bFreezeBehaviour; },
					[](bool B) { AAshfallPerson::bFreezeBehaviour = B; }));
				Out.Add(Npc);
			}

			{
				FGroup Inspector{ TEXT("DEBUG INSPECTOR") };
				Inspector.Rows.Add(BoolToggle(TEXT("dev-debug-inspector"), TEXT("Coords & Object Inspector (F8)"),
					[Ui]() { return Ui ? Ui->IsDebugInspectorOpen() : false; },
					[Ui](bool B) { if (Ui) { Ui->SetDebugInspectorOpen(B); } }));
				Inspector.Rows.Add(FloatSlider(TEXT("dev-inspector-trace-m"), TEXT("Inspector trace range"), 25.f, 500.f, 25.f / 475.f,
					[Ui]() { return Ui ? Ui->GetDebugInspectorTraceDistanceCm() / 100.f : 250.f; },
					[Ui](float M) { if (Ui) { Ui->SetDebugInspectorTraceDistanceCm(M * 100.f); } },
					[](float M) { return FString::Printf(TEXT("%.0f m"), M); }));
				{
					FRow Dump;
					Dump.Name = TEXT("dev-inspector-dump");
					Dump.Label = TEXT("Dump JSON snapshot");
					Dump.Kind = ERowKind::Action;
					Dump.ActionText = TEXT("DUMP JSON");
					Dump.Get = []() { return 0.f; };
					Dump.Set = [Ui](float) { if (Ui) { Ui->DumpDebugInspectorSnapshot(); } };
					Dump.Value = []() { return FString(TEXT("Shift+F8")); };
					Dump.ActionStatus = []() { return FString(TEXT("Inspector snapshot saved to Saved/Inspector/.")); };
					Inspector.Rows.Add(Dump);
				}
				Inspector.Note = TEXT("F8 toggles the live coordinate & raycast card in Play or Photo Mode. Shift+F8 writes Saved/Inspector/inspect-<timestamp>.json.");
				Out.Add(Inspector);
			}

			{
				FGroup Diegetic{ TEXT("DIEGETIC HUD & CINEMATICS") };
				Diegetic.Rows.Add(BoolToggle(TEXT("dev-diegetic-hud"), TEXT("Diegetic HUD Glass"),
					[Ui]() { return Ui ? Ui->IsDiegeticHudEnabled() : true; },
					[Ui](bool B) { if (Ui) { Ui->SetDiegeticHudEnabled(B); } }));
				Diegetic.Rows.Add(FloatSlider(TEXT("dev-diegetic-intensity"), TEXT("Diegetic glass intensity"), 0.f, 1.f, 0.05f,
					[Ui]() { return Ui ? Ui->GetDiegeticHudIntensity() : UAshfallUiSubsystem::DefaultDiegeticHudIntensity; },
					[Ui](float V) { if (Ui) { Ui->SetDiegeticHudIntensity(V); } },
					[](float V) { return Percent(V); }));
				{
					FRow Glitch;
					Glitch.Name = TEXT("dev-diegetic-glitch");
					Glitch.Label = TEXT("Test HUD Glitch Pulse");
					Glitch.Kind = ERowKind::Action;
					Glitch.ActionText = TEXT("PULSE");
					Glitch.Get = []() { return 0.f; };
					Glitch.Set = [Ui](float) { if (Ui) { Ui->TriggerDiegeticGlitch(0.35f, 0.20f); } };
					Glitch.Value = [Ui]()
					{
						return (Ui && Ui->GetDiegeticHudPanel())
							? FString::Printf(TEXT("%.2f"), Ui->GetDiegeticHudPanel()->GetConfig().GlitchPulse)
							: FString(TEXT("0.00"));
					};
					Glitch.ActionStatus = [Ui]()
					{
						return (Ui && Ui->IsDiegeticHudEnabled() && !FAshfallSettings::Get().bReducedMotion && !Ui->IsStartMenuOpen())
							? FString(TEXT("Triggered diegetic HUD glitch pulse."))
							: FString(TEXT("Glitch suppressed (Diegetic HUD off, Start Menu, or Reduced Motion on)."));
					};
					Diegetic.Rows.Add(Glitch);
				}
				auto BeatAction = [World](const TCHAR* Name, const TCHAR* Label, EAshfallStoryBeat Beat)
				{
					FRow R;
					R.Name = Name;
					R.Label = Label;
					R.Kind = ERowKind::Action;
					R.ActionText = TEXT("PLAY BEAT");
					R.Get = []() { return 0.f; };
					R.Set = [World, Beat](float)
					{
						if (UAshfallSequenceDirector* Dir = UAshfallSequenceDirector::Get(World))
						{
							if (Dir->IsBeatPlaying())
							{
								Dir->SkipActiveBeat();
							}
							Dir->PlayBeat(Beat, true);
						}
					};
					R.Value = [World, Beat]()
					{
						const UAshfallSequenceDirector* Dir = UAshfallSequenceDirector::Get(World);
						return (Dir && Dir->IsBeatPlaying() && Dir->GetActiveBeat() == Beat)
							? FString(TEXT("Playing"))
							: FString(TEXT("Force"));
					};
					R.ActionStatus = [World, Beat]()
					{
						const UAshfallSequenceDirector* Dir = UAshfallSequenceDirector::Get(World);
						const FString Id = UAshfallSequenceDirector::SequenceIdForBeat(Beat);
						return (Dir && Dir->IsBeatPlaying())
							? FString::Printf(TEXT("Playing story beat: %s"), *Id)
							: FString::Printf(TEXT("Could not start story beat: %s"), *Id);
					};
					return R;
				};
				Diegetic.Rows.Add(BeatAction(TEXT("dev-preview-warden-intro"), TEXT("Preview Beat: WardenIntro"), EAshfallStoryBeat::WardenIntro));
				Diegetic.Rows.Add(BeatAction(TEXT("dev-preview-span-collapse"), TEXT("Preview Beat: SpanCollapse"), EAshfallStoryBeat::SpanCollapse));
				Diegetic.Rows.Add(BeatAction(TEXT("dev-preview-warden-rescue"), TEXT("Preview Beat: WardenRescue"), EAshfallStoryBeat::WardenRescue));
				Diegetic.Note = TEXT("Diegetic glass automatically zeros on Start Menu or Reduced Motion. Preview Beats force-play even under QA bypass.");
				Out.Add(Diegetic);
			}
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
	case EAshfallSystemPage::Developer:
		Cue(EAshfallCue::SystemClose);
		if (SettingsReturn == EAshfallSystemPage::Pause)
		{
			Open(EAshfallSystemPage::Pause);
		}
		else
		{
			Open(EAshfallSystemPage::None);
			if (OnDeveloperClosed)
			{
				OnDeveloperClosed();
			}
		}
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
	case EAshfallSystemPage::Developer: BuildDeveloper(PageRoot); break;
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
	AddCommand(Column, TEXT("DEVELOPER"), TEXT("pause-developer"), [Weak]() { if (Weak.IsValid()) { Weak->SettingsReturn = EAshfallSystemPage::Pause; Weak->Open(EAshfallSystemPage::Developer); } }, 44.f, CommandFont);
	AddCommand(Column, TEXT("QUIT GAME"), TEXT("pause-quit"), [Weak]()
	{
		if (Weak.IsValid())
		{
			if (UAshfallSessionSubsystem* Session = UAshfallSessionSubsystem::Get(Weak.Get()))
			{
				Session->SaveNow(TEXT("quit"));
			}
			UKismetSystemLibrary::QuitGame(Weak.Get(), Weak->GetOwningPlayer(), EQuitPreference::Quit, false);
		}
	}, 44.f, CommandFont);

	// KEYS / CONTROLLER reference (the controls the port answers).
	const bool bControllerUi = IsGamepadActive() || IsGamepadConnected();
	UVerticalBox* Keys = WidgetTree->ConstructWidget<UVerticalBox>(UVerticalBox::StaticClass());
	AddToCanvas(Root, Keys, FAnchors(0.f, 0.f), FVector2D(0.0, 0.0), FVector2D(LargerText() ? 760.0 : 620.0, bControllerUi ? 300.0 : 280.0));
	Keys->AddChildToVerticalBox(MakeLabel(bControllerUi ? TEXT("Controller (DualSense)") : TEXT("Keys"), T::Caption, Cyan()))->SetPadding(FMargin(0.f, 0.f, 0.f, 10.f));
	const TArray<TPair<FString, FString>> Rows = bControllerUi
		? TArray<TPair<FString, FString>>{
			{ TEXT("L"), TEXT("Move (L3: Toggle sprint)") },
			{ TEXT("×"), TEXT("Jump") },
			{ TEXT("R"), TEXT("Look (R3: 1st / 3rd person)") },
			{ TEXT("□"), TEXT("Interact / Shove") },
			{ TEXT("△"), TEXT("Draw / Swap weapon (Hold: holster)") },
			{ TEXT("○"), TEXT("Dodge") },
			{ TEXT("L2 R2"), TEXT("Aim / Fire") },
			{ TEXT("L1 R1"), TEXT("Nano EMP / Overcharge") },
			{ TEXT("D-Pad"), TEXT("↑ Pip · ← Ammo · → Pack · ↓ Heal") },
			{ TEXT("Create"), TEXT("Anchor (Inventory / Map)") },
			{ TEXT("Options"), TEXT("Pause / close") } }
		: TArray<TPair<FString, FString>>{
			{ TEXT("W A S D"), TEXT("Move / Fly drone / Drive hijacked droid") }, { TEXT("Shift"), TEXT("Run / Drone boost") },
			{ TEXT("Ctrl"), TEXT("Crouch · Stealth (shrinks droid sight)") }, { TEXT("C"), TEXT("Dodge (uses Dodging skill)") },
			{ TEXT("Space"), TEXT("Jump / Drone altitude up") },
			{ TEXT("Mouse"), TEXT("Look (hold Left Alt for a pointer)") }, { TEXT("Wheel"), TEXT("Zoom / first person") },
			{ TEXT("E"), TEXT("Interact / Overload hijacked droid") }, { TEXT("I"), TEXT("Anchor / Inventory / Implants / Map") },
			{ TEXT("Tab"), TEXT("Cycle hostile target (F1: self target)") },
			{ TEXT("H"), TEXT("Lattice Override (hack & pilot droid)") }, { TEXT("B"), TEXT("Pip Stealth Breach Charge (plant / blast)") },
			{ TEXT("Y"), TEXT("Air Recon Drone (LMB acoustic lure)") }, { TEXT("Z"), TEXT("Hold for Pip radial orders") },
			{ TEXT("1 – 9"), TEXT("Hotbar / Choose a reply") }, { TEXT("Esc"), TEXT("Pause / Recall / Release") } };
	for (const TPair<FString, FString>& Row : Rows)
	{
		const FString Caps = Row.Key;
		const FString Word = Row.Value;
		Keys->AddChildToVerticalBox(MakePaint(FVector2D(600.0, 28.0), [Caps, Word](AshfallDraw::FCtx& C, FVector2f S)
		{
			TArray<FString> Parts;
			Caps.ParseIntoArray(Parts, TEXT(" "));
			float X = 0.f;
			for (const FString& Part : Parts)
			{
				if (Part == TEXT("–"))
				{
					AshfallDraw::Text(C, Part, AshfallFonts::Make(EFace::TextRegular, Larger(11.f)), FVector2f(X, 5.f), WhiteDim());
					X += 12.f;
					continue;
				}
				X += AshfallDraw::KeyCap(C, Part, FVector2f(X, 5.f), Larger(18.f), WhiteDim(), White(), Larger(10.f)) + 4.f;
			}
			const FSlateFontInfo F = FontPx(EFace::TextRegular, 11.f);
			AshfallDraw::Text(C, Word, F, FVector2f(210.f, 5.f + (Larger(18.f) - AshfallDraw::Measure(Word, F).Y) * 0.5f), WhiteDim());
		}));
	}
	UAshfallPaint* Hints = MakeHints(bControllerUi
		? TArray<TPair<FString, FString>>{ { TEXT("D-Pad"), TEXT("Navigate") }, { TEXT("×"), TEXT("Confirm") }, { TEXT("○"), TEXT("Resume") } }
		: TArray<TPair<FString, FString>>{ { TEXT("Tab"), TEXT("Select") }, { TEXT("Enter"), TEXT("Confirm") }, { TEXT("Esc"), TEXT("Resume") } }, false);
	AddToCanvas(Root, Hints, FAnchors(0.f, 1.f), FVector2D(0.0, 1.0), FVector2D(128.0, -48.0));
}

void UAshfallSystemWidget::SettingChanged(bool bNeedsRebuild)
{
	FAshfallSettings& S = FAshfallSettings::Get();
	S.Save();
	S.Apply(GetWorld());
	FAshfallSettings::Changed();
	if (UAshfallUiSubsystem* Ui = UAshfallUiSubsystem::Get(GetWorld()))
	{
		Ui->RefreshDiegeticHudState();
	}
	if (bNeedsRebuild && OnRebuildRequested)
	{
		OnRebuildRequested();
	}
}

void UAshfallSystemWidget::FillSettingsRows(UVerticalBox* Body)
{
	auto Populate = [&](const TArray<AshfallSystem::FGroup>& Groups, float RowW, float TrackX0, float TrackW, bool bDevMode)
	{
		TWeakObjectPtr<UAshfallSystemWidget> Weak(this);
		const FSlateFontInfo LabelFont = FontPx(EFace::TextRegular, 12.f, 0.f, false);
		const FSlateFontInfo ValueFont = AshfallFonts::Make(EFace::NumSemiBold, Larger(12.f));
		const FSlateFontInfo ChoiceFont = FontPx(EFace::TextRegular, 12.f, 0.f, false);
		bool bFirstGroup = true;
		for (const AshfallSystem::FGroup& Group : Groups)
		{
			Body->AddChildToVerticalBox(MakeText(Group.Heading, FontPx(EFace::CapsMedium, 10.f, 1.4f, false), Cyan()))->SetPadding(FMargin(12.f, bFirstGroup ? 12.f : 18.f, 0.f, 8.f));
			bFirstGroup = false;
			for (const AshfallSystem::FRow& Row : Group.Rows)
			{
				UAshfallButton* Button = WidgetTree->ConstructWidget<UAshfallButton>(UAshfallButton::StaticClass());
				Button->MinSize = FVector2D(RowW, Larger(bDevMode ? 36.f : 40.f));
				Button->bHoverMovesFocus = true;
				const bool bWired = bDevMode ? true : FAshfallSettings::IsWired(Row.Name);
				Button->Look = [Row, LabelFont, ValueFont, ChoiceFont, bWired, TrackX0, TrackW](AshfallDraw::FCtx& C, FVector2f S, const FAshfallButtonState& St)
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
					const float X0 = TrackX0, W = TrackW;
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
						AshfallDraw::Icon(C, TEXT("down"), P + FVector2f(W - 26.f, 7.f), FVector2f(16.f, 16.f), F > 0.5f ? CyanBright() : WhiteDim());
						break;
					}
					case AshfallSystem::ERowKind::Action:
					{
						const FVector2f P(X0, (S.Y - 26.f) * 0.5f);
						AshfallDraw::CutFrame(C, P, FVector2f(112.f, 26.f), FVector4f(4.f, 0.f, 4.f, 0.f), F > 0.5f ? BgRaised() : BgCell(), F > 0.5f ? CyanBright() : CyanDim(), LineRegular);
						C.Layer += 1;
						const FString Text = Row.ActionText.IsEmpty() ? FString(TEXT("RUN")) : Row.ActionText;
						const FVector2f TS = AshfallDraw::Measure(Text, ChoiceFont);
						AshfallDraw::Text(C, Text, ChoiceFont, P + FVector2f((112.f - TS.X) * 0.5f, (26.f - TS.Y) * 0.5f), F > 0.5f ? White() : WhiteDim());
						break;
					}
					default:
						break;
					}
					const FString Value = Row.Value ? Row.Value() : FString();
					const FVector2f VS = AshfallDraw::Measure(Value, ValueFont);
					AshfallDraw::Text(C, Value, ValueFont, FVector2f(S.X - 16.f - VS.X, (S.Y - VS.Y) * 0.5f), WhiteDim());
				};
				const AshfallSystem::FRow Captured = Row;
				Button->OnAdjust = [Weak, Captured, bDevMode](int32 Dir)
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
					if (!bDevMode && Self->SettingsTab != 1)
					{
						Self->SettingChanged(Captured.bRebuild);
					}
					return true;
				};
				Button->OnClicked = [Weak, Captured, TrackX0, bDevMode]()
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
					else if (Captured.Kind == AshfallSystem::ERowKind::Action)
					{
						Captured.Set(1.f);
						Self->Cue(EAshfallCue::SystemSelect);
						if (bDevMode && Self->StatusText)
						{
							Self->StatusLine = Captured.ActionStatus ? Captured.ActionStatus() : FString(TEXT("Action executed."));
							Self->StatusText->SetText(FText::FromString(Self->StatusLine));
						}
					}
					else
					{
						UAshfallButton* RowButton = nullptr;
						for (const TPair<FString, TWeakObjectPtr<UAshfallButton>>& Known : Self->RowButtons) { if (Known.Key == Captured.Name) { RowButton = Known.Value.Get(); } }
						const AshfallSystem::FRow Row2 = Captured;
						TWeakObjectPtr<UAshfallSystemWidget> WeakSelf(Self);
						Self->OpenPopup(RowButton, Captured.Name, Captured.Choices, FMath::RoundToInt(Captured.Get()), [WeakSelf, Row2, bDevMode](int32 Index)
						{
							Row2.Set(static_cast<float>(Index));
							if (UAshfallSystemWidget* S2 = WeakSelf.Get())
							{
								S2->Cue(EAshfallCue::SystemSelect);
								if (!bDevMode && S2->SettingsTab != 1) { S2->SettingChanged(Row2.bRebuild); }
								else { S2->StatusLine.Reset(); S2->VideoPreview.Message.Reset(); }
							}
						}, TrackX0);
						return;
					}
					if (!bDevMode && Self->SettingsTab != 1)
					{
						Self->SettingChanged(Captured.bRebuild);
					}
				};
				if (Row.Kind == AshfallSystem::ERowKind::Slider)
				{
					Button->DragRange = FVector2D(TrackX0, TrackX0 + TrackW);
					Button->OnDrag = [Weak, Captured, bDevMode](float Fraction)
					{
						if (UAshfallSystemWidget* Self = Weak.Get())
						{
							Captured.Set(Fraction);
							Self->Cue(EAshfallCue::SystemSlider);
							if (!bDevMode && Self->SettingsTab != 1)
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
	};
	if (Page == EAshfallSystemPage::Developer)
	{
		FString DevErr;
		Populate(AshfallSystem::DevGroups(DevTab, GetWorld(), &DevErr), 576.f, 224.f, 226.f, true);
		if (!DevErr.IsEmpty())
		{
			StatusLine = DevErr;
		}
	}
	else
	{
		if (Page == EAshfallSystemPage::Settings && SettingsTab == 2)
		{
			bLastDualSenseConnected = IsDualSenseConnected();
		}
		if (Page == EAshfallSystemPage::Settings && SettingsTab == 2 && bLastDualSenseConnected)
		{
			Body->AddChildToVerticalBox(MakeText(TEXT("CONTROLLER LAYOUT  //  DUALSENSE"), FontPx(EFace::CapsMedium, 10.f, 1.4f, false), Cyan()))->SetPadding(FMargin(12.f, 12.f, 0.f, 8.f));
			const FSlateFontInfo CalloutFont = FontPx(EFace::TextRegular, 10.5f, 0.f, false);
			const FSlateFontInfo SubFont = FontPx(EFace::TextRegular, 9.5f, 0.f, false);
			const FSlateFontInfo BadgeFont = FontPx(EFace::CapsSemiBold, 10.f, 0.f, false);
			const FSlateFontInfo SmallBadgeFont = FontPx(EFace::CapsSemiBold, 9.5f, 0.f, false);
			UAshfallPaint* Diagram = MakePaint(FVector2D(776.0, 408.0), [CalloutFont, SubFont, BadgeFont, SmallBadgeFont](AshfallDraw::FCtx& C, FVector2f S)
			{
				AshfallDraw::CutFrame(C, FVector2f::ZeroVector, S, FVector4f(8.f, 0.f, 8.f, 0.f), BgCell(), CyanFaint(), LineRegular);
				C.Layer += 1;

				const FVector2f ImgPos(232.f, 114.f);
				const FVector2f ImgSize(312.f, 208.f);
				if (UTexture2D* DualSense = AshfallSystem::DualSenseArt())
				{
					AshfallDraw::Texture(C, DualSense, ImgPos, ImgSize, FLinearColor::White);
				}

				C.Layer += 1;
				auto CirclePts = [](FVector2f Center, float R, int32 Steps)
				{
					TArray<FVector2f> Pts;
					Pts.Reserve(Steps);
					for (int32 I = 0; I < Steps; ++I)
					{
						const float Ang = UE_TWO_PI * static_cast<float>(I) / static_cast<float>(Steps);
						Pts.Add(Center + FVector2f(FMath::Cos(Ang) * R, FMath::Sin(Ang) * R));
					}
					return Pts;
				};
				auto Anchor = [&](float SvgX, float SvgY) -> FVector2f
				{
					return ImgPos + FVector2f((SvgX / 600.f) * ImgSize.X, (SvgY / 400.f) * ImgSize.Y);
				};
				auto BannerLeft = [&](float X0, float X1, float Y, float H)
				{
					AshfallDraw::HGradient(C, FVector2f(X0, Y), FVector2f(X1 - X0, H),
						{ { 0.f, WithAlpha(BackingRaised(), 0.f) }, { 1.f, WithAlpha(BackingRaised(), 0.88f) } });
				};
				auto BannerRight = [&](float X0, float X1, float Y, float H)
				{
					AshfallDraw::HGradient(C, FVector2f(X0, Y), FVector2f(X1 - X0, H),
						{ { 0.f, WithAlpha(BackingRaised(), 0.88f) }, { 1.f, WithAlpha(BackingRaised(), 0.f) } });
				};
				auto TriggerBadge = [&](float CX, float Y, const FString& Label, bool bTop)
				{
					const float BW = 28.f, BH = 22.f, X = CX - BW * 0.5f;
					const TArray<FVector2f> Shape = bTop
						? AshfallDraw::CutRect(FVector2f(X, Y), FVector2f(BW, BH), 4.f, 4.f, 0.f, 0.f)
						: AshfallDraw::CutRect(FVector2f(X, Y), FVector2f(BW, BH), 0.f, 0.f, 4.f, 4.f);
					AshfallDraw::FillPoly(C, Shape, WithAlpha(Backing(), 0.94f));
					AshfallDraw::Lines(C, Shape, WhiteDim(), 1.4f, true, false);
					const FVector2f M = AshfallDraw::Measure(Label, BadgeFont);
					AshfallDraw::Text(C, Label, BadgeFont, FVector2f(CX - M.X * 0.5f, Y + (BH - M.Y) * 0.5f), White());
				};
				auto PillBadge = [&](float X, float Y, float W, float H, const FString& Label)
				{
					const TArray<FVector2f> Shape = AshfallDraw::CutRect(FVector2f(X, Y), FVector2f(W, H), 2.f, 2.f, 2.f, 2.f);
					AshfallDraw::FillPoly(C, Shape, WithAlpha(Backing(), 0.94f));
					AshfallDraw::Lines(C, Shape, Cyan(), 1.2f, true, false);
					const FVector2f M = AshfallDraw::Measure(Label, SmallBadgeFont);
					AshfallDraw::Text(C, Label, SmallBadgeFont, FVector2f(X + (W - M.X) * 0.5f, Y + (H - M.Y) * 0.5f), White());
				};
				auto CircleBadge = [&](FVector2f Center, float R, const FString& Sym)
				{
					AshfallDraw::FillPoly(C, CirclePts(Center, R, 22), WithAlpha(Backing(), 0.94f));
					AshfallDraw::Lines(C, CirclePts(Center, R, 22), WhiteDim(), 1.4f, true, false);
					AshfallDraw::Lines(C, CirclePts(Center, R - 2.5f, 20), CyanDim(), 0.9f, true, false);
					if (Sym == TEXT("△"))
					{
						AshfallDraw::Lines(C, { Center + FVector2f(0.f, -5.5f), Center + FVector2f(5.5f, 4.5f), Center + FVector2f(-5.5f, 4.5f) }, White(), 1.6f, true, false);
					}
					else if (Sym == TEXT("○"))
					{
						AshfallDraw::Lines(C, CirclePts(Center, 5.2f, 16), White(), 1.6f, true, false);
					}
					else if (Sym == TEXT("×"))
					{
						AshfallDraw::Line(C, Center + FVector2f(-4.5f, -4.5f), Center + FVector2f(4.5f, 4.5f), White(), 1.6f, false);
						AshfallDraw::Line(C, Center + FVector2f(4.5f, -4.5f), Center + FVector2f(-4.5f, 4.5f), White(), 1.6f, false);
					}
					else if (Sym == TEXT("□"))
					{
						AshfallDraw::Lines(C, { Center + FVector2f(-4.5f, -4.5f), Center + FVector2f(4.5f, -4.5f), Center + FVector2f(4.5f, 4.5f), Center + FVector2f(-4.5f, 4.5f) }, White(), 1.6f, true, false);
					}
					else
					{
						const FVector2f M = AshfallDraw::Measure(Sym, BadgeFont);
						AshfallDraw::Text(C, Sym, BadgeFont, Center - M * 0.5f, White());
					}
				};
				auto Leader = [&](const TArray<FVector2f>& Pts)
				{
					AshfallDraw::Lines(C, Pts, Cyan(), 1.35f, false, true);
				};
				auto AnchorDot = [&](FVector2f P)
				{
					AshfallDraw::FillPoly(C, CirclePts(P, 3.8f, 12), WithAlpha(Halo(), 0.85f));
					AshfallDraw::FillPoly(C, CirclePts(P, 2.6f, 12), CyanBright());
				};
				auto TextRight = [&](const FString& Label, float RightX, float CenterY, const FSlateFontInfo& Font, const FLinearColor& Col)
				{
					const FVector2f M = AshfallDraw::Measure(Label, Font);
					AshfallDraw::Text(C, Label, Font, FVector2f(RightX - M.X, CenterY - M.Y * 0.5f), Col);
				};
				auto TextLeft = [&](const FString& Label, float LeftX, float CenterY, const FSlateFontInfo& Font, const FLinearColor& Col)
				{
					const FVector2f M = AshfallDraw::Measure(Label, Font);
					AshfallDraw::Text(C, Label, Font, FVector2f(LeftX, CenterY - M.Y * 0.5f), Col);
				};

				const FVector2f P_L2 = Anchor(132.f, 14.f);
				const FVector2f P_L1 = Anchor(98.f, 34.f);
				const FVector2f P_Create = Anchor(174.5f, 56.f);
				const FVector2f P_Options = Anchor(425.5f, 56.f);
				const FVector2f P_R2 = Anchor(468.f, 14.f);
				const FVector2f P_R1 = Anchor(502.f, 34.f);
				const FVector2f P_DPad = Anchor(79.f, 127.f);
				const FVector2f P_Tri = Anchor(489.5f, 85.f);
				const FVector2f P_Cir = Anchor(512.f, 146.5f);
				const FVector2f P_Cro = Anchor(470.f, 188.5f);
				const FVector2f P_Squ = Anchor(433.f, 145.5f);
				const FVector2f P_LS = Anchor(211.f, 212.f);
				const FVector2f P_RS = Anchor(389.f, 212.f);

				// Top Left: L2 / L1 (straight vertical stems)
				BannerLeft(52.f, P_L2.X - 14.f, 14.f, 22.f);
				TriggerBadge(P_L2.X, 14.f, TEXT("L2"), true);
				TextRight(TEXT("Aim / Vehicle Reverse"), P_L2.X - 22.f, 25.f, CalloutFont, White());
				Leader({ { P_L2.X, 36.f }, P_L2 });
				AnchorDot(P_L2);

				BannerLeft(34.f, P_L1.X - 14.f, 48.f, 22.f);
				TriggerBadge(P_L1.X, 48.f, TEXT("L1"), false);
				TextRight(TEXT("Nano EMP / Prev Tab"), P_L1.X - 22.f, 59.f, CalloutFont, White());
				Leader({ { P_L1.X, 70.f }, P_L1 });
				AnchorDot(P_L1);

				// Top Right: R2 / R1 (straight vertical stems)
				BannerRight(P_R2.X + 14.f, 724.f, 14.f, 22.f);
				TriggerBadge(P_R2.X, 14.f, TEXT("R2"), true);
				TextLeft(TEXT("Fire / Vehicle Gas"), P_R2.X + 22.f, 25.f, CalloutFont, White());
				Leader({ { P_R2.X, 36.f }, P_R2 });
				AnchorDot(P_R2);

				BannerRight(P_R1.X + 14.f, 742.f, 48.f, 22.f);
				TriggerBadge(P_R1.X, 48.f, TEXT("R1"), false);
				TextLeft(TEXT("Overcharge / Next Tab"), P_R1.X + 22.f, 59.f, CalloutFont, White());
				Leader({ { P_R1.X, 70.f }, P_R1 });
				AnchorDot(P_R1);

				// Top Center: Create & Options
				PillBadge(P_Create.X - 21.f, 80.f, 42.f, 18.f, TEXT("Create"));
				TextLeft(TEXT("Anchor"), P_Create.X + 27.f, 89.f, CalloutFont, White());
				Leader({ { P_Create.X, 98.f }, P_Create });
				AnchorDot(P_Create);

				PillBadge(P_Options.X - 24.f, 80.f, 48.f, 18.f, TEXT("Options"));
				TextRight(TEXT("Pause"), P_Options.X - 30.f, 89.f, CalloutFont, White());
				Leader({ { P_Options.X, 98.f }, P_Options });
				AnchorDot(P_Options);

				// Mid Left: D-Pad
				BannerLeft(22.f, 174.f, 168.f, 24.f);
				PillBadge(174.f, 171.f, 46.f, 18.f, TEXT("D-Pad"));
				TextRight(TEXT("Quick Actions"), 166.f, 180.f, CalloutFont, White());
				TextRight(TEXT("↑ Pip Radial  ·  ↓ Quick Heal"), 218.f, 203.f, SubFont, WhiteDim());
				TextRight(TEXT("← Cycle Ammo  ·  → Field Pack"), 218.f, 219.f, SubFont, WhiteDim());
				Leader({ { 220.f, 180.f }, P_DPad });
				AnchorDot(P_DPad);

				// Right Stack: Face buttons (nested 90-degree L-elbows)
				constexpr float BadgeCX = 576.f;
				constexpr float BadgeR = 12.5f;
				auto FaceRow = [&](float CY, const FString& Sym, const FString& Label, FVector2f Anc, const TArray<FVector2f>& Pts)
				{
					BannerRight(BadgeCX + 12.f, 760.f, CY - 12.f, 24.f);
					Leader(Pts);
					AnchorDot(Anc);
					CircleBadge(FVector2f(BadgeCX, CY), BadgeR, Sym);
					TextLeft(Label, BadgeCX + 20.f, CY, CalloutFont, White());
				};
				FaceRow(158.f, TEXT("△"), TEXT("Draw / Swap (Hold: Holster)"), P_Tri, { P_Tri, { BadgeCX - BadgeR, 158.f } });
				FaceRow(200.f, TEXT("○"), TEXT("Dodge / Back"), P_Cir, { P_Cir, { P_Cir.X, 200.f }, { BadgeCX - BadgeR, 200.f } });
				FaceRow(242.f, TEXT("×"), TEXT("Jump / Confirm"), P_Cro, { P_Cro, { P_Cro.X, 242.f }, { BadgeCX - BadgeR, 242.f } });
				FaceRow(284.f, TEXT("□"), TEXT("Interact / Shove"), P_Squ, { P_Squ, { P_Squ.X, 284.f }, { BadgeCX - BadgeR, 284.f } });

				// Bottom: LS & RS (straight vertical stems to thumbsticks)
				BannerLeft(136.f, P_LS.X - 12.f, 362.f, 24.f);
				Leader({ { P_LS.X, 374.f - BadgeR }, P_LS });
				AnchorDot(P_LS);
				CircleBadge(FVector2f(P_LS.X, 374.f), BadgeR, TEXT("LS"));
				TextRight(TEXT("Move · L3 Sprint"), P_LS.X - 20.f, 374.f, CalloutFont, White());

				BannerRight(P_RS.X + 12.f, 640.f, 362.f, 24.f);
				Leader({ { P_RS.X, 374.f - BadgeR }, P_RS });
				AnchorDot(P_RS);
				CircleBadge(FVector2f(P_RS.X, 374.f), BadgeR, TEXT("RS"));
				TextLeft(TEXT("Look · R3 1st / 3rd"), P_RS.X + 20.f, 374.f, CalloutFont, White());
			});
			Body->AddChildToVerticalBox(Diagram)->SetPadding(FMargin(0.f, 0.f, 0.f, 8.f));
		}
		Populate(AshfallSystem::Groups(SettingsTab), 776.f, 312.f, 320.f, false);
	}
}

void UAshfallSystemWidget::FillDevRows(UVerticalBox* Body)
{
	FillSettingsRows(Body);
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

	const bool bControllerUi = IsGamepadActive() || IsGamepadConnected();
	UAshfallPaint* Hints = MakeHints(bControllerUi
		? TArray<TPair<FString, FString>>{ { TEXT("L1 R1"), TEXT("Switch Tab") }, { TEXT("D-Pad"), TEXT("Navigate / Adjust") }, { TEXT("×"), TEXT("Confirm") }, { TEXT("○"), TEXT("Back") } }
		: TArray<TPair<FString, FString>>{ { TEXT("Tab"), TEXT("Select") }, { TEXT("← →"), TEXT("Change") }, { TEXT("Enter"), TEXT("Confirm") } }, false);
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

void UAshfallSystemWidget::BuildDeveloper(UCanvasPanel* Root)
{
	RowButtons.Reset();
	PopupRoot = nullptr;
	PopupButtons.Reset();
	TWeakObjectPtr<UAshfallSystemWidget> Weak(this);

	// Light backdrop so the live 3D world remains clearly visible on the right while tweaking sliders.
	UAshfallPaint* Shade = MakePaint(FVector2D(10.0, 10.0), [](AshfallDraw::FCtx& C, FVector2f S)
	{
		AshfallDraw::Rect(C, FVector2f::ZeroVector, S, WithAlpha(Halo(), 0.16f));
	});
	UCanvasPanelSlot* ShadeSlot = Root->AddChildToCanvas(Shade);
	ShadeSlot->SetAnchors(FAnchors(0.f, 0.f, 1.f, 1.f));
	ShadeSlot->SetOffsets(FMargin(0.f));

	const float FrameW = 640.f;
	USizeBox* Frame = WidgetTree->ConstructWidget<USizeBox>(USizeBox::StaticClass());
	Frame->SetWidthOverride(FrameW);
	Frame->SetMaxDesiredHeight(860.f);
	AddToCanvas(Root, Frame, FAnchors(0.f, 0.f), FVector2D(0.0, 0.0), FVector2D(36.0, 56.0));
	UOverlay* Overlay = WidgetTree->ConstructWidget<UOverlay>(UOverlay::StaticClass());
	Frame->SetContent(Overlay);
	Overlay->AddChildToOverlay(MakePaint(FVector2D(10.0, 10.0), [](AshfallDraw::FCtx& C, FVector2f S)
	{
		AshfallDraw::CutFrame(C, FVector2f::ZeroVector, S, FVector4f(12.f, 0.f, 12.f, 0.f), WithAlpha(BgPanelDeep(), 0.90f), CyanDim(), LineRegular);
		C.Layer += 1;
		AshfallDraw::Rect(C, FVector2f(12.f, -1.f), FVector2f(110.f, 2.f), Amber());
		AshfallDraw::Rect(C, FVector2f(24.f, 58.f), FVector2f(S.X - 48.f, 1.f), CyanFaint());
	}))->SetHorizontalAlignment(HAlign_Fill);

	UVerticalBox* Column = WidgetTree->ConstructWidget<UVerticalBox>(UVerticalBox::StaticClass());
	UOverlaySlot* ColumnSlot = Overlay->AddChildToOverlay(Column);
	ColumnSlot->SetPadding(FMargin(24.f, 0.f, 24.f, 12.f));

	UHorizontalBox* Header = WidgetTree->ConstructWidget<UHorizontalBox>(UHorizontalBox::StaticClass());
	Header->AddChildToHorizontalBox(MakeText(TEXT("DEVELOPER"), FontPx(EFace::CapsSemiBold, 15.f, 1.3f), AmberText()))->SetVerticalAlignment(VAlign_Center);
	UHorizontalBoxSlot* Sep = Header->AddChildToHorizontalBox(MakePaint(FVector2D(1.0, 20.0), [](AshfallDraw::FCtx& C, FVector2f S) { AshfallDraw::Rect(C, FVector2f::ZeroVector, S, CyanFaint()); }));
	Sep->SetPadding(FMargin(14.f, 0.f));
	Sep->SetVerticalAlignment(VAlign_Center);

	const TCHAR* TabNames[] = { TEXT("LIGHTING"), TEXT("WEATHER"), TEXT("HERO / WORLD") };
	const TCHAR* TabQa[] = { TEXT("dev-tab-lighting"), TEXT("dev-tab-weather"), TEXT("dev-tab-world") };
	for (int32 I = 0; I < 3; ++I)
	{
		const int32 Tab = I;
		const FSlateFontInfo TF = FontPx(EFace::CapsSemiBold, 11.f, 1.2f, false);
		UAshfallButton* TabButton = MakeTextButton(TabNames[I], TF, EAshfallLook::SystemTab, [Weak, Tab]()
		{
			if (UAshfallSystemWidget* Self = Weak.Get())
			{
				Self->DevTab = Tab;
				Self->StatusLine.Reset();
				Self->Cue(EAshfallCue::SystemSelect);
				Self->Build();
			}
		}, FVector2D(AshfallDraw::Measure(TabNames[I], TF).X + 18.0, 32.0));
		TabButton->Look = LookFor(EAshfallLook::SystemTab, TabNames[I], TF, FString(), FString(), [Weak, Tab]() { return Weak.IsValid() && Weak->DevTab == Tab; });
		Header->AddChildToHorizontalBox(TabButton)->SetVerticalAlignment(VAlign_Center);
		NameForQa(TabButton, TabQa[I]);
	}
	Header->AddChildToHorizontalBox(MakePaint(FVector2D(1.0, 1.0), [](AshfallDraw::FCtx&, FVector2f) {}))->SetSize(FSlateChildSize(ESlateSizeRule::Fill));
	UAshfallButton* Close = MakeTextButton(TEXT("Close"), FontPx(EFace::TextRegular, 11.f), EAshfallLook::SystemRow, [Weak]() { if (Weak.IsValid()) { Weak->Back(); } }, FVector2D(0.0, 26.0), FString(), TEXT("` / F9 / Esc"));
	Header->AddChildToHorizontalBox(Close)->SetVerticalAlignment(VAlign_Center);
	NameForQa(Close, TEXT("close"));

	USizeBox* HeaderSize = WidgetTree->ConstructWidget<USizeBox>(USizeBox::StaticClass());
	HeaderSize->SetHeightOverride(58.f);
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
	BodySize->SetMaxDesiredHeight(680.f);
	BodySize->SetContent(Scroll);
	Column->AddChildToVerticalBox(BodySize);
	FillDevRows(Body);

	UHorizontalBox* Footer = WidgetTree->ConstructWidget<UHorizontalBox>(UHorizontalBox::StaticClass());
	StatusText = MakeText(StatusLine.IsEmpty() ? FString(TEXT("` or F9 toggles this menu (F7 hides HUD · F10 console: fly / ghost / walk / credits / weather).")) : StatusLine, FontPx(EFace::TextRegular, 10.f), WhiteDim(), true);
	Footer->AddChildToHorizontalBox(StatusText)->SetSize(FSlateChildSize(ESlateSizeRule::Fill));
	NameForQa(StatusText, TEXT("dev-status"));

	UAshfallButton* Reset = MakeTextButton(TEXT("RESET DEFAULTS"), FontPx(EFace::CapsSemiBold, 10.f, 1.3f, false), EAshfallLook::SystemButton, [Weak]()
	{
		if (UAshfallSystemWidget* Self = Weak.Get())
		{
			if (AAshfallDayCycle* Day = AAshfallDayCycle::Find(Self->GetWorld()))
			{
				Day->ResetTuningToDefaults();
			}
			if (UAshfallWeatherSubsystem* Weather = UAshfallWeatherSubsystem::Get(Self->GetWorld()))
			{
				Weather->ResetToCalm(true);
				Weather->ApplyNow();
			}
			AAshfallPerson::GlobalWalkSpeedScale = 1.f;
			AAshfallPerson::bBumpReactionsEnabled = true;
			AAshfallPerson::bFreezeBehaviour = false;
			if (AAshfallCharacter* Char = AshfallSystem::FindPlayerCharacter(Self->GetWorld()))
			{
				Char->SetGhostMode(false);
				Char->SetFlySpeedCms(AAshfallCharacter::DefaultGhostSpeed);
				Char->SetDevHidePlayer(false);
			}
			if (UAshfallUiSubsystem* Ui = UAshfallUiSubsystem::Get(Self->GetWorld()))
			{
				Ui->SetDevHudHidden(false);
				Ui->SetDebugInspectorTraceDistanceCm(FAshfallDebugInspectorState::DefaultTraceDistanceCm);
				Ui->SetDiegeticHudEnabled(true);
				Ui->SetDiegeticHudIntensity(UAshfallUiSubsystem::DefaultDiegeticHudIntensity);
			}
			Self->StatusLine = TEXT("Reset developer tuning to defaults.");
			Self->Cue(EAshfallCue::SystemSelect);
			Self->Build();
		}
	}, FVector2D(130.0, 32.0));
	Footer->AddChildToHorizontalBox(Reset)->SetVerticalAlignment(VAlign_Center);
	NameForQa(Reset, TEXT("dev-reset"));

	UAshfallButton* Save = MakeTextButton(TEXT("SAVE TUNING"), FontPx(EFace::CapsSemiBold, 10.f, 1.3f, false), EAshfallLook::SystemButton, [Weak]()
	{
		if (UAshfallSystemWidget* Self = Weak.Get())
		{
			FString Path;
			if (AAshfallDayCycle* Day = AAshfallDayCycle::Find(Self->GetWorld()))
			{
				if (Day->SaveDevTuningJson(Path))
				{
					Self->StatusLine = TEXT("Saved -> ") + FPaths::GetCleanFilename(Path);
					Self->Cue(EAshfallCue::SystemSelect);
				}
				else
				{
					Self->StatusLine = TEXT("Failed writing DevLighting.json.");
					Self->Cue(EAshfallCue::Unavailable);
				}
			}
			else
			{
				Self->StatusLine = TEXT("No AAshfallDayCycle in world.");
			}
			if (Self->StatusText)
			{
				Self->StatusText->SetText(FText::FromString(Self->StatusLine));
			}
		}
	}, FVector2D(120.0, 32.0));
	Save->Look = LookFor(EAshfallLook::SystemButton, TEXT("SAVE TUNING"), FontPx(EFace::CapsSemiBold, 10.f, 1.3f, false), FString(), FString(), []() { return true; });
	Footer->AddChildToHorizontalBox(Save)->SetPadding(FMargin(8.f, 0.f, 0.f, 0.f));
	NameForQa(Save, TEXT("dev-save"));

	USizeBox* FooterSize = WidgetTree->ConstructWidget<USizeBox>(USizeBox::StaticClass());
	FooterSize->SetMinDesiredHeight(52.f);
	FooterSize->SetContent(Footer);
	Column->AddChildToVerticalBox(FooterSize)->SetPadding(FMargin(0.f, 8.f, 0.f, 0.f));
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
	if (Page == EAshfallSystemPage::Settings && SettingsTab == 2 && !PopupRoot)
	{
		const bool bDualSense = IsDualSenseConnected();
		if (bDualSense != bLastDualSenseConnected)
		{
			bLastDualSenseConnected = bDualSense;
			Build();
			return;
		}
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
	if (InKeyEvent.GetKey() == EKeys::F9 && (Page == EAshfallSystemPage::Developer || Page == EAshfallSystemPage::Pause))
	{
		if (Page == EAshfallSystemPage::Developer)
		{
			Back();
		}
		else
		{
			SettingsReturn = EAshfallSystemPage::Pause;
			Open(EAshfallSystemPage::Developer);
		}
		return FReply::Handled();
	}
	if (InKeyEvent.GetKey() == EKeys::Escape || InKeyEvent.GetKey() == EKeys::Gamepad_FaceButton_Right || InKeyEvent.GetKey() == EKeys::Gamepad_Special_Right)
	{
		if (!Back() && Page == EAshfallSystemPage::Pause && OnResume)
		{
			OnResume();
		}
		return FReply::Handled();
	}
	if (Page == EAshfallSystemPage::Settings && (InKeyEvent.GetKey() == EKeys::Gamepad_LeftShoulder || InKeyEvent.GetKey() == EKeys::Gamepad_RightShoulder))
	{
		SettingsTab = ((SettingsTab + (InKeyEvent.GetKey() == EKeys::Gamepad_RightShoulder ? 1 : 2)) % 3);
		Cue(EAshfallCue::SystemMove);
		Build();
		return FReply::Handled();
	}
	if (Page == EAshfallSystemPage::Developer && (InKeyEvent.GetKey() == EKeys::Gamepad_LeftShoulder || InKeyEvent.GetKey() == EKeys::Gamepad_RightShoulder))
	{
		DevTab = ((DevTab + (InKeyEvent.GetKey() == EKeys::Gamepad_RightShoulder ? 1 : 2)) % 3);
		StatusLine.Reset();
		Cue(EAshfallCue::SystemMove);
		Build();
		return FReply::Handled();
	}
	return Super::NativeOnKeyDown(InGeometry, InKeyEvent);
}

AshfallStations::FVideoValues UAshfallSystemWidget::VideoOf(const FAshfallSettings& S)
{
	AshfallStations::FVideoValues V;
	V.Resolution = S.Resolution; V.bFullscreen = S.bFullscreen; V.Preset = S.Preset; V.RenderScale = S.RenderScale; V.Shadows = S.Shadows;
	V.LumenQuality = S.LumenQuality; V.EffectsQuality = S.EffectsQuality;
	V.AntiAliasing = S.AntiAliasing; V.Textures = S.Textures; V.FrameLimit = S.FrameLimit; V.bPostProcessing = S.bPostProcessing; V.bVSync = S.bVSync;
	return V;
}

void UAshfallSystemWidget::SetVideo(FAshfallSettings& S, const AshfallStations::FVideoValues& V)
{
	S.Resolution = V.Resolution; S.bFullscreen = V.bFullscreen; S.Preset = V.Preset; S.RenderScale = V.RenderScale; S.Shadows = V.Shadows;
	S.LumenQuality = V.LumenQuality; S.EffectsQuality = V.EffectsQuality;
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

void UAshfallSystemWidget::OpenPopup(UAshfallButton* Row, const FString& RowName, const TArray<FString>& Choices, int32 Current, TFunction<void(int32)> Choose, float PopupX)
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
		const FVector2D Abs = RowGeo.LocalToAbsolute(FVector2D(PopupX, RowGeo.GetLocalSize().Y));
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
