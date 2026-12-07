// Runtime combat data: the JSON the combat exporter writes (Content/Ashfall/Data/Json/Combat/: droids.json, world.json,
// droid-visuals.json, audio.json), loaded once and shared by the world actors, plus small helpers for assets and sound.
// Unity space throughout (metres, +Y up, +Z forward); the actors convert at their boundary.
#pragma once

#include "CoreMinimal.h"
#include "Dom/JsonObject.h"

class USoundBase;
class USoundAttenuation;
class UObject;
class UWorld;
class UMaterialInterface;
class UStaticMesh;
class USkeletalMesh;

struct ASHFALL_API FAshfallCombatData
{
	/** Loaded once per process (null objects when a file is missing; Error() says which). */
	static const FAshfallCombatData& Get();
	/** Re-read the files (QA). */
	static void Reload();

	TSharedPtr<FJsonObject> Droids;     // droids.json
	TSharedPtr<FJsonObject> World;      // world.json
	TSharedPtr<FJsonObject> Visuals;    // droid-visuals.json
	TSharedPtr<FJsonObject> Audio;      // audio.json
	TSharedPtr<FJsonObject> Weapons;    // weapons.json
	FString Error;

	/** droids.json record by prefab id (FeralWorkerDroid ...): {feralDroid, health, droidThreat, droidWeakPoint, lootSource, rootScale}. */
	TSharedPtr<FJsonObject> DroidRecord(const FString& Id) const;
	/** droids.json bolts[] record by id (DroidBolt_Gunner ...). */
	TSharedPtr<FJsonObject> BoltRecord(const FString& Id) const;
	/** droid-visuals.json droids.<id>. */
	TSharedPtr<FJsonObject> Visual(const FString& Id) const;
	/** audio.json droids.<id> / bolts.<id> / player. */
	TSharedPtr<FJsonObject> DroidAudio(const FString& Id) const;
	TSharedPtr<FJsonObject> BoltAudio(const FString& Id) const;
	TSharedPtr<FJsonObject> PlayerAudio() const;
	/** world.json playerCombat[0].fields / tutorial[0]. */
	TSharedPtr<FJsonObject> PlayerCombatFields() const;
	TSharedPtr<FJsonObject> Tutorial() const;
	/** world.json array by name (encounters, salvageNodes, waystations, rangeTargets, rangeResetStations). */
	TArray<TSharedPtr<FJsonValue>> WorldArray(const FString& Name) const;

	// ---- small JSON helpers (missing = the default)
	static float Num(const TSharedPtr<FJsonObject>& O, const TCHAR* Field, float Default);
	static int32 Int(const TSharedPtr<FJsonObject>& O, const TCHAR* Field, int32 Default);
	static bool Bool(const TSharedPtr<FJsonObject>& O, const TCHAR* Field, bool Default);
	static FString Str(const TSharedPtr<FJsonObject>& O, const TCHAR* Field, const FString& Default = FString());
	static TSharedPtr<FJsonObject> Obj(const TSharedPtr<FJsonObject>& O, const TCHAR* Field);
	static FVector Vec3(const TSharedPtr<FJsonObject>& O, const TCHAR* Field, const FVector& Default = FVector::ZeroVector);
	static FVector2D Vec2(const TSharedPtr<FJsonObject>& O, const TCHAR* Field, const FVector2D& Default = FVector2D::ZeroVector);
	/** Linear colour [r,g,b(,a)]. */
	static FLinearColor Colour(const TSharedPtr<FJsonObject>& O, const TCHAR* Field, const FLinearColor& Default);
	/** Unity quaternion [x,y,z,w] (components kept as Unity's). */
	static FQuat Quat(const TSharedPtr<FJsonObject>& O, const TCHAR* Field, const FQuat& Default = FQuat::Identity);
	/** Converts a Unity local transform JSON object ({position, rotation, scale}) to an Unreal FTransform. */
	static FTransform UnityLocalToUnreal(const TSharedPtr<FJsonObject>& O);
	/** Strings of a JSON array field (empty when missing). */
	static TArray<FString> Strings(const TSharedPtr<FJsonObject>& O, const TCHAR* Field);

	/** Unity yaw (degrees, 0 = +Z, positive towards +X) of a Unity rotation's forward. */
	static float UnityYawOf(const FQuat& UnityRotation);
	/** Unity forward (+Z) for a Unity yaw. */
	static FVector UnityForward(float UnityYaw);
	/** Unreal actor rotation whose +X looks along a Unity yaw (the actor convention for characters and droids). */
	static FRotator ActorRotationForUnityYaw(float UnityYaw);
	/** Inverse of ActorRotationForUnityYaw. */
	static float UnityYawOfActor(const FRotator& Rotation);
};

/** Sound helpers: loaded SoundWaves are cached; one shared linear attenuation per range. */
struct ASHFALL_API FAshfallCombatSound
{
	/** Loads a /Game/... sound path (object path or package path); null when missing. */
	static USoundBase* Load(const FString& Path);
	/** Sound paths of a JSON string field or array field. */
	static TArray<USoundBase*> LoadAll(const TSharedPtr<FJsonObject>& O, const TCHAR* Field);
	/** Linear 3D falloff between MinDistance and MaxDistance (metres, Unity AudioSource values). Cached per pair. */
	static USoundAttenuation* Attenuation(float MinDistanceM, float MaxDistanceM);
	/** Plays at a Unreal-space location (cm). Volume is the Unity PlayOneShot volume (Effects mix applied). */
	static void PlayAt(const UObject* WorldContext, USoundBase* Sound, const FVector& LocationCm, float Volume, float Pitch = 1.f,
		float MinDistanceM = 1.f, float MaxDistanceM = 45.f);
	/** Non-spatial (the player's own weapon). */
	static void Play2D(const UObject* WorldContext, USoundBase* Sound, float Volume, float Pitch = 1.f);
	/** Length in seconds (0 when unknown). */
	static float Length(const USoundBase* Sound);
	/** Effects channel level from the player settings (master x effects, 0 when muted). */
	static float EffectsLevel();
	/** Sounds played and refused since start (QA). */
	static int32 Played;
};

/**
 * Render readiness of the combat assets. In the uncooked game their glTF materials (imported headless, -nullrhi) compile
 * on first load; a primitive registered with them while their shader maps are still being built raced the renderer at
 * start-up (SIGSEGV in FMeshDrawShaderBindings, 2 Dec 2026). Combat therefore loads them only once the player is out in
 * the Berms (Warm) and attaches nothing until the mesh and every material (and its parent) report complete.
 */
struct ASHFALL_API FAshfallCombatAssets
{
	static bool MaterialReady(const UMaterialInterface* Material);
	static bool StaticReady(const UStaticMesh* Mesh);
	static bool SkeletalReady(const USkeletalMesh* Mesh);
	/** Cached loads (strong references; object path or package path). */
	static UStaticMesh* Static(const FString& Path);
	static USkeletalMesh* Skeletal(const FString& Path);
	static UMaterialInterface* Material(const FString& Path);
	/** Starts loading every combat mesh and material (shader compilation begins in the background). Once per process. */
	static void Warm();
	static bool IsWarm();
	/** The droid's skeletal mesh (droid-visuals.json) is loaded and ready. Loads it when needed. */
	static bool DroidReady(const FString& DroidId);
	/** Every combat asset Warm loaded is ready (QA). */
	static int32 Pending();
	static TArray<FString> PendingNames();
};
