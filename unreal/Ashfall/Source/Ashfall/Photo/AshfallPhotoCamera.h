// Photo mode's camera (Unity Camera/PhotoMode.cs): a free camera that flies from the current view (WASD along the
// view, Space/E rise, C/Q fall, Shift fast, Ctrl slow, mouse look, wheel zoom, R resets), stays within 15 m of the
// colonist's head and slides along what it hits (0.2 m sphere on the camera channel), applies the panel's lens
// (field of view, roll, depth of field with focus and aperture, exposure), the colonist's visibility and the time of
// day, and captures F12 / left click (cursor locked) to Ashfall_yyyyMMdd_HHmmss.png plus the 2x supersampled copy.
// Everything it changed is restored on close (Unity's restore ledger: view, colonist, time of day).
// The panel itself is the stations agent's UAshfallPhotoWidget (UI/Stations/AshfallOverlayWidgets); its keys (arrows,
// Enter, F12, H, P/Esc) stay with it. Input for the flight is read by a Slate input pre-processor, because the game is
// paused and the gameplay mapping is off while the page is up.
#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "AshfallPhotoCamera.generated.h"

class UCameraComponent;
class UAshfallPhotoWidget;
class FAshfallPhotoInput;

UCLASS(NotPlaceable, Transient)
class ASHFALL_API AAshfallPhotoCamera : public AActor
{
	GENERATED_BODY()

public:
	AAshfallPhotoCamera();

	/** Unity PhotoMode fields (interact.json "photo"). */
	float MoveSpeed = 3.f, FastMultiplier = 4.f, SlowMultiplier = .25f, MaxDistance = 15.f, CollisionRadius = .2f, ZoomStep = 2.f, DefaultAperture = 4.f;
	int32 Supersample = 2;
	FString FolderName = TEXT("Ashfall");

	bool IsActive() const { return bActive; }
	/** Takes the view from the player's camera. Widget = the open photo panel. */
	void Begin(UAshfallPhotoWidget* InWidget);
	/** Gives everything back (view, colonist, hour, input). */
	void End();
	/** Starts a capture (1x now, the supersampled copy after); OutPath = the 1x file. False while one runs. */
	bool StartCapture(FString& OutPath);
	bool IsCapturing() const { return CaptureStage != 0; }

	/** QA: drive the camera without the mouse (Unity space metres / Unity yaw-pitch degrees). */
	void QaMove(const FVector2D& Move, float Vertical, float Seconds) { QaMoveValue = Move; QaVertical = Vertical; QaSeconds = Seconds; }
	FVector PositionUnity() const;
	float YawUnity() const;
	float PitchUnity() const { return Pitch; }
	FVector StartUnity() const { return StartPositionUnity; }
	FString LastPath, LastSupersampledPath, LastError;
	int32 Captures = 0;
	float AppliedFovHorizontal = 0.f;
	bool bDepthOfFieldApplied = false;

	virtual void Tick(float DeltaSeconds) override;

protected:
	virtual void EndPlay(const EEndPlayReason::Type Reason) override;

private:
	friend class FAshfallPhotoInput;
	void Fly(float Dt);
	FVector Sweep(const FVector& From, const FVector& To) const;
	void ApplyLens();
	void ApplyColonist(bool bVisible);
	void TickCapture();
	FString OutputFolder() const;
	void ResetView();

	UPROPERTY(VisibleAnywhere) TObjectPtr<UCameraComponent> Lens;
	TWeakObjectPtr<UAshfallPhotoWidget> Widget;
	TSharedPtr<FAshfallPhotoInput> Input;
	TWeakObjectPtr<AActor> ViewBefore;
	TArray<TPair<TWeakObjectPtr<class UPrimitiveComponent>, bool>> ColonistHidden;   // component, was hidden
	bool bActive = false;
	bool bColonistShown = true;
	bool bCursorReleased = false;
	bool bOrbitMode = false;
	float OrbitDistance = 320.f;
	float Yaw = 0.f, Pitch = 0.f;           // Unreal control rotation (degrees)
	FVector StartLocation = FVector::ZeroVector;
	FRotator StartRotation = FRotator::ZeroRotator;
	float StartFovVertical = 50.f;
	FVector StartPositionUnity = FVector::ZeroVector;
	float HourBefore = -1.f, AppliedHour = -1.f;
	// capture: 0 idle, 1 waiting for the 1x file, 2 waiting for the supersampled file
	int32 CaptureStage = 0;
	double CaptureStarted = 0.0;
	FString PendingStem;
	FVector2D QaMoveValue = FVector2D::ZeroVector;
	float QaVertical = 0.f, QaSeconds = 0.f;
};
