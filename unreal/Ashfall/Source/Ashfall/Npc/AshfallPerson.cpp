#include "Npc/AshfallPerson.h"

#include "Animation/AnimSequence.h"
#include "Ashfall.h"
#include "Camera/PlayerCameraManager.h"
#include "Components/AudioComponent.h"
#include "Components/CapsuleComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Core/AshfallUnitySpace.h"
#include "Dom/JsonObject.h"
#include "Engine/CollisionProfile.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/World.h"
#include "Game/AshfallSessionSubsystem.h"
#include "GameFramework/Pawn.h"
#include "Kismet/GameplayStatics.h"
#include "Npc/AshfallPeopleAnimInstance.h"
#include "Npc/AshfallPeopleSubsystem.h"
#include "Sound/SoundBase.h"
#include "Weather/AshfallWeatherModel.h"
#include "World/AshfallTimeSubsystem.h"

#include UE_INLINE_GENERATED_CPP_BY_NAME(AshfallPerson)

namespace
{
	/** Unity Mathf.Repeat */
	float Repeat(float T, float Length) { return Length > 0.f ? T - FMath::FloorToFloat(T / Length) * Length : 0.f; }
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
	FVector Flat(const FVector& V) { return FVector(V.X, 0.0, V.Z); }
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

TArray<TWeakObjectPtr<AAshfallPerson>>& AAshfallPerson::ActiveRoutines()
{
	static TArray<TWeakObjectPtr<AAshfallPerson>> List;
	return List;
}

AAshfallPerson::AAshfallPerson()
{
	PrimaryActorTick.bCanEverTick = true;

	Root = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	SetRootComponent(Root);

	Mesh = CreateDefaultSubobject<USkeletalMeshComponent>(TEXT("Mesh"));
	Mesh->SetupAttachment(Root);
	Mesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	// Contract: imported characters face Unreal +Y, so the mesh gets -90 yaw. The importer sets scale and offset.
	Mesh->SetRelativeRotation(FRotator(0.f, -90.f, 0.f));
	// Unity culls skinning and animation off screen (LOD groups, culling mode); the pose ticks only when rendered.
	Mesh->VisibilityBasedAnimTickOption = EVisibilityBasedAnimTickOption::OnlyTickPoseWhenRendered;

	Body = CreateDefaultSubobject<UCapsuleComponent>(TEXT("Body"));
	Body->SetupAttachment(Root);
	Body->InitCapsuleSize(30.f, 88.f);
	Body->SetRelativeLocation(FVector(0.f, 0.f, 88.f));
	Body->SetCollisionProfileName(UCollisionProfile::CustomCollisionProfileName);
	Body->SetCollisionEnabled(ECollisionEnabled::QueryAndPhysics);
	Body->SetCollisionObjectType(ECC_WorldStatic);
	Body->SetCollisionResponseToAllChannels(ECR_Ignore);
	Body->SetCollisionResponseToChannel(ECC_Pawn, ECR_Block);
	Body->SetCanEverAffectNavigation(false);
	Body->SetHiddenInGame(true);

	Voice = CreateDefaultSubobject<UAudioComponent>(TEXT("Voice"));
	Voice->SetupAttachment(Root);
	Voice->SetRelativeLocation(FVector(0.f, 0.f, HeadHeight));
	Voice->bAutoActivate = false;
	// Unity voice source: linear roll-off from 1.5 m to 14 m (dialogue; barks set their own max distance).
	Voice->bOverrideAttenuation = true;
	Voice->AttenuationOverrides.bAttenuate = true;
	Voice->AttenuationOverrides.bSpatialize = true;
	Voice->AttenuationOverrides.DistanceAlgorithm = EAttenuationDistanceModel::Linear;
	Voice->AttenuationOverrides.AttenuationShapeExtents = FVector(150.f, 0.f, 0.f);
	Voice->AttenuationOverrides.FalloffDistance = 1250.f;

	BarkVoice = CreateDefaultSubobject<UAudioComponent>(TEXT("BarkVoice"));
	BarkVoice->SetupAttachment(Root);
	BarkVoice->SetRelativeLocation(FVector(0.f, 0.f, 155.f));
	BarkVoice->bAutoActivate = false;
	// Unity NpcBarker: spatial blend .85, linear from 1.5 m to maxDistance (18 m).
	BarkVoice->bOverrideAttenuation = true;
	BarkVoice->AttenuationOverrides.bAttenuate = true;
	BarkVoice->AttenuationOverrides.bSpatialize = true;
	BarkVoice->AttenuationOverrides.DistanceAlgorithm = EAttenuationDistanceModel::Linear;
	BarkVoice->AttenuationOverrides.AttenuationShapeExtents = FVector(150.f, 0.f, 0.f);
	BarkVoice->AttenuationOverrides.FalloffDistance = 1650.f;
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
	return GetActorLocation() + FVector(0, 0, 160);
}

void AAshfallPerson::ApplyConfig(const FJsonObject& E)
{
	E.TryGetStringField(TEXT("kind"), Kind);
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
				if (Slot.IsNull() && (*Roles)->TryGetStringField(Key, Role) && !Role.IsEmpty())
				{
					Slot = TSoftObjectPtr<UAnimSequence>(FSoftObjectPath(FString::Printf(TEXT("/Game/Ashfall/Ported/Characters/%s/A_%s_%s.A_%s_%s"), *Id, *Id, *Role, *Id, *Role)));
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
	if (E.TryGetObjectField(TEXT("variants"), Obj)) { VariantsJson = *Obj; }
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
	Voice->SetRelativeLocation(FVector(0.f, 0.f, HeadHeight));
	UnityPos = FAshfallUnitySpace::PositionToUnity(GetActorLocation());
	UnityYaw = FAshfallUnitySpace::YawToUnity(float(GetActorRotation().Yaw));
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
	// Original model as placed (kept so a run-time switch can come back to it), then the chosen variant.
	Original.MeshAsset = Mesh->GetSkeletalMeshAsset();
	OriginalMeshRef = Original.MeshAsset;
	Original.Relative = Mesh->GetRelativeTransform();
	Original.CharacterId = CharacterId;
	Original.Idle = IdleAnimation; Original.Walk = WalkAnimation; Original.Run = RunAnimation; Original.Talk = TalkAnimation;
	Original.WalkStride = WalkStride; Original.RunStride = RunStride; Original.Arms = Arms;
	bOriginalSaved = true;
	if (!Variant.IsNone() && Variant != TEXT("original") && VariantsJson)
	{
		const TSharedPtr<FJsonObject>* V;
		if (VariantsJson->TryGetObjectField(Variant.ToString(), V) && ApplyVariantJson(**V)) { ActiveVariant = Variant; }
	}
	if (!Mesh->GetSkeletalMeshAsset())
	{
		// Nobody to see: no invisible wall and no prompt (AAshfallNpc) either.
		SetActorHiddenInGame(true);
		Body->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		SetActorTickEnabled(false);
		return;
	}
	if (Mode == EAshfallPersonMode::Routine)
	{
		Body->SetCapsuleSize(Radius * 100.f, FMath::Max(Radius * 100.f, Height * 50.f));
		Body->SetRelativeLocation(FVector(0.f, 0.f, Height * 50.f));
	}
	SetupAnimation();
	if (Mode == EAshfallPersonMode::Static)
	{
		// A few people stand below the ground in the Unity scene (Rell and Ossa at the West Gate checkpoint: the ground
		// collider is 23.7 / 10.9 cm above their transforms). Lift a standing person onto ground found up to 35 cm
		// above its root; walkers and residents keep their authored route heights.
		FCollisionQueryParams SnapParams(SCENE_QUERY_STAT(AshfallPersonSnap), false, this);
		FHitResult Hit;
		const FVector Feet0 = GetActorLocation();
		if (GetWorld()->LineTraceSingleByChannel(Hit, Feet0 + FVector(0, 0, 60), Feet0 - FVector(0, 0, 40), ECC_Visibility, SnapParams) && !Hit.bStartPenetrating)
		{
			const double Up = Hit.ImpactPoint.Z - Feet0.Z;
			if (Up > 1.0 && Up <= 35.0)
			{
				SetActorLocation(FVector(Feet0.X, Feet0.Y, Hit.ImpactPoint.Z));
				UnityPos = FAshfallUnitySpace::PositionToUnity(GetActorLocation());
				GroundSnapCm = float(Up);
			}
		}
	}
	UpdateGround();
	if (bBeyondCityEdge && !bHasGround)
	{
		// Outside the exported city there is no ground yet (the Berms are not ported): keep them out of sight.
		SetActorHiddenInGame(true);
		Body->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		SetActorTickEnabled(false);
		return;
	}

	if (Mode == EAshfallPersonMode::Walker)
	{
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
}

void AAshfallPerson::EndPlay(const EEndPlayReason::Type Reason)
{
	ActiveRoutines().Remove(this);
	if (UAshfallPeopleSubsystem* People = UAshfallPeopleSubsystem::Get(this)) { People->Unregister(this); }
	Super::EndPlay(Reason);
}

bool AAshfallPerson::ApplyVariantJson(const FJsonObject& V)
{
	FString Character;
	if (!V.TryGetStringField(TEXT("character"), Character) || Character.IsEmpty()) { return false; }
	const FString MeshPath = FString::Printf(TEXT("/Game/Ashfall/Ported/Characters/%s/SK_%s.SK_%s"), *Character, *Character, *Character);
	USkeletalMesh* Sk = LoadObject<USkeletalMesh>(nullptr, *MeshPath, nullptr, LOAD_NoWarn | LOAD_Quiet);
	if (!Sk)
	{
		UE_LOG(LogAshfall, Warning, TEXT("%s: variant model %s not imported; keeping the original."), *PersonId, *MeshPath);
		return false;
	}
	CharacterId = FName(*Character);
	auto Clip = [&Character](const FString& Role)
	{
		return TSoftObjectPtr<UAnimSequence>(FSoftObjectPath(FString::Printf(TEXT("/Game/Ashfall/Ported/Characters/%s/A_%s_%s.A_%s_%s"), *Character, *Character, *Role, *Character, *Role)));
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
	Mesh->SetSkeletalMeshAsset(Sk);
	// Contract: glTF characters face Unreal +Y after import, so -90 yaw turns them onto the actor's +X.
	Mesh->SetRelativeTransform(FTransform(FRotator(0.f, -90.f, 0.f), FVector(0.f, 0.f, Lift), FVector(Scale)));
	BaseMeshRotation = Mesh->GetRelativeRotation().Quaternion();
	return true;
}

void AAshfallPerson::RestoreOriginal()
{
	if (!bOriginalSaved) { return; }
	CharacterId = Original.CharacterId;
	IdleAnimation = Original.Idle; WalkAnimation = Original.Walk; RunAnimation = Original.Run; TalkAnimation = Original.Talk;
	WalkStride = Original.WalkStride; RunStride = Original.RunStride; Arms = Original.Arms;
	Mesh->SetSkeletalMeshAsset(Original.MeshAsset);
	Mesh->SetRelativeTransform(Original.Relative);
	BaseMeshRotation = Original.Relative.GetRotation();
}

bool AAshfallPerson::SetVariant(FName NewVariant)
{
	if (NewVariant == ActiveVariant) { return true; }
	bool bOk = false;
	if (NewVariant == TEXT("original")) { RestoreOriginal(); bOk = Original.MeshAsset != nullptr; }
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

void AAshfallPerson::SetupAnimation()
{
	auto Load = [](const TSoftObjectPtr<UAnimSequence>& P) -> UAnimSequence* { return P.IsNull() ? nullptr : P.LoadSynchronous(); };
	UAnimSequence* Idle = Load(IdleAnimation);
	UAnimSequence* Walk = Load(WalkAnimation);
	UAnimSequence* Run = Load(RunAnimation);
	UAnimSequence* Talk = Load(TalkAnimation);
	if (!Idle)
	{
		UE_LOG(LogAshfall, Warning, TEXT("%s (%s): no idle animation (%s)."), *GetName(), *PersonId, *IdleAnimation.ToString());
		return;
	}
	Mesh->SetAnimationMode(EAnimationMode::AnimationBlueprint);
	Mesh->SetAnimInstanceClass(UAshfallPeopleAnimInstance::StaticClass());
	UAshfallPeopleAnimInstance* Anim = GetAnimInstance();
	if (!Anim) { return; }
	// Unity ActorAnimation.Initialize: stable per-placement idle phase and rate jitter.
	const FVector P = UnityPos;
	const float H = FMath::Abs(FMath::Sin(float(P.X) * 12.9898f + float(P.Z) * 78.233f + float(P.Y) * 37.719f) * 43758.5453f);
	Anim->IdlePhase = bRandomIdlePhase ? Repeat(H, 1.f) : IdlePhaseFixed;
	Anim->IdleRate = 1.f + (Repeat(H * 7.31f, 1.f) * 2.f - 1.f) * IdleJitter;
	Anim->WalkStrideSpeed = WalkStride;
	Anim->RunStrideSpeed = RunStride;
	Anim->BlendSeconds = BlendSeconds;
	Anim->Arms = Arms;
	Anim->SetClips(Idle, Walk, Run, Talk);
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
	FVector Feet = GetActorLocation();
	if (Mesh && Mesh->GetSkeletalMeshAsset())
	{
		double Lowest = TNumericLimits<double>::Max();
		for (const TCHAR* Bone : { TEXT("LeftToeBase"), TEXT("RightToeBase"), TEXT("LeftFoot"), TEXT("RightFoot") })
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
	const FVector Location = FAshfallUnitySpace::PositionToUnreal(UnityPos);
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
		if (UAshfallPeopleAnimInstance* Anim = GetAnimInstance()) { Anim->SetMotion(MotionSpeed, false, bTalkingMotion || bBarking || IsInConversation()); }
		return;
	}
	bTalkingMotion = false;
	GroundTimer -= Dt;
	if (GroundTimer <= 0.f) { GroundTimer = 1.f + FMath::FRand() * .2f; UpdateGround(); }
	const bool bHeld = IsInConversation();
	if (Mode == EAshfallPersonMode::Walker)
	{
		if (bHeld) { MotionSpeed = 0.f; }
		else { UpdateWalker(Dt); ApplyTransform(); }
	}
	else if (Mode == EAshfallPersonMode::Routine && bRoutineReady)
	{
		const UAshfallSessionSubsystem* Session = UAshfallSessionSubsystem::Get(this);
		if (!bHeld && !(Session && Session->IsModalOpen())) { UpdateRoutine(Dt); ApplyTransform(); }
		else { MotionSpeed = 0.f; }
	}
	else
	{
		MotionSpeed = 0.f;
	}

	if (UAshfallPeopleAnimInstance* Anim = GetAnimInstance())
	{
		const bool bTalk = bTalkingMotion || bBarking || bHeld;
		Anim->SetMotion(MotionSpeed, false, bTalk);
		const APlayerCameraManager* Cam = UGameplayStatics::GetPlayerCameraManager(this, 0);
		const float CamDist = Cam ? float(FVector::Dist(Cam->GetCameraLocation(), GetActorLocation())) / 100.f : 0.f;
		Anim->bArmsActive = CamDist <= Arms.ActiveDistance;
		UpdateLookAt(Dt);
		if (!bLookAt || (Cam && CamDist > LookActiveDistance)) { Anim->Gaze.Weight = 0.f; }
		else { Anim->Gaze.Yaw = GazeYaw; Anim->Gaze.Pitch = GazePitch; Anim->Gaze.Weight = GazeWeight; Anim->Gaze.NeckShare = NeckShare; }
	}
}

// ---- look-at (Unity ActorLookAt.LateUpdate) ------------------------------------------------------------------------

void AAshfallPerson::UpdateLookAt(float Dt)
{
	if (!bLookAt) { return; }
	const UWorld* World = GetWorld();
	const float Now = World ? World->GetTimeSeconds() : 0.f;
	const bool bTalking = bTalkingMotion || bBarking || IsInConversation();
	float WantYaw = 0.f, WantPitch = 0.f, WantWeight = RestWeight;
	bool bFocused = false;
	const AActor* Target = Partner.IsValid() ? static_cast<const AActor*>(Partner.Get()) : static_cast<const AActor*>(UGameplayStatics::GetPlayerPawn(this, 0));
	if (Target)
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

void AAshfallPerson::UpdateWalker(float Dt)
{
	if (Total <= 0.f) { return; }
	// Living Ward pacing (AmbientWalker.AmbientPacing): night slows walkers and lengthens stops; dust fronts quicken pace and shorten stops.
	float SpeedScale = 1.f, StopScale = 1.f;
	if (bReactToTime)
	{
		if (const UAshfallTimeSubsystem* Time = GetWorld()->GetSubsystem<UAshfallTimeSubsystem>())
		{
			if (Time->HasValidProfile() && Time->GetProfile().Evaluate(Time->GetHour()).SunVisibility < .15f) { SpeedScale = .82f; StopScale = 1.35f; }
		}
		if (FAshfallWeatherConditions::Visibility() < .75f || FAshfallWeatherConditions::WindStrength() > .55f)
		{
			SpeedScale *= 1.18f;
			StopScale *= .65f;
		}
	}
	if (Stops.Num() == 0)
	{
		const float V = WalkerSpeed * SpeedScale;
		Distance = FMath::Fmod(Distance + V * Dt, Total);
		WalkerPlace(Dt, false);
		MotionSpeed = V; Travelled += V * Dt;
		return;
	}
	if (bAtWork && CurrentStop)
	{
		StopSecondsLeft -= Dt;
		UnityPos = WalkerPoint(Distance);
		UnityYaw = UnityYaw + FMath::FindDeltaAngleDegrees(UnityYaw, CurrentStop->FacingYaw) * (1.f - FMath::Exp(-TurnSharpness * .5f * Dt));
		MotionSpeed = 0.f;
		bTalkingMotion = CurrentStop->bTalkClip;
		if (StopSecondsLeft > 0.f) { return; }
		bAtWork = false; CurrentStop = nullptr;
		Activity = TEXT("Walking");
	}
	// ease into and out of stops: the walk clip's playback follows the speed, so the planted foot stays put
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
	const float V = WalkerSpeed * SpeedScale * FMath::Lerp(SlowFactor, 1.f, Ease * Ease * (3.f - 2.f * Ease));
	const float Step = V * Dt;
	if (NextStop && Ahead <= Step)
	{
		Distance = Cumulative[NextStop->Waypoint];
		bAtWork = true; CurrentStop = NextStop; StopSecondsLeft = NextStop->Seconds * StopScale; LastWaypoint = NextStop->Waypoint;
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
	UnityYaw += FMath::Clamp(Delta, -150.f * Dt, 150.f * Dt);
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
	if (AAshfallPerson* P = Partner.Get()) { if (P->Partner.Get() == this) { P->Partner = nullptr; P->Activity = TEXT("Watching the street"); } }
	Partner = nullptr;
	CurrentNode = Network->Nearest(UnityPos);
	TArray<int32> Candidates;
	const bool bVisit = !bChild && !bStayInHomeZone && CompletedActivities % 4 == 0;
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
	for (int32 Attempt = 0; Attempt < 24 && Candidates.Num() > 0; ++Attempt)
	{
		const int32 Index = Random.RandHelper(Candidates.Num());
		const int32 Candidate = Candidates[Index];
		Candidates.RemoveAt(Index);
		if (!PlanTo(Candidate)) { continue; }
		PreviousGoal = LastGoal; LastGoal = Goal; Goal = Candidate;
		Activity = TEXT("Walking to ") + Network->Points[Goal].Label;
		StuckSeconds = 0.f;
		return;
	}
	Activity = TEXT("Watching the street");
	Remaining = Range(8.f, 18.f);
	ActivityElapsed = 0.f;
}

void AAshfallPerson::Arrive()
{
	++CompletedJourneys;
	CurrentNode = Goal; Path.Reset(); Next = 0; ActivityElapsed = 0.f; bPlaying = false;
	Remaining = Range(PauseSeconds.X, PauseSeconds.Y);
	MotionSpeed = 0.f;
	UAnimSequence* Talk = TalkAnimation.Get();
	if (bChild && LastActivity != TEXT("Playing") && Talk && Random.RandHelper(3) == 0)
	{
		const UAshfallPeopleAnimInstance* Anim = GetAnimInstance();
		Activity = TEXT("Playing"); bPlaying = true;
		PlaySeconds = Talk->GetPlayLength() / FMath::Max(.01f, Anim ? Anim->IdleRate : 1.f);
		Remaining = FMath::Max(Remaining, PlaySeconds + Range(4.f, 10.f));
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
	}
	LastActivity = Activity;
}

void AAshfallPerson::UpdateRoutine(float Dt)
{
	if (Dt <= 0.f || !Network) { return; }
	ReplanAfter -= Dt;
	if (Next < Path.Num()) { RoutineWalk(Dt); return; }
	MotionSpeed = 0.f;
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
		bTalkingMotion = !bChild && TalkAnimation.Get() != nullptr;
	}
	else
	{
		bTalkingMotion = bPlaying;
	}
	if (Remaining <= 0.f) { ++CompletedActivities; ChooseDestination(); }
}

void AAshfallPerson::RoutineWalk(float Dt)
{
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
	const float Step = FMath::Min(RoutineSpeed * Dt, Dist);
	bool bBlocked = false;
	AAshfallPerson* Peer = nullptr;
	// Braking gives the player and walls space (Unity capsule cast; vehicles are not ported). Floors (normal.y > .65) pass.
	if (UWorld* World = GetWorld())
	{
		const float Len = FMath::Min(Dist, FMath::Max(.35f, Step + .1f));
		const FVector Centre = FAshfallUnitySpace::PositionToUnreal(UnityPos + FVector(0, Height * .5f + .04f, 0));
		const FVector End = Centre + FAshfallUnitySpace::DirectionToUnreal(Forward) * (Len * 100.f);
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
			bBlocked = true; break;
		}
	}
	// Personal space against the other residents' current positions.
	if (!bBlocked)
	{
		for (const TWeakObjectPtr<AAshfallPerson>& W : ActiveRoutines())
		{
			AAshfallPerson* O = W.Get();
			if (!O || O == this || FMath::Abs(O->UnityPos.Y - UnityPos.Y) > FMath::Min(Height, O->Height)) { continue; }
			const FVector Sep = Flat(O->UnityPos - UnityPos);
			const float Along = float(FVector::DotProduct(Forward, Sep));
			if (Along < 0.f) { continue; }
			const float Space = Radius + O->Radius + .08f;
			if ((Sep - Forward * FMath::Clamp(Along, 0.f, Step + .15f)).SizeSquared() < Space * Space) { bBlocked = true; Peer = O; break; }
		}
	}
	if (bBlocked)
	{
		YieldSeconds += Dt; StuckSeconds += Dt; MotionSpeed = 0.f;
		// The lower identity keeps its course while the higher waits; two replans would otherwise circle forever.
		if (Peer && Peer->Next < Peer->Path.Num() && StuckSeconds < 2.5f && Identity > Peer->Identity) { return; }
		if (StuckSeconds > 3.f)
		{
			Path.Reset(); Next = 0; Remaining = Range(.5f, 1.5f); Activity = TEXT("Taking another route"); StuckSeconds = 0.f;
		}
		return;
	}
	StuckSeconds = 0.f;
	const FVector Prev = UnityPos;
	FVector Dest = Prev + Forward * Step;
	Dest.Y = FMath::Lerp(Prev.Y, Target.Y, FMath::Clamp(Step / Dist, 0.f, 1.f));
	UnityPos = Dest;
	Travelled += float(FVector::Dist(Prev, Dest));
	Face(Target, Dt);
	MotionSpeed = Dt > 0.f ? Step / Dt : 0.f;
}

// ---- voice ------------------------------------------------------------------------------------------------------------

void AAshfallPerson::PlayBark(USoundBase* Sound, float EffectsLevel)
{
	if (!Sound || !BarkVoice) { return; }
	BarkVoice->Stop();
	BarkVoice->SetRelativeLocation(FVector(0.f, 0.f, VoiceHeight * 100.f));
	BarkVoice->AttenuationOverrides.FalloffDistance = FMath::Max(100.f, BarkMaxDistance * 100.f - 150.f);
	BarkVoice->SetSound(Sound);
	BarkVoice->SetVolumeMultiplier(BarkVoiceGain * FMath::Clamp(EffectsLevel, 0.f, 1.f));
	BarkVoice->Play();
}

void AAshfallPerson::StopBark()
{
	if (BarkVoice) { BarkVoice->Stop(); BarkVoice->SetSound(nullptr); }
}

bool AAshfallPerson::IsBarkPlaying() const
{
	return BarkVoice && BarkVoice->IsPlaying();
}

void AAshfallPerson::StopVoice()
{
	if (Voice) { Voice->Stop(); Voice->SetSound(nullptr); }
}

bool AAshfallPerson::IsVoicePlaying() const
{
	return Voice && Voice->IsPlaying();
}
