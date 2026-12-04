#include "Combat/AshfallDroid.h"

#include "Combat/AshfallCombatData.h"
#include "Combat/AshfallCombatFx.h"
#include "Combat/AshfallCombatRuntimeRules.h"
#include "Combat/AshfallDroidAnimInstance.h"
#include "Combat/AshfallDroidBolt.h"
#include "Combat/AshfallDroidEncounter.h"
#include "Combat/AshfallHealthComponent.h"
#include "Combat/AshfallPlayerCombat.h"
#include "Core/AshfallUnitySpace.h"
#include "Game/AshfallSessionSubsystem.h"
#include "Loot/AshfallLootDrops.h"
#include "UI/AshfallSettings.h"
#include "Weather/AshfallWeatherModel.h"
#include "Animation/AnimSequence.h"
#include "Components/CapsuleComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/World.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Sound/SoundBase.h"
#include UE_INLINE_GENERATED_CPP_BY_NAME(AshfallDroid)

float AAshfallDroid::PackLungeAt = -99.f;

namespace AshfallDroidLocal
{
	using FD = FAshfallCombatData;
	FVector Flat(const FVector& V) { return FVector(V.X, 0, V.Z); }
	float FlatDist(const FVector& A, const FVector& B) { return float(Flat(A - B).Size()); }

	TArray<TWeakObjectPtr<AAshfallDroid>>& Registry()
	{
		static TArray<TWeakObjectPtr<AAshfallDroid>> List;
		return List;
	}

	FCollisionObjectQueryParams StaticWorld() { return FCollisionObjectQueryParams(ECC_WorldStatic); }

	/** Unity Quaternion.Slerp towards a heading, expressed on the yaw: shortest way round. */
	float TurnTowards(float From, float To, float K)
	{
		return From + FMath::FindDeltaAngleDegrees(From, To) * FMath::Clamp(K, 0.f, 1.f);
	}

	float Random01() { return FMath::FRand(); }
	FVector2D InsideUnitCircle()
	{
		const float A = FMath::FRandRange(0.f, 2.f * PI);
		const float R = FMath::Sqrt(FMath::FRand());
		return FVector2D(FMath::Cos(A) * R, FMath::Sin(A) * R);
	}

	FName BoneOf(const TSharedPtr<FJsonObject>& Socket)
	{
		const FString B = FD::Str(Socket, TEXT("bone"));
		return B.IsEmpty() ? NAME_None : FName(*B);
	}
}

AAshfallDroid::AAshfallDroid()
{
	PrimaryActorTick.bCanEverTick = true;
	Root = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	RootComponent = Root;
	Root->SetMobility(EComponentMobility::Movable);
	Body = CreateDefaultSubobject<UCapsuleComponent>(TEXT("Body"));
	Body->SetupAttachment(Root);
	Body->InitCapsuleSize(40.f, 90.f);
	Body->SetCollisionEnabled(ECollisionEnabled::QueryAndPhysics);
	Body->SetCollisionObjectType(ECC_Pawn);
	Body->SetCollisionResponseToAllChannels(ECR_Block);
	Body->SetCollisionResponseToChannel(ECC_Camera, ECR_Ignore);
	Body->SetGenerateOverlapEvents(false);
	Body->SetCanEverAffectNavigation(false);
	Mesh = CreateDefaultSubobject<USkeletalMeshComponent>(TEXT("Mesh"));
	Mesh->SetupAttachment(Root);
	Mesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Mesh->SetGenerateOverlapEvents(false);
	Mesh->VisibilityBasedAnimTickOption = EVisibilityBasedAnimTickOption::OnlyTickPoseWhenRendered;
	HealthComp = CreateDefaultSubobject<UAshfallHealthComponent>(TEXT("Health"));
	Laser = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("AimLaser"));
	Laser->SetupAttachment(Root);
	Laser->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Laser->SetCastShadow(false);
	Laser->SetUsingAbsoluteLocation(true);
	Laser->SetUsingAbsoluteRotation(true);
	Laser->SetUsingAbsoluteScale(true);
	Laser->SetVisibility(false);
	Tags.Add(TEXT("ashfall.combat.droid"));
}

bool AAshfallDroid::Configure(const FString& InDroidId)
{
	using namespace AshfallDroidLocal;
	const FAshfallCombatData& Data = FAshfallCombatData::Get();
	DroidId = InDroidId;
	Record = Data.DroidRecord(DroidId);
	const TSharedPtr<FJsonObject> Visual = Data.Visual(DroidId);
	if (!Record.IsValid() || !Visual.IsValid()) return false;

	const TSharedPtr<FJsonObject> F = FD::Obj(Record, TEXT("feralDroid"));
	Kind = EAshfallDroidKind(FMath::Clamp(FD::Int(F, TEXT("kind"), 0), 0, 2));
	DisplayName = FD::Str(F, TEXT("displayName"), DisplayName);
	WanderSpeed = FD::Num(F, TEXT("wanderSpeed"), WanderSpeed); ChaseSpeed = FD::Num(F, TEXT("chaseSpeed"), ChaseSpeed); TurnSpeed = FD::Num(F, TEXT("turnSpeed"), TurnSpeed);
	AggroRadius = FD::Num(F, TEXT("aggroRadius"), AggroRadius); LeashRadius = FD::Num(F, TEXT("leashRadius"), LeashRadius);
	AttackRange = FD::Num(F, TEXT("attackRange"), AttackRange); WanderRadius = FD::Num(F, TEXT("wanderRadius"), WanderRadius);
	AlertSeconds = FD::Num(F, TEXT("alertSeconds"), AlertSeconds); WindupSeconds = FD::Num(F, TEXT("windupSeconds"), WindupSeconds);
	RecoverSeconds = FD::Num(F, TEXT("recoverSeconds"), RecoverSeconds); StaggerSeconds = FD::Num(F, TEXT("staggerSeconds"), StaggerSeconds);
	StaggerImmunity = FD::Num(F, TEXT("staggerImmunity"), StaggerImmunity); StrikeDamage = FD::Num(F, TEXT("strikeDamage"), StrikeDamage);
	RepairPerSecond = FD::Num(F, TEXT("repairPerSecond"), RepairPerSecond); HoverHeight = FD::Num(F, TEXT("hoverHeight"), HoverHeight);
	CorpseSeconds = FD::Num(F, TEXT("corpseSeconds"), CorpseSeconds); bOrganic = FD::Bool(F, TEXT("organic"), false);
	StaggerThreshold = FD::Num(F, TEXT("staggerThreshold"), 0.f); SlamEvery = FD::Int(F, TEXT("slamEvery"), 0);
	SlamWindupSeconds = FD::Num(F, TEXT("slamWindupSeconds"), SlamWindupSeconds); SlamRecoverSeconds = FD::Num(F, TEXT("slamRecoverSeconds"), SlamRecoverSeconds);
	SlamDamage = FD::Num(F, TEXT("slamDamage"), SlamDamage); SlamRadius = FD::Num(F, TEXT("slamRadius"), SlamRadius);
	IdleThrottleDistance = FD::Num(F, TEXT("idleThrottleDistance"), IdleThrottleDistance); FarTickSeconds = FMath::Max(.05f, FD::Num(F, TEXT("farTickSeconds"), FarTickSeconds));
	Flank = FD::Num(F, TEXT("flank"), Flank); Separation = FD::Num(F, TEXT("separation"), Separation);
	Armour = FD::Num(F, TEXT("armour"), 0.f); ArmourMinFraction = FD::Num(F, TEXT("armourMinFraction"), ArmourMinFraction);
	CriticalStaggerImmunity = FD::Num(F, TEXT("criticalStaggerImmunity"), CriticalStaggerImmunity); CriticalPoiseScale = FD::Num(F, TEXT("criticalPoiseScale"), CriticalPoiseScale);
	bLunge = FD::Bool(F, TEXT("lunge"), false);
	LungeMinRange = FD::Num(F, TEXT("lungeMinRange"), LungeMinRange); LungeMaxRange = FD::Num(F, TEXT("lungeMaxRange"), LungeMaxRange);
	LungeTellSeconds = FD::Num(F, TEXT("lungeTellSeconds"), LungeTellSeconds); LungeCommitFraction = FD::Num(F, TEXT("lungeCommitFraction"), LungeCommitFraction);
	LungeLead = FD::Num(F, TEXT("lungeLead"), LungeLead); LungeDashSpeed = FD::Num(F, TEXT("lungeDashSpeed"), LungeDashSpeed);
	LungeDashMax = FD::Num(F, TEXT("lungeDashMax"), LungeDashMax); LungeOvershoot = FD::Num(F, TEXT("lungeOvershoot"), LungeOvershoot);
	LungeDamage = FD::Num(F, TEXT("lungeDamage"), LungeDamage); LungeHitRadius = FD::Num(F, TEXT("lungeHitRadius"), LungeHitRadius);
	LungeHitAngle = FD::Num(F, TEXT("lungeHitAngle"), LungeHitAngle); LungeRecoverSeconds = FD::Num(F, TEXT("lungeRecoverSeconds"), LungeRecoverSeconds);
	LungeCooldown = FD::Num(F, TEXT("lungeCooldown"), LungeCooldown); LungePackSpacing = FD::Num(F, TEXT("lungePackSpacing"), LungePackSpacing);
	LungeCrouch = FD::Num(F, TEXT("lungeCrouch"), LungeCrouch); LungeLean = FD::Num(F, TEXT("lungeLean"), LungeLean);
	WeatherSightFloor = FD::Num(F, TEXT("weatherSightFloor"), WeatherSightFloor); WheelRadius = FMath::Max(.01f, FD::Num(F, TEXT("wheelRadius"), WheelRadius));
	LeanPerTurnRate = FD::Num(F, TEXT("leanPerTurnRate"), LeanPerTurnRate); PitchPerAccel = FD::Num(F, TEXT("pitchPerAccel"), PitchPerAccel); MaxLean = FD::Num(F, TEXT("maxLean"), MaxLean);
	AttackMode = EAshfallDroidAttack(FMath::Clamp(FD::Int(F, TEXT("attackMode"), 0), 0, 1));
	const TSharedPtr<FJsonObject> BoltRef = FD::Obj(F, TEXT("boltPrefab"));
	BoltId = BoltRef.IsValid() ? FPaths::GetBaseFilename(FD::Str(BoltRef, TEXT("asset"))) : FString();
	FireRange = FD::Num(F, TEXT("fireRange"), FireRange); PreferredRange = FD::Num(F, TEXT("preferredRange"), PreferredRange); RetreatRange = FD::Num(F, TEXT("retreatRange"), RetreatRange);
	BurstCount = FMath::Max(1, FD::Int(F, TEXT("burstCount"), BurstCount)); BurstInterval = FD::Num(F, TEXT("burstInterval"), BurstInterval);
	BoltSpeed = FD::Num(F, TEXT("boltSpeed"), BoltSpeed); BoltDamage = FD::Num(F, TEXT("boltDamage"), BoltDamage); AimSpread = FD::Num(F, TEXT("aimSpread"), AimSpread);
	LeadFactor = FD::Num(F, TEXT("leadFactor"), LeadFactor); StrafeSpeed = FD::Num(F, TEXT("strafeSpeed"), StrafeSpeed);
	VolleyPause = FD::Vec2(F, TEXT("volleyPause"), VolleyPause); FireVolume = FD::Num(F, TEXT("fireVolume"), FireVolume); bFireClipPerShot = FD::Bool(F, TEXT("fireClipPerShot"), false);
	WalkStrideSpeed = FMath::Max(.01f, FD::Num(F, TEXT("walkStrideSpeed"), WalkStrideSpeed)); RunStrideSpeed = FMath::Max(.01f, FD::Num(F, TEXT("runStrideSpeed"), RunStrideSpeed));
	AttackImpact = FD::Num(F, TEXT("attackImpact"), AttackImpact);
	GlowCalm = FD::Colour(F, TEXT("glowCalm"), GlowCalm); GlowHostile = FD::Colour(F, TEXT("glowHostile"), GlowHostile); GlowWindup = FD::Colour(F, TEXT("glowWindup"), GlowWindup);
	HitFlash = FD::Num(F, TEXT("hitFlash"), HitFlash); WindupVolume = FD::Num(F, TEXT("windupVolume"), WindupVolume); FootstepVolume = FD::Num(F, TEXT("footstepVolume"), FootstepVolume);
	RotorSpeed = FD::Num(F, TEXT("rotorSpeed"), RotorSpeed); RotorWindupSpeed = FD::Num(F, TEXT("rotorWindupSpeed"), RotorWindupSpeed);

	// Health, threat, weak point, loot
	const TSharedPtr<FJsonObject> H = FD::Obj(Record, TEXT("health"));
	HealthComp->Health = FAshfallHealth(FD::Num(H, TEXT("max"), 100.f));
	HealthComp->Health.RegenPerSecond = FD::Num(H, TEXT("regenPerSecond"), 0.f);
	HealthComp->Health.RegenDelay = FD::Num(H, TEXT("regenDelay"), 5.f);
	HealthComp->bAimTarget = FD::Bool(H, TEXT("aimTarget"), true);
	HealthComp->AimOffsetUnity = FD::Vec3(H, TEXT("aimOffset"), FVector(0, 1, 0));
	const TSharedPtr<FJsonObject> T = FD::Obj(Record, TEXT("droidThreat"));
	ThreatLevel = FD::Int(T, TEXT("level"), FAshfallDroidThreat::DefaultLevel);
	ThreatExperience = FD::Int(T, TEXT("experience"), FAshfallDroidThreat::DefaultExperience);
	ThreatArmour = FD::Num(T, TEXT("armour"), 0.f);
	const TSharedPtr<FJsonObject> W = FD::Obj(Record, TEXT("droidWeakPoint"));
	WeakOffset = FD::Vec3(W, TEXT("offset")); WeakRadius = FD::Num(W, TEXT("radius"), FAshfallDroidWeakPointRules::RadiusFor(Kind));
	WeakMultiplier = FD::Num(W, TEXT("damageMultiplier"), FAshfallDroidWeakPointRules::MultiplierFor(ThreatLevel));
	WeakDepth = FD::Num(W, TEXT("depthTolerance"), .42f); WeakLabel = FD::Str(W, TEXT("label"), TEXT("optic"));
	LootTableId = FD::Str(FD::Obj(Record, TEXT("lootSource")), TEXT("lootTableId"));

	// Visual: mesh, sockets, clips, glow slots
	const FVector RS = FD::Vec3(Visual, TEXT("rootScale"), FD::Vec3(Record, TEXT("rootScale"), FVector::OneVector));
	RootScale = FMath::Max(.01f, float(FMath::Abs(RS.X)));
	HealthComp->AimScale = RootScale;
	HeightM = FD::Num(Visual, TEXT("heightM"), 1.8f);
	const TSharedPtr<FJsonObject> MT = FD::Obj(Visual, TEXT("meshTransform"));
	MeshOffsetUnity = FD::Vec3(MT, TEXT("position"));
	MeshScale = float(FD::Vec3(MT, TEXT("scale"), FVector::OneVector).X);
	const TSharedPtr<FJsonObject> Sockets = FD::Obj(Visual, TEXT("sockets"));
	const TArray<TSharedPtr<FJsonValue>>* Rotors = nullptr;
	if (Sockets.IsValid() && Sockets->TryGetArrayField(TEXT("rotors"), Rotors))
	{
		for (const TSharedPtr<FJsonValue>& R : *Rotors) { const FName B = BoneOf(R->AsObject()); if (!B.IsNone()) RotorBones.Add(B); }
	}
	RotorAngles.SetNumZeroed(RotorBones.Num());
	WheelBone = BoneOf(FD::Obj(Sockets, TEXT("wheel")));
	MuzzleBone = BoneOf(FD::Obj(Sockets, TEXT("muzzle")));
	WeakAnchorBone = BoneOf(FD::Obj(FD::Obj(Sockets, TEXT("weakPoint")), TEXT("anchor")));

	const TSharedPtr<FJsonObject> UeVis = FD::Obj(Visual, TEXT("unreal"));
	const FString MeshPath = FD::Str(UeVis, TEXT("skeletalMesh"));
	USkeletalMesh* SkMesh = FAshfallCombatAssets::Skeletal(MeshPath);
	if (SkMesh)
	{
		Mesh->SetSkeletalMesh(SkMesh);
		Mesh->SetAnimInstanceClass(UAshfallDroidAnimInstance::StaticClass());
	}
	MeshBase = FTransform(FRotator(0.0, -90.0, 0.0), FAshfallUnitySpace::PositionToUnreal(MeshOffsetUnity * RootScale), FVector(MeshScale * RootScale));
	Mesh->SetRelativeTransform(MeshBase);
	Clips.SetNum(int32(EClip::Count));
	const TSharedPtr<FJsonObject> Anims = FD::Obj(UeVis, TEXT("animations"));
	const TCHAR* Roles[] = { TEXT("idle"), TEXT("walk"), TEXT("run"), TEXT("attack"), TEXT("hit"), TEXT("death"), TEXT("aim"), TEXT("strafeLeft"), TEXT("strafeRight") };
	for (int32 I = 0; I < int32(EClip::Count); ++I)
	{
		const FString P = FD::Str(Anims, Roles[I]);
		Clips[I] = P.IsEmpty() ? nullptr : LoadObject<UAnimSequence>(nullptr, *(P + TEXT(".") + FPaths::GetBaseFilename(P)), nullptr, LOAD_NoWarn | LOAD_Quiet);
	}
	const TArray<FString> GlowSlots = FD::Strings(Visual, TEXT("glowMaterialSlots"));
	if (SkMesh)
	{
		const TArray<FName> SlotNames = Mesh->GetMaterialSlotNames();
		for (int32 I = 0; I < SlotNames.Num(); ++I)
		{
			if (GlowSlots.Contains(SlotNames[I].ToString()))
			{
				if (UMaterialInstanceDynamic* Mid = Mesh->CreateDynamicMaterialInstance(I)) GlowMids.Add(Mid);
			}
		}
	}

	// Capsule from the model bounds (Unity: the prefab's collider; the droids keep blocking the player).
	const TSharedPtr<FJsonObject> Bounds = FD::Obj(Visual, TEXT("boundsUnscaled"));
	const FVector BMin = FD::Vec3(Bounds, TEXT("min"), FVector(-.4, 0, -.4)) * MeshScale * RootScale;
	const FVector BMax = FD::Vec3(Bounds, TEXT("max"), FVector(.4, 1.8, .4)) * MeshScale * RootScale;
	const FVector Centre = (BMin + BMax) * .5 + MeshOffsetUnity * RootScale;
	const float Radius = FMath::Clamp(float(FMath::Min(BMax.X - BMin.X, BMax.Z - BMin.Z)) * .5f, .2f, .8f);
	const float Half = FMath::Max(Radius, float(BMax.Y - BMin.Y) * .5f);
	Body->SetCapsuleSize(Radius * 100.f, Half * 100.f);
	Body->SetRelativeLocation(FAshfallUnitySpace::PositionToUnreal(FVector(0, Centre.Y, 0)));

	// Sounds (audio.json): shared clips and per-droid variants
	const TSharedPtr<FJsonObject> A = Data.DroidAudio(DroidId);
	auto One = [&A](const TCHAR* Field) { return FAshfallCombatSound::Load(FD::Str(A, Field)); };
	AlertClip = One(TEXT("alertClip")); StrikeClip = One(TEXT("strikeClip")); HitClip = One(TEXT("hitClip")); DeathClip = One(TEXT("deathClip"));
	WindupClip = One(TEXT("windupClip")); FireClip = One(TEXT("fireClip")); SlamClip = One(TEXT("slamClip"));
	FootstepClips = FAshfallCombatSound::LoadAll(A, TEXT("footstepClips"));
	AlertVariants = FAshfallCombatSound::LoadAll(A, TEXT("alertVariants")); WindupVariants = FAshfallCombatSound::LoadAll(A, TEXT("windupVariants"));
	StrikeVariants = FAshfallCombatSound::LoadAll(A, TEXT("strikeVariants")); SlamVariants = FAshfallCombatSound::LoadAll(A, TEXT("slamVariants"));
	FireVariants = FAshfallCombatSound::LoadAll(A, TEXT("fireVariants")); HitVariants = FAshfallCombatSound::LoadAll(A, TEXT("hitVariants"));
	DeathVariants = FAshfallCombatSound::LoadAll(A, TEXT("deathVariants")); StepVariants = FAshfallCombatSound::LoadAll(A, TEXT("stepVariants"));

	// Aim laser (ranged): a thin stretched cylinder on the additive FX master
	if (IsRanged())
	{
		LaserMid = AAshfallCombatFx::MakeGlow(this, LaserColour, 6.f);
		if (LaserMid) { Laser->SetStaticMesh(AAshfallCombatFx::CylinderMesh()); Laser->SetMaterial(0, LaserMid); }
	}

	// HealthComp hooks
	HealthComp->Health.Damaged.AddUObject(this, &AAshfallDroid::OnDamaged);
	HealthComp->Health.Died.AddUObject(this, &AAshfallDroid::OnDied);
	if (Armour > 0.f) HealthComp->Health.AdjustIncomingDamage = [this](float In) { return Mitigate(In); };
	StrafeSign = Random01() < .5f ? -1.f : 1.f;
	FlankSide = Random01() < .5f ? -1.f : 1.f;
	Bob = Random01() * 10.f;
	RotorSpin = RotorSpeed;
	return SkMesh != nullptr;
}

void AAshfallDroid::Bind(UAshfallPlayerCombat* InPlayer, AAshfallDroidEncounter* InEncounter, const FVector& HomeUnity, float InHomeYaw)
{
	Player = InPlayer;
	Encounter = InEncounter;
	Home = HomeUnity; HomeYaw = InHomeYaw;
	Pos = HomeUnity; Yaw = InHomeYaw;
	WanderTarget = Home;
	SetState(EAshfallDroidState::Idle);
	Play(EClip::Idle, 1.f);
	SnapToGround(1.f);
	ApplyTransform();
}

void AAshfallDroid::BeginPlay()
{
	Super::BeginPlay();
	AshfallDroidLocal::Registry().Add(this);
}

void AAshfallDroid::EndPlay(const EEndPlayReason::Type Reason)
{
	AshfallDroidLocal::Registry().RemoveAll([this](const TWeakObjectPtr<AAshfallDroid>& W) { return !W.IsValid() || W.Get() == this; });
	Super::EndPlay(Reason);
}

TArray<AAshfallDroid*> AAshfallDroid::ActiveIn(const UWorld* World)
{
	TArray<AAshfallDroid*> Out;
	for (const TWeakObjectPtr<AAshfallDroid>& W : AshfallDroidLocal::Registry())
	{
		AAshfallDroid* D = W.Get();
		if (D && D->GetWorld() == World && !D->bParkedState && !D->bSunk) Out.Add(D);
	}
	return Out;
}

FString AAshfallDroid::StateName(EAshfallDroidState S)
{
	static const TCHAR* Names[] = { TEXT("Idle"), TEXT("Alert"), TEXT("Chase"), TEXT("Windup"), TEXT("Recover"), TEXT("Stagger"), TEXT("Returning"), TEXT("Dead"), TEXT("Firing"), TEXT("LungeTell"), TEXT("Lunge") };
	const int32 I = int32(S);
	return I >= 0 && I < UE_ARRAY_COUNT(Names) ? Names[I] : TEXT("?");
}

bool AAshfallDroid::IsAliveDroid() const { return HealthComp && HealthComp->Alive() && State != EAshfallDroidState::Dead; }
float AAshfallDroid::Now() const { const UWorld* W = GetWorld(); return W ? float(W->GetTimeSeconds()) : 0.f; }

bool AAshfallDroid::Hostile() const
{
	switch (State)
	{
	case EAshfallDroidState::Alert: case EAshfallDroidState::Chase: case EAshfallDroidState::Windup: case EAshfallDroidState::Recover:
	case EAshfallDroidState::Stagger: case EAshfallDroidState::Firing: case EAshfallDroidState::LungeTell: case EAshfallDroidState::Lunge: return true;
	default: return false;
	}
}

bool AAshfallDroid::PlayerAvailable() const
{
	const UAshfallPlayerCombat* P = Player.Get();
	return P && P->IsAlive() && P->InBerms();
}

FVector AAshfallDroid::PlayerPos() const { const UAshfallPlayerCombat* P = Player.Get(); return P ? P->FeetUnity() : Pos; }
FVector AAshfallDroid::PlayerAim() const { const UAshfallPlayerCombat* P = Player.Get(); return P ? P->AimPointUnity() : Pos + FVector(0, 1.2, 0); }
float AAshfallDroid::PlayerDistance() const { return AshfallDroidLocal::FlatDist(PlayerPos(), Pos); }

float AAshfallDroid::SightRadius() const
{
	if (HealthComp && HealthComp->Current() < HealthComp->Max()) return AggroRadius;
	return AggroRadius * FAshfallDroidRules::WeatherSightScale(FAshfallWeatherConditions::Visibility(), WeatherSightFloor);
}

float AAshfallDroid::Mitigate(float Incoming) const
{
	const UAshfallPlayerCombat* P = Player.Get();
	const float Effective = FAshfallCombatVerbs::StrippedArmour(Armour, EffectiveArmourStrip(Now()));
	return FAshfallDroidRules::MitigatedDamage(Incoming, Effective, P ? P->EffectiveArmourPenetration() : 0.f, ArmourMinFraction);
}

void AAshfallDroid::SetState(EAshfallDroidState S)
{
	if (State == EAshfallDroidState::Windup && S != EAshfallDroidState::Windup) HideLaser();
	if (S != EAshfallDroidState::Stagger) StaggerNow = StaggerSeconds;
	State = S;
	Timer = 0.f;
}

// ------------------------------------------------------------------------------------------------ Update

void AAshfallDroid::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	if (bSunk || bParkedState || !Player.IsValid()) return;
	const UAshfallSessionSubsystem* Session = UAshfallSessionSubsystem::Get(this);
	const bool bModal = Session && Session->IsModalOpen();
	if (State == EAshfallDroidState::Dead)
	{
		// non-walkers topple onto the ground (Unity: a physics tumble); the cache drops once it rests
		if (!bWreckSettled)
		{
			DeathTip = FMath::Min(1.f, DeathTip + DeltaSeconds / .6f);
			float Ground = Pos.Y;
			if (GroundHeight(Pos, Ground)) { Pos.Y = FMath::Max(Ground, Pos.Y - (Kind == EAshfallDroidKind::Hover ? 4.f : 1.f) * DeltaSeconds); }
			if (DeathTip >= 1.f && (!GroundHeight(Pos, Ground) || Pos.Y <= Ground + .02f || Now() - DeadAt > 4.f)) bWreckSettled = true;
		}
		if (bLootPending) TryPayLoot();
		if (Now() - DeadAt >= CorpseSeconds)
		{
			bSunk = true;
			SetActorHiddenInGame(true);
			SetActorEnableCollision(false);
			HealthComp->Deactivate();
			HideLaser();
			return;
		}
	}
	else if (!bModal) Think(DeltaSeconds);
	Present(DeltaSeconds);
	ApplyTransform();
}

void AAshfallDroid::Think(float InDt)
{
	using namespace AshfallDroidLocal;
	float Dt = InDt;
	bFarIdle = State == EAshfallDroidState::Idle && JoinAt < 0.f && IdleThrottleDistance > 0.f && PlayerDistance() > IdleThrottleDistance;
	if (UAshfallDroidAnimInstance* Anim = Cast<UAshfallDroidAnimInstance>(Mesh->GetAnimInstance())) Anim->bAdvance = !bFarIdle || WasRecentlyRendered(.2f);
	if (bFarIdle)
	{
		FarClock += Dt;
		if (FarClock < FarTickSeconds) return;
		Dt = FarClock; FarClock = 0.f; Timer += Dt; RepairStep(Dt);
		if (!Velocity.IsZero()) { Velocity = FVector::ZeroVector; Play(EClip::Idle, 1.f); }
		return;
	}
	FarClock = 0.f; Timer += Dt;
	{
		const FVector PP = PlayerPos();
		if (Dt > 0.f) PlayerVelocity = FMath::Lerp(PlayerVelocity, Flat(PP - LastPlayerPos) / Dt, 1.0 - FMath::Exp(-5.0 * Dt));
		LastPlayerPos = PP;
	}
	if (State == EAshfallDroidState::Idle || State == EAshfallDroidState::Returning) RepairStep(Dt);
	if (JoinAt >= 0.f && Now() >= JoinAt)
	{
		JoinAt = -1.f;
		if ((State == EAshfallDroidState::Idle || State == EAshfallDroidState::Returning) && PlayerAvailable()) Alert();
	}
	switch (State)
	{
	case EAshfallDroidState::Idle:
		Wander(Dt);
		if (PlayerAvailable() && PlayerDistance() < SightRadius() && CanSee()) Alert();
		break;
	case EAshfallDroidState::Alert:
	{
		const FVector FacePoint = PlayerPos();
		Steer(Pos, 0.f, Dt, &FacePoint);
		if (Timer >= AlertSeconds) SetState(EAshfallDroidState::Chase);
		break;
	}
	case EAshfallDroidState::Chase:
		if (!PlayerAvailable() || FlatDist(Pos, Home) > LeashRadius) { SetState(EAshfallDroidState::Returning); break; }
		if (IsRanged()) { RangedManoeuvre(Dt, true); break; }
		if (PlayerDistance() <= AttackRange)
		{
			bLungeRecovering = false;
			++Strikes; bSlamming = FAshfallDroidRules::IsSlam(Strikes, SlamEvery); WindupNow = bSlamming ? SlamWindupSeconds : WindupSeconds;
			SetState(EAshfallDroidState::Windup); bStruck = false; Play(EClip::Attack, AttackRate());
			Say(Choose(WindupVariants, WindupClip, LastWindupV), WindupVolume, true);
			break;
		}
		if (bLunge && FAshfallDroidRules::LungeReady(Now(), LungeReadyAt, PackLungeAt, LungePackSpacing, PlayerDistance(), LungeMinRange, LungeMaxRange) && CanSee()) { StartLungeTell(); break; }
		Steer(FAshfallDroidSteering::FlankTarget(Pos, PlayerPos(), Flank, FlankSide), ChaseSpeed, Dt);
		Play(HasClip(EClip::Run) ? EClip::Run : EClip::Walk, FMath::Max(.6f, float(Velocity.Size()) / RunStrideSpeed));
		break;
	case EAshfallDroidState::LungeTell: LungeTellStep(Dt); break;
	case EAshfallDroidState::Lunge: LungeStep(Dt); break;
	case EAshfallDroidState::Windup:
		if (IsRanged()) { RangedWindup(Dt); break; }
		if (!bStruck) Face(PlayerPos(), Dt);
		if (Kind == EAshfallDroidKind::Hover) HoverLunge(Dt);
		if (!bStruck && Timer >= WindupNow) { bStruck = true; Strike(); }
		if (Timer >= WindupNow + .2f) SetState(EAshfallDroidState::Recover);
		break;
	case EAshfallDroidState::Firing: RangedFiring(Dt); break;
	case EAshfallDroidState::Recover:
		if (IsRanged())
		{
			if (!PlayerAvailable()) { SetState(EAshfallDroidState::Returning); break; }
			RangedManoeuvre(Dt, false);
			if (Timer >= PauseFor) { PauseFor = 0.f; SetState(EAshfallDroidState::Chase); }
			break;
		}
		if (Kind == EAshfallDroidKind::Hover) Steer(Pos, 0.f, Dt);
		if (Timer >= (bLungeRecovering ? LungeRecoverSeconds : bSlamming ? SlamRecoverSeconds : RecoverSeconds)) { bLungeRecovering = false; SetState(EAshfallDroidState::Chase); }
		break;
	case EAshfallDroidState::Stagger:
		if (Timer >= FMath::Max(StaggerSeconds, StaggerNow)) SetState(EAshfallDroidState::Chase);
		break;
	case EAshfallDroidState::Returning:
		Steer(Home, WanderSpeed * 1.6f, Dt);
		Play(EClip::Walk, FMath::Max(.6f, float(Velocity.Size()) / WalkStrideSpeed));
		if (FlatDist(Pos, Home) < 1.f) { SetState(EAshfallDroidState::Idle); Velocity = FVector::ZeroVector; }
		if (PlayerAvailable() && PlayerDistance() < SightRadius() * .6f && CanSee()) Alert();
		break;
	default: break;
	}
}

void AAshfallDroid::RepairStep(float Dt)
{
	if (RepairPerSecond > 0.f && HealthComp->Alive() && HealthComp->Current() < HealthComp->Max() && Now() - HealthComp->Health.LastDamageTime() > 4.f)
		HealthComp->Health.Heal(RepairPerSecond * Dt);
}

void AAshfallDroid::Alert()
{
	SetState(EAshfallDroidState::Alert);
	Play(EClip::Idle, 1.6f);
	Say(Choose(AlertVariants, AlertClip, LastAlertV), 1.f, true);
	Alerted.Broadcast(this);
}

void AAshfallDroid::JoinFight(float Delay)
{
	if (State == EAshfallDroidState::Idle || State == EAshfallDroidState::Returning)
		JoinAt = JoinAt >= 0.f ? FMath::Min(JoinAt, Now() + Delay) : Now() + Delay;
}

void AAshfallDroid::ApplyShove(const FVector& AwayDir, float Knockback, float StaggerFor, float Damage)
{
	using namespace AshfallDroidLocal;
	if (!HealthComp->Alive() || State == EAshfallDroidState::Dead) return;
	FVector Dir = Flat(AwayDir);
	if (Dir.SizeSquared() < 1e-4) Dir = -Flat(FAshfallCombatData::UnityForward(Yaw));
	Dir = Dir.SizeSquared() > 1e-4 ? Dir.GetSafeNormal() : FVector(0, 0, 1);
	const float Step = FMath::Max(0.f, Knockback);
	if (Step > 0.f && !Blocked(Dir)) { Pos += Dir * Step; SnapToGround(1.f); }
	if (Damage > 0.f) HealthComp->Damage(Damage, Pos + FVector(0, 1, 0));
	if (!HealthComp->Alive()) return;
	if (!(State == EAshfallDroidState::Windup && bSlamming) && State != EAshfallDroidState::Lunge)
	{
		Poise = 0.f; LastStaggerAt = Now(); StaggerNow = FMath::Max(StaggerSeconds, StaggerFor);
		SetState(EAshfallDroidState::Stagger); Play(EClip::Hit, 1.3f);
	}
}

void AAshfallDroid::ApplyEmp(float StunFor, float StripFraction, float StripSeconds)
{
	if (bOrganic || !HealthComp->Alive() || State == EAshfallDroidState::Dead) return;
	if (State == EAshfallDroidState::Idle || State == EAshfallDroidState::Returning || State == EAshfallDroidState::Alert)
	{
		const bool bWasCalm = State != EAshfallDroidState::Alert;
		SetState(EAshfallDroidState::Chase);
		if (bWasCalm) Alerted.Broadcast(this);
	}
	HideLaser();
	EmpStripFraction = FMath::Max(EmpStripFraction, FMath::Clamp(StripFraction, 0.f, 1.f));
	EmpUntil = FMath::Max(EmpUntil, Now() + FMath::Max(0.f, StripSeconds));
	Poise = 0.f; LastStaggerAt = Now(); StaggerNow = FMath::Max(StaggerSeconds, StunFor);
	SetState(EAshfallDroidState::Stagger); Play(EClip::Hit, 1.1f);
	Flash = 1.8f;
	AAshfallCombatFx::Sparks(GetWorld(), FAshfallUnitySpace::PositionToUnreal(Pos + FVector(0, 1.1, 0)), FVector::UpVector, FLinearColor(.35f, 2.6f, 3.2f), 10);
	Say(Choose(HitVariants, HitClip, LastHitV), .95f, true);
}

// ------------------------------------------------------------------------------------------------ movement and senses

void AAshfallDroid::Wander(float Dt)
{
	using namespace AshfallDroidLocal;
	if (FlatDist(WanderTarget, Pos) < .4f)
	{
		WanderWait -= Dt; Velocity = FVector::ZeroVector; Play(EClip::Idle, 1.f);
		if (WanderWait <= 0.f)
		{
			const FVector2D R = InsideUnitCircle() * WanderRadius;
			WanderTarget = Home + FVector(R.X, 0, R.Y);
			WanderWait = FMath::FRandRange(2.5f, 6.f);
		}
		return;
	}
	Steer(WanderTarget, WanderSpeed, Dt);
	Play(EClip::Walk, FMath::Max(.5f, float(Velocity.Size()) / WalkStrideSpeed));
}

void AAshfallDroid::Steer(const FVector& Target, float Speed, float Dt, const FVector* FaceAt)
{
	using namespace AshfallDroidLocal;
	const FVector To = Flat(Target - Pos);
	FVector Dir = To.SizeSquared() > .01 ? To.GetSafeNormal() : FVector::ZeroVector;
	if (!Dir.IsZero() && Blocked(Dir))
	{
		const FQuat L(FVector(0, 1, 0), FMath::DegreesToRadians(-55.f)), R(FVector(0, 1, 0), FMath::DegreesToRadians(55.f)), Back(FVector(0, 1, 0), FMath::DegreesToRadians(100.f));
		const FVector Left = L.RotateVector(Dir), Right = R.RotateVector(Dir);
		Dir = !Blocked(Right) ? Right : !Blocked(Left) ? Left : Back.RotateVector(Dir);
	}
	TArray<TPair<FVector, float>> Others;
	for (AAshfallDroid* O : ActiveIn(GetWorld()))
	{
		if (O == this || O->State == EAshfallDroidState::Dead) continue;
		Others.Emplace(O->Pos, O->Separation);
	}
	const FVector Push = FAshfallDroidSteering::SeparationPush(Pos, Separation, Others, FlankSide);
	Dir = Flat(Dir);
	if (Dir.SizeSquared() > 1) Dir.Normalize();
	Velocity = FAshfallDroidSteering::SmoothVelocity(Velocity, Dir * Speed + Push * 1.5, Dt);
	if (FaceAt) Face(*FaceAt, Dt);
	else if (Velocity.SizeSquared() > .01) Face(Pos + Velocity, Dt);
	Pos += Velocity * Dt;
	SnapToGround(Dt);
}

void AAshfallDroid::Face(const FVector& Point, float Dt)
{
	const FVector To = AshfallDroidLocal::Flat(Point - Pos);
	if (To.SizeSquared() < .001) return;
	const float Want = FMath::RadiansToDegrees(FMath::Atan2(To.X, To.Z));
	Yaw = AshfallDroidLocal::TurnTowards(Yaw, Want, 1.f - FMath::Exp(-TurnSpeed * Dt));
}

bool AAshfallDroid::Blocked(const FVector& Dir) const
{
	const UWorld* World = GetWorld();
	if (!World) return false;
	const FVector Origin = Pos + FVector(0, Kind == EAshfallDroidKind::Hover ? 0.0 : .9, 0);
	const FVector From = FAshfallUnitySpace::PositionToUnreal(Origin);
	const FVector To = FAshfallUnitySpace::PositionToUnreal(Origin + Dir.GetSafeNormal() * 1.3);
	TArray<FHitResult> Hits;
	FCollisionQueryParams Params(SCENE_QUERY_STAT(AshfallDroidBlocked), false, this);
	World->SweepMultiByObjectType(Hits, From, To, FQuat::Identity, AshfallDroidLocal::StaticWorld(), FCollisionShape::MakeSphere(40.f), Params);
	for (const FHitResult& H : Hits)
	{
		if (H.bStartPenetrating) continue;
		if (H.ImpactNormal.Z > .6) continue;   // walkable slope
		return true;
	}
	return false;
}

bool AAshfallDroid::CanSee() const
{
	const UWorld* World = GetWorld();
	if (!World) return true;
	const FVector Eye = FAshfallUnitySpace::PositionToUnreal(Pos + FVector(0, 1.3, 0));
	const FVector Target = FAshfallUnitySpace::PositionToUnreal(PlayerPos() + FVector(0, 1.2, 0));
	FCollisionQueryParams Params(SCENE_QUERY_STAT(AshfallDroidSight), false, this);
	return !World->LineTraceTestByObjectType(Eye, Target, AshfallDroidLocal::StaticWorld(), Params);
}

bool AAshfallDroid::LineOfFire() const
{
	const UWorld* World = GetWorld();
	if (!World) return true;
	FCollisionQueryParams Params(SCENE_QUERY_STAT(AshfallDroidFire), false, this);
	return !World->LineTraceTestByObjectType(FAshfallUnitySpace::PositionToUnreal(MuzzlePoint()), FAshfallUnitySpace::PositionToUnreal(PlayerAim()), AshfallDroidLocal::StaticWorld(), Params);
}

bool AAshfallDroid::GroundHeight(const FVector& At, float& OutY) const
{
	const UWorld* World = GetWorld();
	if (!World) return false;
	const FVector Top = At + FVector(0, Kind == EAshfallDroidKind::Hover ? 1.0 : 2.2, 0);
	FHitResult Hit;
	FCollisionQueryParams Params(SCENE_QUERY_STAT(AshfallDroidGround), false, this);
	if (!World->LineTraceSingleByObjectType(Hit, FAshfallUnitySpace::PositionToUnreal(Top), FAshfallUnitySpace::PositionToUnreal(Top - FVector(0, 8, 0)), AshfallDroidLocal::StaticWorld(), Params)) return false;
	OutY = float(FAshfallUnitySpace::PositionToUnity(Hit.ImpactPoint).Y);
	return true;
}

void AAshfallDroid::SnapToGround(float Dt)
{
	float Y = 0.f;
	if (!GroundHeight(Pos, Y)) { bGrounded = false; return; }
	bGrounded = true; GroundY = Y;
	if (Kind == EAshfallDroidKind::Hover) Pos.Y = FMath::Lerp(float(Pos.Y), Y + HoverHeight, 1.f - FMath::Exp(-4.f * Dt));
	else Pos.Y = Y;
}

FVector AAshfallDroid::MuzzlePoint() const
{
	if (!MuzzleBone.IsNone() && Mesh->GetSkeletalMeshAsset() && Mesh->GetBoneIndex(MuzzleBone) != INDEX_NONE)
		return FAshfallUnitySpace::PositionToUnity(Mesh->GetBoneLocation(MuzzleBone));
	return Pos + FVector(0, Kind == EAshfallDroidKind::Hover ? 0.0 : 1.4, 0) + FAshfallCombatData::UnityForward(Yaw) * .6;
}

FVector AAshfallDroid::PredictedAim(const FVector& From) const
{
	const FVector At = PlayerAim();
	const float T = float(FVector::Dist(From, At)) / FMath::Max(1.f, BoltSpeed);
	return At + PlayerVelocity * T * LeadFactor;
}

// ------------------------------------------------------------------------------------------------ ranged

void AAshfallDroid::RangedManoeuvre(float Dt, bool bMayFire)
{
	const float D = PlayerDistance();
	const bool bClear = D <= FireRange && LineOfFire();
	StrafeClock -= Dt;
	if (StrafeClock <= 0.f || (Velocity.SizeSquared() < .05 && Timer > .6f)) { StrafeSign = -StrafeSign; StrafeClock = FMath::FRandRange(1.6f, 3.4f); }
	const bool bHasStrafe = HasClip(EClip::StrafeLeft) && HasClip(EClip::StrafeRight);
	float Speed = 0.f; bool bFace = false;
	const FVector Goal = FAshfallDroidSteering::RangedGoal(Pos, PlayerPos(), bClear, StrafeSign, FlankSide, RetreatRange, PreferredRange,
		ChaseSpeed, StrafeSpeed, Kind == EAshfallDroidKind::Hover, bHasStrafe, Speed, bFace);
	const FVector FacePoint = PlayerPos();
	Steer(Goal, Speed, Dt, bFace ? &FacePoint : nullptr);
	if (Kind == EAshfallDroidKind::Walker)
	{
		const FVector Local = FQuat(FVector(0, 1, 0), FMath::DegreesToRadians(Yaw)).Inverse().RotateVector(Velocity);
		if (bHasStrafe && FMath::Abs(Local.X) > FMath::Abs(Local.Z) && FMath::Abs(Local.X) > .3) Play(Local.X > 0 ? EClip::StrafeRight : EClip::StrafeLeft, FMath::Max(.6f, float(FMath::Abs(Local.X)) / WalkStrideSpeed));
		else if (Velocity.Size() > WalkStrideSpeed * 1.4f && HasClip(EClip::Run)) Play(EClip::Run, FMath::Max(.6f, float(Velocity.Size()) / RunStrideSpeed));
		else if (Velocity.SizeSquared() > .04) Play(EClip::Walk, FMath::Max(.5f, float(Velocity.Size()) / WalkStrideSpeed));
		else Play(HasClip(EClip::Aim) ? EClip::Aim : EClip::Idle, 1.f);
	}
	if (bMayFire && bClear && Timer >= PauseFor)
	{
		WindupNow = WindupSeconds; SetState(EAshfallDroidState::Windup);
		if (HasClip(EClip::Aim)) Play(EClip::Aim, 1.f);
		Say(Choose(WindupVariants, WindupClip, LastWindupV), WindupVolume, true);
	}
}

void AAshfallDroid::RangedWindup(float Dt)
{
	if (!PlayerAvailable()) { SetState(EAshfallDroidState::Returning); return; }
	const FVector FacePoint = PlayerPos();
	Steer(Pos, 0.f, Dt, &FacePoint);
	Face(FacePoint, Dt * 1.6f);
	if (Kind == EAshfallDroidKind::Walker) Play(HasClip(EClip::Aim) ? EClip::Aim : EClip::Idle, 1.f);
	const FVector From = MuzzlePoint();
	const FVector At = PredictedAim(From);
	const float P = FMath::Clamp(Timer / FMath::Max(.05f, WindupNow), 0.f, 1.f);
	UpdateLaser(From, FMath::Lerp(From, At, FMath::Min(1.f, .15f + P * 1.2f)), FMath::Lerp(.012f, .035f, P * P));
	if (Timer > .25f && !LineOfFire()) { PauseFor = .5f; SetState(EAshfallDroidState::Chase); return; }
	if (Timer >= WindupNow)
	{
		ShotsThisBurst = 0; NextShot = 0.f; SetState(EAshfallDroidState::Firing);
		if (!bFireClipPerShot && HasClip(EClip::Attack)) Play(EClip::Attack, 1.f);
	}
}

void AAshfallDroid::RangedFiring(float Dt)
{
	if (!PlayerAvailable()) { SetState(EAshfallDroidState::Returning); return; }
	const FVector FacePoint = PlayerPos();
	Steer(Pos, 0.f, Dt, &FacePoint);
	Face(FacePoint, Dt * 1.6f);
	if (Timer >= NextShot && ShotsThisBurst < BurstCount)
	{
		FireBolt(); ++ShotsThisBurst; NextShot += BurstInterval;
		if (bFireClipPerShot && HasClip(EClip::Attack))
		{
			if (UAshfallDroidAnimInstance* Anim = Cast<UAshfallDroidAnimInstance>(Mesh->GetAnimInstance())) Anim->Play(Clips[int32(EClip::Attack)], 1.f, false, true, .05f);
		}
	}
	if (ShotsThisBurst >= BurstCount && Timer >= NextShot)
	{
		PauseFor = FMath::FRandRange(VolleyPause.X, FMath::Max(VolleyPause.X, VolleyPause.Y));
		SetState(EAshfallDroidState::Recover); StrafeSign = -StrafeSign;
	}
}

void AAshfallDroid::FireBolt()
{
	const FVector From = MuzzlePoint();
	const FVector At = PredictedAim(From);
	FVector Dir = (At - From).GetSafeNormal();
	const FVector2D Spread = AshfallDroidLocal::InsideUnitCircle() * AimSpread;
	const FVector SideAxis = FVector::CrossProduct(Dir, FVector(0, 1, 0)).GetSafeNormal();
	Dir = FQuat(FVector(0, 1, 0), FMath::DegreesToRadians(Spread.X)).RotateVector(FQuat(SideAxis.IsNearlyZero() ? FVector(1, 0, 0) : SideAxis, FMath::DegreesToRadians(Spread.Y)).RotateVector(Dir));
	if (AAshfallDroidBolt::Fire(GetWorld(), BoltId, this, From, Dir, BoltSpeed, BoltDamage)) ++BoltsFired;
	Flash = FMath::Max(Flash, .45f);
	Say(Choose(FireVariants, FireClip, LastFireV), FireVolume * FMath::FRandRange(.85f, 1.f), true);
	if (!FAshfallSettings::Get().bReducedMotion)
		AAshfallCombatFx::Sparks(GetWorld(), FAshfallUnitySpace::PositionToUnreal(From), FAshfallUnitySpace::DirectionToUnreal(Dir), FLinearColor(4.f, 1.2f, .3f), 3, 2.5f);
}

// ------------------------------------------------------------------------------------------------ lunge

void AAshfallDroid::StartLungeTell()
{
	SetState(EAshfallDroidState::LungeTell); bLungeCommitted = false; bLungeHit = false; bLungeRecovering = false;
	PackLungeAt = Now(); ++LungesStarted;
	Say(Choose(WindupVariants, WindupClip, LastWindupV), WindupVolume, true);
}

void AAshfallDroid::LungeTellStep(float Dt)
{
	if (!PlayerAvailable()) { SetState(EAshfallDroidState::Returning); return; }
	if (!bLungeCommitted)
	{
		Steer(PlayerPos(), ChaseSpeed, Dt);
		if (Timer >= LungeTellSeconds * LungeCommitFraction) CommitLunge();
	}
	else Steer(Pos + LungeDir * 4.0, ChaseSpeed, Dt);
	Play(HasClip(EClip::Run) ? EClip::Run : EClip::Walk, FMath::Max(.6f, float(Velocity.Size()) / RunStrideSpeed));
	if (Timer >= LungeTellSeconds) StartDash();
}

void AAshfallDroid::CommitLunge()
{
	using namespace AshfallDroidLocal;
	bLungeCommitted = true;
	const FVector P = PlayerPos();
	const float Remaining = FMath::Max(0.f, LungeTellSeconds - Timer);
	const float Dash = FlatDist(P, Pos) / FMath::Max(1.f, LungeDashSpeed);
	LungeAim = P + Flat(PlayerVelocity) * LungeLead * (Remaining + Dash);
	const FVector To = Flat(LungeAim - Pos);
	LungeDir = To.SizeSquared() > .01 ? To.GetSafeNormal() : Flat(FAshfallCombatData::UnityForward(Yaw)).GetSafeNormal();
}

void AAshfallDroid::StartDash()
{
	if (!bLungeCommitted) CommitLunge();
	LungeTravel = FMath::Min(LungeDashMax, AshfallDroidLocal::FlatDist(LungeAim, Pos) + LungeOvershoot);
	LungeTravelled = 0.f;
	SetState(EAshfallDroidState::Lunge);
	Yaw = FMath::RadiansToDegrees(FMath::Atan2(LungeDir.X, LungeDir.Z));
	if (HasClip(EClip::Attack))
	{
		const float Len = Clips[int32(EClip::Attack)]->GetPlayLength();
		Play(EClip::Attack, FMath::Max(.5f, Len * AttackImpact / FMath::Max(.05f, LungeTravel / FMath::Max(1.f, LungeDashSpeed))));
	}
}

void AAshfallDroid::LungeStep(float Dt)
{
	float Step = FMath::Min(LungeDashSpeed * Dt, FMath::Max(0.f, LungeTravel - LungeTravelled));
	if (Step > 0.f && Blocked(LungeDir)) Step = LungeTravel - LungeTravelled;
	else { Pos += LungeDir * Step; SnapToGround(1.f); }
	LungeTravelled += Step; Velocity = LungeDir * LungeDashSpeed;
	if (!bLungeHit && PlayerAvailable() && FAshfallDroidRules::LungeReaches(Pos, LungeDir, PlayerPos(), LungeHitRadius, LungeHitAngle))
	{
		bLungeHit = true;
		UAshfallPlayerCombat* P = Player.Get();
		const float Before = P->GetHealthComp()->Current();
		P->TakeHit(LungeDamage, Pos);
		if (P->GetHealthComp()->Current() < Before) ++LungeHits;
		Say(Choose(StrikeVariants, StrikeClip, LastStrikeV), 1.f, true);
	}
	if (LungeTravelled < LungeTravel - 1e-4f) return;
	if (!bLungeHit) Say(Choose(StrikeVariants, StrikeClip, LastStrikeV), .7f, true);
	Velocity = FVector::ZeroVector; LungeReadyAt = Now() + LungeCooldown; bLungeRecovering = true;
	SetState(EAshfallDroidState::Recover);
}

void AAshfallDroid::HoverLunge(float Dt)
{
	const FVector To = AshfallDroidLocal::Flat(PlayerPos() - Pos);
	const float Phase = Timer / FMath::Max(.05f, WindupSeconds);
	Velocity = Phase < 1.f ? -To.GetSafeNormal() * 1.2 : To.GetSafeNormal() * 9.0;
	if (Phase >= 1.f && To.Size() < .9) Velocity = FVector::ZeroVector;
	Pos += Velocity * Dt;
	SnapToGround(Dt);
}

void AAshfallDroid::Strike()
{
	if (bSlamming) { Slam(); return; }
	Say(Choose(StrikeVariants, StrikeClip, LastStrikeV), 1.f, true);
	if (!PlayerAvailable()) return;
	if (FAshfallDroidSteering::StrikeReaches(Pos, FAshfallCombatData::UnityForward(Yaw), PlayerPos(), AttackRange)) Player->TakeHit(StrikeDamage, Pos);
}

void AAshfallDroid::Slam()
{
	USoundBase* Shared = SlamClip ? SlamClip : Choose(StrikeVariants, StrikeClip, LastStrikeV);
	Say(Choose(SlamVariants, Shared, LastSlamV), 1.f, true);
	const bool bReduced = FAshfallSettings::Get().bReducedMotion;
	AAshfallCombatFx::Sparks(GetWorld(), FAshfallUnitySpace::PositionToUnreal(Pos + FVector(0, .3, 0)), FVector::UpVector, FLinearColor(4.f, 1.6f, .4f), bReduced ? 6 : 16);
	for (int32 I = 0; I < 8; ++I)
	{
		const float A = I * PI / 4.f;
		const FVector At = Pos + FVector(FMath::Cos(A), 0, FMath::Sin(A)) * SlamRadius * .45f + FVector(0, .05, 0);
		AAshfallCombatFx::Flash(GetWorld(), FAshfallUnitySpace::PositionToUnreal(At), FLinearColor(.5f, .42f, .3f), bReduced ? 20.f : 45.f, .5f);
	}
	if (PlayerAvailable() && PlayerDistance() <= SlamRadius) Player->TakeHit(SlamDamage, Pos);
}

float AAshfallDroid::AttackRate() const
{
	if (!HasClip(EClip::Attack)) return 1.f;
	const float Len = Clips[int32(EClip::Attack)]->GetPlayLength();
	return FMath::Max(bSlamming ? .3f : .5f, Len * AttackImpact / FMath::Max(.05f, WindupNow));
}

// ------------------------------------------------------------------------------------------------ damage and death

void AAshfallDroid::OnDamaged(float Amount, const FVector& Point)
{
	const bool bCritical = bCriticalPending;
	bCriticalPending = false;
	if (Amount <= 0.f) return;
	Flash = bCritical ? 1.6f : 1.f;
	AAshfallCombatFx::Sparks(GetWorld(), FAshfallUnitySpace::PositionToUnreal(Point), FVector::UpVector, FLinearColor(4.f, 1.8f, .5f), bCritical ? 9 : 5);
	Say(Choose(HitVariants, HitClip, LastHitV), .8f, false);
	if (!HealthComp->Alive()) return;
	if (State == EAshfallDroidState::Idle || State == EAshfallDroidState::Returning || State == EAshfallDroidState::Alert)
	{
		const bool bWasCalm = State != EAshfallDroidState::Alert;
		SetState(EAshfallDroidState::Chase);
		if (bWasCalm) Alerted.Broadcast(this);
	}
	Poise += Amount * (bCritical ? CriticalPoiseScale : 1.f);
	if (FAshfallDroidRules::StaggerReady(Now(), LastStaggerAt, StaggerImmunity, CriticalStaggerImmunity, bCritical)
		&& (State != EAshfallDroidState::Windup || IsRanged()) && State != EAshfallDroidState::Firing && State != EAshfallDroidState::Lunge
		&& FAshfallDroidRules::Staggers(Poise, StaggerThreshold))
	{
		if (bCritical) ++CriticalStaggers;
		Poise = 0.f; LastStaggerAt = Now(); SetState(EAshfallDroidState::Stagger); Play(EClip::Hit, 1.4f);
		if (Player.IsValid()) Pos += AshfallDroidLocal::Flat(Pos - PlayerPos()).GetSafeNormal() * .25;
	}
}

void AAshfallDroid::OnDied()
{
	SetState(EAshfallDroidState::Dead);
	Velocity = FVector::ZeroVector; DeadAt = Now(); JoinAt = -1.f;
	HideLaser();
	bWreckSettled = Kind == EAshfallDroidKind::Walker;
	DeathTip = Kind == EAshfallDroidKind::Walker ? 1.f : 0.f;
	DeathFall = FVector(FMath::FRandRange(-1.f, 1.f), 0, FMath::FRandRange(-1.f, 1.f));
	Say(Choose(DeathVariants, DeathClip, LastDeathV), 1.f, true);
	AAshfallCombatFx::Sparks(GetWorld(), FAshfallUnitySpace::PositionToUnreal(Pos + FVector(0, .8, 0)), FVector::UpVector, FLinearColor(4.f, 1.6f, .4f), 14);
	if (Kind == EAshfallDroidKind::Walker && HasClip(EClip::Death))
	{
		if (UAshfallDroidAnimInstance* Anim = Cast<UAshfallDroidAnimInstance>(Mesh->GetAnimInstance())) Anim->Play(Clips[int32(EClip::Death)], 1.f, false, true, .1f);
	}
	if (UAshfallDroidAnimInstance* Anim = Cast<UAshfallDroidAnimInstance>(Mesh->GetAnimInstance())) Anim->bAdvance = true;
	Killed.Broadcast(this);
	if (!bLootPaid) { bLootPending = true; TryPayLoot(); }
}

void AAshfallDroid::TryPayLoot()
{
	if (!bWreckSettled || bLootPaid) return;
	if (LootTableId.IsEmpty()) { bLootPaid = true; bLootPending = false; return; }
	if (FAshfallLootDrops::DropLoot(GetWorld(), LootTableId, Pos, DisplayName)) { bLootPaid = true; bLootPending = false; }
}

void AAshfallDroid::ResetToHome(bool bRevive)
{
	if (!HealthComp->Alive() && !bRevive) return;
	const bool bWasDead = !HealthComp->Alive();
	bSunk = false;
	if (!bParkedState) { SetActorHiddenInGame(false); SetActorEnableCollision(true); }
	HealthComp->Activate();
	Pos = Home; Yaw = HomeYaw;
	HealthComp->Health.Restore();
	SetState(EAshfallDroidState::Idle); Play(EClip::Idle, 1.f); SnapToGround(1.f);
	Poise = 0.f; Strikes = 0; bSlamming = false; bLungeRecovering = false; bLungeCommitted = false; bWreckSettled = false; JoinAt = -1.f; ShotsThisBurst = 0;
	StaggerNow = StaggerSeconds; EmpUntil = -99.f; EmpStripFraction = 0.f; DeathTip = 0.f;
	HideLaser();
	if (bRevive && bWasDead) { bLootPaid = false; bLootPending = false; }
	Flash = 0.f; RotorSpin = RotorSpeed;
	ApplyTransform();
}

void AAshfallDroid::SetParked(bool bParked)
{
	bParkedState = bParked;
	const bool bShow = !bParked && !bSunk;
	SetActorHiddenInGame(!bShow);
	SetActorEnableCollision(bShow);
	SetActorTickEnabled(!bParked);
	if (bParked) HealthComp->Deactivate(); else if (!bSunk) HealthComp->Activate();
}

bool AAshfallDroid::WeakPointTest(const FVector& Origin, const FVector& Direction, float ReachDistance, float& OutDistance, float RadiusScale) const
{
	return FAshfallDroidWeakPointRules::Test(Origin, Direction, ReachDistance, WeakPointCentre(), WeakRadius, WeakDepth, RootScale, OutDistance, RadiusScale);
}

FVector AAshfallDroid::WeakPointCentre() const
{
	FVector Anchor = Pos;
	if (!WeakAnchorBone.IsNone() && Mesh->GetSkeletalMeshAsset() && Mesh->GetBoneIndex(WeakAnchorBone) != INDEX_NONE)
		Anchor = FAshfallUnitySpace::PositionToUnity(Mesh->GetBoneLocation(WeakAnchorBone));
	// The offset is in the anchor bone's frame in Unity; the droid's heading stands in for it (offsets are a few cm).
	return FAshfallDroidWeakPointRules::Centre(Anchor, FQuat(FVector(0, 1, 0), FMath::DegreesToRadians(Yaw)), WeakOffset, RootScale);
}

// ------------------------------------------------------------------------------------------------ presentation

bool AAshfallDroid::HasClip(EClip Clip) const
{
	const int32 I = int32(Clip);
	return Clips.IsValidIndex(I) && Clips[I] != nullptr;
}

void AAshfallDroid::Play(EClip Clip, float Speed)
{
	if (!HasClip(Clip)) return;
	UAshfallDroidAnimInstance* Anim = Cast<UAshfallDroidAnimInstance>(Mesh->GetAnimInstance());
	if (!Anim) return;
	const bool bOneShot = Clip == EClip::Attack || Clip == EClip::Hit || Clip == EClip::Death;
	UAnimSequence* Seq = Clips[int32(Clip)];
	const bool bRestart = (Clip == EClip::Attack || Clip == EClip::Hit) && Timer == 0.f && Anim->Current() == Seq;
	Anim->Play(Seq, Speed, !bOneShot, bRestart, .12f);
}

void AAshfallDroid::ApplyTransform()
{
	SetActorLocationAndRotation(FAshfallUnitySpace::PositionToUnreal(Pos), FAshfallCombatData::ActorRotationForUnityYaw(Yaw));
}

void AAshfallDroid::Present(float Dt)
{
	const bool bReduced = FAshfallSettings::Get().bReducedMotion;
	Glow(Dt, bReduced);
	PoseVisual(Dt, bReduced);
	if (bFarIdle && !WasRecentlyRendered(.2f)) return;
	if (Kind == EAshfallDroidKind::Walker) Footsteps(Dt);
	UAshfallDroidAnimInstance* Anim = Cast<UAshfallDroidAnimInstance>(Mesh->GetAnimInstance());
	if (!Anim) return;
	Anim->Spins.Reset();
	const bool bDead = State == EAshfallDroidState::Dead;
	if (Kind == EAshfallDroidKind::Hover)
	{
		const float Target = bDead ? 0.f : State == EAshfallDroidState::Windup ? RotorWindupSpeed : RotorSpeed;
		RotorSpin = FMath::FInterpConstantTo(RotorSpin, Target, Dt, bDead ? 700.f : 3500.f);
		for (int32 I = 0; I < RotorBones.Num(); ++I)
		{
			RotorAngles[I] = FMath::Fmod(RotorAngles[I] + RotorSpin * Dt * (I % 2 == 0 ? 1.f : -1.f), 360.f);
			Anim->Spins.Add({ RotorBones[I], FVector(0, 0, 1), RotorAngles[I] });
		}
	}
	else if (Kind == EAshfallDroidKind::Wheeled && !WheelBone.IsNone() && !bDead)
	{
		const float V = float(FVector::DotProduct(Velocity, FAshfallCombatData::UnityForward(Yaw)));
		WheelAngle = FMath::Fmod(WheelAngle + V / WheelRadius * (180.f / PI) * Dt, 360.f);
		Anim->Spins.Add({ WheelBone, FVector(-1, 0, 0), WheelAngle });
	}
}

void AAshfallDroid::PoseVisual(float Dt, bool bReduced)
{
	FVector Offset = FVector::ZeroVector;   // Unity droid-local metres
	float PitchDown = 0.f, Roll = 0.f;      // degrees (Unity Euler x, z)
	const FVector Local = FQuat(FVector(0, 1, 0), FMath::DegreesToRadians(Yaw)).Inverse().RotateVector(Velocity);
	if (Kind == EAshfallDroidKind::Hover)
	{
		Bob += Dt * 2.3f;
		Offset.Y = FMath::Sin(Bob) * .08f;
		PitchDown = FMath::Clamp(float(Local.Z) * 6.f, -20.f, 20.f);
		Roll = FMath::Clamp(float(-Local.X) * 8.f, -20.f, 20.f);
	}
	else if (Kind == EAshfallDroidKind::Wheeled && Dt > 0.f)
	{
		const float Rate = FMath::FindDeltaAngleDegrees(WheelHeading, Yaw) / Dt; WheelHeading = Yaw;
		const float Speed = float(AshfallDroidLocal::Flat(Velocity).Size()); const float Accel = (Speed - WheelSpeed) / Dt; WheelSpeed = Speed;
		const float RollT = FMath::Clamp(-Rate * LeanPerTurnRate * FMath::Clamp(Speed / 2.f, 0.f, 1.f), -MaxLean, MaxLean);
		const float PitchT = FMath::Clamp(Accel * PitchPerAccel, -MaxLean, MaxLean);
		WheelRoll = FMath::Lerp(WheelRoll, RollT, 1.f - FMath::Exp(-6.f * Dt)); WheelPitch = FMath::Lerp(WheelPitch, PitchT, 1.f - FMath::Exp(-5.f * Dt));
		Bob += Dt * (1.5f + Speed * .6f);
		PitchDown = WheelPitch + FMath::Sin(Bob) * .8f; Roll = WheelRoll + FMath::Sin(Bob * .7f) * .6f;
		Offset.Y = FMath::Abs(FMath::Sin(Bob * 1.3f)) * .01f * FMath::Min(Speed, 4.f);
	}
	if (bLunge && Kind == EAshfallDroidKind::Walker)
	{
		const bool bOn = State == EAshfallDroidState::LungeTell || State == EAshfallDroidState::Lunge;
		LungePose = FMath::FInterpConstantTo(LungePose, bOn ? 1.f : 0.f, Dt, bOn ? 5.f : 3.f);
		const float K = FMath::SmoothStep(0.f, 1.f, LungePose) * (bReduced ? .5f : 1.f);
		Offset.Y -= LungeCrouch * K; PitchDown += LungeLean * K;
	}
	if (State == EAshfallDroidState::Dead && Kind != EAshfallDroidKind::Walker)
	{
		PitchDown += 70.f * DeathTip * float(DeathFall.Z >= 0 ? 1 : -1);
		Roll += 50.f * DeathTip * float(DeathFall.X);
	}
	// Unity droid-local (x right, y up, z forward) -> actor local (x forward, y right, z up)
	const FVector OffsetCm(Offset.Z * 100.0, Offset.X * 100.0, Offset.Y * 100.0);
	const FQuat Lean = FRotator(-PitchDown, 0.0, Roll).Quaternion();
	FTransform T = MeshBase;
	T.SetRotation(Lean * MeshBase.GetRotation());
	T.SetLocation(Lean.RotateVector(MeshBase.GetLocation()) + OffsetCm);
	Mesh->SetRelativeTransform(T);
}

void AAshfallDroid::Glow(float Dt, bool bReduced)
{
	if (GlowMids.Num() == 0) return;
	FLinearColor Target; float Rate = 10.f;
	const float T = Now();
	if (State == EAshfallDroidState::Dead)
	{
		const float Since = T - DeadAt; Rate = 40.f;
		Target = Since < .7f && !bReduced && FMath::PerlinNoise1D(T * 28.f) > -.1f ? GlowHostile * .5f : FLinearColor::Black;
	}
	else if (State == EAshfallDroidState::Windup || State == EAshfallDroidState::Firing || State == EAshfallDroidState::LungeTell || State == EAshfallDroidState::Lunge)
	{
		const float P = (State == EAshfallDroidState::Firing || State == EAshfallDroidState::Lunge) ? 1.f
			: FMath::Clamp(Timer / FMath::Max(.05f, State == EAshfallDroidState::LungeTell ? LungeTellSeconds : WindupNow), 0.f, 1.f);
		Rate = 30.f;
		Target = FMath::Lerp(GlowHostile, GlowWindup, P * P) * (bSlamming ? 1.35f : 1.f);
		if (!bReduced) Target *= 1.f + .3f * FMath::Sin(T * 38.f);
	}
	else if (T < EmpUntil && EmpStripFraction > 0.f)
	{
		Target = FLinearColor(.35f, 2.6f, 3.2f) * (bReduced ? 1.f : .8f + .35f * FMath::Sin(T * 32.f)); Rate = 24.f;
	}
	else Target = Hostile() ? GlowHostile : GlowCalm;
	GlowNow = FMath::Lerp(GlowNow, Target, 1.f - FMath::Exp(-Rate * Dt));
	Flash = FMath::FInterpConstantTo(Flash, 0.f, Dt, 4.f);
	const FLinearColor Shown = GlowNow + FLinearColor(1.f, .85f, .7f) * (Flash * HitFlash);
	if (FMath::Abs(Shown.R - GlowShown.R) + FMath::Abs(Shown.G - GlowShown.G) + FMath::Abs(Shown.B - GlowShown.B) < .02f) return;
	GlowShown = Shown;
	const float Peak = FMath::Max3(Shown.R, Shown.G, FMath::Max(Shown.B, .001f));
	for (UMaterialInstanceDynamic* Mid : GlowMids)
	{
		if (!Mid) continue;
		Mid->SetVectorParameterValue(TEXT("EmissiveFactor"), FLinearColor(Shown.R / Peak, Shown.G / Peak, Shown.B / Peak, 1.f));
		Mid->SetScalarParameterValue(TEXT("EmissiveStrength"), Peak);
	}
}

void AAshfallDroid::Footsteps(float Dt)
{
	// Unity detects foot plants from the toe bones; here a plant every half stride of the walk/run clip while moving.
	if (State == EAshfallDroidState::Dead || Velocity.SizeSquared() <= .09) { StepClock = 0.f; return; }
	const float Speed = float(Velocity.Size());
	const float Stride = Speed > WalkStrideSpeed * 1.4f ? RunStrideSpeed : WalkStrideSpeed;
	StepClock += Dt * Speed / FMath::Max(.1f, Stride);
	if (StepClock < .5f) return;
	StepClock -= .5f;
	USoundBase* Shared = FootstepClips.Num() > 0 ? FootstepClips[FMath::RandHelper(FootstepClips.Num())] : nullptr;
	Say(Choose(StepVariants, Shared, LastStepV), FootstepVolume * FMath::FRandRange(.75f, 1.f), false);
}

void AAshfallDroid::UpdateLaser(const FVector& From, const FVector& To, float Width)
{
	if (!Laser->GetStaticMesh() && IsRanged() && (LaserMid = AAshfallCombatFx::MakeGlow(this, LaserColour, 6.f)) != nullptr)
	{
		Laser->SetStaticMesh(AAshfallCombatFx::CylinderMesh());
		Laser->SetMaterial(0, LaserMid);
	}
	if (!Laser->GetStaticMesh()) return;
	const FVector A = FAshfallUnitySpace::PositionToUnreal(From), B = FAshfallUnitySpace::PositionToUnreal(To);
	const FVector D = B - A;
	const double Len = D.Size();
	if (Len < 1.0) { HideLaser(); return; }
	Laser->SetWorldTransform(FTransform(FRotationMatrix::MakeFromZ(D / Len).Rotator(), (A + B) * .5, FVector(Width, Width, Len / 100.0)));
	Laser->SetVisibility(true);
}

void AAshfallDroid::HideLaser()
{
	if (Laser) Laser->SetVisibility(false);
}

USoundBase* AAshfallDroid::Choose(const TArray<USoundBase*>& Variants, USoundBase* Shared, int32& Last)
{
	if (Variants.Num() == 0) return Shared;
	const int32 I = FAshfallCombatAudio::PickIndex(Variants.Num(), Last, FMath::FRand(), FMath::FRand());
	if (!Variants.IsValidIndex(I)) return Shared;
	Last = I;
	return Variants[I];
}

void AAshfallDroid::Say(USoundBase* Clip, float Volume, bool bEssential)
{
	if (!Clip) return;
	if (!FAshfallVoiceLimiter::Droids().TryAcquire(Now(), int32(GetTypeHash(Clip)), FAshfallCombatSound::Length(Clip), bEssential)) { ++VoicesDropped; return; }
	FAshfallCombatSound::PlayAt(this, Clip, GetActorLocation() + FVector(0, 0, 80), Volume, 1.f, 2.f, 45.f);
	++VoicesPlayed;
	LastVoiceClip = Clip->GetName();
}
