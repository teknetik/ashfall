// Player settings (Unity GameSettings: SoundOptions, ControlOptions, InterfaceOptions, VideoOptions, plus the separate
// ReducedMotion, BarkCaptions and BenchGuidance keys), persisted in GameUserSettings.ini section [Ashfall.Settings.v1]
// ([Ashfall.Settings.v1.QA] when the game runs with --athen-qa, as Unity kept a QA prefix so checks never touch the
// player's own settings). Apply() pushes each value to whatever the Unreal side has for it; the rows that have no
// Unreal effect yet are listed by IsWired() so the Settings screen can say so.
#pragma once

#include "CoreMinimal.h"

class UWorld;

enum class EAshfallInterfaceMode : uint8 { Full, Adaptive };

struct ASHFALL_API FAshfallSettings
{
	// Sound (0..1)
	float Master = 1.f;
	bool bMuted = false;
	float Music = 0.25f;
	float Ambience = 1.f;
	float Effects = 1.f;
	bool bReducedMotion = false;
	bool bBarkCaptions = true;

	// Controls
	float Sensitivity = 1.f;      // 0.25 .. 3
	bool bInvertY = false;
	float CameraShake = 1.f;
	bool bHitMarkers = true;
	bool bConversationCamera = true;
	bool bBenchGuidance = true;

	// Interface
	EAshfallInterfaceMode Mode = EAshfallInterfaceMode::Adaptive;
	bool bLargerText = false;
	int32 ScalePercent = 100;     // 90 / 100 / 110 / 125
	bool bMinimapHeadingUp = false;
	int32 MinimapZoom = 1;        // 0 close, 1 standard, 2 wide

	// Video (applied through UGameUserSettings and scalability)
	FIntPoint Resolution = FIntPoint(0, 0);   // 0 = keep the current
	bool bFullscreen = false;
	int32 Preset = 2;             // 0 Low, 1 Medium, 2 High, 3 Custom
	int32 RenderScale = 100;      // 50..100 (TSR r.ScreenPercentage)
	int32 Shadows = 3;            // 0..3
	int32 LumenQuality = 2;       // 0..3 (GI & Reflections scalability)
	int32 EffectsQuality = 2;     // 0..3 (Visual Effects scalability)
	int32 AntiAliasing = 2;       // 0 Off, 1 FXAA (stands in for SMAA), 2 Temporal (TSR), 3 MSAA (not offered by the deferred renderer)
	int32 Textures = 0;           // 0 Full, 1 Half, 2 Quarter
	bool bPostProcessing = true;
	bool bVSync = false;
	int32 FrameLimit = 60;        // 0 = unlimited

	static const int32 ScaleChoices[4];
	static const int32 FrameLimitChoices[8];

	/** The live settings (loaded on first use). */
	static FAshfallSettings& Get();
	/** Defaults as Unity ships them. */
	static FAshfallSettings Defaults();

	void Load();
	void Save() const;
	/** Pushes every value to the game (audio, character, camera, bark captions, DPI scale, video). */
	void Apply(UWorld* World) const;
	/** Video only (Apply calls it); separate so the preview can revert. */
	void ApplyVideo() const;
	/** Effective interface effects volume (effects only; the audio device already applies Master). */
	float InterfaceVolume() const { return bMuted ? 0.f : Effects; }
	/** Snaps a percentage to the allowed Interface Scale values, at least 100 on windows smaller than 1500 x 900. */
	static int32 SnapScale(int32 Percent, FIntPoint WindowSize);

	/** Whether a settings row (Unity element name) changes anything in the Unreal build yet. */
	static bool IsWired(const FString& RowName);

	/** Bumped on every change; widgets compare it to rebuild. */
	static uint32 Revision;
	static void Changed() { ++Revision; }
};
