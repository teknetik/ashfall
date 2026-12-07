// In-game Coordinate & Object Inspector debug overlay (F8 toggle, Shift+F8 JSON snapshot dump).
// Defaults OFF at startup and stays HitTestInvisible so gameplay, Photo Mode, and QA screens are unaffected.
#pragma once

#include "CoreMinimal.h"
#include "Components/SceneComponent.h"
#include "UI/AshfallWidgetBase.h"
#include "AshfallDebugInspectorWidget.generated.h"

class APlayerController;
class FJsonObject;
class UAshfallPaint;
class UCanvasPanel;
class UWorld;

/** Persistent toggle & trace configuration shared between UAshfallUiSubsystem and UAshfallDebugInspectorWidget. */
struct ASHFALL_API FAshfallDebugInspectorState
{
	static constexpr float DefaultTraceDistanceCm = 25000.f;
	static constexpr float MinTraceDistanceCm = 2500.f;
	static constexpr float MaxTraceDistanceCm = 100000.f;

	bool bEnabled = false;
	float TraceDistanceCm = DefaultTraceDistanceCm;

	bool IsEnabled() const { return bEnabled; }
	void SetEnabled(bool bInEnabled) { bEnabled = bInEnabled; }
	bool Toggle() { bEnabled = !bEnabled; return bEnabled; }
	void SetTraceDistanceCm(float InDistanceCm)
	{
		TraceDistanceCm = FMath::Clamp(InDistanceCm, MinTraceDistanceCm, MaxTraceDistanceCm);
	}
};

/** Snapshot of camera, player, environment, performance, and center-screen visibility trace target. */
struct ASHFALL_API FAshfallDebugInspectorSnapshot
{
	FString TimestampIso;
	float TraceDistanceCm = FAshfallDebugInspectorState::DefaultTraceDistanceCm;

	// Camera & environment
	FVector CameraPosCm = FVector::ZeroVector;
	FRotator CameraRotDeg = FRotator::ZeroRotator;
	float CameraHorizontalFovDeg = 90.f;
	float CameraVerticalFovDeg = 58.7f;
	bool bPhotoMode = false;
	FString DistrictOrRegion = TEXT("THE WARD");
	float ClockHour = 13.f;
	bool bClockPaused = false;
	FString Weather = TEXT("CALM");
	float Fps = 0.f;
	float FrameMs = 0.f;
	float GpuMs = -1.f;

	// Player
	bool bHasPlayer = false;
	FVector PlayerPosCm = FVector::ZeroVector;
	float PlayerUeYawDeg = 0.f;
	float PlayerUnityYawDeg = 0.f;
	FVector PlayerUnityPosM = FVector::ZeroVector;

	// Center-screen trace
	bool bHasHit = false;
	FString ActorLabel;
	FString ActorName;
	FString ActorClass;
	FString ComponentName;
	FString ComponentClass;
	FString Mobility = TEXT("Static");
	FString MeshPath;
	bool bIsInstancedMesh = false;
	int32 IsmInstanceIndex = INDEX_NONE;
	int32 IsmInstanceCount = 0;
	FVector IsmInstancePosCm = FVector::ZeroVector;
	FRotator IsmInstanceRotDeg = FRotator::ZeroRotator;
	TArray<FString> MaterialPaths;
	FVector ActorPosCm = FVector::ZeroVector;
	FRotator ActorRotDeg = FRotator::ZeroRotator;
	FVector ActorScale = FVector::OneVector;
	FVector BoundsCm = FVector::ZeroVector;
	FVector HitPosCm = FVector::ZeroVector;
	FVector HitNormal = FVector::UpVector;
	float HitDistanceM = 0.f;
	FString PhysMatName = TEXT("None");
	TArray<FString> ActorTags;
};

enum class EAshfallInspectorLineKind : uint8
{
	Section,
	Row,
	Muted
};

struct ASHFALL_API FAshfallDebugInspectorLine
{
	EAshfallInspectorLineKind Kind = EAshfallInspectorLineKind::Row;
	FString Label;
	FString Value;
};

/** Pure formatting, projection, and JSON serialization helpers for the Coordinate & Object Inspector. */
struct ASHFALL_API FAshfallDebugInspectorMath
{
	/** Converts Unreal world coordinates (cm) to Unity coordinates (m). */
	static FVector UnrealToUnity(const FVector& UnrealCm);
	/** Converts Unreal yaw (deg) to Unity yaw (deg). */
	static float UnrealYawToUnity(float UnrealYawDeg);

	static FString FormatVectorCm(const FVector& VecCm);
	static FString FormatVectorMetres(const FVector& VecM);
	static FString FormatRotatorDeg(const FRotator& RotDeg);
	static FString FormatBoundsCm(const FVector& BoundsSizeCm);
	static FString FormatClock(float Hour);
	static FString MobilityToString(EComponentMobility::Type Mobility);
	static FString RegionFallbackForUnreal(const FVector& UnrealCm);
	static FString TrimAssetPath(const FString& AssetPath, int32 MaxChars = 64);

	static FString BuildSnapshotFilename(const FDateTime& Timestamp);
	static FString BuildSnapshotFilePath(const FDateTime& Timestamp);

	static TArray<FAshfallDebugInspectorLine> FormatDisplayLines(const FAshfallDebugInspectorSnapshot& Snap);
	static TArray<FString> FormatOverlayLines(const FAshfallDebugInspectorSnapshot& Snap);

	static TSharedRef<FJsonObject> ToJsonObject(const FAshfallDebugInspectorSnapshot& Snap);
	static FString ToJsonString(const FAshfallDebugInspectorSnapshot& Snap);
};

/**
 * Compact top-left monospace inspector card + 6 px center-screen crosshair reticle.
 * Always HitTestInvisible so it never intercepts mouse clicks in Play or Photo Mode.
 */
UCLASS()
class ASHFALL_API UAshfallDebugInspectorWidget : public UAshfallWidgetBase
{
	GENERATED_BODY()

public:
	void SetInspectorEnabled(bool bInEnabled);
	bool IsInspectorEnabled() const { return State.IsEnabled(); }
	void SetTraceDistanceCm(float InDistanceCm) { State.SetTraceDistanceCm(InDistanceCm); }
	float GetTraceDistanceCm() const { return State.TraceDistanceCm; }
	void NotifySnapshotSaved(const FString& SavedPath);

	/** Captures a live snapshot from World/PC (safe to call even when the overlay is hidden). */
	static FAshfallDebugInspectorSnapshot CaptureSnapshot(UWorld* World, APlayerController* PC, float TraceDistanceCm = FAshfallDebugInspectorState::DefaultTraceDistanceCm, float SmoothedFps = 0.f, float SmoothedFrameMs = 0.f);
	/** Captures and writes a JSON snapshot under Saved/Inspector/inspect-<timestamp>.json. */
	static bool DumpSnapshotToFile(UWorld* World, APlayerController* PC, float TraceDistanceCm, FString* OutSavedPath = nullptr);

protected:
	virtual void NativeOnInitialized() override;
	virtual void NativeTick(const FGeometry& MyGeometry, float InDeltaTime) override;

private:
	void PaintInspector(AshfallDraw::FCtx& C, FVector2f Size) const;
	static FString ResolveDistrictOrRegion(const UWorld* World, const FVector& CameraUnrealCm);

	UPROPERTY(Transient) TObjectPtr<UCanvasPanel> Root;
	UPROPERTY(Transient) TObjectPtr<UAshfallPaint> Canvas;

	FAshfallDebugInspectorState State;
	FAshfallDebugInspectorSnapshot Snapshot;
	float SmoothedFrameMs = 16.667f;
	float SmoothedFps = 60.f;
	FString SavedNotice;
	double SavedNoticeUntil = 0.0;
};
