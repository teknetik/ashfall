// The city's sound mix (Unity CityAudio + City.mixer): sound classes for the mixer groups with their volumes bound to
// Settings > Sound, the music playlist (shuffle bag, three-second equal-power crossfades, ducking under conversations,
// counters and menus), the placed sources' Unity rolloff and class, and the player's footsteps.
// Data: Content/Ashfall/Data/Json/atmosphere_audio.json and atmosphere_footsteps.json (port/tools/atmosphere).
// Notes: port/NOTES-atmosphere.md.
#pragma once

#include "CoreMinimal.h"
#include "Math/RandomStream.h"
#include "Subsystems/WorldSubsystem.h"
#include "Audio/AshfallFootstepModel.h"
#include "Audio/AshfallMetaSoundBuilder.h"

#include "AshfallAudioSubsystem.generated.h"

class AActor;
class FJsonObject;
class UAudioComponent;
class USoundBase;
class USoundClass;
class USoundWave;

/** Unity City.mixer groups (plus Voice: Unity routed voices through SFX, so its volume is the Effects setting). */
enum class EAshfallAudioGroup : uint8 { Music, Ambience, Effects, Voice, Interface, Count };

UCLASS()
class ASHFALL_API UAshfallAudioSubsystem : public UTickableWorldSubsystem
{
	GENERATED_BODY()

public:
	static UAshfallAudioSubsystem* Get(const UObject* WorldContext);

	/** Sound class asset folder written by the importer step `atmosphere`. */
	static const TCHAR* ClassFolder;
	static FString GroupName(EAshfallAudioGroup Group);
	static EAshfallAudioGroup GroupFromMixer(const FString& MixerGroup);
	/** Settings > Sound volume for a group (0 when muted is handled by the device's primary volume). */
	static float SettingVolume(EAshfallAudioGroup Group);

	// USubsystem / UWorldSubsystem
	virtual bool ShouldCreateSubsystem(UObject* Outer) const override;
	virtual bool DoesSupportWorldType(const EWorldType::Type WorldType) const override;
	virtual void OnWorldBeginPlay(UWorld& InWorld) override;
	virtual void Deinitialize() override;
	virtual void Tick(float DeltaTime) override;
	virtual TStatId GetStatId() const override;

	/** The sound class of a group (asset when imported, else a transient class registered with the audio device). */
	USoundClass* GetClass(EAshfallAudioGroup Group) const;
	/** SoundWave for a Unity asset path (contract audio rule), cached; null when not imported. */
	USoundBase* LoadSound(const FString& UnityAssetPath);
	/** A 2D one-shot in a group (Unity PlayOneShot on a 2D source). */
	UAudioComponent* PlayOneShot2D(USoundBase* Sound, EAshfallAudioGroup Group, float Volume, float Pitch = 1.f);
	/** Loads a generated MSS_* MetaSound Source (returns nullptr quietly if not yet built). */
	USoundBase* LoadMetaSound(EAshfallMetaSoundKind Kind);
	bool IsMetaSoundLoaded(EAshfallMetaSoundKind Kind) const;
	/** Plays the requested MSS_* MetaSound Source when loaded, falling back to FallbackSound (USoundWave) otherwise. */
	UAudioComponent* PlayMetaSound2D(
		EAshfallMetaSoundKind Kind,
		USoundBase* FallbackSound,
		EAshfallAudioGroup Group,
		float Volume,
		float Pitch = 1.f,
		const TArray<USoundWave*>& Waves = TArray<USoundWave*>());
	/** Creates a MetaSound-backed (or USoundWave-fallback) AudioComponent attached to an owner/scene component. */
	UAudioComponent* SpawnMetaSoundComponent(
		AActor* Owner,
		USceneComponent* AttachTo,
		EAshfallMetaSoundKind Kind,
		USoundBase* FallbackSound,
		EAshfallAudioGroup Group,
		bool bAutoActivate = false);

	/** Unity CityAudio.NextMusic: cross-fade to the next track of the shuffle bag. */
	void NextMusic();
	FString GetCurrentTrack() const;

	void AppendQaSnapshot(const TSharedRef<FJsonObject>& Root) const;
	/** dev.audio.next, dev.audio.volumes {master, music, ambience, effects}, dev.audio.state (audio-state.json), dev.audio.combat. */
	bool HandleQaCommand(const FString& Action, const TSharedPtr<FJsonObject>& Command, const FString& Folder, FString& OutError);

	const FAshfallFootstepModel& GetFootsteps() const { return Footsteps; }
	FAshfallFootstepModel& GetFootstepsMutable() { return Footsteps; }
	bool IsDataLoaded() const { return bAudioLoaded; }

	/** Mix data (C# CityAudio fields). */
	float MusicSourceVolume = .65f;
	float MusicFadeSeconds = 3.f;
	float CombatFadeInSeconds = 1.2f;
	float CombatFadeOutSeconds = 3.f;
	float CombatCooldownSeconds = 6.f;
	float CombatMusicVolumeScale = 1.15f;
	float DuckAttackSeconds = .45f, DuckReleaseSeconds = 1.6f;
	float DialogueMusicLevel = .65f, TravelMusicLevel = .4f;

private:
	struct FPlacedSource
	{
		FString Path;
		FString Clip;
		FString MixerGroup;
		float Volume = 1.f;
		bool bLoop = false;
		bool bPlayOnAwake = false;
		float SpatialBlend = 0.f;
		float MinDistance = 1.f, MaxDistance = 500.f;
		uint8 Rolloff = 0;
		TArray<FVector2f> Curve;
	};

	void LoadData();
	void SetUpClasses();
	void ApplyVolumes();
	void SetUpMusic();
	void StepMusic(float Dt);
	void ApplyMusicLevels();
	void StartMusicCrossfade(USoundBase* NextSound, float FadeSeconds);
	bool DetectCombatEngaged() const;
	void ConfigurePlacedSources();
	void EnsureFootsteps();
	FString MusicStateName() const;
	static FString LastStartKey();

	UPROPERTY(Transient) TObjectPtr<AActor> Holder;
	UPROPERTY(Transient) TArray<TObjectPtr<USoundClass>> Classes;
	UPROPERTY(Transient) TObjectPtr<UAudioComponent> ActiveMusic;
	UPROPERTY(Transient) TObjectPtr<UAudioComponent> IncomingMusic;
	UPROPERTY(Transient) TMap<FString, TObjectPtr<USoundBase>> SoundCache;
	UPROPERTY(Transient) TMap<uint8, TObjectPtr<USoundBase>> MetaSoundCache;

	TArray<FString> Playlist;            // Unity asset paths; empty = not imported
	TArray<int32> ShuffleOrder;
	int32 ShufflePosition = 0;
	int32 TrackIndex = -1;
	TArray<FString> CombatPlaylist;      // Fast combat tracks; empty = not imported
	TArray<int32> CombatShuffleOrder;
	int32 CombatShufflePosition = -1;
	int32 CombatTrackIndex = -1;
	bool bCombatMusicActive = false;
	bool bHostileCached = false;
	float CombatPollTimer = 0.f;
	float CombatCooldownTimer = 0.f;
	float CombatGain = 1.f;
	TOptional<bool> CombatOverride;
	int32 MusicTransitions = 0;
	float Duck = 1.f, FadeIn = 0.f, Crossfade = 0.f;
	float ActiveCrossfadeDuration = 3.f;
	float ActiveTime = 0.f, IncomingTime = 0.f;
	bool bTransitioning = false;
	FRandomStream ShuffleRandom;

	TArray<FPlacedSource> PlacedSources;
	int32 ConfiguredSources = 0;
	TArray<FString> PlacedMissing;
	FAshfallFootstepModel Footsteps;
	bool bAudioLoaded = false;
	bool bStarted = false;
	bool bFootstepsAttached = false;
	uint32 AppliedRevision = MAX_uint32;
	bool bTransientClasses = false;
	FString LoadError;
};
