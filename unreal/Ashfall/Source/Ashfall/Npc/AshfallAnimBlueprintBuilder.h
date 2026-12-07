// Editor-only BlueprintFunctionLibrary to build and wire ABP_AshfallPerson headlessly from Python/C++.
// Works around UE 5.9 Preview 2's lack of Python APIs for UAnimationGraph and UAnimationStateMachineGraph.
#pragma once

#include "CoreMinimal.h"
#include "Kismet/BlueprintFunctionLibrary.h"
#include "AshfallAnimBlueprintBuilder.generated.h"

class UAnimBlueprint;
class UAnimSequence;
class USkeletalMesh;
class USkeleton;

UCLASS()
class ASHFALL_API UAshfallAnimBlueprintBuilder : public UBlueprintFunctionLibrary
{
	GENERATED_BODY()

public:
	/**
	 * Creates or loads a UAnimBlueprint at PackagePath/AssetName with ParentClass=UAshfallPersonAnimInstance.
	 * Supports both skeleton-bound (e.g. ABP_AshfallPlayer) and skeleton-agnostic template AnimBPs (per-family crowd).
	 */
	UFUNCTION(BlueprintCallable, Category = "Ashfall|Rig")
	static UAnimBlueprint* CreateOrUpdatePersonAnimBlueprintAsset(
		const FString& PackagePath,
		const FString& AssetName,
		USkeleton* TargetSkeleton,
		USkeletalMesh* PreviewMesh,
		bool bIsTemplate,
		FString& OutError);

	/**
	 * Idempotently clears and builds ABP_AshfallPerson's LocomotionSM (Idle / Moving / Talk, or PoseSearch Motion Matching
	 * when MotionMatchingDatabase is provided), BodyOverride BlendListByBool, Inertialization, optional AnimationWarping
	 * (OrientationWarping + StrideWarping), and ControlRig node wired to UAshfallPersonAnimInstance properties,
	 * then compiles the AnimBlueprint. Safe no-op (returns false) in non-editor targets.
	 */
	UFUNCTION(BlueprintCallable, Category = "Ashfall|Rig")
	static bool BuildPersonAnimBlueprint(
		UAnimBlueprint* AnimBlueprint,
		UObject* ControlRigAsset,
		UObject* LocomotionBlendSpace,
		FString& OutError,
		UObject* MotionMatchingDatabase = nullptr,
		bool bEnableWarping = false);

	/**
	 * Duplicates an in-place AnimSequence and synthesizes a linear root-bone translation track for PoseSearch indexing,
	 * setting bEnableRootMotion=true and bForceRootLock=true so gameplay capsule movement stays authoritative.
	 */
	UFUNCTION(BlueprintCallable, Category = "Ashfall|Rig")
	static UAnimSequence* SynthesizeRootMotionCopy(
		UAnimSequence* SourceSeq,
		const FString& DestPackagePath,
		const FString& DestAssetName,
		float ForwardSpeedCmPerSec,
		const FVector& ForwardAxis,
		FString& OutError);

	/**
	 * Builds and synchronously indexes a UPoseSearchSchema + UPoseSearchDatabase for the given skeleton and clips.
	 */
	UFUNCTION(BlueprintCallable, Category = "Ashfall|Rig")
	static UObject* BuildMotionMatchingAssets(
		const FString& PackagePath,
		const FString& SchemaName,
		const FString& DatabaseName,
		USkeleton* TargetSkeleton,
		USkeletalMesh* PreviewMesh,
		const TArray<UAnimSequence*>& Sequences,
		FString& OutError);
};
