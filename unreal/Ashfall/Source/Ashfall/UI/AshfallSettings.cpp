#include "UI/AshfallSettings.h"

#include "AudioDevice.h"
#include "Camera/AshfallConversationCamera.h"
#include "Core/AshfallCommandLine.h"
#include "Engine/Engine.h"
#include "Engine/UserInterfaceSettings.h"
#include "Engine/World.h"
#include "GameFramework/GameUserSettings.h"
#include "GameFramework/PlayerController.h"
#include "HAL/IConsoleManager.h"
#include "Misc/ConfigCacheIni.h"
#include "Npc/AshfallBarkDirector.h"
#include "Player/AshfallCharacter.h"

const int32 FAshfallSettings::ScaleChoices[4] = { 90, 100, 110, 125 };
const int32 FAshfallSettings::FrameLimitChoices[8] = { 0, 30, 60, 90, 120, 144, 165, 240 };
uint32 FAshfallSettings::Revision = 1;

namespace
{
	const TCHAR* Section()
	{
		static const FString Name = FAshfallCommandLine::HasSwitch(TEXT("athen-qa")) ? TEXT("Ashfall.Settings.v1.QA") : TEXT("Ashfall.Settings.v1");
		return *Name;
	}

	bool bLoaded = false;
	bool bVideoSaved = false;
}

FAshfallSettings& FAshfallSettings::Get()
{
	static FAshfallSettings Live;
	if (!bLoaded)
	{
		bLoaded = true;
		Live.Load();
	}
	return Live;
}

FAshfallSettings FAshfallSettings::Defaults()
{
	return FAshfallSettings();
}

void FAshfallSettings::Load()
{
	if (!GConfig)
	{
		return;
	}
	const TCHAR* S = Section();
	const FString& Ini = GGameUserSettingsIni;
	auto F = [&](const TCHAR* Key, float& V) { GConfig->GetFloat(S, Key, V, Ini); };
	auto B = [&](const TCHAR* Key, bool& V) { GConfig->GetBool(S, Key, V, Ini); };
	auto I = [&](const TCHAR* Key, int32& V) { GConfig->GetInt(S, Key, V, Ini); };
	F(TEXT("Master"), Master); B(TEXT("Muted"), bMuted); F(TEXT("Music"), Music); F(TEXT("Ambience"), Ambience); F(TEXT("Effects"), Effects);
	B(TEXT("ReducedMotion"), bReducedMotion); B(TEXT("BarkCaptions"), bBarkCaptions);
	F(TEXT("Sensitivity"), Sensitivity); B(TEXT("InvertY"), bInvertY); F(TEXT("CameraShake"), CameraShake); B(TEXT("HitMarkers"), bHitMarkers);
	B(TEXT("ConversationCamera"), bConversationCamera); B(TEXT("BenchGuidance"), bBenchGuidance);
	int32 ModeValue = static_cast<int32>(Mode);
	I(TEXT("InterfaceMode"), ModeValue);
	Mode = ModeValue == 0 ? EAshfallInterfaceMode::Full : EAshfallInterfaceMode::Adaptive;
	B(TEXT("LargerText"), bLargerText); I(TEXT("InterfaceScale"), ScalePercent);
	B(TEXT("MinimapHeadingUp"), bMinimapHeadingUp); I(TEXT("MinimapZoom"), MinimapZoom);
	bVideoSaved = GConfig->GetInt(S, TEXT("Preset"), Preset, Ini);
	I(TEXT("RenderScale"), RenderScale); I(TEXT("Shadows"), Shadows); I(TEXT("LumenQuality"), LumenQuality); I(TEXT("EffectsQuality"), EffectsQuality);
	I(TEXT("AntiAliasing"), AntiAliasing); I(TEXT("Textures"), Textures);
	B(TEXT("PostProcessing"), bPostProcessing); B(TEXT("VSync"), bVSync); I(TEXT("FrameLimit"), FrameLimit); B(TEXT("Fullscreen"), bFullscreen);
	I(TEXT("ResolutionX"), Resolution.X); I(TEXT("ResolutionY"), Resolution.Y);

	Master = FMath::Clamp(Master, 0.f, 1.f); Music = FMath::Clamp(Music, 0.f, 1.f);
	Ambience = FMath::Clamp(Ambience, 0.f, 1.f); Effects = FMath::Clamp(Effects, 0.f, 1.f);
	Sensitivity = FMath::Clamp(Sensitivity, 0.25f, 3.f); CameraShake = FMath::Clamp(CameraShake, 0.f, 1.f);
	ScalePercent = SnapScale(ScalePercent, FIntPoint(1920, 1080));
	MinimapZoom = FMath::Clamp(MinimapZoom, 0, 2);
	RenderScale = FMath::Clamp(RenderScale, 50, 100); Shadows = FMath::Clamp(Shadows, 0, 3);
	LumenQuality = FMath::Clamp(LumenQuality, 0, 3); EffectsQuality = FMath::Clamp(EffectsQuality, 0, 3);
	AntiAliasing = FMath::Clamp(AntiAliasing, 0, 2); Textures = FMath::Clamp(Textures, 0, 2); Preset = FMath::Clamp(Preset, 0, 3);
}

void FAshfallSettings::Save() const
{
	if (!GConfig)
	{
		return;
	}
	const TCHAR* S = Section();
	const FString& Ini = GGameUserSettingsIni;
	GConfig->SetFloat(S, TEXT("Master"), Master, Ini); GConfig->SetBool(S, TEXT("Muted"), bMuted, Ini);
	GConfig->SetFloat(S, TEXT("Music"), Music, Ini); GConfig->SetFloat(S, TEXT("Ambience"), Ambience, Ini); GConfig->SetFloat(S, TEXT("Effects"), Effects, Ini);
	GConfig->SetBool(S, TEXT("ReducedMotion"), bReducedMotion, Ini); GConfig->SetBool(S, TEXT("BarkCaptions"), bBarkCaptions, Ini);
	GConfig->SetFloat(S, TEXT("Sensitivity"), Sensitivity, Ini); GConfig->SetBool(S, TEXT("InvertY"), bInvertY, Ini);
	GConfig->SetFloat(S, TEXT("CameraShake"), CameraShake, Ini); GConfig->SetBool(S, TEXT("HitMarkers"), bHitMarkers, Ini);
	GConfig->SetBool(S, TEXT("ConversationCamera"), bConversationCamera, Ini); GConfig->SetBool(S, TEXT("BenchGuidance"), bBenchGuidance, Ini);
	GConfig->SetInt(S, TEXT("InterfaceMode"), static_cast<int32>(Mode), Ini); GConfig->SetBool(S, TEXT("LargerText"), bLargerText, Ini);
	GConfig->SetInt(S, TEXT("InterfaceScale"), ScalePercent, Ini); GConfig->SetBool(S, TEXT("MinimapHeadingUp"), bMinimapHeadingUp, Ini);
	GConfig->SetInt(S, TEXT("MinimapZoom"), MinimapZoom, Ini);
	GConfig->SetInt(S, TEXT("Preset"), Preset, Ini); GConfig->SetInt(S, TEXT("RenderScale"), RenderScale, Ini);
	GConfig->SetInt(S, TEXT("Shadows"), Shadows, Ini); GConfig->SetInt(S, TEXT("LumenQuality"), LumenQuality, Ini); GConfig->SetInt(S, TEXT("EffectsQuality"), EffectsQuality, Ini);
	GConfig->SetInt(S, TEXT("AntiAliasing"), AntiAliasing, Ini);
	GConfig->SetInt(S, TEXT("Textures"), Textures, Ini); GConfig->SetBool(S, TEXT("PostProcessing"), bPostProcessing, Ini);
	GConfig->SetBool(S, TEXT("VSync"), bVSync, Ini); GConfig->SetInt(S, TEXT("FrameLimit"), FrameLimit, Ini);
	GConfig->SetBool(S, TEXT("Fullscreen"), bFullscreen, Ini);
	GConfig->SetInt(S, TEXT("ResolutionX"), Resolution.X, Ini); GConfig->SetInt(S, TEXT("ResolutionY"), Resolution.Y, Ini);
	GConfig->Flush(false, Ini);
	bVideoSaved = true;
}

int32 FAshfallSettings::SnapScale(int32 Percent, FIntPoint WindowSize)
{
	int32 Best = 100;
	for (int32 Choice : ScaleChoices)
	{
		if (FMath::Abs(Choice - Percent) < FMath::Abs(Best - Percent))
		{
			Best = Choice;
		}
	}
	if (WindowSize.X > 0 && (WindowSize.X < 1500 || WindowSize.Y < 900))
	{
		Best = FMath::Max(Best, 100);
	}
	return Best;
}

bool FAshfallSettings::IsWired(const FString& Row)
{
	// Rows with no Unreal effect yet (no minimap in the port).
	static const TSet<FString> Inert = {
		TEXT("minimap-orientation"), TEXT("minimap-zoom") };
	return !Inert.Contains(Row);
}

void FAshfallSettings::Apply(UWorld* World) const
{
	// Sound: the master volume is the audio device's transient primary volume (Unity AudioListener.volume). Interface
	// cues read InterfaceVolume() (Effects only, avoiding master^2 double-scaling on top of the device volume).
	if (World)
	{
		if (FAudioDeviceHandle Device = World->GetAudioDevice())
		{
			Device->SetTransientPrimaryVolume(bMuted ? 0.f : Master);
		}
		if (UAshfallBarkDirector* Barks = World->GetSubsystem<UAshfallBarkDirector>())
		{
			Barks->bCaptionsEnabled = bBarkCaptions;
		}
		if (APlayerController* PC = World->GetFirstPlayerController())
		{
			if (AAshfallCharacter* Character = Cast<AAshfallCharacter>(PC->GetPawn()))
			{
				Character->SensitivityScale = Sensitivity;
				Character->bInvertY = bInvertY;
				if (UAshfallConversationCamera* Conversation = Character->GetConversationCamera())
				{
					Conversation->bFramingEnabled = bConversationCamera;
				}
			}
		}
	}
	// Interface Scale: UMG's DPI curve times ApplicationScale (every screen-space widget; nothing else uses UMG).
	if (UUserInterfaceSettings* UiSettings = GetMutableDefault<UUserInterfaceSettings>())
	{
		UiSettings->ApplicationScale = ScalePercent / 100.f;
	}
	if (bVideoSaved && !FAshfallCommandLine::HasSwitch(TEXT("athen-qa")))
	{
		ApplyVideo();
	}
}

void FAshfallSettings::ApplyVideo() const
{
	UGameUserSettings* User = GEngine ? GEngine->GetGameUserSettings() : nullptr;
	if (!User)
	{
		return;
	}
	if (Resolution.X > 0 && Resolution.Y > 0)
	{
		User->SetScreenResolution(Resolution);
	}
	User->SetFullscreenMode(bFullscreen ? EWindowMode::WindowedFullscreen : EWindowMode::Windowed);
	User->SetVSyncEnabled(bVSync);
	User->SetFrameRateLimit(bVSync ? 0.f : static_cast<float>(FrameLimit));
	if (Preset < 3)
	{
		// Low / Medium / High as scalability levels 1 / 2 / 3 (Epic), like Unity's three quality presets.
		User->SetOverallScalabilityLevel(Preset + 1);
	}
	User->SetShadowQuality(Shadows);
	User->SetGlobalIlluminationQuality(LumenQuality);
	User->SetReflectionQuality(LumenQuality);
	User->SetVisualEffectQuality(EffectsQuality);
	User->SetTextureQuality(3 - Textures);
	User->SetPostProcessingQuality(bPostProcessing ? 3 : 0);
	User->SetResolutionScaleNormalized((RenderScale - 50) / 50.f);
	User->ApplySettings(false);
	// Anti-aliasing method: 0 none, 1 FXAA, 4 TSR (the port's default).
	if (IConsoleVariable* Aa = IConsoleManager::Get().FindConsoleVariable(TEXT("r.AntiAliasingMethod")))
	{
		Aa->Set(AntiAliasing == 0 ? 0 : (AntiAliasing == 1 ? 1 : 4), ECVF_SetByGameSetting);
	}
	if (IConsoleVariable* Sp = IConsoleManager::Get().FindConsoleVariable(TEXT("r.ScreenPercentage")))
	{
		Sp->Set(static_cast<float>(RenderScale), ECVF_SetByGameSetting);
	}
	if (IConsoleVariable* MaxFps = IConsoleManager::Get().FindConsoleVariable(TEXT("t.MaxFPS")))
	{
		MaxFps->Set(bVSync ? 0.f : static_cast<float>(FrameLimit), ECVF_SetByGameSetting);
	}
}
