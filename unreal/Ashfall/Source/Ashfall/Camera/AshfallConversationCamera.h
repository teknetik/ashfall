// Conversation camera (Unity Camera/ConversationCamera.cs and ConversationFraming, 19 Nov 2026). While a dialogue or
// counter is open the follow camera's gameplay pose is eased to an over-the-shoulder framing: the NPC's head on a thirds
// line, the player's shoulder in the foreground. Too close or walled in, the shot falls back to the player's eye line
// (the body is hidden then). It never changes the follow camera's yaw, pitch or boom, so blending out returns exactly to
// the gameplay view. First person keeps the plain view. A mild depth of field comes with it.
// Space: the framing math works in Unity space (metres, +Y up, vertical FOV) so it reads like the C#; the component
// converts at the edges.
#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "AshfallConversationCamera.generated.h"

struct FMinimalViewInfo;
class UCineCameraComponent;

/** Unity ConversationFraming (pure). */
struct ASHFALL_API FAshfallConversationFraming
{
	struct FShot
	{
		float FieldOfView = 40.f;   // vertical, degrees
		float Back = 1.25f;
		float Height = .05f;
		float MaxShoulder = .75f;
		FVector2D NpcViewport = FVector2D(.667f, .635f);
		float PlayerViewportX = .27f;
		float MinDepth = .8f;
	};
	struct FPose
	{
		FVector Position = FVector::ZeroVector;
		FQuat Rotation = FQuat::Identity;   // Unity rotation (camera looks along +Z)
		float Shoulder = 0.f;
	};
	static float ShoulderOffset(float Back, float Depth, float NpcNdcX, float PlayerNdcX, float TanHalfHorizontal, float MaxShoulder);
	static float Separation(float Shoulder, float Back, float Depth);
	static FQuat Aim(const FVector& From, const FVector& Target, const FVector2D& Viewport, float VerticalFov, float Aspect);
	static FPose Solve(const FVector& PlayerHead, const FVector& NpcHead, float Side, const FShot& Shot, float Aspect);
	static FPose SolveUnreal(const FVector& PlayerHeadCm, const FVector& NpcHeadCm, float Side, const FShot& Shot, float Aspect);
	static bool TooClose(const FVector& PlayerHead, const FVector& NpcHead, float MinSeparation);
	static bool TooTight(float Clear, float Full, float MinClearance, float MinFraction);
	static FVector PullIn(const FVector& Pivot, const FVector& Desired, float HitDistance, float Margin, float& OutDistance);
	static float StepWeight(float Weight, bool bOn, float DeltaTime, float Seconds, bool bCut);
	static float Ease(float Weight);
	/** Computes physical focal length (mm) matching VerticalFovDeg on SensorHeightMm. */
	static float FocalLengthFromVerticalFovMm(float VerticalFovDeg, float SensorHeightMm = 20.25f);
	/** Unity Quaternion.Euler(x, y, 0) (degrees). */
	static FQuat UnityEuler(float X, float Y);
};

UCLASS(ClassGroup = (Ashfall), meta = (BlueprintSpawnableComponent))
class ASHFALL_API UAshfallConversationCamera : public UActorComponent
{
	GENERATED_BODY()

public:
	UAshfallConversationCamera();

	UPROPERTY(EditAnywhere, Category = "Ashfall|Conversation") bool bFramingEnabled = true;
	UPROPERTY(EditAnywhere, Category = "Ashfall|Conversation") float PlayerHeadHeight = 1.58f;
	UPROPERTY(EditAnywhere, Category = "Ashfall|Conversation") float NpcHeadFallback = 1.6f;
	UPROPERTY(EditAnywhere, Category = "Ashfall|Conversation") float HeadSmoothing = .25f;
	UPROPERTY(EditAnywhere, Category = "Ashfall|Conversation") float SweepRadius = .18f;
	UPROPERTY(EditAnywhere, Category = "Ashfall|Conversation") float WallMargin = .05f;
	UPROPERTY(EditAnywhere, Category = "Ashfall|Conversation") float MinClearance = .35f;
	UPROPERTY(EditAnywhere, Category = "Ashfall|Conversation") float MinShotFraction = .75f;
	UPROPERTY(EditAnywhere, Category = "Ashfall|Conversation") float MinSeparation = 1.2f;
	UPROPERTY(EditAnywhere, Category = "Ashfall|Conversation") float EyeLineDistance = 1.3f;
	UPROPERTY(EditAnywhere, Category = "Ashfall|Conversation") float NpcClearance = .5f;
	UPROPERTY(EditAnywhere, Category = "Ashfall|Conversation") float BlendSeconds = .6f;
	UPROPERTY(EditAnywhere, Category = "Ashfall|Conversation") bool bDepthOfField = true;
	UPROPERTY(EditAnywhere, Category = "Ashfall|Conversation") float Aperture = 2.8f;
	UPROPERTY(EditAnywhere, Category = "Ashfall|Conversation") bool bUseCineOptics = true;
	UPROPERTY(EditAnywhere, Category = "Ashfall|Conversation") float FocusTrackingSmoothTime = 0.12f;
	UPROPERTY(EditAnywhere, Category = "Ashfall|Conversation") float SensorWidthMm = 36.f;
	UPROPERTY(EditAnywhere, Category = "Ashfall|Conversation") float SensorHeightMm = 20.25f;
	UPROPERTY(EditAnywhere, Category = "Ashfall|Conversation") int32 DiaphragmBladeCount = 7;
	FAshfallConversationFraming::FShot Shot;

	/** Optional physical CineCameraComponent used to evaluate filmback/lens/bokeh post-process settings. */
	void SetCineCamera(UCineCameraComponent* InCineCamera);

	/**
	 * Called from the character's CalcCamera with the gameplay view it is about to use (Unreal space). Eases it toward the
	 * conversation framing; returns the eased weight (0 = untouched).
	 */
	float Compose(float DeltaSeconds, const FVector& PlayerFeetUnreal, bool bFirstPersonView, FMinimalViewInfo& InOutView);

	/** Yaw (Unreal degrees) the player should turn to while framing, or unset. */
	TOptional<float> GetTalkYaw() const { return TalkYaw; }

	/** Immediately cancels conversation framing and clears subject/talk-yaw state. */
	void ResetFraming();

	// QA
	float GetWeight() const { return Weight; }
	bool IsActive() const { return Weight > 0.f; }
	bool IsFraming() const { return Weight > 0.f && !bFirstPerson; }
	bool IsEyeLine() const { return Weight > 0.f && !bFirstPerson && bEyeFallback; }
	bool HidesPlayer() const { return Weight > .5f && !bFirstPerson && bEyeFallback; }
	float GetSide() const { return Side; }
	float GetShotFraction() const { return ShotFraction; }
	float GetFocusDistance() const { return FocusDistance; }
	float GetCurrentFocalLengthMm() const { return CurrentFocalLengthMm; }
	float GetCurrentAperture() const { return CurrentAperture; }
	bool IsCineOpticsActive() const { return bUseCineOptics && bDepthOfField && Weight > 0.f; }
	AActor* GetSubject() const { return Subject.Get(); }
	/** The NPC head point being framed (Unity space, metres). */
	FVector GetSubjectHeadUnity() const { return SmoothedHead; }

private:
	void Begin(AActor* Npc, const FVector& PlayerFeet, const FVector& CameraPosition, bool bFirstPersonView);
	void Suspend();
	FAshfallConversationFraming::FPose ShoulderPose(const FVector& Pivot, const FVector& NpcHead, bool& bOutFallback);
	FVector Sweep(const FVector& Pivot, const FVector& Desired, float& OutDistance) const;
	FVector HeadPosition() const;

	TWeakObjectPtr<UCineCameraComponent> CineCamera;
	TWeakObjectPtr<AActor> Subject;
	float Weight = 0.f;
	float Side = 1.f;
	bool bFirstPerson = false;
	bool bEyeFallback = false;
	FVector SmoothedHead = FVector::ZeroVector;
	FVector HeadVelocity = FVector::ZeroVector;
	float ShotFraction = 1.f;
	float FocusDistance = 0.f;
	float SmoothedFocusDistance = 0.f;
	float FocusVelocity = 0.f;
	float CurrentFocalLengthMm = 27.8f;
	float CurrentAperture = 22.f;
	float Aspect = 16.f / 9.f;
	TOptional<float> TalkYaw;
};
