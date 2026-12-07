#include "Audio/AshfallAudioSubsystem.h"

#include "AudioDevice.h"
#include "AudioDeviceManager.h"
#include "Audio/AshfallAtmosphereQa.h"
#include "Audio/AshfallAudioMix.h"
#include "Audio/AshfallFootstepComponent.h"
#include "Combat/AshfallDroid.h"
#include "Components/AudioComponent.h"
#include "Core/AshfallCommandLine.h"
#include "Dom/JsonObject.h"
#include "Engine/Engine.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/Character.h"
#include "GameFramework/PlayerController.h"
#include "Game/AshfallDataLoader.h"
#include "Game/AshfallJson.h"
#include "Game/AshfallSessionSubsystem.h"
#include "Kismet/GameplayStatics.h"
#include "Misc/ConfigCacheIni.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Policies/PrettyJsonPrintPolicy.h"
#include "Serialization/JsonSerializer.h"
#include "Sound/AmbientSound.h"
#include "Sound/SoundBase.h"
#include "Sound/SoundClass.h"
#include "Sound/SoundWave.h"
#include "UI/AshfallSettings.h"

DEFINE_LOG_CATEGORY_STATIC(LogAshfallAudio, Log, All);

const TCHAR* UAshfallAudioSubsystem::ClassFolder = TEXT("/Game/Ashfall/Ported/Audio/_Atmosphere");

namespace
{
	FString JsonDir() { return FPaths::Combine(FPaths::ProjectContentDir(), TEXT("Ashfall/Data/Json")); }

	TSharedPtr<FJsonObject> LoadJson(const FString& File, FString& Error)
	{
		TSharedPtr<FJsonObject> Root;
		AshfallJson::LoadObjectFile(FPaths::Combine(JsonDir(), File), Root, Error);
		return Root;
	}

	TArray<FVector2f> CurveOf(const TSharedPtr<FJsonObject>& O, const TCHAR* Field)
	{
		TArray<FVector2f> Out;
		const TArray<TSharedPtr<FJsonValue>>* A = nullptr;
		if (!O.IsValid() || !O->TryGetArrayField(Field, A)) return Out;
		for (const TSharedPtr<FJsonValue>& K : *A)
		{
			const TArray<TSharedPtr<FJsonValue>>& P = K->AsArray();
			if (P.Num() >= 2) Out.Add(FVector2f(P[0]->AsNumber(), P[1]->AsNumber()));
		}
		return Out;
	}

	void ApplyPlan(FSoundAttenuationSettings& S, const FAshfallAttenuationPlan& Plan)
	{
		S.bAttenuate = Plan.bSpatial;
		S.bSpatialize = Plan.bSpatial;
		S.AttenuationShape = EAttenuationShape::Sphere;
		S.AttenuationShapeExtents = FVector(Plan.InnerRadius, 0, 0);
		S.FalloffDistance = FMath::Max(1.f, Plan.FalloffDistance);
		if (Plan.bLinear)
		{
			S.DistanceAlgorithm = EAttenuationDistanceModel::Linear;
		}
		else
		{
			S.DistanceAlgorithm = EAttenuationDistanceModel::Custom;
			FRichCurve& Curve = S.CustomAttenuationCurve.EditorCurveData;
			Curve.Reset();
			for (const FVector2f& K : Plan.CurveKeys)
			{
				Curve.AddKey(K.X, K.Y);
			}
		}
	}
}

UAshfallAudioSubsystem* UAshfallAudioSubsystem::Get(const UObject* WorldContext)
{
	const UWorld* World = WorldContext ? WorldContext->GetWorld() : nullptr;
	return World ? World->GetSubsystem<UAshfallAudioSubsystem>() : nullptr;
}

FString UAshfallAudioSubsystem::GroupName(EAshfallAudioGroup Group)
{
	switch (Group)
	{
	case EAshfallAudioGroup::Music: return TEXT("Music");
	case EAshfallAudioGroup::Ambience: return TEXT("Ambience");
	case EAshfallAudioGroup::Effects: return TEXT("Effects");
	case EAshfallAudioGroup::Voice: return TEXT("Voice");
	default: return TEXT("Interface");
	}
}

EAshfallAudioGroup UAshfallAudioSubsystem::GroupFromMixer(const FString& Mixer)
{
	if (Mixer == TEXT("Music")) return EAshfallAudioGroup::Music;
	if (Mixer == TEXT("Ambience")) return EAshfallAudioGroup::Ambience;
	if (Mixer == TEXT("UI")) return EAshfallAudioGroup::Interface;
	// SFX and sources with no group (vehicles, beacons): Unity's Effects setting scaled SFX and UI only; ungrouped
	// sources followed the master alone. They are put with Effects here (documented deviation).
	return EAshfallAudioGroup::Effects;
}

float UAshfallAudioSubsystem::SettingVolume(EAshfallAudioGroup Group)
{
	const FAshfallSettings& S = FAshfallSettings::Get();
	switch (Group)
	{
	case EAshfallAudioGroup::Music: return S.Music;
	case EAshfallAudioGroup::Ambience: return S.Ambience;
	default: return S.Effects;
	}
}

bool UAshfallAudioSubsystem::ShouldCreateSubsystem(UObject* Outer) const
{
	return Super::ShouldCreateSubsystem(Outer) && !IsRunningDedicatedServer();
}

bool UAshfallAudioSubsystem::DoesSupportWorldType(const EWorldType::Type WorldType) const
{
	return WorldType == EWorldType::Game || WorldType == EWorldType::PIE;
}

TStatId UAshfallAudioSubsystem::GetStatId() const
{
	RETURN_QUICK_DECLARE_CYCLE_STAT(UAshfallAudioSubsystem, STATGROUP_Tickables);
}

USoundClass* UAshfallAudioSubsystem::GetClass(EAshfallAudioGroup Group) const
{
	const int32 I = static_cast<int32>(Group);
	return Classes.IsValidIndex(I) ? Classes[I].Get() : nullptr;
}

USoundBase* UAshfallAudioSubsystem::LoadSound(const FString& UnityPath)
{
	if (UnityPath.IsEmpty()) return nullptr;
	if (TObjectPtr<USoundBase>* Found = SoundCache.Find(UnityPath)) return Found->Get();
	const FSoftObjectPath Path = FAshfallDataLoader::AudioAssetPath(UnityPath);
	USoundBase* Sound = Path.IsValid() ? Cast<USoundBase>(Path.TryLoad()) : nullptr;
	SoundCache.Add(UnityPath, Sound);
	return Sound;
}

UAudioComponent* UAshfallAudioSubsystem::PlayOneShot2D(USoundBase* Sound, EAshfallAudioGroup Group, float Volume, float Pitch)
{
	if (!Sound || !GetWorld()) return nullptr;
	UAudioComponent* C = UGameplayStatics::CreateSound2D(GetWorld(), Sound, Volume, Pitch, 0.f, nullptr, false, /*bAutoDestroy*/ true);
	if (!C) return nullptr;
	C->SoundClassOverride = GetClass(Group);
	C->Play();
	return C;
}

USoundBase* UAshfallAudioSubsystem::LoadMetaSound(EAshfallMetaSoundKind Kind)
{
	const uint8 Key = static_cast<uint8>(Kind);
	if (const TObjectPtr<USoundBase>* Found = MetaSoundCache.Find(Key))
	{
		return Found->Get();
	}
	USoundBase* MSS = LoadObject<USoundBase>(nullptr, AshfallMetaSounds::AssetPath(Kind), nullptr, LOAD_NoWarn | LOAD_Quiet);
	MetaSoundCache.Add(Key, MSS);
	return MSS;
}

bool UAshfallAudioSubsystem::IsMetaSoundLoaded(EAshfallMetaSoundKind Kind) const
{
	if (const TObjectPtr<USoundBase>* Found = MetaSoundCache.Find(static_cast<uint8>(Kind)))
	{
		return Found->Get() != nullptr;
	}
	return false;
}

UAudioComponent* UAshfallAudioSubsystem::PlayMetaSound2D(
	EAshfallMetaSoundKind Kind,
	USoundBase* FallbackSound,
	EAshfallAudioGroup Group,
	float Volume,
	float Pitch,
	const TArray<USoundWave*>& Waves)
{
	if (!GetWorld()) return nullptr;
	USoundBase* MSS = LoadMetaSound(Kind);
	if (!MSS)
	{
		return PlayOneShot2D(FallbackSound, Group, Volume, Pitch);
	}

	UAudioComponent* C = UGameplayStatics::CreateSound2D(GetWorld(), MSS, Volume, 1.f, 0.f, nullptr, false, /*bAutoDestroy*/ true);
	if (!C)
	{
		return PlayOneShot2D(FallbackSound, Group, Volume, Pitch);
	}

	C->SoundClassOverride = GetClass(Group);

	TArray<UObject*> WaveObjs;
	for (USoundWave* W : Waves)
	{
		if (W) WaveObjs.Add(W);
	}
	if (WaveObjs.IsEmpty())
	{
		if (USoundWave* FallbackWave = Cast<USoundWave>(FallbackSound))
		{
			WaveObjs.Add(FallbackWave);
		}
	}
	if (!WaveObjs.IsEmpty())
	{
		C->SetObjectArrayParameter(TEXT("Waves"), WaveObjs);
	}

	const float PitchSemitones = 12.f * FMath::Log2(FMath::Max(0.1f, Pitch));
	C->SetFloatParameter(TEXT("PitchShift"), PitchSemitones);
	C->SetFloatParameter(TEXT("Volume"), 1.f);
	if (!WaveObjs.IsEmpty() || !FMath::IsNearlyEqual(Pitch, 1.f))
	{
		// Exact pitch/volume requested by caller; disable double-jitter inside the graph.
		C->SetFloatParameter(TEXT("PitchMin"), 0.f);
		C->SetFloatParameter(TEXT("PitchMax"), 0.f);
		C->SetFloatParameter(TEXT("GainMin"), 1.f);
		C->SetFloatParameter(TEXT("GainMax"), 1.f);
	}

	C->Play();
	return C;
}

UAudioComponent* UAshfallAudioSubsystem::SpawnMetaSoundComponent(
	AActor* Owner,
	USceneComponent* AttachTo,
	EAshfallMetaSoundKind Kind,
	USoundBase* FallbackSound,
	EAshfallAudioGroup Group,
	bool bAutoActivate)
{
	if (!Owner) return nullptr;
	USoundBase* MSS = LoadMetaSound(Kind);
	USoundBase* SoundToUse = MSS ? MSS : FallbackSound;
	if (!SoundToUse) return nullptr;

	UAudioComponent* C = NewObject<UAudioComponent>(Owner, NAME_None, RF_Transient);
	if (!C) return nullptr;
	if (AttachTo)
	{
		C->SetupAttachment(AttachTo);
	}
	else if (Owner->GetRootComponent())
	{
		C->SetupAttachment(Owner->GetRootComponent());
	}
	C->bAutoActivate = bAutoActivate;
	C->SoundClassOverride = GetClass(Group);
	C->SetSound(SoundToUse);
	if (MSS)
	{
		if (USoundWave* Wave = Cast<USoundWave>(FallbackSound))
		{
			C->SetObjectArrayParameter(TEXT("Waves"), { Wave });
		}
	}
	C->RegisterComponent();
	return C;
}

// ---------------------------------------------------------------------------------------------------------- set up

void UAshfallAudioSubsystem::OnWorldBeginPlay(UWorld& InWorld)
{
	Super::OnWorldBeginPlay(InWorld);
	ShuffleRandom.Initialize(int32(FPlatformTime::Cycles() ^ 0x5bd1e995));
	LoadData();
	SetUpClasses();
	FActorSpawnParameters Params;
	Params.Name = MakeUniqueObjectName(&InWorld, AActor::StaticClass(), TEXT("AshfallAtmosphereAudio"));
	Params.ObjectFlags |= RF_Transient;
	Holder = InWorld.SpawnActor<AActor>(AActor::StaticClass(), FTransform::Identity, Params);
	if (Holder)
	{
		USceneComponent* Root = NewObject<USceneComponent>(Holder, TEXT("Root"));
		Holder->SetRootComponent(Root);
		Root->RegisterComponent();
	}
	for (uint8 K = 0; K < static_cast<uint8>(EAshfallMetaSoundKind::Count); ++K)
	{
		LoadMetaSound(static_cast<EAshfallMetaSoundKind>(K));
	}
	SetUpMusic();
	ConfigurePlacedSources();
	ApplyVolumes();
	bStarted = true;
}

void UAshfallAudioSubsystem::Deinitialize()
{
	if (ActiveMusic) ActiveMusic->Stop();
	if (IncomingMusic) IncomingMusic->Stop();
	Super::Deinitialize();
}

void UAshfallAudioSubsystem::LoadData()
{
	FString Error;
	TSharedPtr<FJsonObject> Audio = LoadJson(TEXT("atmosphere_audio.json"), Error);
	if (Audio.IsValid())
	{
		const TSharedPtr<FJsonObject> City = AshfallJson::GetObject(Audio, TEXT("cityAudio"));
		Playlist = AshfallJson::GetStringArray(City, TEXT("playlist"));
		CombatPlaylist = AshfallJson::GetStringArray(City, TEXT("combatPlaylist"));
		MusicSourceVolume = AshfallJson::GetNumber(City, TEXT("musicSourceVolume"), MusicSourceVolume);
		MusicFadeSeconds = AshfallJson::GetNumber(City, TEXT("musicFadeSeconds"), MusicFadeSeconds);
		CombatFadeInSeconds = AshfallJson::GetNumber(City, TEXT("combatFadeInSeconds"), CombatFadeInSeconds);
		CombatFadeOutSeconds = AshfallJson::GetNumber(City, TEXT("combatFadeOutSeconds"), CombatFadeOutSeconds);
		CombatCooldownSeconds = AshfallJson::GetNumber(City, TEXT("combatCooldownSeconds"), CombatCooldownSeconds);
		CombatMusicVolumeScale = AshfallJson::GetNumber(City, TEXT("combatMusicVolumeScale"), CombatMusicVolumeScale);
		DuckAttackSeconds = AshfallJson::GetNumber(City, TEXT("duckAttackSeconds"), DuckAttackSeconds);
		DuckReleaseSeconds = AshfallJson::GetNumber(City, TEXT("duckReleaseSeconds"), DuckReleaseSeconds);
		DialogueMusicLevel = AshfallJson::GetNumber(City, TEXT("dialogueMusicLevel"), DialogueMusicLevel);
		TravelMusicLevel = AshfallJson::GetNumber(City, TEXT("travelMusicLevel"), TravelMusicLevel);
		PlacedSources.Reset();
		for (const TSharedPtr<FJsonObject>& S : AshfallJson::GetObjectArray(Audio, TEXT("sources")))
		{
			FPlacedSource P;
			P.Path = AshfallJson::GetString(S, TEXT("path"));
			P.Clip = AshfallJson::GetString(S, TEXT("clip"));
			P.MixerGroup = AshfallJson::GetString(S, TEXT("mixerGroup"));
			P.Volume = AshfallJson::GetNumber(S, TEXT("volume"), 1);
			P.bLoop = AshfallJson::GetBool(S, TEXT("loop"));
			P.bPlayOnAwake = AshfallJson::GetBool(S, TEXT("playOnAwake"));
			P.SpatialBlend = AshfallJson::GetNumber(S, TEXT("spatialBlend"), 0);
			P.MinDistance = AshfallJson::GetNumber(S, TEXT("minDistance"), 1);
			P.MaxDistance = AshfallJson::GetNumber(S, TEXT("maxDistance"), 500);
			const FString Mode = AshfallJson::GetString(S, TEXT("rolloffMode"), TEXT("Logarithmic"));
			P.Rolloff = Mode == TEXT("Linear") ? 1 : Mode == TEXT("Custom") ? 2 : 0;
			P.Curve = CurveOf(S, TEXT("rolloffCurve"));
			PlacedSources.Add(MoveTemp(P));
		}
		bAudioLoaded = true;
	}
	else
	{
		LoadError = Error;
		UE_LOG(LogAshfallAudio, Warning, TEXT("atmosphere_audio.json not loaded: %s"), *Error);
	}
	TSharedPtr<FJsonObject> Steps = LoadJson(TEXT("atmosphere_footsteps.json"), Error);
	FString StepError;
	if (!Footsteps.LoadJson(Steps, StepError))
	{
		UE_LOG(LogAshfallAudio, Warning, TEXT("atmosphere_footsteps.json not loaded: %s %s"), *Error, *StepError);
	}
}

void UAshfallAudioSubsystem::SetUpClasses()
{
	Classes.SetNum(static_cast<int32>(EAshfallAudioGroup::Count));
	for (int32 I = 0; I < Classes.Num(); ++I)
	{
		const FString Name = TEXT("SC_") + GroupName(static_cast<EAshfallAudioGroup>(I));
		const FString Path = FString::Printf(TEXT("%s/%s.%s"), ClassFolder, *Name, *Name);
		USoundClass* Class = LoadObject<USoundClass>(nullptr, *Path, nullptr, LOAD_NoWarn | LOAD_Quiet);
		if (!Class)
		{
			// Importer step not run yet: a transient class still carries the volume for the sounds this area plays.
			Class = NewObject<USoundClass>(this, FName(*Name), RF_Transient);
			bTransientClasses = true;
			if (GEngine && GEngine->GetAudioDeviceManager()) GEngine->GetAudioDeviceManager()->RegisterSoundClass(Class);
		}
		Classes[I] = Class;
	}
}

void UAshfallAudioSubsystem::ApplyVolumes()
{
	// Unity: AudioListener.volume = master (FAshfallSettings::Apply sets the device's primary volume); the mixer
	// groups were at 0 dB and CityAudio scaled each source by its setting. Here the class volume carries the setting.
	// Interface cues already apply master x effects themselves and keep their own (unclassed) waves.
	for (int32 I = 0; I < Classes.Num(); ++I)
	{
		const EAshfallAudioGroup G = static_cast<EAshfallAudioGroup>(I);
		if (USoundClass* C = Classes[I].Get())
		{
			C->Properties.Volume = G == EAshfallAudioGroup::Interface ? FAshfallSettings::Get().Effects : SettingVolume(G);
		}
	}
	AppliedRevision = FAshfallSettings::Revision;
}

FString UAshfallAudioSubsystem::LastStartKey()
{
	return FAshfallCommandLine::HasSwitch(TEXT("athen-qa")) ? TEXT("Ashfall.Music.v1.QA") : TEXT("Ashfall.Music.v1");
}

void UAshfallAudioSubsystem::SetUpMusic()
{
	if (!Holder) return;
	auto Make = [this](const TCHAR* Name)
	{
		UAudioComponent* C = NewObject<UAudioComponent>(Holder, Name);
		C->bAutoActivate = false;
		C->bAllowSpatialization = false;
		C->bIsUISound = false;
		C->SoundClassOverride = GetClass(EAshfallAudioGroup::Music);
		C->SetupAttachment(Holder->GetRootComponent());
		C->RegisterComponent();
		return C;
	};
	ActiveMusic = Make(TEXT("CityMusic"));
	IncomingMusic = Make(TEXT("CityMusicCrossfade"));
	// Playlist entries that were not imported count as missing clips (Unity null entries).
	TArray<FString> Playable = Playlist;
	for (FString& P : Playable)
	{
		if (!LoadSound(P)) P.Reset();
	}
	Playlist = Playable;
	for (FString& P : CombatPlaylist)
	{
		if (!LoadSound(P)) P.Reset();
	}
	CombatShuffleOrder = FAshfallAudioMix::ShuffledOrder(CombatPlaylist, -1, ShuffleRandom);
	CombatShufflePosition = -1;
	CombatTrackIndex = -1;
	bCombatMusicActive = false;
	bHostileCached = false;
	CombatPollTimer = 0.f;
	CombatCooldownTimer = 0.f;
	CombatGain = 1.f;
	ActiveCrossfadeDuration = FMath::Max(.1f, MusicFadeSeconds);
	FString LastStart;
	GConfig->GetString(*LastStartKey(), TEXT("LastStart"), LastStart, GGameUserSettingsIni);
	TArray<FString> Names;
	for (const FString& P : Playlist) Names.Add(P.IsEmpty() ? FString() : FPaths::GetBaseFilename(P));
	ShuffleOrder = FAshfallAudioMix::ShuffledOrder(Playlist, FAshfallAudioMix::IndexOfTrack(Names, LastStart), ShuffleRandom);
	ShufflePosition = 0;
	if (ShuffleOrder.Num() > 0)
	{
		TrackIndex = ShuffleOrder[0];
		ActiveMusic->SetSound(LoadSound(Playlist[TrackIndex]));
		GConfig->SetString(*LastStartKey(), TEXT("LastStart"), *Names[TrackIndex], GGameUserSettingsIni);
		GConfig->Flush(false, GGameUserSettingsIni);
		ActiveMusic->SetVolumeMultiplier(0.f);
		ActiveMusic->Play();
		ActiveTime = 0.f;
	}
	FadeIn = 0.f;
	Duck = 1.f;
}

bool UAshfallAudioSubsystem::DetectCombatEngaged() const
{
	if (CombatOverride.IsSet())
	{
		return CombatOverride.GetValue();
	}
	const UWorld* World = GetWorld();
	if (!World)
	{
		return false;
	}
	for (TActorIterator<AAshfallDroid> It(const_cast<UWorld*>(World)); It; ++It)
	{
		const AAshfallDroid* D = *It;
		if (IsValid(D) && D->Engaged())
		{
			return true;
		}
	}
	return false;
}

void UAshfallAudioSubsystem::StartMusicCrossfade(USoundBase* NextSound, float FadeSeconds)
{
	if (!ActiveMusic || !IncomingMusic || !NextSound)
	{
		return;
	}
	if (bTransitioning)
	{
		// Interrupt an in-progress crossfade cleanly without overlapping three components.
		IncomingMusic->Stop();
	}
	IncomingMusic->SetSound(NextSound);
	IncomingMusic->SetVolumeMultiplier(0.f);
	IncomingMusic->Play();
	IncomingTime = 0.f;
	Crossfade = 0.f;
	ActiveCrossfadeDuration = FMath::Max(.1f, FadeSeconds);
	bTransitioning = true;
	++MusicTransitions;
}

FString UAshfallAudioSubsystem::GetCurrentTrack() const
{
	return ActiveMusic && ActiveMusic->Sound ? ActiveMusic->Sound->GetName() : FString(TEXT("Music unavailable"));
}

FString UAshfallAudioSubsystem::MusicStateName() const
{
	const UAshfallSessionSubsystem* Session = UAshfallSessionSubsystem::Get(this);
	return Session ? FAshfallAudioMix::UnityStateName(Session->GetModal()) : FString(TEXT("Play"));
}

void UAshfallAudioSubsystem::NextMusic()
{
	if (!ActiveMusic || !IncomingMusic || bTransitioning) return;
	if (bCombatMusicActive && CombatShuffleOrder.Num() > 0)
	{
		const int32 Next = FAshfallAudioMix::AdvanceShuffle(CombatPlaylist, CombatShuffleOrder, CombatShufflePosition, CombatTrackIndex, ShuffleRandom);
		if (Next < 0) return;
		CombatTrackIndex = Next;
		StartMusicCrossfade(LoadSound(CombatPlaylist[Next]), FMath::Min(2.f, CombatFadeOutSeconds));
		return;
	}
	if (Playlist.Num() == 0) return;
	const int32 Next = FAshfallAudioMix::AdvanceShuffle(Playlist, ShuffleOrder, ShufflePosition, TrackIndex, ShuffleRandom);
	if (Next < 0) return;
	TrackIndex = Next;
	StartMusicCrossfade(LoadSound(Playlist[Next]), MusicFadeSeconds);
}

void UAshfallAudioSubsystem::ApplyMusicLevels()
{
	if (!ActiveMusic) return;
	// The Music setting is the class volume; the component carries the source level, duck, fade-in, combat boost and crossfade.
	const float Level = MusicSourceVolume * Duck * FadeIn * CombatGain;
	if (bTransitioning)
	{
		float OutGain = 1.f, InGain = 0.f;
		FAshfallAudioMix::EqualPowerCrossfade(Crossfade, OutGain, InGain);
		ActiveMusic->SetVolumeMultiplier(Level * OutGain);
		if (IncomingMusic) IncomingMusic->SetVolumeMultiplier(Level * InGain);
	}
	else
	{
		ActiveMusic->SetVolumeMultiplier(Level);
		if (IncomingMusic) IncomingMusic->SetVolumeMultiplier(0.f);
	}
}

void UAshfallAudioSubsystem::StepMusic(float Dt)
{
	if (!ActiveMusic) return;
	const float Target = FAshfallAudioMix::TargetMusicDuck(MusicStateName(), DialogueMusicLevel, TravelMusicLevel);
	Duck = FAshfallAudioMix::StepDuck(Duck, Target, Dt, DuckAttackSeconds, DuckReleaseSeconds);
	const float FadeInDelta = Dt / FMath::Max(.1f, MusicFadeSeconds);
	FadeIn = FMath::Min(1.f, FadeIn + FadeInDelta);

	if (CombatShuffleOrder.Num() > 0)
	{
		CombatPollTimer -= Dt;
		if (CombatPollTimer <= 0.f)
		{
			CombatPollTimer = 0.25f;
			bHostileCached = DetectCombatEngaged();
		}
		if (bHostileCached)
		{
			CombatCooldownTimer = CombatCooldownSeconds;
			if (!bCombatMusicActive)
			{
				const int32 Next = FAshfallAudioMix::AdvanceShuffle(CombatPlaylist, CombatShuffleOrder, CombatShufflePosition, CombatTrackIndex, ShuffleRandom);
				if (Next >= 0)
				{
					bCombatMusicActive = true;
					CombatTrackIndex = Next;
					StartMusicCrossfade(LoadSound(CombatPlaylist[Next]), CombatFadeInSeconds);
				}
			}
		}
		else if (bCombatMusicActive)
		{
			CombatCooldownTimer -= Dt;
			if (CombatCooldownTimer <= 0.f)
			{
				bCombatMusicActive = false;
				const int32 Next = FAshfallAudioMix::AdvanceShuffle(Playlist, ShuffleOrder, ShufflePosition, TrackIndex, ShuffleRandom);
				if (Next >= 0)
				{
					TrackIndex = Next;
					StartMusicCrossfade(LoadSound(Playlist[Next]), CombatFadeOutSeconds);
				}
			}
		}
	}

	const float TargetCombatGain = bCombatMusicActive ? CombatMusicVolumeScale : 1.f;
	CombatGain = FMath::FInterpTo(CombatGain, TargetCombatGain, Dt, 2.5f);

	ActiveTime += Dt;
	if (bTransitioning) IncomingTime += Dt;
	if (!bTransitioning && ActiveMusic->Sound)
	{
		const float Length = ActiveMusic->Sound->GetDuration();
		const float FadeWindow = FMath::Min(bCombatMusicActive ? FMath::Min(2.f, CombatFadeOutSeconds) : MusicFadeSeconds, Length * .45f);
		// A component that has not started yet (stream warming up) is given a second before it counts as stopped.
		const bool bStopped = ActiveTime > 1.f && !ActiveMusic->IsPlaying();
		if (bStopped || (Length > 0.f && Length < INDEFINITELY_LOOPING_DURATION && Length - ActiveTime <= FadeWindow)) NextMusic();
	}
	if (bTransitioning)
	{
		const float CrossDelta = Dt / FMath::Max(.1f, ActiveCrossfadeDuration);
		Crossfade = FMath::Min(1.f, Crossfade + CrossDelta);
		if (Crossfade >= 1.f)
		{
			ActiveMusic->Stop();
			Swap(ActiveMusic, IncomingMusic);
			ActiveTime = IncomingTime;
			bTransitioning = false;
		}
	}
	ApplyMusicLevels();
}

void UAshfallAudioSubsystem::ConfigurePlacedSources()
{
	UWorld* World = GetWorld();
	if (!World) return;
	TMap<FString, const FPlacedSource*> ByPath;
	for (const FPlacedSource& P : PlacedSources) ByPath.Add(P.Path, &P);
	ConfiguredSources = 0;
	TSet<FString> Seen;
	for (TActorIterator<AAmbientSound> It(World); It; ++It)
	{
		const FPlacedSource* P = nullptr;
		for (const FName& Tag : It->Tags)
		{
			if (const FPlacedSource* const* Found = ByPath.Find(Tag.ToString())) { P = *Found; break; }
		}
		if (!P)
		{
			// Sources whose Unity name is unique carry only that name as a tag.
			for (const FName& Tag : It->Tags)
			{
				for (const FPlacedSource& Q : PlacedSources)
				{
					if (FPaths::GetCleanFilename(Q.Path) == Tag.ToString() && !Q.Path.Contains(TEXT("/"))) { P = &Q; break; }
				}
				if (P) break;
			}
		}
		UAudioComponent* C = It->GetAudioComponent();
		if (!P || !C) continue;
		Seen.Add(P->Path);
		const FAshfallAttenuationPlan Plan = FAshfallAttenuationPlan::FromUnity(static_cast<EAshfallRolloff>(P->Rolloff), P->MinDistance, P->MaxDistance, P->SpatialBlend, P->Curve);
		C->bOverrideAttenuation = true;
		FSoundAttenuationSettings Settings = C->AttenuationOverrides;
		ApplyPlan(Settings, Plan);
		C->AttenuationOverrides = Settings;
		C->bAllowSpatialization = Plan.bSpatial;
		C->SoundClassOverride = GetClass(GroupFromMixer(P->MixerGroup));
		// Music and the weather layers are driven by their systems; the placed copies stay silent.
		const bool bDriven = P->MixerGroup == TEXT("Music") || P->Path.StartsWith(TEXT("Ward weather/"));
		if (bDriven)
		{
			C->bAutoActivate = false;
			C->Stop();
		}
		else
		{
			if (P->MixerGroup == TEXT("Ambience") && P->bLoop)
			{
				if (USoundBase* MssAmb = LoadMetaSound(EAshfallMetaSoundKind::AmbienceLayer))
				{
					if (USoundWave* OrigWave = Cast<USoundWave>(C->Sound))
					{
						const bool bWasPlaying = C->IsPlaying();
						if (bWasPlaying) C->Stop();
						C->SetSound(MssAmb);
						C->SetObjectArrayParameter(TEXT("Waves"), { OrigWave });
						C->SetBoolParameter(TEXT("Loop"), true);
						if (bWasPlaying) C->Play();
					}
				}
			}
			else if (C->IsPlaying())
			{
				C->Stop();
				C->Play();
			}
		}
		++ConfiguredSources;
	}
	PlacedMissing.Reset();
	for (const FPlacedSource& P : PlacedSources)
	{
		if (!P.Clip.IsEmpty() && !Seen.Contains(P.Path)) PlacedMissing.Add(P.Path);
	}
	UE_LOG(LogAshfallAudio, Log, TEXT("Configured %d placed sources (%d with a clip not found in the level)"), ConfiguredSources, PlacedMissing.Num());
}

void UAshfallAudioSubsystem::EnsureFootsteps()
{
	if (bFootstepsAttached) return;
	APlayerController* PC = GetWorld() ? GetWorld()->GetFirstPlayerController() : nullptr;
	ACharacter* Pawn = PC ? Cast<ACharacter>(PC->GetPawn()) : nullptr;
	if (!Pawn) return;
	if (!Pawn->FindComponentByClass<UAshfallFootstepComponent>())
	{
		UAshfallFootstepComponent* F = NewObject<UAshfallFootstepComponent>(Pawn, TEXT("AshfallFootsteps"));
		F->RegisterComponent();
	}
	bFootstepsAttached = true;
}

void UAshfallAudioSubsystem::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);
	FAshfallAtmosphereQa::TickSideMailbox(GetWorld(), DeltaTime);
	if (!bStarted) return;
	if (AppliedRevision != FAshfallSettings::Revision) ApplyVolumes();
	StepMusic(DeltaTime);
	EnsureFootsteps();
}

// ---------------------------------------------------------------------------------------------------------- QA

void UAshfallAudioSubsystem::AppendQaSnapshot(const TSharedRef<FJsonObject>& Root) const
{
	TSharedRef<FJsonObject> A = MakeShared<FJsonObject>();
	A->SetBoolField(TEXT("available"), bAudioLoaded);
	A->SetStringField(TEXT("track"), GetCurrentTrack());
	A->SetNumberField(TEXT("musicTransitions"), MusicTransitions);
	A->SetBoolField(TEXT("musicPlaying"), ActiveMusic && ActiveMusic->IsPlaying());
	A->SetNumberField(TEXT("musicVolume"), ActiveMusic ? ActiveMusic->VolumeMultiplier : 0.f);
	A->SetNumberField(TEXT("duck"), Duck);
	A->SetNumberField(TEXT("fadeIn"), FadeIn);
	A->SetBoolField(TEXT("crossfading"), bTransitioning);
	A->SetBoolField(TEXT("combatMusic"), bCombatMusicActive);
	A->SetNumberField(TEXT("combatTrackCount"), CombatShuffleOrder.Num());
	A->SetStringField(TEXT("state"), MusicStateName());
	A->SetBoolField(TEXT("transientClasses"), bTransientClasses);
	TSharedRef<FJsonObject> Vols = MakeShared<FJsonObject>();
	for (int32 I = 0; I < Classes.Num(); ++I)
	{
		if (const USoundClass* C = Classes[I].Get()) Vols->SetNumberField(GroupName(static_cast<EAshfallAudioGroup>(I)).ToLower(), C->Properties.Volume);
	}
	A->SetObjectField(TEXT("classVolumes"), Vols);
	const FAshfallSettings& S = FAshfallSettings::Get();
	TSharedRef<FJsonObject> Set = MakeShared<FJsonObject>();
	Set->SetNumberField(TEXT("master"), S.Master);
	Set->SetBoolField(TEXT("muted"), S.bMuted);
	Set->SetNumberField(TEXT("music"), S.Music);
	Set->SetNumberField(TEXT("ambience"), S.Ambience);
	Set->SetNumberField(TEXT("effects"), S.Effects);
	Set->SetBoolField(TEXT("reducedMotion"), S.bReducedMotion);
	A->SetObjectField(TEXT("settings"), Set);
	A->SetNumberField(TEXT("placedSourcesConfigured"), ConfiguredSources);
	A->SetNumberField(TEXT("placedSourcesMissing"), PlacedMissing.Num());
	int32 MetaSoundLoadedCount = 0;
	TSharedRef<FJsonObject> MetaSoundMap = MakeShared<FJsonObject>();
	for (uint8 K = 0; K < static_cast<uint8>(EAshfallMetaSoundKind::Count); ++K)
	{
		const EAshfallMetaSoundKind Kind = static_cast<EAshfallMetaSoundKind>(K);
		const bool bHas = IsMetaSoundLoaded(Kind);
		if (bHas) ++MetaSoundLoadedCount;
		MetaSoundMap->SetBoolField(AshfallMetaSounds::AssetName(Kind), bHas);
	}
	A->SetNumberField(TEXT("metaSoundsLoaded"), MetaSoundLoadedCount);
	A->SetObjectField(TEXT("metaSounds"), MetaSoundMap);
	TArray<TSharedPtr<FJsonValue>> Sources;
	if (const UWorld* World = GetWorld())
	{
		for (TActorIterator<AAmbientSound> It(const_cast<UWorld*>(World)); It; ++It)
		{
			const UAudioComponent* C = It->GetAudioComponent();
			if (!C) continue;
			TSharedRef<FJsonObject> O = MakeShared<FJsonObject>();
			O->SetStringField(TEXT("name"), It->Tags.Num() ? It->Tags[0].ToString() : It->GetName());
			O->SetStringField(TEXT("clip"), C->Sound ? C->Sound->GetName() : FString());
			O->SetBoolField(TEXT("playing"), C->IsPlaying());
			O->SetNumberField(TEXT("volume"), C->VolumeMultiplier);
			O->SetStringField(TEXT("class"), C->SoundClassOverride ? C->SoundClassOverride->GetName() : FString());
			O->SetBoolField(TEXT("spatial"), C->bOverrideAttenuation && C->AttenuationOverrides.bAttenuate);
			Sources.Add(MakeShared<FJsonValueObject>(O));
		}
	}
	A->SetArrayField(TEXT("sources"), Sources);
	Root->SetObjectField(TEXT("audio"), A);

	// Unity NativeQa "footsteps": StepCount, LandCount, surface, clip, under.
	const APlayerController* PC = GetWorld() ? GetWorld()->GetFirstPlayerController() : nullptr;
	const APawn* Pawn = PC ? PC->GetPawn() : nullptr;
	if (const UAshfallFootstepComponent* F = Pawn ? Pawn->FindComponentByClass<UAshfallFootstepComponent>() : nullptr)
	{
		TSharedRef<FJsonObject> O = MakeShared<FJsonObject>();
		O->SetNumberField(TEXT("StepCount"), F->StepCount);
		O->SetNumberField(TEXT("LandCount"), F->LandCount);
		O->SetStringField(TEXT("surface"), FAshfallFootstepModel::SurfaceName(F->LastSurface));
		O->SetStringField(TEXT("clip"), F->LastClip);
		FString HitPath;
		O->SetStringField(TEXT("under"), FAshfallFootstepModel::SurfaceName(F->SurfaceUnderfoot(&HitPath)));
		O->SetStringField(TEXT("underHit"), HitPath);
		O->SetNumberField(TEXT("level"), F->LastLevel);
		O->SetNumberField(TEXT("leftFoot"), F->LastLeftHeight);
		O->SetNumberField(TEXT("rightFoot"), F->LastRightHeight);
		Root->SetObjectField(TEXT("footsteps"), O);
	}
}

bool UAshfallAudioSubsystem::HandleQaCommand(const FString& Action, const TSharedPtr<FJsonObject>& Command, const FString& Folder, FString& OutError)
{
	if (Action == TEXT("dev.audio.next"))
	{
		NextMusic();
		return true;
	}
	if (Action == TEXT("dev.audio.combat"))
	{
		bool bActive = false;
		if (Command.IsValid() && Command->TryGetBoolField(TEXT("active"), bActive))
		{
			CombatOverride = bActive;
			bHostileCached = bActive;
			CombatPollTimer = 0.25f;
		}
		else
		{
			CombatOverride.Reset();
			CombatPollTimer = 0.f;
		}
		return true;
	}
	if (Action == TEXT("dev.audio.volumes"))
	{
		// Same effect as moving the Settings > Sound sliders (not saved).
		FAshfallSettings& S = FAshfallSettings::Get();
		auto Read = [&Command](const TCHAR* Field, float& Value)
		{
			double V = 0.0;
			if (Command.IsValid() && Command->TryGetNumberField(Field, V)) Value = FMath::Clamp(float(V), 0.f, 1.f);
		};
		Read(TEXT("master"), S.Master);
		Read(TEXT("music"), S.Music);
		Read(TEXT("ambience"), S.Ambience);
		Read(TEXT("effects"), S.Effects);
		bool bMuted = S.bMuted;
		if (Command.IsValid() && Command->TryGetBoolField(TEXT("muted"), bMuted)) S.bMuted = bMuted;
		FAshfallSettings::Changed();
		S.Apply(GetWorld());
		return true;
	}
	if (Action == TEXT("dev.audio.state"))
	{
		TSharedRef<FJsonObject> Root = MakeShared<FJsonObject>();
		AppendQaSnapshot(Root);
		TArray<TSharedPtr<FJsonValue>> Missing;
		for (const FString& P : PlacedMissing) Missing.Add(MakeShared<FJsonValueString>(P));
		Root->SetArrayField(TEXT("placedMissing"), Missing);
		TArray<TSharedPtr<FJsonValue>> Tracks;
		for (const FString& P : Playlist) Tracks.Add(MakeShared<FJsonValueString>(P));
		Root->SetArrayField(TEXT("playlist"), Tracks);
		FString Text;
		const TSharedRef<TJsonWriter<TCHAR, TPrettyJsonPrintPolicy<TCHAR>>> W = TJsonWriterFactory<TCHAR, TPrettyJsonPrintPolicy<TCHAR>>::Create(&Text);
		FJsonSerializer::Serialize(Root, W);
		if (!FFileHelper::SaveStringToFile(Text, *FPaths::Combine(Folder, TEXT("audio-state.json"))))
		{
			OutError = TEXT("io_error: cannot write audio-state.json");
		}
		return true;
	}
	return false;
}
