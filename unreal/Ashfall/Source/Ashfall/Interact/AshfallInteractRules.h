// Engine-free rules of the world interactions (port/NOTES-interact.md), translated from Unity:
//   LatticeTerminalLogic (Combat/LatticeTerminal.cs): key gating, permanent unlock, combat lock, prompts, Ward Jack
//     destinations, wake terminal resolution;
//   PackDropRules (PackDrop.cs): whether a projected pack adds anything, and why the pack cannot be set down;
//   HomeDoor (Home/HomeDoor.cs): the leaf's open fraction, yaw and whether the leaf still blocks the doorway;
//   CameraConfineZone (Home/CameraConfineZone.cs): the chest-in-box test;
//   WorldInteractable.Nearest's 3D reach as a horizontal radius for the port's interaction scan;
//   PhotoFlight and PhotoFiles (Camera/PhotoModeModel.cs): fly speed, displacement, anchor clamp, pitch wrap, still names.
// Everything is in Unity space (metres, Unity axes) unless a name says otherwise.
#pragma once

#include "CoreMinimal.h"

struct FAshfallTravelNode;

namespace AshfallLatticeTerminal
{
	inline const TCHAR* DefaultKeyId = TEXT("berms_relay_key");
	inline const TCHAR* DefaultWaystationId = TEXT("berms_mid");
	inline const TCHAR* DefaultDisplayName = TEXT("Waystation Lattice Relay");
	inline const TCHAR* WaystationGridLabel = TEXT("Outer Berms · Waystation Relay");
	inline const TCHAR* TerminalDestinationPrefix = TEXT("terminal:");
	inline const TCHAR* WardJackDestinationId = TEXT("ward_lattice_jack");
	inline const TCHAR* CombatBlockedMessage = TEXT("Cannot link while under fire — break contact first.");
	/** LatticeTerminal.TravelArmSeconds: E again within this many seconds after a save travels to Ward. */
	inline constexpr float TravelArmSeconds = 6.f;

	enum class EOutcome : uint8 { CombatBlocked, MissingKey, Unlocked, Online };

	struct FTravelTarget
	{
		FString Id;
		FString Name;
		FString Description;
		bool bFastTravel = false;
		FString TerminalId;
	};

	ASHFALL_API bool CanUseTerminal(bool bAnyDroidEngaged, FString& OutBlockedReason);
	ASHFALL_API EOutcome EvaluateInteraction(bool bUnlocked, bool bHasKey, bool bAnyDroidEngaged, FString& OutMessage);
	ASHFALL_API FString PromptText(bool bUnlocked, bool bHasKey, bool bTravelArmed, const FString& DisplayName = FString());
	ASHFALL_API FString DestinationId(const FString& TerminalId);
	ASHFALL_API FString ParseTerminalDestinationId(const FString& DestinationId);
	ASHFALL_API FString GridLabelForTerminal(const FString& TerminalId, const FString& DisplayName = FString());
	/** Catalog sector nodes, then one fast-travel target per unlocked terminal (ordinal order, no duplicates). Names: terminal id -> display name. */
	ASHFALL_API TArray<FTravelTarget> ResolveWardJackDestinations(const TArray<FAshfallTravelNode>& Catalog, const TArray<FString>& Unlocked, const TMap<FString, FString>& Names = TMap<FString, FString>());
	ASHFALL_API FTravelTarget ResolveTerminalReturnTarget();
	/** Continue wakes at the last terminal only when it is unlocked; empty otherwise. */
	ASHFALL_API FString ResolveWakeTerminalId(const FString& LastTerminalId, const TSet<FString>& Unlocked);
}

namespace AshfallPackDropRules
{
	/** A projected pack is heavier or fuller than the current one (a pickup or a purchase; a sale or a use is not). */
	ASHFALL_API bool Adds(const TMap<FName, int32>& Now, const TMap<FName, int32>& Projected);
	/** Why the pack cannot be set down: "busy" (not in play or not alive), a notice, or empty when it can. */
	ASHFALL_API FString Refusal(bool bPlay, bool bPackWorn, bool bOutside, bool bAlive);
	inline const TCHAR* HelpFlag = TEXT("pack_drop_explained");
}

/** Unity HomeDoor: opens for the tenant within OpenDistance, closes when they leave. */
struct ASHFALL_API FAshfallHomeDoorModel
{
	float ClosedYaw = 0.f;
	float OpenYaw = -100.f;
	float DegreesPerSecond = 170.f;
	float OpenDistance = 2.4f;
	bool bLocked = true;
	float OpenFraction = 0.f;
	bool bWantOpen = false;
	/** One frame: returns +1 when the door starts opening, -1 when it starts closing (the sound cue), else 0. */
	int32 Step(bool bPlayerNear, float Dt);
	/** Mathf.LerpAngle(closed, open, SmoothStep(0, 1, fraction)). */
	float Yaw() const;
	/** The leaf collider is enabled only while the door is (nearly) shut. */
	bool LeafBlocks() const { return OpenFraction < .15f; }
};

/** Interactive roll-up shutter door: toggles open/closed and blocks passage until mostly raised. */
struct ASHFALL_API FAshfallShutterDoorModel
{
	bool bWantOpen = true;
	float OpenFraction = 1.f;
	float OpenSpeed = 0.85f;
	/** Flips bWantOpen and returns +1 if now opening, -1 if now closing. */
	int32 Toggle();
	/** Advances OpenFraction toward target; returns +1 when reaching 1.f, -1 when reaching 0.f, else 0. */
	int32 Step(float Dt);
	/** Smoothstep-eased bottom rail Z (cm) between ClosedZ and OpenZ. */
	float BottomZ(float ClosedZ, float OpenZ) const;
	/** True while the shutter is low enough to block player/AI passage. */
	bool BlocksPassage() const { return OpenFraction < 0.72f; }
	FString PromptText(const FString& Label = TEXT("shutter door")) const;
};

namespace AshfallInteractRules
{
	/** CameraConfineZone: the chest point (feet + ChestHeight up) inside the box (Unity local space of the zone). */
	ASHFALL_API bool InsideBox(const FVector& LocalChest, const FVector& Center, const FVector& Size);
	/**
	 * WorldInteractable.Nearest uses the 3D distance from the feet; the port's scan measures horizontally with a vertical
	 * window, so the horizontal radius that matches is sqrt(range^2 - dz^2) (0 when out of reach).
	 */
	ASHFALL_API float HorizontalReach(float RangeMetres, float VerticalMetres);
	/** Mathf.LerpAngle. */
	ASHFALL_API float LerpAngle(float A, float B, float T);
}

namespace AshfallPhotoFlight
{
	ASHFALL_API float Speed(float BaseSpeed, bool bFast, bool bSlow, float FastMultiplier = 4.f, float SlowMultiplier = .25f);
	/** Planar input moves along the view (pitch and yaw in Unity degrees; forward follows the pitch); vertical is world up. Unity space. */
	ASHFALL_API FVector Displacement(float YawDeg, float PitchDeg, const FVector2D& Move, float Vertical, float Speed, float DeltaTime);
	ASHFALL_API FVector ClampToAnchor(const FVector& Anchor, const FVector& Desired, float MaxDistance);
	ASHFALL_API float WrapPitch(float EulerX);
}

namespace AshfallPhotoFiles
{
	/** $HOME/Pictures/<FolderName>. */
	ASHFALL_API FString DefaultFolder(const FString& FolderName = TEXT("Ashfall"));
	/** Folder/Ashfall_yyyyMMdd_HHmmss (then -2, -3 ...) colliding with neither the 1x nor the supersampled file. */
	ASHFALL_API FString Stem(const FString& Folder, const FDateTime& When, int32 Supersample, TFunctionRef<bool(const FString&)> Exists);
	ASHFALL_API FString SupersampledPath(const FString& Stem, int32 Supersample);
}
