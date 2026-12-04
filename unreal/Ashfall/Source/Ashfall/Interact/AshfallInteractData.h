// The world interactions' data: port/export/interact/interact.json (port/tools/interact/export_interact.py, read-only
// on the Unity scene), staged at Content/Ashfall/Data/Json/Interact/interact.json. Unity space throughout (metres,
// Unity axes, quaternions [x,y,z,w]); the actors convert with FAshfallUnitySpace.
#pragma once

#include "CoreMinimal.h"

struct ASHFALL_API FAshfallInteractPose
{
	bool bValid = false;
	FVector Position = FVector::ZeroVector;
	FQuat Rotation = FQuat::Identity;
	float Yaw = 0.f;
	FString Path;
	/** Unreal location (cm). */
	FVector Location() const;
	/** Unreal rotation of a facing actor (+X looks along the Unity object's +Z). */
	FRotator FacingRotator() const;
};

struct ASHFALL_API FAshfallInteractPoint
{
	FAshfallInteractPose Pose;
	FString Prompt;
	float Range = 2.4f;
};

struct ASHFALL_API FAshfallInteractTerminal
{
	FString TerminalId, DisplayName, RequiredKeyId;
	bool bConsumeKeyOnUnlock = false;
	FAshfallInteractPose Pose, Wake;
	float Range = 2.4f;
};

struct ASHFALL_API FAshfallInteractStation
{
	FString Path, StationId, Title, Subtitle;
	bool bActive = true;
	FAshfallInteractPose Pose;
};

struct ASHFALL_API FAshfallInteractData
{
	bool bLoaded = false;
	FString Error;

	// GameSession
	FAshfallInteractPose LatticePoint;
	float LatticeRange = 3.15f;
	float InteractionRange = 2.4f;

	// WardHome
	FAshfallInteractPose HomeRoot, LockerPoint, WakePoint;
	FAshfallInteractPoint Locker, Bunk;
	int32 LeasePrice = 40;
	int32 LockerSlots = 60;
	// HomeDoor
	FAshfallInteractPose Door, Leaf;
	FAshfallInteractPoint DoorLocked;
	float ClosedYaw = 0.f, OpenYaw = -176.f, DegreesPerSecond = 170.f, OpenDistance = 2.4f;
	FString LockedNotice = TEXT("Locked. Linn on the hill keeps the housing roll for these homes.");
	FString LeafRoot, LeafMesh;
	TArray<FString> LeafMaterials;
	FMatrix LeafMatrix = FMatrix::Identity;   // Unity row-major localToWorld of the leaf renderer
	FVector LeafColliderCenter = FVector::ZeroVector, LeafColliderSize = FVector::ZeroVector;   // in the leaf's space
	// CameraConfineZone
	FAshfallInteractPose Zone;
	FVector ZoneCenter = FVector(0, 1.2, 0), ZoneSize = FVector(5.8, 2.3, 2.2);
	float ChestHeight = 1.1f;

	// PackDrop
	float PackReach = 3.5f, PackSpeedBonus = 1.08f, PackSteadyScale = .75f;

	// PhotoMode
	float PhotoMoveSpeed = 3.f, PhotoFast = 4.f, PhotoSlow = .25f, PhotoMaxDistance = 15.f, PhotoCollisionRadius = .2f, PhotoZoomStep = 2.f, PhotoDefaultAperture = 4.f;
	int32 PhotoSupersample = 2;
	FString PhotoFolderName = TEXT("Ashfall");

	TArray<FAshfallInteractTerminal> Terminals;
	TArray<FAshfallInteractStation> Stations;

	/** Content/Ashfall/Data/Json/Interact/interact.json. */
	static FString DefaultPath();
	bool LoadFile(const FString& Path);
	bool LoadString(const FString& Json);
	/** The process-wide copy (loaded once). */
	static const FAshfallInteractData& Get();
};
