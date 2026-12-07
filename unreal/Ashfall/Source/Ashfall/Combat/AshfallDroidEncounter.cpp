#include "Combat/AshfallDroidEncounter.h"

#include "Combat/AshfallCombatData.h"
#include "Combat/AshfallCombatRules.h"
#include "Combat/AshfallDroid.h"
#include "Combat/AshfallHealthComponent.h"
#include "Combat/AshfallPlayerCombat.h"
#include "Core/AshfallUnitySpace.h"
#include "Player/AshfallCharacter.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include UE_INLINE_GENERATED_CPP_BY_NAME(AshfallDroidEncounter)

AAshfallDroidEncounter::AAshfallDroidEncounter()
{
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.TickInterval = 0.f;
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	Tags.Add(TEXT("ashfall.combat.encounter"));
}

bool AAshfallDroidEncounter::LoadRecord(const TSharedPtr<FJsonObject>& Record)
{
	using FD = FAshfallCombatData;
	if (!Record.IsValid()) return false;
	UnityPath = FD::Str(Record, TEXT("path"), UnityPath);
	const TSharedPtr<FJsonObject> F = FD::Obj(Record, TEXT("fields"));
	DisplayName = FD::Str(F, TEXT("displayName"), DisplayName);
	RespawnSeconds = FD::Num(F, TEXT("respawnSeconds"), RespawnSeconds);
	RespawnClearance = FD::Num(F, TEXT("respawnClearance"), RespawnClearance);
	AwaySeconds = FD::Num(F, TEXT("awaySeconds"), AwaySeconds);
	ActivateWithin = FD::Num(F, TEXT("activateWithin"), ActivateWithin);
	bRequirePistol = FD::Bool(F, TEXT("requirePistol"), bRequirePistol);
	PackRadius = FD::Num(F, TEXT("packRadius"), PackRadius);
	PackDelay = FD::Vec2(F, TEXT("packDelay"), PackDelay);
	ParkBeyond = FD::Num(F, TEXT("parkBeyond"), ParkBeyond);
	Spawns.Reset();
	const TArray<TSharedPtr<FJsonValue>>* Array = nullptr;
	if (Record->TryGetArrayField(TEXT("spawns"), Array))
	{
		for (const TSharedPtr<FJsonValue>& V : *Array)
		{
			const TSharedPtr<FJsonObject> S = V->AsObject();
			const TSharedPtr<FJsonObject> Point = FD::Obj(S, TEXT("point"));
			FAshfallDroidSpawn& Sp = Spawns.AddDefaulted_GetRef();
			Sp.DroidId = FD::Str(S, TEXT("droid"));
			Sp.PositionUnity = FD::Vec3(Point, TEXT("position"));
			Sp.YawUnity = FAshfallCombatData::UnityYawOf(FD::Quat(Point, TEXT("rotation")));
		}
	}
	return true;
}

void AAshfallDroidEncounter::BeginPlay()
{
	Super::BeginPlay();
	if (!UnityPath.IsEmpty() && Spawns.Num() == 0)
	{
		for (const TSharedPtr<FJsonValue>& V : FAshfallCombatData::Get().WorldArray(TEXT("encounters")))
		{
			const TSharedPtr<FJsonObject> O = V->AsObject();
			if (O.IsValid() && O->GetStringField(TEXT("path")) == UnityPath) { LoadRecord(O); break; }
		}
	}
}

TArray<AAshfallDroidEncounter*> AAshfallDroidEncounter::AllIn(const UWorld* World)
{
	TArray<AAshfallDroidEncounter*> Out;
	if (!World) return Out;
	for (TActorIterator<AAshfallDroidEncounter> It(const_cast<UWorld*>(World)); It; ++It) Out.Add(*It);
	return Out;
}

AAshfallDroidEncounter* AAshfallDroidEncounter::FindByPath(const UWorld* World, const FString& Fragment)
{
	for (AAshfallDroidEncounter* E : AllIn(World)) { if (E->UnityPath.Contains(Fragment)) return E; }
	return nullptr;
}

UAshfallPlayerCombat* AAshfallDroidEncounter::Player() const { return UAshfallPlayerCombat::Find(GetWorld()); }

FVector AAshfallDroidEncounter::PositionUnity() const { return FAshfallUnitySpace::PositionToUnity(GetActorLocation()); }

int32 AAshfallDroidEncounter::Remaining() const
{
	int32 N = 0;
	for (const TWeakObjectPtr<AAshfallDroid>& D : Live) { if (D.IsValid() && D->IsAliveDroid()) ++N; }
	return N;
}

void AAshfallDroidEncounter::Activate()
{
	if (bSpawned) return;
	// droids appear once their meshes and materials have compiled (FAshfallCombatAssets); Tick retries
	FAshfallCombatAssets::Warm();
	for (const FAshfallDroidSpawn& S : Spawns)
	{
		if (!S.DroidId.IsEmpty() && !FAshfallCombatAssets::DroidReady(S.DroidId)) { bActivatePending = true; return; }
	}
	bActivatePending = false;
	bSpawned = true;
	UWorld* World = GetWorld();
	UAshfallPlayerCombat* P = Player();
	if (!World) return;
	for (const FAshfallDroidSpawn& S : Spawns)
	{
		if (S.DroidId.IsEmpty()) continue;
		FActorSpawnParameters Params;
		Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
		Params.ObjectFlags |= RF_Transient;
		AAshfallDroid* D = World->SpawnActor<AAshfallDroid>(AAshfallDroid::StaticClass(),
			FTransform(FAshfallCombatData::ActorRotationForUnityYaw(S.YawUnity), FAshfallUnitySpace::PositionToUnreal(S.PositionUnity)), Params);
		if (!D) continue;
		if (!D->Configure(S.DroidId)) UE_LOG(LogTemp, Warning, TEXT("Ashfall combat: droid %s has no imported mesh or data"), *S.DroidId);
		D->Bind(P, this, S.PositionUnity, S.YawUnity);
		D->Killed.AddUObject(this, &AAshfallDroidEncounter::OnKilled);
		D->Alerted.AddUObject(this, &AAshfallDroidEncounter::CallPack);
		Live.Add(D);
	}
	Created.Broadcast(this);
}

void AAshfallDroidEncounter::CallPack(AAshfallDroid* Caller)
{
	if (!Caller || PackRadius <= 0.f) return;
	const UWorld* World = GetWorld();
	for (const TWeakObjectPtr<AAshfallDroid>& W : Live)
	{
		AAshfallDroid* D = W.Get();
		if (!D || D == Caller || D->IsParked() || !D->IsAliveDroid() || D->Engaged()) continue;
		const FVector CallerFeet = Caller->GetFeetLocation();
		const FVector DroidFeet = D->GetFeetLocation();
		const float Dist = float(FVector::Dist(DroidFeet, CallerFeet) / 100.0);
		if (Dist > PackRadius) continue;
		bool bClear = true;
		if (World)
		{
			FCollisionQueryParams Params(SCENE_QUERY_STAT(AshfallPackSight), false, Caller);
			Params.AddIgnoredActor(D);
			bClear = !World->LineTraceTestByObjectType(CallerFeet + FVector(0.0, 0.0, 120.0),
				DroidFeet + FVector(0.0, 0.0, 120.0), FCollisionObjectQueryParams(ECC_WorldStatic), Params);
		}
		D->JoinFight(FAshfallEncounterRules::PackCallDelay(Dist, PackRadius, PackDelay, FMath::FRand(), bClear));
	}
}

void AAshfallDroidEncounter::OnKilled(AAshfallDroid*)
{
	if (Remaining() == 0)
	{
		ClearedAt = float(GetWorld() ? GetWorld()->GetTimeSeconds() : 0.0);
		WasCleared.Broadcast(this);
	}
}

void AAshfallDroidEncounter::OnPlayerDowned()
{
	for (const TWeakObjectPtr<AAshfallDroid>& D : Live) { if (D.IsValid()) D->ResetToHome(false); }
}

void AAshfallDroidEncounter::ReformNow()
{
	if (!bSpawned) return;
	AwayFor = 0.f;
	ClearedAt = 0.f;
	for (const TWeakObjectPtr<AAshfallDroid>& W : Live)
	{
		if (W.IsValid()) W->ResetToHome(true);
	}
}

void AAshfallDroidEncounter::Park(bool bFar)
{
	UAshfallPlayerCombat* P = Player();
	if (bFar == bParked)
	{
		if (bParked)
		{
			for (const TWeakObjectPtr<AAshfallDroid>& D : Live)
			{
				if (D.IsValid() && !D->IsParked() && D->IsAliveDroid()) { D->SetParked(true); ParkedSet.Add(D); }
			}
		}
		return;
	}
	if (bFar)
	{
		for (const TWeakObjectPtr<AAshfallDroid>& D : Live) { if (D.IsValid() && D->IsAliveDroid() && D->Engaged()) return; }
	}
	else if (P)
	{
		const AAshfallCharacter* Ch = Cast<AAshfallCharacter>(P->GetOwner());
		const FVector PlayerFeet = Ch ? Ch->GetFeetLocation() : FVector::ZeroVector;
		const double UnparkCm = double(FAshfallEncounterRules::UnparkDistance(ParkBeyond, 15.f)) * 100.0;
		if (FVector::DistSquared(PlayerFeet, GetActorLocation()) > UnparkCm * UnparkCm) return;
	}
	bParked = bFar;
	if (bFar)
	{
		for (const TWeakObjectPtr<AAshfallDroid>& D : Live) { if (D.IsValid() && !D->IsParked() && D->IsAliveDroid()) { D->SetParked(true); ParkedSet.Add(D); } }
	}
	else
	{
		for (const TWeakObjectPtr<AAshfallDroid>& D : ParkedSet) { if (D.IsValid()) D->SetParked(false); }
		ParkedSet.Reset();
	}
}

void AAshfallDroidEncounter::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	if (bActivatePending) Activate();
	UAshfallPlayerCombat* P = Player();
	if (!P) return;
	const AAshfallCharacter* Ch = Cast<AAshfallCharacter>(P->GetOwner());
	const FVector PlayerPos = Ch ? Ch->GetFeetLocation() : FVector::ZeroVector;
	const double D2Cm = FVector::DistSquared(PlayerPos, GetActorLocation());
	const double ActivateWithinCm = double(ActivateWithin) * 100.0;
	const double ParkBeyondCm = double(ParkBeyond) * 100.0;
	if (!bSpawned && ActivateWithin > 0.f && (!bRequirePistol || P->HasPistol()) && D2Cm < ActivateWithinCm * ActivateWithinCm) Activate();
	if (bSpawned && ParkBeyond > 0.f) Park(D2Cm > ParkBeyondCm * ParkBeyondCm);
	if (RespawnSeconds <= 0.f || !Cleared()) { AwayFor = 0.f; return; }
	const bool bAway = FMath::Sqrt(D2Cm) >= double(RespawnClearance) * 100.0;
	AwayFor = bAway ? AwayFor + DeltaSeconds : 0.f;
	const float Now = float(GetWorld()->GetTimeSeconds());
	if (!FAshfallEncounterRules::ShouldReform(RespawnSeconds, Now - ClearedAt, bAway, AwayFor, AwaySeconds)) return;
	AwayFor = 0.f;
	for (const TWeakObjectPtr<AAshfallDroid>& W : Live) { if (W.IsValid()) W->ResetToHome(true); }
}
