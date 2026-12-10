#include "Npc/AshfallPerson.h"

#include "AI/AshfallCrowdAIController.h"
#include "Animation/AnimSequence.h"
#include "Animation/Skeleton.h"
#include "Ashfall.h"
#include "Camera/PlayerCameraManager.h"
#include "Characters/AshfallMetaHumanFaceAnimInstance.h"
#include "Characters/AshfallWardrobeComponent.h"
#include "Characters/AshfallWardrobeData.h"
#include "Components/AudioComponent.h"
#include "Components/CapsuleComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Core/AshfallMath.h"
#include "Core/AshfallUnitySpace.h"
#include "Dom/JsonObject.h"
#include "Engine/CollisionProfile.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/World.h"
#include "Game/AshfallSessionSubsystem.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/Pawn.h"
#include "HAL/FileManager.h"
#include "Kismet/GameplayStatics.h"
#include "Misc/PackageName.h"
#include "Misc/Paths.h"
#include "Navigation/CrowdFollowingComponent.h"
#include "NavigationSystem.h"
#include "Npc/AshfallBarkDirector.h"
#include "Npc/AshfallPeopleAnimInstance.h"
#include "Npc/AshfallPersonAnimInstance.h"
#include "Npc/AshfallPeopleSubsystem.h"
#include "Sound/SoundBase.h"
#include "Weather/AshfallWeatherModel.h"
#include "World/AshfallTimeSubsystem.h"

#include UE_INLINE_GENERATED_CPP_BY_NAME(AshfallPerson)

namespace
{
	using AshfallMath::Repeat;
	/** Unity Mathf.SmoothDamp (maxSpeed infinite). */
	float SmoothDamp(float Current, float Target, float& Velocity, float SmoothTime, float Dt)
	{
		if (Dt <= 0.f) { return Current; }
		SmoothTime = FMath::Max(.0001f, SmoothTime);
		const float Omega = 2.f / SmoothTime, X = Omega * Dt;
		const float Exp = 1.f / (1.f + X + .48f * X * X + .235f * X * X * X);
		const float Change = Current - Target, Original = Target;
		const float T = Current - Change;
		const float Temp = (Velocity + Omega * Change) * Dt;
		Velocity = (Velocity - Omega * Temp) * Exp;
		float Out = T + (Change + Temp) * Exp;
		if ((Original - Current > 0.f) == (Out > Original)) { Out = Original; Velocity = (Out - Original) / Dt; }
		return Out;
	}
	float YawOf(const FVector& UnityDir) { return FMath::RadiansToDegrees(FMath::Atan2(UnityDir.X, UnityDir.Z)); }
	inline FVector Flat(const FVector& V) { return AshfallMath::FlatUnity(V); }
	double GetNum(const FJsonObject& O, const TCHAR* F, double Default)
	{
		double V; return O.TryGetNumberField(F, V) ? V : Default;
	}
	FVector UnityVec(const TArray<TSharedPtr<FJsonValue>>& A)
	{
		return A.Num() >= 3 ? FVector(A[0]->AsNumber(), A[1]->AsNumber(), A[2]->AsNumber()) : FVector::ZeroVector;
	}
}

bool AAshfallPerson::bFreezeBehaviour = false;
float AAshfallPerson::GlobalWalkSpeedScale = 1.f;
bool AAshfallPerson::bBumpReactionsEnabled = true;

TArray<TWeakObjectPtr<AAshfallPerson>>& AAshfallPerson::ActiveRoutines()
{
	static TArray<TWeakObjectPtr<AAshfallPerson>> List;
	return List;
}

AAshfallPerson::AAshfallPerson(const FObjectInitializer& ObjectInitializer)
	: Super(ObjectInitializer)
{
	PrimaryActorTick.bCanEverTick = true;
	AIControllerClass = AAshfallCrowdAIController::StaticClass();
	AutoPossessAI = EAutoPossessAI::PlacedInWorldOrSpawned;
	SpawnCollisionHandlingMethod = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;

	bUseControllerRotationPitch = false;
	bUseControllerRotationYaw = false;
	bUseControllerRotationRoll = false;

	UCapsuleComponent* Capsule = GetCapsuleComponent();
	Capsule->InitCapsuleSize(30.f, 88.f);
	Capsule->SetCollisionProfileName(UCollisionProfile::CustomCollisionProfileName);
	// Default to QueryOnly + ignore static/dynamic world so placed Static/Walker people are never depenetrated off authored spots; Routine re-enables full walking collision in BeginPlay.
	Capsule->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
	Capsule->SetCollisionObjectType(ECC_Pawn);
	Capsule->SetCollisionResponseToAllChannels(ECR_Block);
	Capsule->SetCollisionResponseToChannel(ECC_Camera, ECR_Ignore);
	Capsule->SetCollisionResponseToChannel(ECC_Visibility, ECR_Ignore);
	Capsule->SetCollisionResponseToChannel(ECC_WorldStatic, ECR_Ignore);
	Capsule->SetCollisionResponseToChannel(ECC_WorldDynamic, ECR_Ignore);
	Capsule->SetCanEverAffectNavigation(false);
	Capsule->SetHiddenInGame(true);

	Mesh = GetMesh();
	Mesh->SetupAttachment(Capsule);
	Mesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Mesh->SetRelativeLocation(FVector(0.f, 0.f, -88.f));
	// Contract: imported characters face Unreal +Y, so the mesh gets -90 yaw. The importer sets scale and offset.
	Mesh->SetRelativeRotation(FRotator(0.f, -90.f, 0.f));
	Mesh->SetBoundsScale(1.4f);
	// Unity culls skinning and animation off screen (LOD groups, culling mode); the pose ticks only when rendered.
	Mesh->VisibilityBasedAnimTickOption = EVisibilityBasedAnimTickOption::OnlyTickPoseWhenRendered;

	if (UCharacterMovementComponent* Move = GetCharacterMovement())
	{
		Move->bOrientRotationToMovement = true;
		Move->bUseControllerDesiredRotation = false;
		Move->RotationRate = FRotator(0.f, 260.f, 0.f);
		Move->MaxStepHeight = 45.f;
		Move->SetWalkableFloorAngle(46.f);
		Move->MaxAcceleration = 1400.f;
		Move->BrakingDecelerationWalking = 1400.f;
		Move->bUseRVOAvoidance = false;
		Move->bRequestedMoveUseAcceleration = true;
		Move->bEnablePhysicsInteraction = false;
		Move->bRunPhysicsWithNoController = false;
		Move->DisableMovement();
		Move->SetComponentTickEnabled(false);
	}

	Voice = CreateDefaultSubobject<UAudioComponent>(TEXT("Voice"));
	Voice->SetupAttachment(Capsule);
	Voice->SetRelativeLocation(FVector(0.f, 0.f, HeadHeight - 88.f));
	Voice->bAutoActivate = false;
	// Unity voice source: linear roll-off from 1.5 m to 14 m (dialogue; barks set their own max distance).
	Voice->bOverrideAttenuation = true;
	Voice->AttenuationOverrides.bAttenuate = true;
	Voice->AttenuationOverrides.bSpatialize = true;
	Voice->AttenuationOverrides.DistanceAlgorithm = EAttenuationDistanceModel::Linear;
	Voice->AttenuationOverrides.AttenuationShapeExtents = FVector(150.f, 0.f, 0.f);
	Voice->AttenuationOverrides.FalloffDistance = 1250.f;

	BarkVoice = CreateDefaultSubobject<UAudioComponent>(TEXT("BarkVoice"));
	BarkVoice->SetupAttachment(Capsule);
	BarkVoice->SetRelativeLocation(FVector(0.f, 0.f, 155.f - 88.f));
	BarkVoice->bAutoActivate = false;
	// Unity NpcBarker: spatial blend .85, linear from 1.5 m to maxDistance (18 m).
	BarkVoice->bOverrideAttenuation = true;
	BarkVoice->AttenuationOverrides.bAttenuate = true;
	BarkVoice->AttenuationOverrides.bSpatialize = true;
	BarkVoice->AttenuationOverrides.DistanceAlgorithm = EAttenuationDistanceModel::Linear;
	BarkVoice->AttenuationOverrides.AttenuationShapeExtents = FVector(150.f, 0.f, 0.f);
	BarkVoice->AttenuationOverrides.FalloffDistance = 1650.f;

	Wardrobe = CreateDefaultSubobject<UAshfallWardrobeComponent>(TEXT("Wardrobe"));
}

void AAshfallPerson::PostInitProperties()
{
	Super::PostInitProperties();
	Mesh = GetMesh();
	if (!Mesh)
	{
		Mesh = FindComponentByClass<USkeletalMeshComponent>();
	}
}

void AAshfallPerson::PostLoad()
{
	Super::PostLoad();
	Mesh = GetMesh();
	if (!Mesh)
	{
		Mesh = FindComponentByClass<USkeletalMeshComponent>();
	}
}

FVector AAshfallPerson::GetFeetLocation() const
{
	const float HalfHeight = GetCapsuleComponent() ? GetCapsuleComponent()->GetUnscaledCapsuleHalfHeight() : 88.f;
	return GetActorLocation() - FVector(0.f, 0.f, HalfHeight);
}

UAshfallPeopleAnimInstance* AAshfallPerson::GetAnimInstance() const
{
	return Mesh ? Cast<UAshfallPeopleAnimInstance>(Mesh->GetAnimInstance()) : nullptr;
}

FString AAshfallPerson::GetDisplayName() const
{
	return DisplayNameFromBarks.IsEmpty() ? PersonId : DisplayNameFromBarks;
}

FVector AAshfallPerson::GetHeadLocation() const
{
	if (Mesh && Mesh->GetSkeletalMeshAsset())
	{
		for (const TCHAR* Name : { TEXT("Head"), TEXT("head") })
		{
			if (Mesh->GetBoneIndex(FName(Name)) != INDEX_NONE) { return Mesh->GetBoneLocation(FName(Name)); }
		}
	}
	return GetFeetLocation() + FVector(0, 0, 160);
}

void AAshfallPerson::ApplyConfig(const FJsonObject& E)
{
	E.TryGetStringField(TEXT("kind"), Kind);
	FString CharStr;
	if (CharacterId.IsNone() && E.TryGetStringField(TEXT("character"), CharStr) && !CharStr.IsEmpty())
	{
		CharacterId = FName(*CharStr);
	}
	const TSharedPtr<FJsonObject>* Obj;
	if (E.TryGetObjectField(TEXT("animation"), Obj))
	{
		const FJsonObject& A = **Obj;
		WalkStride = float(GetNum(A, TEXT("walkStrideSpeed"), WalkStride));
		RunStride = float(GetNum(A, TEXT("runStrideSpeed"), RunStride));
		BlendSeconds = float(GetNum(A, TEXT("blendSeconds"), BlendSeconds));
		IdleJitter = float(GetNum(A, TEXT("idleSpeedJitter"), IdleJitter));
		IdlePhaseFixed = float(GetNum(A, TEXT("idlePhase"), 0.0));
		A.TryGetBoolField(TEXT("randomIdlePhase"), bRandomIdlePhase);
		const TSharedPtr<FJsonObject>* Roles;
		if (A.TryGetObjectField(TEXT("roles"), Roles) && !CharacterId.IsNone())
		{
			const FString Id = CharacterId.ToString();
			auto Fill = [&](TSoftObjectPtr<UAnimSequence>& Slot, const TCHAR* Key)
			{
				FString Role;
				if ((*Roles)->TryGetStringField(Key, Role) && !Role.IsEmpty())
				{
					const FString PkgPath = FString::Printf(TEXT("/Game/Ashfall/Ported/Characters/%s/A_%s_%s"), *Id, *Id, *Role);
					if (FPackageName::DoesPackageExist(PkgPath))
					{
						Slot = TSoftObjectPtr<UAnimSequence>(FSoftObjectPath(FString::Printf(TEXT("%s.A_%s_%s"), *PkgPath, *Id, *Role)));
					}
					else
					{
						Slot.Reset();
					}
				}
			};
			Fill(IdleAnimation, TEXT("idle")); Fill(WalkAnimation, TEXT("walk")); Fill(RunAnimation, TEXT("run")); Fill(TalkAnimation, TEXT("talk"));
		}
	}
	if (E.TryGetObjectField(TEXT("npc"), Obj)) { (*Obj)->TryGetBoolField(TEXT("beyondCityEdge"), bBeyondCityEdge); }
	if (E.TryGetObjectField(TEXT("walker"), Obj))
	{
		const FJsonObject& W = **Obj;
		const TArray<TSharedPtr<FJsonValue>>* Wps;
		Waypoints.Reset();
		if (W.TryGetArrayField(TEXT("waypoints"), Wps))
		{
			for (const auto& V : *Wps) { if (V->Type == EJson::Array) { Waypoints.Add(UnityVec(V->AsArray())); } }
		}
		WalkerSpeed = float(GetNum(W, TEXT("speed"), 1.0));
		WalkerPhase = float(GetNum(W, TEXT("phase"), 0.0));
		TurnLookAhead = float(GetNum(W, TEXT("turnLookAhead"), .18));
		TurnSharpness = float(GetNum(W, TEXT("turnSharpness"), 12.0));
		EaseDistance = float(GetNum(W, TEXT("easeDistance"), .9));
		SlowFactor = float(GetNum(W, TEXT("slowFactor"), .45));
		W.TryGetBoolField(TEXT("reactToWeatherAndTime"), bReactToTime);
		const TArray<TSharedPtr<FJsonValue>>* S;
		Stops.Reset();
		if (W.TryGetArrayField(TEXT("stops"), S))
		{
			for (const auto& V : *S)
			{
				const TSharedPtr<FJsonObject> O = V->AsObject();
				if (!O) { continue; }
				FAshfallWalkerStop& St = Stops.AddDefaulted_GetRef();
				St.Waypoint = int32(GetNum(*O, TEXT("waypoint"), 0));
				St.Seconds = float(GetNum(*O, TEXT("seconds"), 20));
				St.FacingYaw = float(GetNum(*O, TEXT("facingYaw"), 0));
				O->TryGetBoolField(TEXT("talkClip"), St.bTalkClip);
				O->TryGetStringField(TEXT("label"), St.Label);
			}
		}
		if (Waypoints.Num() >= 2) { Mode = EAshfallPersonMode::Walker; }
	}
	if (E.TryGetObjectField(TEXT("routine"), Obj))
	{
		const FJsonObject& R = **Obj;
		FString NetName; R.TryGetStringField(TEXT("network"), NetName);
		if (UAshfallPeopleSubsystem* People = UAshfallPeopleSubsystem::Get(this)) { Network = People->GetNetwork(NetName); }
		R.TryGetStringField(TEXT("homeZone"), HomeZone);
		Identity = int32(GetNum(R, TEXT("identity"), 0));
		R.TryGetBoolField(TEXT("child"), bChild);
		R.TryGetBoolField(TEXT("stayInHomeZone"), bStayInHomeZone);
		RoutineSpeed = float(GetNum(R, TEXT("speed"), 1.35));
		Radius = float(GetNum(R, TEXT("radius"), .28));
		Height = float(GetNum(R, TEXT("height"), 1.8));
		const TArray<TSharedPtr<FJsonValue>>* Pause;
		if (R.TryGetArrayField(TEXT("pauseSeconds"), Pause) && Pause->Num() == 2) { PauseSeconds = FVector2D((*Pause)[0]->AsNumber(), (*Pause)[1]->AsNumber()); }
		if (Network) { Mode = EAshfallPersonMode::Routine; }
	}
	if (E.TryGetObjectField(TEXT("lookAt"), Obj))
	{
		const FJsonObject& L = **Obj;
		bLookAt = true;
		FocusRadius = float(GetNum(L, TEXT("focusRadius"), FocusRadius)); MaxYaw = float(GetNum(L, TEXT("maxYaw"), MaxYaw));
		MaxPitch = float(GetNum(L, TEXT("maxPitch"), MaxPitch)); RestWeight = float(GetNum(L, TEXT("restWeight"), RestWeight));
		FocusWeight = float(GetNum(L, TEXT("focusWeight"), FocusWeight)); NeckShare = float(GetNum(L, TEXT("neckShare"), NeckShare));
		SettleSeconds = float(GetNum(L, TEXT("settleSeconds"), SettleSeconds)); GlanceYaw = float(GetNum(L, TEXT("glanceYaw"), GlanceYaw));
		GlanceHold = float(GetNum(L, TEXT("glanceHold"), GlanceHold)); LookActiveDistance = float(GetNum(L, TEXT("activeDistance"), LookActiveDistance));
		const TArray<TSharedPtr<FJsonValue>>* GI;
		if (L.TryGetArrayField(TEXT("glanceInterval"), GI) && GI->Num() == 2) { GlanceInterval = FVector2D((*GI)[0]->AsNumber(), (*GI)[1]->AsNumber()); }
	}
	if (E.TryGetObjectField(TEXT("armPose"), Obj)) { Arms.ReadJson(**Obj); }
	if (E.TryGetObjectField(TEXT("variants"), Obj))
	{
		VariantsJson = *Obj;
		const TSharedPtr<FJsonObject>* ModVar = nullptr;
		if (!ModularConfigOverride.IsValid() && VariantsJson->TryGetObjectField(TEXT("modular"), ModVar) && ModVar && ModVar->IsValid())
		{
			ModularConfigOverride = *ModVar;
		}
	}
	if (!ModularConfigOverride.IsValid() && E.TryGetObjectField(TEXT("modular"), Obj) && Obj && Obj->IsValid())
	{
		ModularConfigOverride = *Obj;
	}
	FString DefaultVariant;
	if (Variant.IsNone() && E.TryGetStringField(TEXT("variant"), DefaultVariant) && !DefaultVariant.IsEmpty()) { Variant = FName(*DefaultVariant); }
	if (E.TryGetObjectField(TEXT("barker"), Obj))
	{
		const FJsonObject& B = **Obj;
		FString Set; B.TryGetStringField(TEXT("set"), Set);
		BarkSetId = Set.IsEmpty() ? NAME_None : FName(*Set);
		GreetRadius = float(GetNum(B, TEXT("greetRadius"), GreetRadius)); RearmMargin = float(GetNum(B, TEXT("rearmMargin"), RearmMargin));
		IdleRadius = float(GetNum(B, TEXT("idleRadius"), IdleRadius)); WeaponRadius = float(GetNum(B, TEXT("weaponRadius"), WeaponRadius));
		PassRadius = float(GetNum(B, TEXT("passRadius"), PassRadius)); VoiceHeight = float(GetNum(B, TEXT("voiceHeight"), VoiceHeight));
		BarkVoiceGain = float(GetNum(B, TEXT("voiceGain"), BarkVoiceGain)); BarkMaxDistance = float(GetNum(B, TEXT("maxDistance"), BarkMaxDistance));
	}
	bConfigured = true;
}

void AAshfallPerson::BeginPlay()
{
	Super::BeginPlay();
	UCapsuleComponent* Capsule = GetCapsuleComponent();
	if (Capsule && GetRootComponent() != Capsule)
	{
		Capsule->SetWorldTransform(GetActorTransform());
		SetRootComponent(Capsule);
	}
	Mesh = GetMesh();
	if (!Mesh)
	{
		Mesh = FindComponentByClass<USkeletalMeshComponent>();
	}
	if (!Mesh)
	{
		Mesh = NewObject<USkeletalMeshComponent>(this, ACharacter::MeshComponentName);
		Mesh->SetupAttachment(Capsule ? static_cast<USceneComponent*>(Capsule) : GetRootComponent());
		Mesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Mesh->SetRelativeLocation(FVector(0.f, 0.f, -88.f));
		Mesh->SetRelativeRotation(FRotator(0.f, -90.f, 0.f));
		Mesh->SetBoundsScale(1.4f);
		Mesh->VisibilityBasedAnimTickOption = EVisibilityBasedAnimTickOption::OnlyTickPoseWhenRendered;
		Mesh->RegisterComponent();
	}
	else
	{
		Mesh->SetBoundsScale(1.4f);
	}
	if (Capsule && Mesh && Mesh->GetAttachParent() != Capsule)
	{
		Mesh->AttachToComponent(Capsule, FAttachmentTransformRules::KeepRelativeTransform);
	}
	if (Capsule && Voice && Voice->GetAttachParent() != Capsule)
	{
		Voice->AttachToComponent(Capsule, FAttachmentTransformRules::KeepRelativeTransform);
	}
	if (Capsule && BarkVoice && BarkVoice->GetAttachParent() != Capsule)
	{
		BarkVoice->AttachToComponent(Capsule, FAttachmentTransformRules::KeepRelativeTransform);
	}
	if (Mesh) { BaseMeshRotation = Mesh->GetRelativeRotation().Quaternion(); bMeshBaseKnown = true; }

	UAshfallPeopleSubsystem* People = UAshfallPeopleSubsystem::Get(this);
	if (People)
	{
		People->Register(this);
		if (!PersonId.IsEmpty())
		{
			if (const TSharedPtr<FJsonObject> Entry = People->FindEntry(FName(*PersonId))) { ApplyConfig(*Entry); }
		}
	}

	const float CapsuleRadius = (Mode == EAshfallPersonMode::Routine) ? FMath::Max(18.f, Radius * 100.f) : 30.f;
	const float HalfHeight = (Mode == EAshfallPersonMode::Routine) ? FMath::Max(CapsuleRadius, Height * 50.f) : 88.f;
	const bool bWardRobot = CharacterId.ToString().ToLower().StartsWith(TEXT("ward_bot_"));
	if (bWardRobot)
	{
		HeadHeight = FMath::Max(85.f, Height * 88.f);
	}
	if (Capsule)
	{
		Capsule->SetCapsuleSize(CapsuleRadius, HalfHeight, true);
	}
	if (Mesh && Mesh->GetRelativeLocation().Z > -HalfHeight * 0.5f)
	{
		FVector RelLoc = Mesh->GetRelativeLocation();
		RelLoc.Z -= HalfHeight;
		Mesh->SetRelativeLocation(RelLoc);
		SetActorLocation(GetActorLocation() + FVector(0.f, 0.f, HalfHeight), false, nullptr, ETeleportType::TeleportPhysics);
	}
	else if (bWardRobot && Mesh)
	{
		FVector RelLoc = Mesh->GetRelativeLocation();
		RelLoc.Z = -HalfHeight;
		Mesh->SetRelativeLocation(RelLoc);
	}
	if (Voice) { Voice->SetRelativeLocation(FVector(0.f, 0.f, HeadHeight - HalfHeight)); }
	if (BarkVoice) { BarkVoice->SetRelativeLocation(FVector(0.f, 0.f, VoiceHeight * 100.f - HalfHeight)); }

	auto BindVoiceEnvelope = [WeakSelf = TWeakObjectPtr<AAshfallPerson>(this)](UAudioComponent* AudioComp)
	{
		if (!AudioComp) { return; }
		AudioComp->OnAudioSingleEnvelopeValueNative.AddLambda(
			[WeakSelf](const UAudioComponent*, const USoundWave*, const float EnvelopeValue)
			{
				if (AAshfallPerson* Self = WeakSelf.Get())
				{
					const float NormEnv = FMath::Clamp(EnvelopeValue * 2.5f, 0.f, 1.f);
					Self->UpdateSpeechAudioEnvelope(NormEnv);
					if (USkeletalMeshComponent* FaceComp = Self->Wardrobe ? Self->Wardrobe->GetFaceMeshComponent() : nullptr)
					{
						if (UAshfallMetaHumanFaceAnimInstance* FaceAnim = Cast<UAshfallMetaHumanFaceAnimInstance>(FaceComp->GetAnimInstance()))
						{
							FaceAnim->SetSpeechAudioEnvelope(NormEnv, 0.5f);
						}
					}
				}
			});
	};
	BindVoiceEnvelope(Voice);
	BindVoiceEnvelope(BarkVoice);

	UnityPos = FAshfallUnitySpace::PositionToUnity(GetFeetLocation());
	UnityYaw = FAshfallUnitySpace::YawToUnity(float(GetActorRotation().Yaw));

	// Original model as placed (kept so a run-time switch can come back to it), then the chosen variant.
	SaveOriginalStateIfNeeded();
	if (Wardrobe && Mesh)
	{
		Wardrobe->SetLeaderMesh(Mesh);
	}
	bool bModularAutoApplied = false;
	{
		TSharedPtr<FJsonObject> ModEntry, ModRoot;
		const bool bHasModular = ResolveModularConfig(ModEntry, ModRoot);
		bool bDefaultEnabled = true;
		if (ModRoot.IsValid())
		{
			ModRoot->TryGetBoolField(TEXT("defaultEnabled"), bDefaultEnabled);
		}
		if (bHasModular && (Variant == TEXT("modular") || bDefaultEnabled))
		{
			if (ApplyModularVariant())
			{
				ActiveVariant = TEXT("modular");
				Variant = TEXT("modular");
				bModularAutoApplied = true;
			}
		}
	}
	if (!bModularAutoApplied && !Variant.IsNone() && Variant != TEXT("original") && Variant != TEXT("modular") && VariantsJson)
	{
		const TSharedPtr<FJsonObject>* V;
		if (VariantsJson->TryGetObjectField(Variant.ToString(), V) && ApplyVariantJson(**V)) { ActiveVariant = Variant; }
	}
	if (!Mesh || !Mesh->GetSkeletalMeshAsset())
	{
		// Nobody to see: no invisible wall and no prompt (AAshfallNpc) either.
		SetActorHiddenInGame(true);
		if (Capsule) { Capsule->SetCollisionEnabled(ECollisionEnabled::NoCollision); }
		if (UCharacterMovementComponent* Move = GetCharacterMovement()) { Move->DisableMovement(); Move->SetComponentTickEnabled(false); }
		if (AAshfallCrowdAIController* AI = Cast<AAshfallCrowdAIController>(GetController()))
		{
			if (UCrowdFollowingComponent* Crowd = AI->GetCrowdFollowingComponent()) { Crowd->SetCrowdSimulationState(ECrowdSimulationState::Disabled); }
		}
		SetActorTickEnabled(false);
		return;
	}
	SetupAnimation();
	if (Mode == EAshfallPersonMode::Static)
	{
		// A few people stand below the ground in the Unity scene (Rell and Ossa at the West Gate checkpoint: the ground
		// collider is 23.7 / 10.9 cm above their transforms). Lift a standing person onto ground found up to 35 cm
		// above its root; walkers and residents keep their authored route heights.
		FCollisionQueryParams SnapParams(SCENE_QUERY_STAT(AshfallPersonSnap), false, this);
		FHitResult Hit;
		const FVector Feet0 = GetFeetLocation();
		if (GetWorld()->LineTraceSingleByChannel(Hit, Feet0 + FVector(0, 0, 60), Feet0 - FVector(0, 0, 40), ECC_Visibility, SnapParams) && !Hit.bStartPenetrating)
		{
			const double Up = Hit.ImpactPoint.Z - Feet0.Z;
			if (Up > 1.0 && Up <= 35.0)
			{
				SetActorLocation(FVector(Feet0.X, Feet0.Y, Hit.ImpactPoint.Z + HalfHeight));
				UnityPos = FAshfallUnitySpace::PositionToUnity(GetFeetLocation());
				GroundSnapCm = float(Up);
			}
		}
	}
	UpdateGround();
	if (bBeyondCityEdge && !bHasGround)
	{
		// Outside the exported city there is no ground yet (the Berms are not ported): keep them out of sight.
		SetActorHiddenInGame(true);
		if (Capsule) { Capsule->SetCollisionEnabled(ECollisionEnabled::NoCollision); }
		if (UCharacterMovementComponent* Move = GetCharacterMovement()) { Move->DisableMovement(); Move->SetComponentTickEnabled(false); }
		if (AAshfallCrowdAIController* AI = Cast<AAshfallCrowdAIController>(GetController()))
		{
			if (UCrowdFollowingComponent* Crowd = AI->GetCrowdFollowingComponent()) { Crowd->SetCrowdSimulationState(ECrowdSimulationState::Disabled); }
		}
		SetActorTickEnabled(false);
		return;
	}

	if (UCharacterMovementComponent* Move = GetCharacterMovement())
	{
		const bool bMovingNav = (Mode == EAshfallPersonMode::Routine && Network) || (Mode == EAshfallPersonMode::Walker && Waypoints.Num() >= 2);
		if (bMovingNav)
		{
			if (Capsule)
			{
				Capsule->SetCollisionEnabled(ECollisionEnabled::QueryAndPhysics);
				Capsule->SetCollisionResponseToChannel(ECC_WorldStatic, ECR_Block);
				Capsule->SetCollisionResponseToChannel(ECC_WorldDynamic, ECR_Block);
			}
			Move->SetComponentTickEnabled(true);
			Move->SetMovementMode(MOVE_Walking);
			Move->MaxWalkSpeed = (Mode == EAshfallPersonMode::Walker ? WalkerSpeed : RoutineSpeed) * GlobalWalkSpeedScale * 100.f;
			if (AAshfallCrowdAIController* AI = Cast<AAshfallCrowdAIController>(GetController()))
			{
				AI->ConfigureCrowdAgent(1.05f, 240.f, 1, 0x7FFFFFFF);
				if (UCrowdFollowingComponent* Crowd = AI->GetCrowdFollowingComponent())
				{
					Crowd->SetCrowdSimulationState(ECrowdSimulationState::Enabled);
					Crowd->SetCrowdSlowdownAtGoal(Mode == EAshfallPersonMode::Walker, true);
				}
			}
		}
		else
		{
			Move->DisableMovement();
			Move->SetComponentTickEnabled(false);
			if (Capsule)
			{
				Capsule->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
				Capsule->SetCollisionResponseToChannel(ECC_WorldStatic, ECR_Ignore);
				Capsule->SetCollisionResponseToChannel(ECC_WorldDynamic, ECR_Ignore);
			}
			if (AAshfallCrowdAIController* AI = Cast<AAshfallCrowdAIController>(GetController()))
			{
				if (UCrowdFollowingComponent* Crowd = AI->GetCrowdFollowingComponent())
				{
					Crowd->SetCrowdSimulationState(ECrowdSimulationState::ObstacleOnly);
				}
			}
		}
	}

	if (Mode == EAshfallPersonMode::Walker)
	{
		Random.Initialize(71331 + int32(FCrc::StrCrc32(*PersonId)));
		Lengths.SetNum(Waypoints.Num()); Cumulative.SetNum(Waypoints.Num()); Total = 0.f;
		for (int32 I = 0; I < Waypoints.Num(); ++I)
		{
			Cumulative[I] = Total;
			Lengths[I] = float(FVector::Dist(Waypoints[I], Waypoints[(I + 1) % Waypoints.Num()]));
			Total += Lengths[I];
		}
		Distance = WalkerPhase * Total;
		WalkerPlace(0.f, true);
		ApplyTransform();
		WalkerWaypointCursor = 0;
		float DCheck = Total > 0.f ? Repeat(Distance, Total) : 0.f;
		for (int32 I = 0; I < Cumulative.Num(); ++I)
		{
			if (DCheck >= Cumulative[I]) { WalkerWaypointCursor = (I + 1) % FMath::Max(1, Waypoints.Num()); }
		}
		bWalkerNavActive = false;
	}
	else if (Mode == EAshfallPersonMode::Routine && Network)
	{
		Random.Initialize(291129 + Identity * 7919);
		CurrentNode = Network->Nearest(UnityPos, &HomeZone);
		if (CurrentNode != INDEX_NONE)
		{
			Remaining = Range(2.f, 9.f);
			bRoutineReady = true;
			Activity = TEXT("Settling");
			ActiveRoutines().AddUnique(this);
		}
	}
	const UWorld* World = GetWorld();
	NextGlance = (World ? World->GetTimeSeconds() : 0.f) + FMath::Lerp(GlanceInterval.X, GlanceInterval.Y, FMath::FRand());
	const uint32 SeedHash = !PersonId.IsEmpty() ? FCrc::StrCrc32(*PersonId) : GetUniqueID();
	FAshfallExpressiveGestureDirector::Initialize(ExpressiveState, SeedHash);
}

void AAshfallPerson::EndPlay(const EEndPlayReason::Type Reason)
{
	SetCinematicBeckon(false);
	if (SmartSlotLease.IsValid())
	{
		if (UAshfallSmartObjectBridge* Bridge = UAshfallSmartObjectBridge::Get(this)) { Bridge->ReleaseLease(this); }
		SmartSlotLease = FAshfallSmartSlotLease();
	}
	bWalkingToSmartSlot = false;
	bApproachingSmartSlot = false;
	SmartSlotApproachSeconds = 0.f;
	ActiveRoutines().Remove(this);
	if (UAshfallPeopleSubsystem* People = UAshfallPeopleSubsystem::Get(this)) { People->Unregister(this); }
	Super::EndPlay(Reason);
}

bool AAshfallPerson::ApplyVariantJson(const FJsonObject& V)
{
	FString Character;
	if (!V.TryGetStringField(TEXT("character"), Character) || Character.IsEmpty()) { return false; }
	const FString MeshPkg = FString::Printf(TEXT("/Game/Ashfall/Ported/Characters/%s/SK_%s"), *Character, *Character);
	const FString MeshPath = FString::Printf(TEXT("%s.SK_%s"), *MeshPkg, *Character);
	USkeletalMesh* Sk = FPackageName::DoesPackageExist(MeshPkg)
		? LoadObject<USkeletalMesh>(nullptr, *MeshPath, nullptr, LOAD_NoWarn | LOAD_Quiet)
		: nullptr;
	if (!Sk)
	{
		UE_LOG(LogAshfall, Warning, TEXT("%s: variant model %s not imported; keeping the original."), *PersonId, *MeshPath);
		return false;
	}
	CharacterId = FName(*Character);
	auto Clip = [&Character](const FString& Role) -> TSoftObjectPtr<UAnimSequence>
	{
		const FString PkgPath = FString::Printf(TEXT("/Game/Ashfall/Ported/Characters/%s/A_%s_%s"), *Character, *Character, *Role);
		if (!FPackageName::DoesPackageExist(PkgPath))
		{
			return TSoftObjectPtr<UAnimSequence>();
		}
		return TSoftObjectPtr<UAnimSequence>(FSoftObjectPath(FString::Printf(TEXT("%s.A_%s_%s"), *PkgPath, *Character, *Role)));
	};
	const TSharedPtr<FJsonObject>* Roles;
	if (V.TryGetObjectField(TEXT("roles"), Roles))
	{
		FString R;
		IdleAnimation = (*Roles)->TryGetStringField(TEXT("idle"), R) ? Clip(R) : nullptr;
		WalkAnimation = (*Roles)->TryGetStringField(TEXT("walk"), R) ? Clip(R) : nullptr;
		RunAnimation = (*Roles)->TryGetStringField(TEXT("run"), R) ? Clip(R) : nullptr;
		TalkAnimation = (*Roles)->TryGetStringField(TEXT("talk"), R) ? Clip(R) : nullptr;
	}
	WalkStride = float(GetNum(V, TEXT("walkStrideSpeed"), WalkStride));
	RunStride = float(GetNum(V, TEXT("runStrideSpeed"), RunStride));
	const TSharedPtr<FJsonObject>* ArmJson;
	if (V.TryGetObjectField(TEXT("armPose"), ArmJson)) { Arms = FAshfallArmPoseSet(); Arms.ReadJson(**ArmJson); }
	const float Scale = float(GetNum(V, TEXT("scale"), 1.0));
	const float Lift = float(GetNum(V, TEXT("liftCm"), 0.0));
	const float HalfHeight = GetCapsuleComponent() ? GetCapsuleComponent()->GetUnscaledCapsuleHalfHeight() : 88.f;
	Mesh->EmptyOverrideMaterials();
	Mesh->SetSkeletalMeshAsset(Sk);
	// Contract: glTF characters face Unreal +Y after import, so -90 yaw turns them onto the actor's +X.
	Mesh->SetRelativeTransform(FTransform(FRotator(0.f, -90.f, 0.f), FVector(0.f, 0.f, Lift - HalfHeight), FVector(Scale)));
	BaseMeshRotation = Mesh->GetRelativeRotation().Quaternion();
	return true;
}

void AAshfallPerson::SetModularConfigOverride(const TSharedPtr<FJsonObject>& InEntry, const TSharedPtr<FJsonObject>& InRootDoc)
{
	ModularConfigOverride = InEntry;
	ModularRootOverride = InRootDoc;
}

void AAshfallPerson::SaveOriginalStateIfNeeded()
{
	if (bOriginalSaved) { return; }
	Original.MeshAsset = Mesh ? Mesh->GetSkeletalMeshAsset() : nullptr;
	OriginalMeshRef = Original.MeshAsset;
	Original.Relative = Mesh ? Mesh->GetRelativeTransform() : FTransform::Identity;
	Original.CharacterId = CharacterId;
	Original.Idle = IdleAnimation; Original.Walk = WalkAnimation; Original.Run = RunAnimation; Original.Talk = TalkAnimation;
	Original.WalkStride = WalkStride; Original.RunStride = RunStride; Original.Arms = Arms;
	bOriginalSaved = true;
}

bool AAshfallPerson::ResolveModularConfig(TSharedPtr<FJsonObject>& OutEntry, TSharedPtr<FJsonObject>& OutRoot) const
{
	OutEntry.Reset();
	OutRoot.Reset();

	if (ModularRootOverride.IsValid())
	{
		OutRoot = ModularRootOverride;
	}
	else
	{
		static FDateTime CachedStamp = FDateTime::MinValue();
		static TSharedPtr<FJsonObject> CachedDoc;
		const FString JsonPath = FPaths::ProjectContentDir() / TEXT("Ashfall/Data/Json/People/modular_outfits.json");
		const FDateTime Stamp = IFileManager::Get().GetTimeStamp(*JsonPath);
		if (Stamp == FDateTime::MinValue())
		{
			CachedStamp = FDateTime::MinValue();
			CachedDoc.Reset();
		}
		else if (Stamp != CachedStamp || !CachedDoc.IsValid())
		{
			TSharedPtr<FJsonObject> Loaded;
			if (UAshfallWardrobeComponent::LoadModularOutfitsDocument(Loaded, JsonPath))
			{
				CachedDoc = Loaded;
				CachedStamp = Stamp;
			}
		}
		OutRoot = CachedDoc;
	}

	if (ModularConfigOverride.IsValid())
	{
		OutEntry = ModularConfigOverride;
		return true;
	}

	if (!OutRoot.IsValid())
	{
		return false;
	}

	const TSharedPtr<FJsonObject>* PeopleObj = nullptr;
	if (OutRoot->TryGetObjectField(TEXT("people"), PeopleObj) && PeopleObj && PeopleObj->IsValid())
	{
		const TSharedPtr<FJsonObject>* EntryPtr = nullptr;
		if (!PersonId.IsEmpty() && (*PeopleObj)->TryGetObjectField(PersonId, EntryPtr) && EntryPtr && EntryPtr->IsValid())
		{
			OutEntry = *EntryPtr;
			return true;
		}
		if (!CharacterId.IsNone() && (*PeopleObj)->TryGetObjectField(CharacterId.ToString(), EntryPtr) && EntryPtr && EntryPtr->IsValid())
		{
			OutEntry = *EntryPtr;
			return true;
		}
	}
	return false;
}

bool AAshfallPerson::ApplyModularVariant()
{
	if (!Wardrobe || !Mesh) { return false; }
	TSharedPtr<FJsonObject> Entry, RootDoc;
	if (!ResolveModularConfig(Entry, RootDoc) || !Entry.IsValid())
	{
		return false;
	}

	// Verify that a modular base body mesh can actually resolve before replacing the current mesh.
	auto TryLoadMesh = [](const FString& RawPath) -> USkeletalMesh*
	{
		const FString Norm = FAshfallWardrobeMaskHelper::NormalizeAssetPath(RawPath, false);
		if (Norm.IsEmpty()) { return nullptr; }
		if (USkeletalMesh* Found = FindObject<USkeletalMesh>(nullptr, *Norm)) { return Found; }
		FString Pkg;
		if (Norm.Split(TEXT("."), &Pkg, nullptr) && Pkg.StartsWith(TEXT("/Game/")) && !FPackageName::DoesPackageExist(Pkg))
		{
			return nullptr;
		}
		return LoadObject<USkeletalMesh>(nullptr, *Norm, nullptr, LOAD_NoWarn | LOAD_Quiet);
	};

	USkeletalMesh* ModularBody = nullptr;
	FString PresetPath;
	if (Entry->TryGetStringField(TEXT("preset"), PresetPath) && !PresetPath.IsEmpty())
	{
		const FString NormPreset = FAshfallWardrobeMaskHelper::NormalizeAssetPath(PresetPath, false);
		UAshfallOutfitPresetData* Preset = FindObject<UAshfallOutfitPresetData>(nullptr, *NormPreset);
		if (!Preset)
		{
			FString Pkg;
			if (NormPreset.Split(TEXT("."), &Pkg, nullptr) && (!Pkg.StartsWith(TEXT("/Game/")) || FPackageName::DoesPackageExist(Pkg)))
			{
				Preset = LoadObject<UAshfallOutfitPresetData>(nullptr, *NormPreset, nullptr, LOAD_NoWarn | LOAD_Quiet);
			}
		}
		if (Preset && !Preset->BaseBodyMesh.IsNull())
		{
			ModularBody = TryLoadMesh(Preset->BaseBodyMesh.ToSoftObjectPath().ToString());
		}
	}
	if (!ModularBody)
	{
		FString BodyPath;
		if (Entry->TryGetStringField(TEXT("baseBodyMesh"), BodyPath) && !BodyPath.IsEmpty())
		{
			ModularBody = TryLoadMesh(BodyPath);
		}
	}
	if (!ModularBody)
	{
		FString ArchStr;
		EAshfallBodyArchetype Arch = EAshfallBodyArchetype::AdultMale;
		if (Entry->TryGetStringField(TEXT("archetype"), ArchStr) && FAshfallWardrobeMaskHelper::TryParseArchetype(ArchStr, Arch))
		{
			ModularBody = TryLoadMesh(FAshfallWardrobeMaskHelper::GetDefaultBodyMeshPath(Arch));
		}
	}
	if (!ModularBody)
	{
		return false;
	}

	Wardrobe->SetLeaderMesh(Mesh);
	Mesh->EmptyOverrideMaterials();
	Mesh->SetSkeletalMeshAsset(ModularBody);
	if (!Wardrobe->ApplyModularConfigEntry(*Entry, true) || !Mesh->GetSkeletalMeshAsset())
	{
		Wardrobe->ClearAllSlots();
		RestoreOriginal();
		return false;
	}

	float Scale = 1.f;
	float Lift = 0.f;
	float YawDeg = -90.f;
	if (RootDoc.IsValid())
	{
		YawDeg = float(GetNum(*RootDoc, TEXT("defaultYawDeg"), YawDeg));
	}
	Scale = float(GetNum(*Entry, TEXT("scale"), Scale));
	Lift = float(GetNum(*Entry, TEXT("liftCm"), Lift));
	YawDeg = float(GetNum(*Entry, TEXT("yawDeg"), YawDeg));

	const float HalfHeight = GetCapsuleComponent() ? GetCapsuleComponent()->GetUnscaledCapsuleHalfHeight() : 88.f;
	Mesh->SetBoundsScale(1.4f);
	Mesh->SetRelativeTransform(FTransform(FRotator(0.f, YawDeg, 0.f), FVector(0.f, 0.f, Lift - HalfHeight), FVector(Scale)));
	BaseMeshRotation = Mesh->GetRelativeRotation().Quaternion();
	bMeshBaseKnown = true;

	auto ResolveModClip = [&Entry, &RootDoc](const TCHAR* Role) -> TSoftObjectPtr<UAnimSequence>
	{
		auto TryClipObj = [Role](const FJsonObject& Doc) -> TSoftObjectPtr<UAnimSequence>
		{
			const TSharedPtr<FJsonObject>* AnimsObj = nullptr;
			FString PathStr;
			if (Doc.TryGetObjectField(TEXT("animations"), AnimsObj) && (*AnimsObj)->TryGetStringField(Role, PathStr) && !PathStr.IsEmpty())
			{
				const FString Norm = FAshfallWardrobeMaskHelper::NormalizeAssetPath(PathStr, false);
				FString Pkg;
				if (Norm.Split(TEXT("."), &Pkg, nullptr) && (!Pkg.StartsWith(TEXT("/Game/")) || FPackageName::DoesPackageExist(Pkg)))
				{
					return TSoftObjectPtr<UAnimSequence>(FSoftObjectPath(Norm));
				}
			}
			return TSoftObjectPtr<UAnimSequence>();
		};
		const TSoftObjectPtr<UAnimSequence> EntryClip = Entry.IsValid() ? TryClipObj(*Entry) : TSoftObjectPtr<UAnimSequence>();
		if (!EntryClip.IsNull()) { return EntryClip; }
		if (RootDoc.IsValid())
		{
			const TSoftObjectPtr<UAnimSequence> RootClip = TryClipObj(*RootDoc);
			if (!RootClip.IsNull()) { return RootClip; }
		}
		const FString Candidates[2] = {
			FString::Printf(TEXT("/Game/Ashfall/Characters/Animations/A_Mannequin_%s"), Role),
			FString::Printf(TEXT("/Game/Ashfall/Characters/Animations/A_mannequin_%s"), Role)
		};
		for (const FString& Pkg : Candidates)
		{
			if (FPackageName::DoesPackageExist(Pkg))
			{
				const FString Leaf = FPackageName::GetLongPackageAssetName(Pkg);
				return TSoftObjectPtr<UAnimSequence>(FSoftObjectPath(FString::Printf(TEXT("%s.%s"), *Pkg, *Leaf)));
			}
		}
		return TSoftObjectPtr<UAnimSequence>();
	};

	const TSoftObjectPtr<UAnimSequence> ModIdle = ResolveModClip(TEXT("idle"));
	const TSoftObjectPtr<UAnimSequence> ModWalk = ResolveModClip(TEXT("walk"));
	const TSoftObjectPtr<UAnimSequence> ModRun = ResolveModClip(TEXT("run"));
	const TSoftObjectPtr<UAnimSequence> ModTalk = ResolveModClip(TEXT("talk"));
	if (!ModIdle.IsNull()) { IdleAnimation = ModIdle; }
	if (!ModWalk.IsNull()) { WalkAnimation = ModWalk; }
	if (!ModRun.IsNull()) { RunAnimation = ModRun; }
	if (!ModTalk.IsNull()) { TalkAnimation = ModTalk; }

	WalkStride = UAshfallPersonAnimInstance::UE5WalkStrideSpeed;
	RunStride = UAshfallPersonAnimInstance::UE5RunStrideSpeed;
	if (RootDoc.IsValid())
	{
		WalkStride = float(GetNum(*RootDoc, TEXT("walkStrideSpeed"), WalkStride));
		RunStride = float(GetNum(*RootDoc, TEXT("runStrideSpeed"), RunStride));
		FString AbpPath;
		if (RootDoc->TryGetStringField(TEXT("animBlueprint"), AbpPath) && !AbpPath.IsEmpty())
		{
			ActiveModularAnimBlueprintPath = FAshfallWardrobeMaskHelper::NormalizeAssetPath(AbpPath, true);
		}
	}
	if (Entry.IsValid())
	{
		WalkStride = float(GetNum(*Entry, TEXT("walkStrideSpeed"), WalkStride));
		RunStride = float(GetNum(*Entry, TEXT("runStrideSpeed"), RunStride));
		TorsoClearanceCm = float(GetNum(*Entry, TEXT("torsoClearanceCm"), TorsoClearanceCm));
		FString EntryAbpPath;
		if (Entry->TryGetStringField(TEXT("animBlueprint"), EntryAbpPath) && !EntryAbpPath.IsEmpty())
		{
			ActiveModularAnimBlueprintPath = FAshfallWardrobeMaskHelper::NormalizeAssetPath(EntryAbpPath, true);
		}
	}
	if (TorsoClearanceCm <= 0.f && Mesh && Mesh->GetSkeletalMeshAsset())
	{
		const FString IdLow = PersonId.ToLower();
		const FString CharLow = CharacterId.ToString().ToLower();
		if (IdLow.Contains(TEXT("brann")) || CharLow.Contains(TEXT("brann")) || IdLow.Contains(TEXT("torr")) || CharLow.Contains(TEXT("torr")))
		{
			TorsoClearanceCm = 24.f;
		}
		else
		{
			TorsoClearanceCm = 19.f;
		}
	}
	if (ActiveModularAnimBlueprintPath.IsEmpty())
	{
		ActiveModularAnimBlueprintPath = TEXT("/Game/Ashfall/Characters/Rig/ABP_AshfallMannequin.ABP_AshfallMannequin_C");
	}
	return true;
}

void AAshfallPerson::RestoreOriginal()
{
	if (Wardrobe)
	{
		Wardrobe->ClearAllSlots();
	}
	ActiveModularAnimBlueprintPath.Reset();
	if (!bOriginalSaved) { return; }
	CharacterId = Original.CharacterId;
	IdleAnimation = Original.Idle; WalkAnimation = Original.Walk; RunAnimation = Original.Run; TalkAnimation = Original.Talk;
	WalkStride = Original.WalkStride; RunStride = Original.RunStride; Arms = Original.Arms;
	Mesh->EmptyOverrideMaterials();
	Mesh->SetSkeletalMeshAsset(Original.MeshAsset);
	Mesh->SetRelativeTransform(Original.Relative);
	BaseMeshRotation = Original.Relative.GetRotation();
}

bool AAshfallPerson::SetVariant(FName NewVariant)
{
	SaveOriginalStateIfNeeded();
	if (NewVariant == ActiveVariant) { return true; }
	bool bOk = false;
	if (NewVariant == TEXT("original")) { RestoreOriginal(); bOk = Original.MeshAsset != nullptr; }
	else if (NewVariant == TEXT("modular"))
	{
		if (ActiveVariant != TEXT("original")) { RestoreOriginal(); }
		bOk = ApplyModularVariant();
	}
	else if (VariantsJson)
	{
		const TSharedPtr<FJsonObject>* V;
		if (VariantsJson->TryGetObjectField(NewVariant.ToString(), V))
		{
			if (ActiveVariant != TEXT("original")) { RestoreOriginal(); }
			bOk = ApplyVariantJson(**V);
		}
	}
	if (!bOk) { return false; }
	ActiveVariant = NewVariant;
	Variant = NewVariant;
	FacingOffsetYaw = 0.f;
	SetupAnimation();
	return true;
}

bool AAshfallPerson::ShouldPlayTalkClip(bool bInConversation, bool bInTalkingMotion, bool bInBarking, float SpeedMps)
{
	return bInConversation || ((bInTalkingMotion || bInBarking) && SpeedMps <= 0.05f);
}

FString AAshfallPerson::ResolveFamilyAnimBlueprintPath(FName InCharacterId, const USkeletalMesh* MeshAsset)
{
	const FString Id = InCharacterId.ToString().ToLower();
	if (Id.StartsWith(TEXT("ward_bot_")))
	{
		return FString();
	}
	if (MeshAsset)
	{
		if (const USkeleton* Skel = MeshAsset->GetSkeleton())
		{
			if (Skel->GetName().ToLower().Contains(TEXT("ward_bot_")))
			{
				return FString();
			}
			if (Skel->GetName().Contains(TEXT("metahuman_base_skel")))
			{
				return TEXT("/Game/Ashfall/MetaHumans/Rig/ABP_AshfallPersonMetaHuman.ABP_AshfallPersonMetaHuman_C");
			}
			if (Skel->GetName().Contains(TEXT("AshfallHumanoid")))
			{
				return TEXT("/Game/Ashfall/Characters/Rig/ABP_AshfallMannequin.ABP_AshfallMannequin_C");
			}
		}
	}
	if (Id == TEXT("colonist"))
	{
		return TEXT("/Game/Ashfall/Rig/ABP_AshfallPerson.ABP_AshfallPerson_C");
	}
	if (Id.StartsWith(TEXT("rodin_")))
	{
		return TEXT("/Game/Ashfall/Rig/ABP_AshfallPerson_rodin_hyper3d.ABP_AshfallPerson_rodin_hyper3d_C");
	}
	static const TCHAR* HeroIds[] = {
		TEXT("anso"), TEXT("brann"), TEXT("daro"), TEXT("linn"), TEXT("mira"), TEXT("nadje"), TEXT("oren"),
		TEXT("ossa"), TEXT("pell"), TEXT("rell"), TEXT("sel"), TEXT("tamsin"), TEXT("torr"), TEXT("vex")
	};
	for (const TCHAR* Hero : HeroIds)
	{
		if (Id == Hero)
		{
			return TEXT("/Game/Ashfall/Rig/ABP_AshfallPerson_meshy_hero.ABP_AshfallPerson_meshy_hero_C");
		}
	}
	if (MeshAsset)
	{
		const FReferenceSkeleton& Ref = MeshAsset->GetRefSkeleton();
		if (Ref.FindBoneIndex(TEXT("pelvis")) != INDEX_NONE)
		{
			return Ref.FindBoneIndex(TEXT("clavicle_l")) != INDEX_NONE && Id.Contains(TEXT("rodin"))
				? TEXT("/Game/Ashfall/Rig/ABP_AshfallPerson_rodin_hyper3d.ABP_AshfallPerson_rodin_hyper3d_C")
				: TEXT("/Game/Ashfall/Rig/ABP_AshfallPerson.ABP_AshfallPerson_C");
		}
		if (Ref.FindBoneIndex(TEXT("Spine2")) != INDEX_NONE)
		{
			return TEXT("/Game/Ashfall/Rig/ABP_AshfallPerson_meshy_ward.ABP_AshfallPerson_meshy_ward_C");
		}
		if (Ref.FindBoneIndex(TEXT("Spine02")) != INDEX_NONE)
		{
			return TEXT("/Game/Ashfall/Rig/ABP_AshfallPerson_meshy_hero.ABP_AshfallPerson_meshy_hero_C");
		}
	}
	return TEXT("/Game/Ashfall/Rig/ABP_AshfallPerson_meshy_ward.ABP_AshfallPerson_meshy_ward_C");
}

void AAshfallPerson::SetupAnimation()
{
	auto Load = [](const TSoftObjectPtr<UAnimSequence>& P) -> UAnimSequence*
	{
		if (P.IsNull()) { return nullptr; }
		const FString Pkg = P.ToSoftObjectPath().GetLongPackageName();
		if (!Pkg.IsEmpty() && Pkg.StartsWith(TEXT("/Game/")) && !FPackageName::DoesPackageExist(Pkg))
		{
			return nullptr;
		}
		return P.LoadSynchronous();
	};
	UAnimSequence* Idle = Load(IdleAnimation);
	UAnimSequence* Walk = Load(WalkAnimation);
	UAnimSequence* Run = Load(RunAnimation);
	UAnimSequence* Talk = Load(TalkAnimation);
	const bool bModularVariant = (ActiveVariant == TEXT("modular"));
	bool bUsingUE5 = bModularVariant;

	if (!bModularVariant && !CharacterId.IsNone())
	{
		const FString Id = CharacterId.ToString();
		auto LoadUE5Clip = [&Id](const TCHAR* Role) -> UAnimSequence*
		{
			const FString Pkg = FString::Printf(TEXT("/Game/Ashfall/Rig/Locomotion/%s/A_%s_ue5_%s"), *Id, *Id, Role);
			if (!FPackageName::DoesPackageExist(Pkg)) { return nullptr; }
			const FString ObjPath = FString::Printf(TEXT("%s.A_%s_ue5_%s"), *Pkg, *Id, Role);
			return LoadObject<UAnimSequence>(nullptr, *ObjPath, nullptr, LOAD_NoWarn | LOAD_Quiet);
		};
		UAnimSequence* UE5Idle = LoadUE5Clip(TEXT("idle"));
		UAnimSequence* UE5Walk = LoadUE5Clip(TEXT("walk"));
		UAnimSequence* UE5Run = LoadUE5Clip(TEXT("run"));
		if (UE5Idle && UE5Walk)
		{
			Idle = UE5Idle;
			Walk = UE5Walk;
			Run = UE5Run ? UE5Run : UE5Walk;
			bUsingUE5 = true;
		}
	}

	if (!Idle)
	{
		UE_LOG(LogAshfall, Warning, TEXT("%s (%s): no idle animation (%s)."), *GetName(), *PersonId, *IdleAnimation.ToString());
		return;
	}

	const USkeletalMesh* SkMesh = Mesh ? Mesh->GetSkeletalMeshAsset() : nullptr;
	UClass* DesiredAnimClass = nullptr;
	if (SkMesh)
	{
		if (bModularVariant && !ActiveModularAnimBlueprintPath.IsEmpty())
		{
			FString ModPkg;
			if (ActiveModularAnimBlueprintPath.Split(TEXT("."), &ModPkg, nullptr) && FPackageName::DoesPackageExist(ModPkg))
			{
				DesiredAnimClass = LoadObject<UClass>(nullptr, *ActiveModularAnimBlueprintPath, nullptr, LOAD_NoWarn | LOAD_Quiet);
			}
		}
		if (!DesiredAnimClass)
		{
			const FString ClassPath = ResolveFamilyAnimBlueprintPath(CharacterId, SkMesh);
			FString PkgName;
			if (ClassPath.Split(TEXT("."), &PkgName, nullptr) && FPackageName::DoesPackageExist(PkgName))
			{
				DesiredAnimClass = LoadObject<UClass>(nullptr, *ClassPath, nullptr, LOAD_NoWarn | LOAD_Quiet);
			}
		}
		if (!DesiredAnimClass && !bModularVariant && !CharacterId.ToString().ToLower().StartsWith(TEXT("ward_bot_")) && FPackageName::DoesPackageExist(TEXT("/Game/Ashfall/Rig/ABP_AshfallPerson")))
		{
			DesiredAnimClass = LoadObject<UClass>(nullptr, TEXT("/Game/Ashfall/Rig/ABP_AshfallPerson.ABP_AshfallPerson_C"), nullptr, LOAD_NoWarn | LOAD_Quiet);
		}
	}
	if (!DesiredAnimClass)
	{
		DesiredAnimClass = UAshfallPeopleAnimInstance::StaticClass();
	}

	Mesh->SetAnimationMode(EAnimationMode::AnimationBlueprint);
	Mesh->SetAnimInstanceClass(DesiredAnimClass);
	if (!Mesh->GetAnimInstance() || !Cast<UAshfallPeopleAnimInstance>(Mesh->GetAnimInstance()))
	{
		Mesh->SetAnimInstanceClass(UAshfallPeopleAnimInstance::StaticClass());
	}
	UAshfallPeopleAnimInstance* Anim = GetAnimInstance();
	if (!Anim) { return; }
	// Unity ActorAnimation.Initialize: stable per-placement idle phase and rate jitter.
	const FVector P = UnityPos;
	const float H = FMath::Abs(FMath::Sin(float(P.X) * 12.9898f + float(P.Z) * 78.233f + float(P.Y) * 37.719f) * 43758.5453f);
	Anim->IdlePhase = bRandomIdlePhase ? Repeat(H, 1.f) : IdlePhaseFixed;
	Anim->IdleRate = 1.f + (Repeat(H * 7.31f, 1.f) * 2.f - 1.f) * IdleJitter;
	Anim->WalkStrideSpeed = (bUsingUE5 && !bModularVariant) ? UAshfallPersonAnimInstance::UE5WalkStrideSpeed : WalkStride;
	Anim->RunStrideSpeed = (bUsingUE5 && !bModularVariant) ? UAshfallPersonAnimInstance::UE5RunStrideSpeed : RunStride;
	Anim->BlendSeconds = BlendSeconds;
	Anim->Arms = Arms;
	if (UAshfallPersonAnimInstance* NativeAnim = Cast<UAshfallPersonAnimInstance>(Anim))
	{
		NativeAnim->bEnableFootIK = true;
		NativeAnim->bUsingUE5LocomotionClips = bUsingUE5;
		NativeAnim->TorsoClearanceRadiusCm = TorsoClearanceCm;
		NativeAnim->SetClips(Idle, Walk, Run, Talk);
	}
	else
	{
		Anim->SetClips(Idle, Walk, Run, Talk);
	}
}

void AAshfallPerson::UpdateGround()
{
	const UWorld* World = GetWorld();
	if (!World) { return; }
	FCollisionQueryParams Params(SCENE_QUERY_STAT(AshfallPersonGround), false, this);
	FHitResult Hit;
	// Feet = the visual's origin (dock workers stand on a deck above their root). From 2 m above, so a raised floor
	// (counter, deck, stall) is found from above instead of from inside its collider.
	// Feet = the lowest toe/foot bone of the posed body (what is seen standing), else the actor origin. The trace starts
	// 30 cm above them, so a deck or counter the person stands on is found and a roof above is not.
	FVector Feet = GetFeetLocation();
	if (Mesh && Mesh->GetSkeletalMeshAsset())
	{
		double Lowest = TNumericLimits<double>::Max();
		for (const TCHAR* Bone : { TEXT("LeftToeBase"), TEXT("RightToeBase"), TEXT("LeftFoot"), TEXT("RightFoot"), TEXT("ball_l"), TEXT("ball_r"), TEXT("foot_l"), TEXT("foot_r") })
		{
			if (Mesh->GetBoneIndex(FName(Bone)) != INDEX_NONE) { Lowest = FMath::Min(Lowest, Mesh->GetBoneLocation(FName(Bone)).Z); }
		}
		if (Lowest < TNumericLimits<double>::Max()) { Feet.Z = Lowest - 4.0; }   // toe joint sits ~4 cm above the sole
	}
	const FVector From = Feet + FVector(0, 0, 30);
	bHasGround = World->LineTraceSingleByChannel(Hit, From, From - FVector(0, 0, 330), ECC_Visibility, Params);
	GroundGap = bHasGround ? float(Hit.Distance - 30.0) : 0.f;
	GroundActor = bHasGround && Hit.GetActor() ? Hit.GetActor()->GetName() : FString();
}

void AAshfallPerson::ApplyTransform()
{
	const float HalfHeight = GetCapsuleComponent() ? GetCapsuleComponent()->GetUnscaledCapsuleHalfHeight() : 88.f;
	const FVector Location = FAshfallUnitySpace::PositionToUnreal(UnityPos) + FVector(0.0, 0.0, HalfHeight);
	const FRotator Rotation(0.0, FAshfallUnitySpace::YawToUnreal(UnityYaw), 0.0);
	SetActorLocationAndRotation(Location, Rotation);
}

void AAshfallPerson::SetFacingOffsetYaw(float Degrees)
{
	if (!Mesh || !bMeshBaseKnown || FMath::IsNearlyEqual(Degrees, FacingOffsetYaw, .01f)) { return; }
	FacingOffsetYaw = Degrees;
	Mesh->SetRelativeRotation(FQuat(FVector::UpVector, FMath::DegreesToRadians(Degrees)) * BaseMeshRotation);
}

float AAshfallPerson::Range(float A, float B) { return FMath::Lerp(A, B, Random.GetFraction()); }

void AAshfallPerson::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	const float Dt = DeltaSeconds;
	if (bFreezeBehaviour)
	{
		// QA hold: no route or routine step; the animation keeps the motion it had.
		if (AAshfallCrowdAIController* AI = Cast<AAshfallCrowdAIController>(GetController())) { AI->StopMovement(); }
		if (UCharacterMovementComponent* Move = GetCharacterMovement()) { Move->StopMovementImmediately(); }
		if (UAshfallPeopleAnimInstance* Anim = GetAnimInstance())
		{
			const bool bTalk = ShouldPlayTalkClip(IsInConversation(), bTalkingMotion, bBarking, MotionSpeed);
			if (UAshfallPersonAnimInstance* NativeAnim = Cast<UAshfallPersonAnimInstance>(Anim))
			{
				NativeAnim->SetMotion(MotionSpeed, false, bTalk, Travelled);
			}
			else
			{
				Anim->SetMotion(MotionSpeed, false, bTalk, Travelled);
			}
		}
		return;
	}
	bTalkingMotion = false;
	BumpCooldown = FMath::Max(0.f, BumpCooldown - Dt);
	BumpRecoilAlpha = FMath::Max(0.f, BumpRecoilAlpha - Dt * 2.4f);
	GroundTimer -= Dt;
	if (GroundTimer <= 0.f) { GroundTimer = 1.f + FMath::FRand() * .2f; UpdateGround(); }
	const bool bHeld = IsInConversation();
	if (bHeld)
	{
		// Dialogue hold across all modes (Walker, Routine, Static): stop AI/movement immediately so NPC never slides.
		if (AAshfallCrowdAIController* AI = Cast<AAshfallCrowdAIController>(GetController())) { AI->StopMovement(); }
		if (UCharacterMovementComponent* Move = GetCharacterMovement()) { Move->StopMovementImmediately(); }
		bNavMoveActive = false;
		bWalkerNavActive = false;
		BumpTimer = 0.f;
		BumpPushLeft = 0.f;
		VehicleYieldTimer = 0.f;
		MotionSpeed = 0.f;
		RoutineCurrentSpeed = 0.f;
	}
	else if (BumpTimer > 0.f)
	{
		UpdateBumpReaction(Dt);
	}
	else if (VehicleYieldTimer > 0.f)
	{
		UpdateVehicleYield(Dt);
	}
	else
	{
		if (bBumpReactionsEnabled && BumpCooldown <= 0.f)
		{
			if (const APawn* PlayerPawn = UGameplayStatics::GetPlayerPawn(this, 0))
			{
				const UAshfallSessionSubsystem* Session = UAshfallSessionSubsystem::Get(this);
				const bool bModal = Session && Session->IsModalOpen();
				if (!bModal && ShouldTriggerPlayerBump(GetActorLocation(), PlayerPawn->GetActorLocation(), PlayerPawn->GetVelocity()))
				{
					TriggerPlayerBump(PlayerPawn->GetActorLocation(), Mode != EAshfallPersonMode::Static);
				}
			}
		}
		if (BumpTimer > 0.f)
		{
			UpdateBumpReaction(Dt);
		}
		else if (Mode == EAshfallPersonMode::Walker)
		{
			UpdateWalker(Dt);
			if (!bWalkerNavActive) { ApplyTransform(); }
		}
		else if (Mode == EAshfallPersonMode::Routine && bRoutineReady)
		{
			const UAshfallSessionSubsystem* Session = UAshfallSessionSubsystem::Get(this);
			if (!(Session && Session->IsModalOpen()))
			{
				UpdateRoutine(Dt);
				if (!bNavMoveActive) { ApplyTransform(); }
			}
			else
			{
				if (bNavMoveActive)
				{
					if (AAshfallCrowdAIController* AI = Cast<AAshfallCrowdAIController>(GetController())) { AI->StopMovement(); }
					bNavMoveActive = false;
				}
				if (UCharacterMovementComponent* Move = GetCharacterMovement()) { Move->StopMovementImmediately(); }
				MotionSpeed = 0.f; RoutineCurrentSpeed = 0.f;
			}
		}
		else
		{
			MotionSpeed = 0.f;
		}
	}

	if (UAshfallPeopleAnimInstance* Anim = GetAnimInstance())
	{
		const float EffectiveSpeed = bHeld ? 0.f : FMath::Max(MotionSpeed, static_cast<float>(GetVelocity().Size2D() / 100.f));
		const bool bTalk = ShouldPlayTalkClip(bHeld, bTalkingMotion, bBarking, EffectiveSpeed);
		if (UAshfallPersonAnimInstance* NativeAnim = Cast<UAshfallPersonAnimInstance>(Anim))
		{
			const UCharacterMovementComponent* Move = GetCharacterMovement();
			NativeAnim->bIsInAir = Move && Move->IsFalling();
			NativeAnim->BumpRecoilAlpha = BumpRecoilAlpha;
			NativeAnim->TorsoClearanceRadiusCm = TorsoClearanceCm;
			NativeAnim->SetMotion(EffectiveSpeed, false, bTalk, Travelled);
		}
		else
		{
			Anim->SetMotion(EffectiveSpeed, false, bTalk, Travelled);
		}
		const APlayerCameraManager* Cam = UGameplayStatics::GetPlayerCameraManager(this, 0);
		const float CamDist = Cam ? float(FVector::Dist(Cam->GetCameraLocation(), GetActorLocation())) / 100.f : 0.f;
		if (Mesh)
		{
			Mesh->VisibilityBasedAnimTickOption = (CamDist <= 45.f)
				? EVisibilityBasedAnimTickOption::AlwaysTickPoseAndRefreshBones
				: EVisibilityBasedAnimTickOption::OnlyTickPoseWhenRendered;
		}
		Anim->bArmsActive = CamDist <= Arms.ActiveDistance;
		UpdateLookAt(Dt);
		if ((!bLookAt && !bHasLookAtTargetOverride) || (Cam && CamDist > LookActiveDistance)) { Anim->Gaze.Weight = 0.f; }
		else { Anim->Gaze.Yaw = GazeYaw; Anim->Gaze.Pitch = GazePitch; Anim->Gaze.Weight = GazeWeight; Anim->Gaze.NeckShare = NeckShare; }

		if (bSpeechAudioEnvelopeActive)
		{
			SpeechAudioEnvelopeFreshTimer -= Dt;
			if (SpeechAudioEnvelopeFreshTimer <= 0.f)
			{
				SpeechAudioEnvelopeFreshTimer = 0.f;
				bSpeechAudioEnvelopeActive = false;
				SpeechAudioEnvelope = 0.f;
			}
		}

		if (UAshfallPersonAnimInstance* NativeAnim = Cast<UAshfallPersonAnimInstance>(Anim))
		{
			if (CamDist <= 45.f)
			{
				const UWorld* World = GetWorld();
				FAshfallExpressiveContextInput CtxIn;
				CtxIn.SpeakerId = !PersonId.IsEmpty() ? FName(*PersonId) : CharacterId;
				CtxIn.Activity = Activity;
				CtxIn.SmartActivity = SmartSlotLease.Activity;
				CtxIn.bInConversation = bHeld;
				CtxIn.bActivelySpeaking = IsVoicePlaying() || IsBarkPlaying();
				CtxIn.bIsBarking = bBarking;
				CtxIn.bHasPartner = Partner.IsValid();
				CtxIn.bIsMoving = EffectiveSpeed > 0.05f;
				CtxIn.bIsInAir = NativeAnim->bIsInAir;
				CtxIn.bHasFullBodyOverride = NativeAnim->bHasFullBodyOverride;
				CtxIn.VoiceEnvelope01 = bSpeechAudioEnvelopeActive ? SpeechAudioEnvelope : -1.f;
				CtxIn.TorsoClearanceCm = TorsoClearanceCm;
				if (const AAshfallPerson* PartnerPtr = Partner.Get())
				{
					CtxIn.PartnerSeed = PartnerPtr->ExpressiveState.Seed != 0u ? PartnerPtr->ExpressiveState.Seed : PartnerPtr->GetUniqueID();
				}
				CtxIn.WorldTimeSeconds = World ? float(World->GetTimeSeconds()) : 0.f;

				FAshfallExpressiveGestureDirector::Step(ExpressiveState, CtxIn, Dt, LastExpressivePose);
				NativeAnim->ApplyExpressivePose(LastExpressivePose);
			}
			else
			{
				NativeAnim->ClearExpressivePose();
			}
		}

		if (USkeletalMeshComponent* FaceComp = Wardrobe ? Wardrobe->GetFaceMeshComponent() : nullptr)
		{
			if (UAshfallMetaHumanFaceAnimInstance* FaceAnim = Cast<UAshfallMetaHumanFaceAnimInstance>(FaceComp->GetAnimInstance()))
			{
				FaceAnim->SetDialogueMood(LastExpressivePose.FacialMood, LastExpressivePose.FacialMoodIntensity);
			}
		}

		if (bCinematicBeckoning && Mesh)
		{
			CinematicBeckonElapsed += Dt;
			const FQuat Facing = FQuat(FVector::UpVector, FMath::DegreesToRadians(FacingOffsetYaw)) * GetActorQuat();
			FVector HandWorld = FVector::ZeroVector;
			FVector PoleWorld = FVector::ZeroVector;
			float Weight = 0.f;
			ComputeBeckonHandPose(
				GetFeetLocation(),
				Facing.GetForwardVector(),
				Facing.GetRightVector(),
				CinematicBeckonElapsed,
				HandWorld,
				PoleWorld,
				Weight);
			const FTransform MeshToWorld = Mesh->GetComponentTransform();
			Anim->BodyOverride.Clip = nullptr;
			Anim->BodyOverride.Weight = 0.f;
			Anim->BodyOverride.HandCS[0] = FVector::ZeroVector;
			Anim->BodyOverride.HandCS[1] = MeshToWorld.InverseTransformPosition(HandWorld);
			Anim->BodyOverride.PoleCS[1] = MeshToWorld.InverseTransformPosition(PoleWorld);
			Anim->BodyOverride.HandWeight = Weight;
		}
	}
}

void AAshfallPerson::SetCinematicBeckon(bool bActive)
{
	bCinematicBeckoning = bActive;
	CinematicBeckonElapsed = 0.f;
	if (!bActive)
	{
		if (UAshfallPeopleAnimInstance* Anim = GetAnimInstance())
		{
			Anim->BodyOverride = FAshfallBodyOverride();
		}
	}
}

void AAshfallPerson::NotifyDialogueLine(const FString& NodeId, const FString& Text, const FString& ExplicitMood)
{
	const FName SpkId = !PersonId.IsEmpty() ? FName(*PersonId) : CharacterId;
	const EAshfallDialogueMood Mood = FAshfallExpressiveContextAnalyzer::ClassifyDialogueMood(SpkId, NodeId, Text, false, 0, ExplicitMood);
	const EAshfallSpeechGesture Hint = FAshfallExpressiveContextAnalyzer::ClassifyIntentGestureHint(NodeId, Text, Mood);
	const UWorld* World = GetWorld();
	FAshfallExpressiveGestureDirector::NotifyLine(ExpressiveState, Mood, Hint, false, World ? float(World->GetTimeSeconds()) : 0.f);
}

void AAshfallPerson::NotifyBarkLine(const FString& LineId, const FString& Text, int32 BarkTriggerInt)
{
	const FName SpkId = !PersonId.IsEmpty() ? FName(*PersonId) : CharacterId;
	const EAshfallDialogueMood Mood = FAshfallExpressiveContextAnalyzer::ClassifyDialogueMood(SpkId, LineId, Text, true, BarkTriggerInt);
	const EAshfallSpeechGesture Hint = FAshfallExpressiveContextAnalyzer::ClassifyIntentGestureHint(LineId, Text, Mood);
	const UWorld* World = GetWorld();
	FAshfallExpressiveGestureDirector::NotifyLine(ExpressiveState, Mood, Hint, true, World ? float(World->GetTimeSeconds()) : 0.f);
}

void AAshfallPerson::UpdateSpeechAudioEnvelope(float Envelope01)
{
	SpeechAudioEnvelope = FMath::Clamp(Envelope01, 0.f, 1.f);
	SpeechAudioEnvelopeFreshTimer = 0.25f;
	bSpeechAudioEnvelopeActive = true;
}

FString AAshfallPerson::GetExpressiveMoodName() const
{
	return FAshfallExpressiveGestureDirector::MoodToString(LastExpressivePose.FacialMood);
}

FString AAshfallPerson::GetExpressiveStanceName() const
{
	return FAshfallExpressiveGestureDirector::StanceToString(ExpressiveState.CurrentStance);
}

FString AAshfallPerson::GetExpressiveGestureName() const
{
	return FAshfallExpressiveGestureDirector::GestureToString(ExpressiveState.ActiveGesture);
}

void AAshfallPerson::ComputeBeckonHandPose(
	const FVector& FeetWorld,
	const FVector& ForwardWorld,
	const FVector& RightWorld,
	float ElapsedSeconds,
	FVector& OutHandWorld,
	FVector& OutPoleWorld,
	float& OutWeight)
{
	const float T = FMath::Max(0.f, ElapsedSeconds);
	float Env = 1.f;
	if (T < 0.35f)
	{
		Env = FMath::SmoothStep(0.f, 0.35f, T);
	}
	else if (T > 3.5f)
	{
		Env = 1.f - FMath::SmoothStep(3.5f, 4.2f, T);
	}
	const float S = 0.5f + 0.5f * FMath::Sin(FMath::Max(0.f, T - 0.3f) * 5.2f);
	const FVector Fwd = ForwardWorld.GetSafeNormal2D(UE_SMALL_NUMBER, FVector::ForwardVector);
	const FVector Right = RightWorld.GetSafeNormal2D(UE_SMALL_NUMBER, FVector::RightVector);
	const FVector RaisedOut = FeetWorld + Right * 34.f + Fwd * 42.f + FVector::UpVector * 156.f;
	const FVector PulledIn = FeetWorld + Right * 20.f + Fwd * 20.f + FVector::UpVector * 144.f;
	OutHandWorld = FMath::Lerp(RaisedOut, PulledIn, S);
	OutPoleWorld = FeetWorld + Right * 52.f + Fwd * 12.f + FVector::UpVector * 118.f;
	OutWeight = FMath::Clamp(Env * 0.92f, 0.f, 1.f);
}

// ---- look-at (Unity ActorLookAt.LateUpdate) ------------------------------------------------------------------------

void AAshfallPerson::SetLookAtTargetOverride(const FVector& WorldLocationUe)
{
	bHasLookAtTargetOverride = true;
	LookAtTargetOverride = WorldLocationUe;
}

void AAshfallPerson::ClearLookAtTargetOverride()
{
	bHasLookAtTargetOverride = false;
	LookAtTargetOverride = FVector::ZeroVector;
}

void AAshfallPerson::UpdateLookAt(float Dt)
{
	if (!bLookAt && !bHasLookAtTargetOverride) { return; }
	const UWorld* World = GetWorld();
	const float Now = World ? World->GetTimeSeconds() : 0.f;
	const bool bTalking = bTalkingMotion || bBarking || IsInConversation();
	float WantYaw = 0.f, WantPitch = 0.f, WantWeight = RestWeight;
	bool bFocused = false;
	const AActor* Target = Partner.IsValid() ? static_cast<const AActor*>(Partner.Get()) : static_cast<const AActor*>(UGameplayStatics::GetPlayerPawn(this, 0));
	if (bHasLookAtTargetOverride)
	{
		const FVector To = LookAtTargetOverride - GetHeadLocation();
		const FQuat Facing = FQuat(FVector::UpVector, FMath::DegreesToRadians(FacingOffsetYaw)) * GetActorQuat();
		const FVector Local = Facing.UnrotateVector(To);
		const float Y = FMath::RadiansToDegrees(FMath::Atan2(float(Local.Y), float(Local.X)));
		const float P = FMath::RadiansToDegrees(FMath::Atan2(float(Local.Z), float(FVector2D(Local.X, Local.Y).Size())));
		bFocused = true;
		WantYaw = FMath::Clamp(Y, -MaxYaw, MaxYaw);
		WantPitch = FMath::Clamp(P, -FMath::Max(MaxPitch, 45.f), FMath::Max(MaxPitch, 45.f));
		WantWeight = FocusWeight;
	}
	else if (Target)
	{
		const FVector TargetFeet = Target == Partner.Get() ? Target->GetActorLocation() : Target->GetActorLocation() - FVector(0, 0, 90);
		const FVector To = TargetFeet + FVector(0, 0, 155) - GetHeadLocation();
		// the visual's facing (actor yaw plus the conversation turn on the mesh)
		const FQuat Facing = FQuat(FVector::UpVector, FMath::DegreesToRadians(FacingOffsetYaw)) * GetActorQuat();
		const FVector Local = Facing.UnrotateVector(To);
		const float Y = FMath::RadiansToDegrees(FMath::Atan2(float(Local.Y), float(Local.X)));
		const float P = FMath::RadiansToDegrees(FMath::Atan2(float(Local.Z), float(FVector2D(Local.X, Local.Y).Size())));
		if ((bTalking || To.Size() / 100.0 < FocusRadius || Partner.IsValid()) && FMath::Abs(Y) < MaxYaw + 50.f)
		{
			bFocused = true;
			WantYaw = FMath::Clamp(Y, -MaxYaw, MaxYaw);
			WantPitch = FMath::Clamp(P, -MaxPitch, MaxPitch);
			WantWeight = FocusWeight;
		}
	}
	if (!bFocused)
	{
		if (Now >= NextGlance)
		{
			GlanceTarget = FMath::FRandRange(-GlanceYaw, GlanceYaw);
			GlanceUntil = Now + GlanceHold * FMath::FRandRange(.8f, 1.3f);
			NextGlance = Now + FMath::FRandRange(GlanceInterval.X, GlanceInterval.Y);
		}
		if (Now < GlanceUntil) { WantYaw = GlanceTarget; }
	}
	GazeYaw = SmoothDamp(GazeYaw, WantYaw, YawVel, SettleSeconds, Dt);
	GazePitch = SmoothDamp(GazePitch, WantPitch, PitchVel, SettleSeconds, Dt);
	GazeWeight = SmoothDamp(GazeWeight, WantWeight, WeightVel, SettleSeconds, Dt);
}

// ---- walker (Unity AmbientWalker) ------------------------------------------------------------------------------------

FVector AAshfallPerson::WalkerPoint(float At) const
{
	float D = Total > 0.f ? Repeat(At, Total) : 0.f;
	for (int32 I = 0; I < Lengths.Num(); ++I)
	{
		if (D <= Lengths[I]) { return FMath::Lerp(Waypoints[I], Waypoints[(I + 1) % Waypoints.Num()], D / FMath::Max(.001f, Lengths[I])); }
		D -= Lengths[I];
	}
	return UnityPos;
}

void AAshfallPerson::WalkerPlace(float Dt, bool bImmediate)
{
	UnityPos = WalkerPoint(Distance);
	// Anticipate the next authored segment; position, speed and route timing stay exact.
	const FVector Heading = WalkerPoint(Distance + FMath::Max(.01f, WalkerSpeed * TurnLookAhead)) - UnityPos;
	if (Flat(Heading).SizeSquared() < 1e-6) { return; }
	const float Target = YawOf(Heading);
	UnityYaw = bImmediate ? Target : UnityYaw + FMath::FindDeltaAngleDegrees(UnityYaw, Target) * (1.f - FMath::Exp(-TurnSharpness * Dt));
}

void AAshfallPerson::ComputeAmbientPacing(float Visibility, float SunVisibility, float& OutSpeedScale, float& OutStopScale)
{
	// A dust front is read from visibility only: WindStrength defaults to 1.0 in calm weather.
	if (Visibility < .75f)
	{
		OutSpeedScale = FMath::Lerp(1.25f, 1.4f, FMath::Clamp((.75f - Visibility) / .45f, 0.f, 1.f));
		OutStopScale = 1.5f;
	}
	else if (SunVisibility < .15f)
	{
		OutSpeedScale = .82f;
		OutStopScale = 1.35f;
	}
	else
	{
		OutSpeedScale = 1.f;
		OutStopScale = 1.f;
	}
}

bool AAshfallPerson::ShouldTriggerPlayerBump(
	const FVector& NpcLocationUe,
	const FVector& PlayerLocationUe,
	const FVector& PlayerVelocityUe,
	float MaxDistCm,
	float MinPlayerSpeedCms)
{
	if (FMath::Abs(NpcLocationUe.Z - PlayerLocationUe.Z) > 115.f)
	{
		return false;
	}
	const FVector Delta2D(NpcLocationUe.X - PlayerLocationUe.X, NpcLocationUe.Y - PlayerLocationUe.Y, 0.f);
	const float Dist2D = float(Delta2D.Size());
	if (Dist2D > MaxDistCm || Dist2D < 1.f)
	{
		return false;
	}
	const FVector Vel2D(PlayerVelocityUe.X, PlayerVelocityUe.Y, 0.f);
	const float Speed2D = float(Vel2D.Size());
	if (Speed2D < MinPlayerSpeedCms)
	{
		return false;
	}
	return FVector::DotProduct(Delta2D / Dist2D, Vel2D / Speed2D) >= 0.25f;
}

void AAshfallPerson::TriggerPlayerBump(const FVector& PlayerLocationUe, bool bAllowDisplacement)
{
	if (AAshfallCrowdAIController* AI = Cast<AAshfallCrowdAIController>(GetController()))
	{
		AI->StopMovement();
	}
	if (UCharacterMovementComponent* Move = GetCharacterMovement())
	{
		Move->StopMovementImmediately();
	}
	bNavMoveActive = false;
	bWalkerNavActive = false;

	FVector Away = (GetActorLocation() - PlayerLocationUe);
	Away.Z = 0.f;
	if (!Away.Normalize())
	{
		Away = GetActorForwardVector().GetSafeNormal2D();
	}
	BumpPushDirUe = Away;
	BumpLookTargetUe = PlayerLocationUe;
	BumpTimer = 1.20f;
	BumpPushLeft = 0.f;
	BumpCooldown = 4.2f;
	BumpRecoilAlpha = 1.f;
	MotionSpeed = 0.f;
	RoutineCurrentSpeed = 0.f;

	if (bAllowDisplacement)
	{
		bool bClearBehind = true;
		if (const UWorld* World = GetWorld())
		{
			FHitResult SweepHit;
			FCollisionQueryParams Params(SCENE_QUERY_STAT(AshfallBumpClearance), false, this);
			const float CapR = GetCapsuleComponent() ? GetCapsuleComponent()->GetUnscaledCapsuleRadius() : 28.f;
			const float CapH = GetCapsuleComponent() ? GetCapsuleComponent()->GetUnscaledCapsuleHalfHeight() : 88.f;
			const FVector Start = GetActorLocation();
			const FVector End = Start + BumpPushDirUe * 55.f;
			if (World->SweepSingleByChannel(SweepHit, Start, End, FQuat::Identity, ECC_WorldStatic, FCollisionShape::MakeCapsule(CapR, CapH * 0.8f), Params))
			{
				bClearBehind = SweepHit.Distance >= 28.f;
			}
		}
		if (bClearBehind)
		{
			BumpPushLeft = 0.36f;
		}
	}

	if (UAshfallBarkDirector* Barks = UAshfallBarkDirector::Get(this))
	{
		Barks->TriggerBumpBark(this);
	}
}

void AAshfallPerson::UpdateBumpReaction(float Dt)
{
	BumpTimer = FMath::Max(0.f, BumpTimer - Dt);
	MotionSpeed = 0.f;
	bTalkingMotion = bBarking;

	FaceUnreal(BumpLookTargetUe, Dt);

	if (BumpPushLeft > 0.f)
	{
		const float StepSec = FMath::Min(Dt, BumpPushLeft);
		BumpPushLeft = FMath::Max(0.f, BumpPushLeft - Dt);
		const float StepCm = 85.f * StepSec;
		const FVector CurLoc = GetActorLocation();
		FVector NextLoc = CurLoc + BumpPushDirUe * StepCm;
		if (const UWorld* World = GetWorld())
		{
			FHitResult Hit;
			FCollisionQueryParams Params(SCENE_QUERY_STAT(AshfallBumpStep), false, this);
			const float CapR = GetCapsuleComponent() ? GetCapsuleComponent()->GetUnscaledCapsuleRadius() : 28.f;
			const float CapH = GetCapsuleComponent() ? GetCapsuleComponent()->GetUnscaledCapsuleHalfHeight() : 88.f;
			if (!World->SweepSingleByChannel(Hit, CurLoc, NextLoc, FQuat::Identity, ECC_WorldStatic, FCollisionShape::MakeCapsule(CapR, CapH * 0.8f), Params))
			{
				FHitResult Ground;
				if (World->LineTraceSingleByChannel(Ground, NextLoc + FVector(0.f, 0.f, 50.f), NextLoc - FVector(0.f, 0.f, 120.f), ECC_WorldStatic, Params))
				{
					NextLoc.Z = Ground.ImpactPoint.Z + CapH;
				}
				SetActorLocation(NextLoc, false);
			}
			else
			{
				BumpPushLeft = 0.f;
			}
		}
		UnityPos = FAshfallUnitySpace::PositionToUnity(GetFeetLocation());
	}
	if (!bWalkerNavActive && !bNavMoveActive)
	{
		const FRotator Rot(0.0, FAshfallUnitySpace::YawToUnreal(UnityYaw), 0.0);
		SetActorRotation(Rot);
	}
}

FVector AAshfallPerson::ComputeVehicleEvadeDirection(const FVector& NpcLocationUe, const FVector& VehicleLocationUe, const FVector& VehicleForwardUe)
{
	FVector Fwd(VehicleForwardUe.X, VehicleForwardUe.Y, 0.f);
	if (!Fwd.Normalize()) Fwd = FVector(0.f, 1.f, 0.f);
	const FVector Right(-Fwd.Y, Fwd.X, 0.f);
	const FVector Delta(NpcLocationUe.X - VehicleLocationUe.X, NpcLocationUe.Y - VehicleLocationUe.Y, 0.f);
	const float Lat = float(FVector::DotProduct(Delta, Right));
	return (Lat >= 0.f) ? Right : -Right;
}

bool AAshfallPerson::EvadeVehicle(const FVector& VehicleLocationUe, const FVector& VehicleForwardUe, float VehicleHalfWidthCm)
{
	if (Mode == EAshfallPersonMode::Static || IsInConversation() || bFreezeBehaviour)
	{
		return false;
	}
	const FVector CurLoc = GetActorLocation();
	FVector Fwd(VehicleForwardUe.X, VehicleForwardUe.Y, 0.f);
	if (!Fwd.Normalize()) Fwd = FVector(0.f, 1.f, 0.f);
	const FVector PreferredSide = ComputeVehicleEvadeDirection(CurLoc, VehicleLocationUe, Fwd);
	const FVector Candidates[4] = {
		PreferredSide,
		-PreferredSide,
		(PreferredSide + Fwd * 0.65f).GetSafeNormal(),
		(-PreferredSide + Fwd * 0.65f).GetSafeNormal()
	};
	FVector ChosenDir = PreferredSide;
	if (const UWorld* World = GetWorld())
	{
		FCollisionQueryParams Params(SCENE_QUERY_STAT(AshfallVehicleYieldClear), false, this);
		const float CapR = GetCapsuleComponent() ? GetCapsuleComponent()->GetUnscaledCapsuleRadius() : 28.f;
		const float CapH = GetCapsuleComponent() ? GetCapsuleComponent()->GetUnscaledCapsuleHalfHeight() : 88.f;
		const float ProbeDist = FMath::Max(130.f, VehicleHalfWidthCm + 50.f);
		for (const FVector& Cand : Candidates)
		{
			if (Cand.IsNearlyZero()) continue;
			FHitResult Hit;
			if (!World->SweepSingleByChannel(Hit, CurLoc, CurLoc + Cand * ProbeDist, FQuat::Identity, ECC_WorldStatic, FCollisionShape::MakeCapsule(CapR, CapH * 0.8f), Params))
			{
				ChosenDir = Cand;
				break;
			}
		}
	}
	if (AAshfallCrowdAIController* AI = Cast<AAshfallCrowdAIController>(GetController()))
	{
		AI->StopMovement();
	}
	if (UCharacterMovementComponent* Move = GetCharacterMovement())
	{
		Move->StopMovementImmediately();
	}
	bNavMoveActive = false;
	bWalkerNavActive = false;
	VehicleYieldDirUe = ChosenDir;
	VehicleYieldLookUe = VehicleLocationUe;
	VehicleYieldTimer = FMath::Max(VehicleYieldTimer, 1.15f);
	if (FVector::Dist2D(CurLoc, VehicleLocationUe) <= 350.f && BumpCooldown <= 0.f)
	{
		BumpCooldown = 4.5f;
		if (UAshfallBarkDirector* Barks = UAshfallBarkDirector::Get(this))
		{
			Barks->TriggerBumpBark(this);
		}
	}
	return true;
}

void AAshfallPerson::UpdateVehicleYield(float Dt)
{
	VehicleYieldTimer = FMath::Max(0.f, VehicleYieldTimer - Dt);
	bTalkingMotion = bBarking;
	const float StepDuration = FMath::Min(Dt, 1.f);
	const FVector CurLoc = GetActorLocation();
	float MovedCm = 0.f;
	if (VehicleYieldTimer > 0.35f && !VehicleYieldDirUe.IsNearlyZero())
	{
		const FVector Step = VehicleYieldDirUe * (205.f * StepDuration);
		FVector TargetLoc = CurLoc + Step;
		if (const UWorld* World = GetWorld())
		{
			FHitResult SweepHit;
			FCollisionQueryParams Params(SCENE_QUERY_STAT(AshfallVehicleYieldStep), false, this);
			const float CapR = GetCapsuleComponent() ? GetCapsuleComponent()->GetUnscaledCapsuleRadius() : 28.f;
			const float CapH = GetCapsuleComponent() ? GetCapsuleComponent()->GetUnscaledCapsuleHalfHeight() : 88.f;
			if (!World->SweepSingleByChannel(SweepHit, CurLoc, TargetLoc, FQuat::Identity, ECC_WorldStatic, FCollisionShape::MakeCapsule(CapR, CapH * 0.8f), Params))
			{
				FHitResult Ground;
				if (World->LineTraceSingleByChannel(Ground, TargetLoc + FVector(0.f, 0.f, 60.f), TargetLoc - FVector(0.f, 0.f, 140.f), ECC_WorldStatic, Params))
				{
					TargetLoc.Z = Ground.ImpactPoint.Z + CapH;
				}
				SetActorLocation(TargetLoc, false);
				MovedCm = float(FVector::Dist2D(CurLoc, TargetLoc));
			}
			else
			{
				// Blocked on this side; pause briefly and let vehicle pass.
				MovedCm = 0.f;
			}
		}
		UnityPos = FAshfallUnitySpace::PositionToUnity(GetFeetLocation());
		if (MovedCm > 0.5f)
		{
			FaceUnreal(CurLoc + VehicleYieldDirUe * 200.f, Dt);
		}
		else
		{
			FaceUnreal(VehicleYieldLookUe, Dt);
		}
	}
	else
	{
		FaceUnreal(VehicleYieldLookUe, Dt);
	}
	MotionSpeed = Dt > 1e-4f ? (MovedCm / 100.f) / Dt : 0.f;
	if (!bWalkerNavActive && !bNavMoveActive)
	{
		SetActorRotation(FRotator(0.0, FAshfallUnitySpace::YawToUnreal(UnityYaw), 0.0));
	}
}

void AAshfallPerson::UpdateWalker(float Dt)
{
	if (Total <= 0.f || Waypoints.Num() < 2) { return; }
	// Living Ward pacing (AmbientWalker.AmbientPacing): night slows walkers and lengthens stops; dust fronts quicken pace and shelter stops.
	float SpeedScale = 1.f, StopScale = 1.f;
	if (bReactToTime)
	{
		float SunVis = 1.f;
		if (const UAshfallTimeSubsystem* Time = GetWorld()->GetSubsystem<UAshfallTimeSubsystem>())
		{
			if (Time->HasValidProfile()) { SunVis = Time->GetProfile().Evaluate(Time->GetHour()).SunVisibility; }
		}
		ComputeAmbientPacing(FAshfallWeatherConditions::Visibility(), SunVis, SpeedScale, StopScale);
	}
	const float EffectiveSpeed = WalkerSpeed * SpeedScale * GlobalWalkSpeedScale;

	if (Stops.Num() > 0 && bAtWork && CurrentStop)
	{
		StopSecondsLeft -= Dt;
		UnityPos = FAshfallUnitySpace::PositionToUnity(GetFeetLocation());
		UnityYaw = UnityYaw + FMath::FindDeltaAngleDegrees(UnityYaw, CurrentStop->FacingYaw) * (1.f - FMath::Exp(-TurnSharpness * .5f * Dt));
		SetActorRotation(FRotator(0.0, FAshfallUnitySpace::YawToUnreal(UnityYaw), 0.0));
		MotionSpeed = 0.f;
		bTalkingMotion = CurrentStop->bTalkClip;
		if (StopSecondsLeft > 0.f) { return; }
		bAtWork = false; CurrentStop = nullptr;
		WalkerWaypointCursor = (WalkerWaypointCursor + 1) % Waypoints.Num();
		bWalkerNavActive = false;
		Activity = TEXT("Walking");
	}

	const int32 TargetIdx = (WalkerWaypointCursor >= 0 ? WalkerWaypointCursor : 0) % Waypoints.Num();
	const FAshfallWalkerStop* TargetStop = nullptr;
	for (const FAshfallWalkerStop& S : Stops)
	{
		if (S.Waypoint == TargetIdx) { TargetStop = &S; break; }
	}

	AAshfallCrowdAIController* AI = Cast<AAshfallCrowdAIController>(GetController());
	if (AI && !bWalkerNavActive)
	{
		FVector GoalUe = FAshfallUnitySpace::PositionToUnreal(Waypoints[TargetIdx]);
		if (!TargetStop)
		{
			// Organic lateral offset on intermediate waypoints so walkers don't march along identical rails.
			const float JitterAngle = Random.FRandRange(0.f, 2.f * PI);
			const float JitterRadius = Random.FRandRange(35.f, 125.f);
			GoalUe.X += FMath::Cos(JitterAngle) * JitterRadius;
			GoalUe.Y += FMath::Sin(JitterAngle) * JitterRadius;
		}
		FVector StartProj = FVector::ZeroVector, GoalProj = FVector::ZeroVector;
		if (AI->ProjectToNavMesh(GetActorLocation(), StartProj, FVector(260.f, 260.f, 380.f))
			&& AI->ProjectToNavMesh(GoalUe, GoalProj, FVector(260.f, 260.f, 380.f)))
		{
			if (UCharacterMovementComponent* Move = GetCharacterMovement())
			{
				Move->MaxWalkSpeed = EffectiveSpeed * 100.f;
			}
			const float AcceptR = TargetStop ? 40.f : 85.f;
			const EPathFollowingRequestResult::Type Req = AI->MoveToLocationCrowd(GoalProj, AcceptR, false, true, true);
			if (Req == EPathFollowingRequestResult::RequestSuccessful)
			{
				bWalkerNavActive = true;
				WalkerNavTargetUe = GoalProj;
				StuckSeconds = 0.f;
			}
			else if (Req == EPathFollowingRequestResult::AlreadyAtGoal)
			{
				if (TargetStop)
				{
					bAtWork = true; CurrentStop = TargetStop; StopSecondsLeft = TargetStop->Seconds * StopScale;
					MotionSpeed = 0.f; bTalkingMotion = TargetStop->bTalkClip;
					Activity = TargetStop->Label.IsEmpty() ? TEXT("At work") : TargetStop->Label;
					return;
				}
				WalkerWaypointCursor = (TargetIdx + 1) % Waypoints.Num();
			}
		}
	}

	if (bWalkerNavActive && AI)
	{
		if (UCharacterMovementComponent* Move = GetCharacterMovement())
		{
			Move->MaxWalkSpeed = EffectiveSpeed * 100.f;
		}
		const FVector Prev = UnityPos;
		UnityPos = FAshfallUnitySpace::PositionToUnity(GetFeetLocation());
		UnityYaw = FAshfallUnitySpace::YawToUnity(float(GetActorRotation().Yaw));
		Travelled += float(FVector::Dist(Prev, UnityPos));

		const float ActualSpeed = float(GetVelocity().Size2D()) / 100.f;
		MotionSpeed = ActualSpeed >= 0.35f ? EffectiveSpeed : (ActualSpeed > 0.08f ? ActualSpeed : 0.f);

		const float DistToGoal2D = float(FVector::Dist2D(GetActorLocation(), WalkerNavTargetUe));
		const bool bArrived = AI->GetMoveStatus() == EPathFollowingStatus::Idle || DistToGoal2D <= (TargetStop ? 50.f : 95.f);
		if (bArrived)
		{
			AI->StopMovement();
			bWalkerNavActive = false;
			if (TargetStop)
			{
				bAtWork = true; CurrentStop = TargetStop; StopSecondsLeft = TargetStop->Seconds * StopScale;
				MotionSpeed = 0.f; bTalkingMotion = TargetStop->bTalkClip;
				Activity = TargetStop->Label.IsEmpty() ? TEXT("At work") : TargetStop->Label;
			}
			else
			{
				WalkerWaypointCursor = (TargetIdx + 1) % Waypoints.Num();
			}
			return;
		}
		if (ActualSpeed < 0.08f)
		{
			StuckSeconds += Dt;
			if (StuckSeconds > 2.0f)
			{
				AI->StopMovement();
				bWalkerNavActive = false;
				StuckSeconds = 0.f;
				WalkerWaypointCursor = (TargetIdx + 1) % Waypoints.Num();
				Distance = Total > 0.f ? FMath::Fmod(Distance + EffectiveSpeed * FMath::Max(Dt, 0.25f), Total) : 0.f;
				WalkerPlace(Dt, false);
				ApplyTransform();
				MotionSpeed = EffectiveSpeed;
				Travelled += EffectiveSpeed * Dt;
				return;
			}
		}
		else
		{
			StuckSeconds = 0.f;
		}
		return;
	}

	// Fallback rail step when off NavMesh (e.g. elevated catwalk/dock).
	if (Stops.Num() == 0)
	{
		Distance = FMath::Fmod(Distance + EffectiveSpeed * Dt, Total);
		WalkerPlace(Dt, false);
		MotionSpeed = EffectiveSpeed; Travelled += EffectiveSpeed * Dt;
		return;
	}
	float Ahead = TNumericLimits<float>::Max(), Behind = TNumericLimits<float>::Max();
	const FAshfallWalkerStop* NextStop = nullptr;
	if (LastWaypoint >= 0 && Repeat(Distance - Cumulative[LastWaypoint], Total) > .001f) { LastWaypoint = -1; }
	for (const FAshfallWalkerStop& S : Stops)
	{
		if (S.Waypoint < 0 || S.Waypoint >= Cumulative.Num()) { continue; }
		const float A = Repeat(Cumulative[S.Waypoint] - Distance, Total), B = Repeat(Distance - Cumulative[S.Waypoint], Total);
		const bool bDue = A > 0.f || (A < .0001f && S.Waypoint > LastWaypoint);
		if (bDue && A < Ahead) { Ahead = A; NextStop = &S; }
		if (B < Behind) { Behind = B; }
	}
	const float Ease = EaseDistance > 0.f ? FMath::Clamp(FMath::Min(Ahead, Behind) / EaseDistance, 0.f, 1.f) : 1.f;
	const float V = EffectiveSpeed * FMath::Lerp(SlowFactor, 1.f, Ease * Ease * (3.f - 2.f * Ease));
	const float Step = V * Dt;
	if (NextStop && Ahead <= Step)
	{
		Distance = Cumulative[NextStop->Waypoint];
		bAtWork = true; CurrentStop = NextStop; StopSecondsLeft = NextStop->Seconds * StopScale; LastWaypoint = NextStop->Waypoint;
		WalkerWaypointCursor = NextStop->Waypoint;
		UnityPos = WalkerPoint(Distance);
		MotionSpeed = 0.f;
		bTalkingMotion = NextStop->bTalkClip;
		Activity = NextStop->Label.IsEmpty() ? TEXT("At work") : NextStop->Label;
		return;
	}
	Distance = FMath::Fmod(Distance + Step, Total);
	WalkerPlace(Dt, false);
	MotionSpeed = V; Travelled += Step;
}

// ---- routine (Unity ResidentRoutine) ---------------------------------------------------------------------------------

void AAshfallPerson::Face(const FVector& Target, float Dt)
{
	const FVector D = Flat(Target - UnityPos);
	if (D.SizeSquared() <= .001) { return; }
	const float Delta = FMath::FindDeltaAngleDegrees(UnityYaw, YawOf(D));
	const float Step = Delta * (1.f - FMath::Exp(-10.f * Dt));
	const float MaxTurn = 320.f * Dt;
	UnityYaw += FMath::Clamp(Step, -MaxTurn, MaxTurn);
}

void AAshfallPerson::FaceUnreal(const FVector& TargetUe, float Dt)
{
	const FVector FeetUe = GetFeetLocation();
	const FVector2D D(TargetUe.X - FeetUe.X, TargetUe.Y - FeetUe.Y);
	if (D.SizeSquared() <= 10.0) { return; }
	const float DesiredYawUe = FMath::RadiansToDegrees(FMath::Atan2(float(D.Y), float(D.X)));
	const float CurrentYawUe = FAshfallUnitySpace::YawToUnreal(UnityYaw);
	const float Delta = FMath::FindDeltaAngleDegrees(CurrentYawUe, DesiredYawUe);
	const float Step = Delta * (1.f - FMath::Exp(-10.f * Dt));
	const float MaxTurn = 320.f * Dt;
	UnityYaw = static_cast<float>(FRotator::NormalizeAxis(UnityYaw + FMath::Clamp(Step, -MaxTurn, MaxTurn)));
}

bool AAshfallPerson::PlanTo(int32 Destination)
{
	ReplanAfter = 1.f + (Identity % 11) * .08f;
	const int32 Start = Network->Nearest(UnityPos);
	if (Start == INDEX_NONE) { return false; }
	TArray<int32> Route = Network->FindPath(Start, Destination);
	if (Start != Destination && Route.Num() == 0) { return false; }
	if (FVector::Dist(UnityPos, Network->Points[Start].Position) > .07) { Route.Insert(Start, 0); }
	Path = MoveTemp(Route); Next = 0; StuckSeconds = 0.f;
	return true;
}

void AAshfallPerson::ChooseDestination()
{
	if (SmartSlotLease.IsValid())
	{
		if (UAshfallSmartObjectBridge* Bridge = UAshfallSmartObjectBridge::Get(this)) { Bridge->ReleaseLease(this); }
		SmartSlotLease = FAshfallSmartSlotLease();
	}
	bWalkingToSmartSlot = false;
	bApproachingSmartSlot = false;
	SmartSlotApproachSeconds = 0.f;
	SmartSlotGoalUe = FVector::ZeroVector;
	if (AAshfallPerson* P = Partner.Get()) { if (P->Partner.Get() == this) { P->Partner = nullptr; P->Activity = TEXT("Watching the street"); } }
	Partner = nullptr;

	// Periodically seek a nearby Smart Object slot (market stall, cookfire, railing, or awning shelter in storms)
	if (!bChild && ConsecutiveNavStalls == 0)
	{
		const bool bInclement = UAshfallSmartObjectBridge::IsInclementWeatherNow();
		if (Random.FRand() < (bInclement ? 0.75f : 0.45f))
		{
			if (UAshfallSmartObjectBridge* Bridge = UAshfallSmartObjectBridge::Get(this))
			{
				FAshfallSmartSlotLease Lease;
				if (Bridge->TryClaimBestSlot(this, GetFeetLocation(), 2400.f, bInclement, Lease))
				{
					bool bDispatched = false;
					if (AAshfallCrowdAIController* AI = Cast<AAshfallCrowdAIController>(GetController()))
					{
						FVector StartProj = FVector::ZeroVector;
						FVector GoalProj = FVector::ZeroVector;
						if (AI->ProjectToNavMesh(GetActorLocation(), StartProj, FVector(260.f, 260.f, 380.f))
							&& AI->ProjectToNavMesh(Lease.SlotLocationUe, GoalProj, FVector(260.f, 260.f, 380.f)))
						{
							if (UCharacterMovementComponent* Move = GetCharacterMovement())
							{
								Move->MaxWalkSpeed = RoutineSpeed * GlobalWalkSpeedScale * 100.f;
							}
							const EPathFollowingRequestResult::Type Req = AI->MoveToLocationCrowd(GoalProj, 45.f, false, true, true);
							if (Req == EPathFollowingRequestResult::RequestSuccessful)
							{
								SmartSlotLease = Lease;
								bWalkingToSmartSlot = true;
								SmartSlotGoalUe = Lease.SlotLocationUe;
								Path.Reset(); Next = 0; StuckSeconds = 0.f; NavWalkTimer = 0.f;
								bNavMoveActive = true;
								Activity = TEXT("Heading to ") + FAshfallSmartObjectMath::ActivityDisplayName(Lease.Activity);
								return;
							}
							if (Req == EPathFollowingRequestResult::AlreadyAtGoal)
							{
								SmartSlotLease = Lease;
								bWalkingToSmartSlot = true;
								SmartSlotGoalUe = Lease.SlotLocationUe;
								Path.Reset(); Next = 0; StuckSeconds = 0.f;
								Arrive();
								return;
							}
						}
					}
					if (!bDispatched)
					{
						Bridge->ReleaseLease(this);
					}
				}
			}
		}
	}

	CurrentNode = Network->Nearest(UnityPos);
	TArray<int32> Candidates;
	const bool bVisit = !bChild && !bStayInHomeZone && CompletedActivities % 2 == 0;
	for (int32 I = 0; I < Network->Points.Num(); ++I)
	{
		const FAshfallResidentNetwork::FPoint& P = Network->Points[I];
		if (!P.bDestination || I == CurrentNode || I == LastGoal || I == PreviousGoal || Network->Component(CurrentNode) != Network->Component(I)) { continue; }
		if (FVector::Dist(UnityPos, P.Position) < 2.5) { continue; }
		if ((bChild || bStayInHomeZone) && P.Zone != HomeZone) { continue; }
		if (!bVisit && P.Zone != HomeZone) { continue; }
		bool bOccupied = false;
		for (const TWeakObjectPtr<AAshfallPerson>& W : ActiveRoutines())
		{
			const AAshfallPerson* O = W.Get();
			if (O && O != this && O->Goal == I && O->Network == Network) { bOccupied = true; break; }
		}
		if (!bOccupied) { Candidates.Add(I); }
	}
	const bool bPreferGraphRail = ConsecutiveNavStalls >= 1;
	for (int32 Attempt = 0; Attempt < 24 && Candidates.Num() > 0; ++Attempt)
	{
		const int32 Index = Random.RandHelper(Candidates.Num());
		const int32 Candidate = Candidates[Index];
		Candidates.RemoveAt(Index);
		bNavMoveActive = false;
		if (!bPreferGraphRail)
		{
			if (AAshfallCrowdAIController* AI = Cast<AAshfallCrowdAIController>(GetController()))
			{
				const FVector GoalWorld = FAshfallUnitySpace::PositionToUnreal(Network->Points[Candidate].Position);
				FVector StartProj = FVector::ZeroVector;
				FVector GoalProj = FVector::ZeroVector;
				if (AI->ProjectToNavMesh(GetActorLocation(), StartProj, FVector(260.f, 260.f, 380.f))
					&& AI->ProjectToNavMesh(GoalWorld, GoalProj, FVector(260.f, 260.f, 380.f)))
				{
					if (const UNavigationSystemV1* NavSys = FNavigationSystem::GetCurrent<UNavigationSystemV1>(GetWorld()))
					{
						FNavLocation Jittered;
						if (NavSys->GetRandomReachablePointInRadius(GoalProj, 160.f, Jittered))
						{
							GoalProj = Jittered.Location;
						}
					}
					if (UCharacterMovementComponent* Move = GetCharacterMovement())
					{
						Move->MaxWalkSpeed = RoutineSpeed * GlobalWalkSpeedScale * 100.f;
					}
					const EPathFollowingRequestResult::Type Req = AI->MoveToLocationCrowd(GoalProj, 40.f, false, true, true);
					if (Req == EPathFollowingRequestResult::RequestSuccessful)
					{
						PreviousGoal = LastGoal; LastGoal = Goal; Goal = Candidate;
						Path.Reset(); Next = 0; StuckSeconds = 0.f; NavWalkTimer = 0.f;
						bNavMoveActive = true;
						Activity = TEXT("Walking to ") + Network->Points[Goal].Label;
						return;
					}
					if (Req == EPathFollowingRequestResult::AlreadyAtGoal)
					{
						PreviousGoal = LastGoal; LastGoal = Goal; Goal = Candidate;
						Path.Reset(); Next = 0; StuckSeconds = 0.f;
						Arrive();
						return;
					}
				}
			}
		}
		if (!PlanTo(Candidate)) { continue; }
		PreviousGoal = LastGoal; LastGoal = Goal; Goal = Candidate;
		if (ConsecutiveNavStalls > 0) { --ConsecutiveNavStalls; }
		Activity = TEXT("Walking to ") + Network->Points[Goal].Label;
		StuckSeconds = 0.f;
		return;
	}
	Activity = TEXT("Watching the street");
	Remaining = Range(6.f, 12.f);
	ActivityElapsed = 0.f;
}

void AAshfallPerson::Arrive()
{
	++CompletedJourneys;
	bNavMoveActive = false;
	if (AAshfallCrowdAIController* AI = Cast<AAshfallCrowdAIController>(GetController()))
	{
		if (AI->GetMoveStatus() != EPathFollowingStatus::Idle) { AI->StopMovement(); }
	}
	CurrentNode = Goal; Path.Reset(); Next = 0; ActivityElapsed = 0.f; bPlaying = false;
	Remaining = FMath::Clamp(Range(PauseSeconds.X, PauseSeconds.Y), 4.f, 12.f);
	MotionSpeed = 0.f;
	RoutineCurrentSpeed = 0.f;
	UAnimSequence* Talk = TalkAnimation.Get();
	if (bWalkingToSmartSlot && SmartSlotLease.IsValid())
	{
		bWalkingToSmartSlot = false;
		bApproachingSmartSlot = FVector::Dist2D(GetFeetLocation(), SmartSlotLease.SlotLocationUe) > 65.f;
		SmartSlotApproachSeconds = 0.f;
		Activity = FAshfallSmartObjectMath::ActivityDisplayName(SmartSlotLease.Activity);
		Remaining = FMath::Clamp(SmartSlotLease.DurationSeconds, 6.f, 14.f);
	}
	else if (bChild && LastActivity != TEXT("Playing") && Talk && Random.RandHelper(3) == 0)
	{
		const UAshfallPeopleAnimInstance* Anim = GetAnimInstance();
		Activity = TEXT("Playing"); bPlaying = true;
		PlaySeconds = Talk->GetPlayLength() / FMath::Max(.01f, Anim ? Anim->IdleRate : 1.f);
		Remaining = FMath::Max(Remaining, PlaySeconds + Range(4.f, 8.f));
	}
	else
	{
		Activity = LastActivity == TEXT("Resting") ? TEXT("Watching the street") : (Random.RandHelper(2) == 0 ? TEXT("Resting") : TEXT("Watching the street"));
		// A social gesture requires another person who is actually here and paused.
		for (const TWeakObjectPtr<AAshfallPerson>& W : ActiveRoutines())
		{
			AAshfallPerson* O = W.Get();
			if (O && O != this && O->bChild == bChild && O->Next >= O->Path.Num() && !O->Partner.IsValid() && !O->bPlaying &&
				FVector::Dist(UnityPos, O->UnityPos) < 2.8 && O->Remaining > 3.f)
			{
				Partner = O; O->Partner = this; Activity = TEXT("Conversation"); O->Activity = TEXT("Conversation");
				Remaining = FMath::Min(Remaining, O->Remaining);
				break;
			}
		}
		if (!Partner.IsValid() && !bChild)
		{
			if (UAshfallSmartObjectBridge* Bridge = UAshfallSmartObjectBridge::Get(this))
			{
				FAshfallSmartSlotLease Lease;
				if (Bridge->TryClaimBestSlot(this, GetFeetLocation(), 350.f, UAshfallSmartObjectBridge::IsInclementWeatherNow(), Lease))
				{
					SmartSlotLease = Lease;
					bApproachingSmartSlot = true;
					SmartSlotApproachSeconds = 0.f;
					Activity = FAshfallSmartObjectMath::ActivityDisplayName(Lease.Activity);
					Remaining = FMath::Clamp(Lease.DurationSeconds, 6.f, 14.f);
				}
			}
		}
	}
	LastActivity = Activity;
}

void AAshfallPerson::UpdateRoutine(float Dt)
{
	if (Dt <= 0.f || !Network) { return; }
	ReplanAfter -= Dt;
	if (bNavMoveActive)
	{
		if (UCharacterMovementComponent* Move = GetCharacterMovement())
		{
			Move->MaxWalkSpeed = RoutineSpeed * GlobalWalkSpeedScale * 100.f;
		}
		const FVector Prev = UnityPos;
		UnityPos = FAshfallUnitySpace::PositionToUnity(GetFeetLocation());
		UnityYaw = FAshfallUnitySpace::YawToUnity(float(GetActorRotation().Yaw));
		const float StepM = float(FVector::Dist(Prev, UnityPos));
		Travelled += StepM;

		const float ActualSpeed = float(GetVelocity().Size2D()) / 100.f;
		const float EffectiveRoutine = RoutineSpeed * GlobalWalkSpeedScale;
		MotionSpeed = ActualSpeed >= 0.35f ? EffectiveRoutine : (ActualSpeed > 0.08f ? ActualSpeed : 0.f);
		NavWalkTimer += Dt;
		if (ActualSpeed >= 0.35f && NavWalkTimer > 1.5f)
		{
			ConsecutiveNavStalls = 0;
		}

		AAshfallCrowdAIController* AI = Cast<AAshfallCrowdAIController>(GetController());
		if (!AI || AI->GetMoveStatus() == EPathFollowingStatus::Idle)
		{
			bNavMoveActive = false;
			Arrive();
			return;
		}
		if (ActualSpeed < 0.08f)
		{
			StuckSeconds += Dt;
			if (StuckSeconds > 2.0f)
			{
				AI->StopMovement();
				bNavMoveActive = false;
				++ConsecutiveNavStalls;
				StuckSeconds = 0.f; RoutineCurrentSpeed = 0.f; MotionSpeed = 0.f;
				if (bWalkingToSmartSlot)
				{
					bWalkingToSmartSlot = false;
					if (SmartSlotLease.IsValid())
					{
						if (UAshfallSmartObjectBridge* Bridge = UAshfallSmartObjectBridge::Get(this)) { Bridge->ReleaseLease(this); }
						SmartSlotLease = FAshfallSmartSlotLease();
					}
					ChooseDestination();
					return;
				}
				if (Goal != INDEX_NONE && PlanTo(Goal))
				{
					Activity = TEXT("Walking to ") + Network->Points[Goal].Label;
					return;
				}
				Path.Reset(); Next = 0; Remaining = Range(.5f, 1.5f);
				Activity = TEXT("Taking another route");
			}
		}
		else
		{
			StuckSeconds = 0.f;
		}
		return;
	}
	if (Next < Path.Num()) { RoutineWalk(Dt); return; }
	if (bApproachingSmartSlot && UpdateSmartSlotApproach(Dt)) { return; }
	MotionSpeed = 0.f;
	RoutineCurrentSpeed = 0.f;
	ActivityElapsed += Dt; Remaining -= Dt;
	if (bPlaying && ActivityElapsed >= PlaySeconds) { bPlaying = false; }
	if (AAshfallPerson* P = Partner.Get())
	{
		if (FVector::Dist(UnityPos, P->UnityPos) > 2.8) { Partner = nullptr; Activity = TEXT("Watching the street"); }
	}
	else if (Partner.IsStale() || (Partner.IsValid() == false && Activity == TEXT("Conversation"))) { Partner = nullptr; Activity = TEXT("Watching the street"); }
	if (const AAshfallPerson* P = Partner.Get())
	{
		Face(P->UnityPos, Dt);
		const int32 TurnIdx = FMath::FloorToInt(ActivityElapsed / 5.f) % 2;
		const bool bMyTurn = (Identity < P->Identity) ? (TurnIdx == 0) : (TurnIdx == 1);
		bTalkingMotion = !bChild && bMyTurn && TalkAnimation.Get() != nullptr;
	}
	else
	{
		bTalkingMotion = bPlaying;
		if (SmartSlotLease.IsValid())
		{
			const FVector LookWorld = UAshfallSmartObjectBridge::ComputeLookTarget(SmartSlotLease);
			FaceUnreal(LookWorld, Dt);
			if ((SmartSlotLease.Activity == EAshfallSmartActivity::MarketBrowse
				|| SmartSlotLease.Activity == EAshfallSmartActivity::CookfireWarm
				|| SmartSlotLease.Activity >= EAshfallSmartActivity::WeldStation)
				&& TalkAnimation.Get() != nullptr)
			{
				bTalkingMotion = (FMath::FloorToInt(ActivityElapsed / 3.5f) % 2) == 0;
			}
		}
	}
	if (Remaining <= 0.f) { ++CompletedActivities; ChooseDestination(); }
}

bool AAshfallPerson::UpdateSmartSlotApproach(float Dt)
{
	if (!SmartSlotLease.IsValid() || Partner.IsValid())
	{
		bApproachingSmartSlot = false;
		SmartSlotApproachSeconds = 0.f;
		return false;
	}

	const FVector FeetUe = GetFeetLocation();
	const FVector SlotUe = SmartSlotLease.SlotLocationUe;
	const FVector2D Delta2D(SlotUe.X - FeetUe.X, SlotUe.Y - FeetUe.Y);
	const float Dist2DCm = float(Delta2D.Size());

	auto FinishOrAbort = [&](bool bAllowFallbackReplan) -> bool
	{
		bApproachingSmartSlot = false;
		SmartSlotApproachSeconds = 0.f;
		MotionSpeed = 0.f;
		RoutineCurrentSpeed = 0.f;
		StuckSeconds = 0.f;
		ActivityElapsed = 0.f;
		if (bAllowFallbackReplan && Dist2DCm > 120.f)
		{
			if (UAshfallSmartObjectBridge* Bridge = UAshfallSmartObjectBridge::Get(this)) { Bridge->ReleaseLease(this); }
			SmartSlotLease = FAshfallSmartSlotLease();
			ChooseDestination();
			return true;
		}
		return false;
	};

	if (Dist2DCm <= 65.f)
	{
		return FinishOrAbort(false);
	}

	SmartSlotApproachSeconds += Dt;
	if (SmartSlotApproachSeconds >= 6.0f)
	{
		return FinishOrAbort(true);
	}

	GiveWayCooldown = FMath::Max(0.f, GiveWayCooldown - Dt);
	const FVector ForwardUe(Delta2D.X / Dist2DCm, Delta2D.Y / Dist2DCm, 0.0);
	const FVector RightUe(-ForwardUe.Y, ForwardUe.X, 0.0);
	const float EffectiveSpeedMps = RoutineSpeed * GlobalWalkSpeedScale;
	constexpr float HardStopDistCm = 35.f;
	constexpr float BrakeDistCm = 95.f;
	const float ProbeDistCm = FMath::Max(BrakeDistCm, EffectiveSpeedMps * 100.f * Dt + 35.f);

	FVector SteerDirUe = ForwardUe;
	AAshfallPerson* Peer = nullptr;
	float ClearDistCm = ProbeDistCm;
	bool bHardBlocked = false;

	if (!IsUnrealDirectionClear(ForwardUe, ProbeDistCm, Peer, ClearDistCm))
	{
		bool bSteered = false;
		if (Dist2DCm > 40.f)
		{
			float Preferred = (GiveWayCooldown > 0.f && GiveWaySide != 0.f) ? GiveWaySide : 1.f;
			if (GiveWayCooldown <= 0.f && Peer)
			{
				const FVector PeerSep = Peer->GetFeetLocation() - FeetUe;
				const float Lateral = float(PeerSep.X * RightUe.X + PeerSep.Y * RightUe.Y);
				Preferred = Lateral >= 5.f ? -1.f : 1.f;
			}
			const float SteerProbeCm = FMath::Max(55.f, EffectiveSpeedMps * 100.f * Dt + 25.f);
			for (float Sign : { Preferred, -Preferred })
			{
				const FVector Candidate = (ForwardUe + RightUe * (Sign * 0.85f)).GetSafeNormal2D();
				AAshfallPerson* SidePeer = nullptr;
				float SideClearCm = SteerProbeCm;
				if (IsUnrealDirectionClear(Candidate, SteerProbeCm, SidePeer, SideClearCm))
				{
					SteerDirUe = Candidate;
					ClearDistCm = ProbeDistCm;
					GiveWaySide = Sign;
					GiveWayCooldown = 0.45f;
					bSteered = true;
					break;
				}
			}
		}
		if (!bSteered && ClearDistCm <= HardStopDistCm)
		{
			bHardBlocked = true;
		}
	}

	if (bHardBlocked)
	{
		StuckSeconds += Dt;
		RoutineCurrentSpeed = FMath::FInterpConstantTo(RoutineCurrentSpeed, 0.f, Dt, 6.f);
		MotionSpeed = 0.f;
		if (StuckSeconds >= 1.5f)
		{
			return FinishOrAbort(true);
		}
		return true;
	}

	StuckSeconds = 0.f;
	const float DesiredYawUe = FMath::RadiansToDegrees(FMath::Atan2(float(SteerDirUe.Y), float(SteerDirUe.X)));
	const float CurrentYawUe = FAshfallUnitySpace::YawToUnreal(UnityYaw);
	const float YawError = FMath::Abs(FMath::FindDeltaAngleDegrees(CurrentYawUe, DesiredYawUe));
	const float RawTargetSpeed = ComputeRoutineTargetSpeed(
		EffectiveSpeedMps,
		Dist2DCm / 100.f,
		true,
		YawError,
		ClearDistCm / 100.f,
		BrakeDistCm / 100.f);
	RoutineCurrentSpeed = FMath::FInterpConstantTo(RoutineCurrentSpeed, RawTargetSpeed, Dt, 6.0f);

	const float StepCm = FMath::Min(RoutineCurrentSpeed * 100.f * Dt, Dist2DCm);
	FVector DestUe = FeetUe + SteerDirUe * StepCm;
	DestUe.Z = FMath::Lerp(FeetUe.Z, SlotUe.Z, FMath::Clamp(StepCm / FMath::Max(1.f, Dist2DCm), 0.f, 1.f));

	if (const UWorld* World = GetWorld())
	{
		FHitResult GroundHit;
		FCollisionQueryParams GroundParams(SCENE_QUERY_STAT(AshfallResidentGround), false, this);
		const FVector TopUe(DestUe.X, DestUe.Y, FeetUe.Z + 60.0);
		const FVector BotUe(DestUe.X, DestUe.Y, FeetUe.Z - 120.0);
		if (World->LineTraceSingleByChannel(GroundHit, TopUe, BotUe, ECC_WorldStatic, GroundParams)
			&& !GroundHit.bStartPenetrating && GroundHit.ImpactNormal.Z > .5 && !Cast<AAshfallPerson>(GroundHit.GetActor()))
		{
			const double ClampedZ = FMath::Clamp(GroundHit.ImpactPoint.Z, FeetUe.Z - 35.0, FeetUe.Z + 35.0);
			const double Blend = 1.0 - FMath::Exp(-18.0 * Dt);
			DestUe.Z = FMath::Lerp(FeetUe.Z, ClampedZ, Blend);
		}
	}

	UnityPos = FAshfallUnitySpace::PositionToUnity(DestUe);
	const float MovedHorizCm = float(FVector2D(DestUe.X - FeetUe.X, DestUe.Y - FeetUe.Y).Size());
	Travelled += float(FVector::Dist(FeetUe, DestUe)) / 100.f;
	FaceUnreal(FeetUe + SteerDirUe * 100.f, Dt);
	MotionSpeed = Dt > 0.f ? (MovedHorizCm / 100.f) / Dt : 0.f;
	return true;
}

float AAshfallPerson::ComputeRoutineCornerTurnScale(float YawErrorDeg)
{
	const float AbsErr = FMath::Abs(YawErrorDeg);
	if (AbsErr > 105.f) { return 0.f; }
	if (AbsErr <= 15.f) { return 1.f; }
	return FMath::Lerp(1.f, .2f, (AbsErr - 15.f) / 90.f);
}

float AAshfallPerson::ComputeRoutineTargetSpeed(float BaseSpeed, float DistToTarget, bool bFinalWaypoint, float YawErrorDeg, float ClearDist, float BrakeDist)
{
	float Speed = FMath::Max(0.f, BaseSpeed);
	if (bFinalWaypoint)
	{
		constexpr float EaseDist = .9f;
		if (DistToTarget < EaseDist)
		{
			const float E = FMath::Clamp(DistToTarget / EaseDist, 0.f, 1.f);
			Speed *= FMath::Lerp(.45f, 1.f, E * E * (3.f - 2.f * E));
		}
	}
	Speed *= ComputeRoutineCornerTurnScale(YawErrorDeg);
	if (ClearDist < BrakeDist)
	{
		constexpr float HardStopDist = .35f;
		Speed *= FMath::Clamp((ClearDist - HardStopDist) / FMath::Max(.01f, BrakeDist - HardStopDist), 0.f, 1.f);
	}
	return Speed;
}

bool AAshfallPerson::IsUnrealDirectionClear(const FVector& DirUe, float ProbeDistCm, AAshfallPerson*& OutPeer, float& OutClearDistCm) const
{
	OutPeer = nullptr;
	OutClearDistCm = ProbeDistCm;
	bool bClear = true;
	const FVector FeetUe = GetFeetLocation();
	if (UWorld* World = GetWorld())
	{
		const FVector Centre = FeetUe + FVector(0.0, 0.0, (Height * .5f + .04f) * 100.f);
		const FVector End = Centre + DirUe * ProbeDistCm;
		FCollisionQueryParams Params(SCENE_QUERY_STAT(AshfallResidentSweep), false, this);
		FCollisionObjectQueryParams Objects;
		Objects.AddObjectTypesToQuery(ECC_WorldStatic);
		Objects.AddObjectTypesToQuery(ECC_WorldDynamic);
		Objects.AddObjectTypesToQuery(ECC_Pawn);
		TArray<FHitResult> Hits;
		const float HalfHeight = FMath::Max(Radius, Height * .5f - .08f) * 100.f;
		World->SweepMultiByObjectType(Hits, Centre, End, FQuat::Identity, Objects, FCollisionShape::MakeCapsule(Radius * 100.f, HalfHeight), Params);
		for (const FHitResult& Hit : Hits)
		{
			if (Hit.bStartPenetrating || Hit.ImpactNormal.Z > .65) { continue; }
			if (Cast<AAshfallPerson>(Hit.GetActor())) { continue; }
			OutClearDistCm = FMath::Min(OutClearDistCm, float(Hit.Distance));
			bClear = false;
			break;
		}
	}
	for (const TWeakObjectPtr<AAshfallPerson>& W : ActiveRoutines())
	{
		AAshfallPerson* O = W.Get();
		if (!O || O == this) { continue; }
		const FVector PeerFeetUe = O->GetFeetLocation();
		if (FMath::Abs(PeerFeetUe.Z - FeetUe.Z) > FMath::Min(Height, O->Height) * 100.f) { continue; }
		const FVector Sep(PeerFeetUe.X - FeetUe.X, PeerFeetUe.Y - FeetUe.Y, 0.0);
		const float Along = float(FVector::DotProduct(DirUe, Sep));
		if (Along < 0.f) { continue; }
		const float SpaceCm = (Radius + O->Radius + .08f) * 100.f;
		if ((Sep - DirUe * FMath::Clamp(Along, 0.f, ProbeDistCm)).SizeSquared() < SpaceCm * SpaceCm)
		{
			const float PeerClearCm = FMath::Max(0.f, Along - SpaceCm);
			if (!OutPeer || PeerClearCm < OutClearDistCm) { OutPeer = O; }
			OutClearDistCm = FMath::Min(OutClearDistCm, PeerClearCm);
			bClear = false;
		}
	}
	return bClear;
}

bool AAshfallPerson::IsDirectionClear(const FVector& UnityDir, float ProbeDist, AAshfallPerson*& OutPeer, float& OutClearDist) const
{
	float ClearDistCm = ProbeDist * 100.f;
	const bool bClear = IsUnrealDirectionClear(FAshfallUnitySpace::DirectionToUnreal(UnityDir), ProbeDist * 100.f, OutPeer, ClearDistCm);
	OutClearDist = ClearDistCm / 100.f;
	return bClear;
}

void AAshfallPerson::RoutineWalk(float Dt)
{
	if (Dt <= 0.f) { return; }
	GiveWayCooldown = FMath::Max(0.f, GiveWayCooldown - Dt);
	const FVector Target = Network->Points[Path[Next]].Position;
	const FVector Direction = Flat(Target - UnityPos);
	const float Dist = float(Direction.Size());
	if (Dist < .07f)
	{
		++Next;
		if (Next >= Path.Num()) { Arrive(); }
		return;
	}
	const FVector Forward = Direction / Dist;
	const FVector Right(Forward.Z, 0.0, -Forward.X);

	constexpr float HardStopDist = .35f;
	constexpr float BrakeDist = .95f;
	const float ProbeDist = FMath::Max(BrakeDist, RoutineSpeed * Dt + .35f);

	FVector SteerDir = Forward;
	AAshfallPerson* Peer = nullptr;
	float ClearDist = ProbeDist;
	bool bHardBlocked = false;

	if (!IsDirectionClear(Forward, ProbeDist, Peer, ClearDist))
	{
		bool bSteered = false;
		if (Dist > .40f)
		{
			float Preferred = GiveWayCooldown > 0.f && GiveWaySide != 0.f ? GiveWaySide : 1.f;
			if (GiveWayCooldown <= 0.f && Peer)
			{
				const float Lateral = float(FVector::DotProduct(Flat(Peer->UnityPos - UnityPos), Right));
				Preferred = Lateral >= .05f ? -1.f : 1.f;
			}
			const float SteerProbe = FMath::Max(.55f, RoutineSpeed * Dt + .25f);
			for (float Sign : { Preferred, -Preferred })
			{
				const FVector Candidate = (Forward + Right * (Sign * .85f)).GetSafeNormal();
				AAshfallPerson* SidePeer = nullptr;
				float SideClear = SteerProbe;
				if (IsDirectionClear(Candidate, SteerProbe, SidePeer, SideClear))
				{
					SteerDir = Candidate;
					ClearDist = ProbeDist;
					GiveWaySide = Sign;
					GiveWayCooldown = .45f;
					bSteered = true;
					break;
				}
			}
		}
		if (!bSteered && ClearDist <= HardStopDist)
		{
			bHardBlocked = true;
		}
	}

	if (bHardBlocked)
	{
		YieldSeconds += Dt;
		StuckSeconds += Dt;
		RoutineCurrentSpeed = FMath::FInterpConstantTo(RoutineCurrentSpeed, 0.f, Dt, 6.f);
		MotionSpeed = 0.f;
		// The lower identity keeps its course while the higher waits; two replans would otherwise circle forever.
		if (Peer && Peer->Next < Peer->Path.Num() && StuckSeconds < 2.5f && Identity > Peer->Identity) { return; }
		if (StuckSeconds > 3.f)
		{
			Path.Reset(); Next = 0; Remaining = Range(.5f, 1.5f); Activity = TEXT("Taking another route");
			StuckSeconds = 0.f; RoutineCurrentSpeed = 0.f;
		}
		return;
	}

	StuckSeconds = 0.f;
	const float DesiredYaw = YawOf(SteerDir);
	const float YawError = FMath::Abs(FMath::FindDeltaAngleDegrees(UnityYaw, DesiredYaw));
	const bool bFinal = (Next == Path.Num() - 1);
	const float EffectiveRoutine = RoutineSpeed * GlobalWalkSpeedScale;
	const float RawTargetSpeed = ComputeRoutineTargetSpeed(EffectiveRoutine, Dist, bFinal, YawError, ClearDist, BrakeDist);
	const float TargetSpeed = (!bFinal && ClearDist >= BrakeDist && YawError <= 65.f) ? EffectiveRoutine : RawTargetSpeed;
	const float AccelRate = TargetSpeed >= RoutineCurrentSpeed ? 6.0f : 6.0f;
	RoutineCurrentSpeed = FMath::FInterpConstantTo(RoutineCurrentSpeed, TargetSpeed, Dt, AccelRate);

	const float Step = FMath::Min(RoutineCurrentSpeed * Dt, Dist);
	const FVector Prev = UnityPos;
	FVector Dest = Prev + SteerDir * Step;
	Dest.Y = FMath::Lerp(Prev.Y, Target.Y, FMath::Clamp(Step / Dist, 0.f, 1.f));

	if (const UWorld* World = GetWorld())
	{
		FHitResult GroundHit;
		FCollisionQueryParams GroundParams(SCENE_QUERY_STAT(AshfallResidentGround), false, this);
		const FVector TopUe = FAshfallUnitySpace::PositionToUnreal(FVector(Dest.X, Prev.Y + .6, Dest.Z));
		const FVector BotUe = FAshfallUnitySpace::PositionToUnreal(FVector(Dest.X, Prev.Y - 1.2, Dest.Z));
		if (World->LineTraceSingleByChannel(GroundHit, TopUe, BotUe, ECC_WorldStatic, GroundParams)
			&& !GroundHit.bStartPenetrating && GroundHit.ImpactNormal.Z > .5 && !Cast<AAshfallPerson>(GroundHit.GetActor()))
		{
			const double HitY = GroundHit.ImpactPoint.Z / FAshfallUnitySpace::MetresToCm;
			const double ClampedHitY = FMath::Clamp(HitY, Prev.Y - .35, Prev.Y + .35);
			const double Blend = 1.0 - FMath::Exp(-18.0 * Dt);
			Dest.Y = FMath::Lerp(Prev.Y, ClampedHitY, Blend);
		}
	}

	UnityPos = Dest;
	const float MovedHoriz = float(Flat(Dest - Prev).Size());
	Travelled += float(FVector::Dist(Prev, Dest));
	Face(UnityPos + SteerDir, Dt);
	MotionSpeed = Dt > 0.f ? MovedHoriz / Dt : 0.f;
}

// ---- voice ------------------------------------------------------------------------------------------------------------

void AAshfallPerson::PlayBark(USoundBase* Sound, float EffectsLevel)
{
	if (!Sound || !BarkVoice) { return; }
	const float HalfHeight = GetCapsuleComponent() ? GetCapsuleComponent()->GetUnscaledCapsuleHalfHeight() : 88.f;
	BarkVoice->Stop();
	BarkVoice->SetRelativeLocation(FVector(0.f, 0.f, VoiceHeight * 100.f - HalfHeight));
	BarkVoice->AttenuationOverrides.FalloffDistance = FMath::Max(100.f, BarkMaxDistance * 100.f - 150.f);
	BarkVoice->SetSound(Sound);
	BarkVoice->SetVolumeMultiplier(BarkVoiceGain * FMath::Clamp(EffectsLevel, 0.f, 1.f));
	BarkVoice->Play();
}

void AAshfallPerson::StopBark()
{
	if (BarkVoice) { BarkVoice->Stop(); BarkVoice->SetSound(nullptr); }
	if (USkeletalMeshComponent* FaceComp = Wardrobe ? Wardrobe->GetFaceMeshComponent() : nullptr)
	{
		if (UAshfallMetaHumanFaceAnimInstance* FaceAnim = Cast<UAshfallMetaHumanFaceAnimInstance>(FaceComp->GetAnimInstance()))
		{
			FaceAnim->ResetSpeechAudioEnvelope();
		}
	}
}

bool AAshfallPerson::IsBarkPlaying() const
{
	return BarkVoice && BarkVoice->IsPlaying();
}

void AAshfallPerson::StopVoice()
{
	if (Voice) { Voice->Stop(); Voice->SetSound(nullptr); }
	if (USkeletalMeshComponent* FaceComp = Wardrobe ? Wardrobe->GetFaceMeshComponent() : nullptr)
	{
		if (UAshfallMetaHumanFaceAnimInstance* FaceAnim = Cast<UAshfallMetaHumanFaceAnimInstance>(FaceComp->GetAnimInstance()))
		{
			FaceAnim->ResetSpeechAudioEnvelope();
		}
	}
}

bool AAshfallPerson::IsVoicePlaying() const
{
	return Voice && Voice->IsPlaying();
}
