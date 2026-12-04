#include "Combat/AshfallPlayerCombat.h"

#include "Combat/AshfallBurnRules.h"
#include "Combat/AshfallCombatData.h"
#include "Combat/AshfallCombatFx.h"
#include "Combat/AshfallCombatPlaces.h"
#include "Combat/AshfallDroid.h"
#include "Combat/AshfallFirstPersonViewModel.h"
#include "Combat/AshfallHealthComponent.h"
#include "Core/AshfallUnitySpace.h"
#include "Game/AshfallCarryMounts.h"
#include "Game/AshfallCharacterModel.h"
#include "Game/AshfallCraftingModel.h"
#include "Game/AshfallCraftingText.h"
#include "Game/AshfallLatticeModel.h"
#include "Game/AshfallSessionSubsystem.h"
#include "Game/AshfallWeaponLoadout.h"
#include "Interact/AshfallInteractHooks.h"
#include "Loot/AshfallLootDrops.h"
#include "Player/AshfallCharacter.h"
#include "Player/AshfallPlayerController.h"
#include "UI/AshfallSettings.h"
#include "Camera/PlayerCameraManager.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "InputCoreTypes.h"
#include UE_INLINE_GENERATED_CPP_BY_NAME(AshfallPlayerCombat)

namespace AshfallPlayerCombatLocal
{
	const TCHAR* const RifleId = TEXT("weapon_field_rifle");

	FTransform UnityLocalToUnreal(const TSharedPtr<FJsonObject>& T)
	{
		using FD = FAshfallCombatData;
		const FVector P = FD::Vec3(T, TEXT("position"));
		const FQuat Q = FD::Quat(T, TEXT("rotation"));
		const FVector S = FD::Vec3(T, TEXT("scale"), FVector::OneVector);
		return FTransform(FAshfallUnitySpace::RotationToUnreal(Q), FAshfallUnitySpace::PositionToUnreal(P), S);
	}

	float Angle(const FVector& A, const FVector& B)
	{
		const double Den = A.Size() * B.Size();
		if (Den < 1e-12) return 0.f;
		return float(FMath::RadiansToDegrees(FMath::Acos(FMath::Clamp(FVector::DotProduct(A, B) / Den, -1.0, 1.0))));
	}
}

UAshfallPlayerCombat::UAshfallPlayerCombat()
{
	PrimaryComponentTick.bCanEverTick = true;
	PrimaryComponentTick.TickGroup = TG_PostPhysics;
}

TArray<TWeakObjectPtr<UPrimitiveComponent>>& UAshfallPlayerCombat::ShotIgnores()
{
	static TArray<TWeakObjectPtr<UPrimitiveComponent>> List;
	return List;
}

namespace AshfallPlayerCombatLocal
{
	void IgnoreTargetColliders(FCollisionQueryParams& Params)
	{
		for (const TWeakObjectPtr<UPrimitiveComponent>& C : UAshfallPlayerCombat::ShotIgnores()) { if (C.IsValid()) Params.AddIgnoredComponent(C.Get()); }
	}
}

UAshfallPlayerCombat* UAshfallPlayerCombat::Find(const UWorld* World)
{
	if (!World) return nullptr;
	for (TActorIterator<AAshfallCharacter> It(const_cast<UWorld*>(World)); It; ++It)
	{
		if (UAshfallPlayerCombat* C = It->FindComponentByClass<UAshfallPlayerCombat>()) return C;
	}
	return nullptr;
}

void UAshfallPlayerCombat::Setup(AAshfallCharacter* InCharacter, UAshfallHealthComponent* InHealth)
{
	using FD = FAshfallCombatData;
	Character = InCharacter;
	Health = InHealth;
	const TSharedPtr<FJsonObject> F = FAshfallCombatData::Get().PlayerCombatFields();
	FallbackDamage = FD::Num(F, TEXT("damage"), FallbackDamage); FallbackRange = FD::Num(F, TEXT("range"), FallbackRange);
	FallbackSpread = FD::Num(F, TEXT("spread"), FallbackSpread); FallbackInterval = FD::Num(F, TEXT("fireInterval"), FallbackInterval);
	FallbackNanoMax = FD::Num(F, TEXT("nanoMax"), FallbackNanoMax); FallbackNanoPerShot = FD::Num(F, TEXT("nanoPerShot"), FallbackNanoPerShot);
	FallbackNanoRegen = FD::Num(F, TEXT("nanoRegen"), FallbackNanoRegen); FallbackRecoil = FD::Num(F, TEXT("recoil"), FallbackRecoil);
	FallbackAimAssist = FD::Num(F, TEXT("aimAssistDegrees"), FallbackAimAssist);
	NanoRegenDelay = FD::Num(F, TEXT("nanoRegenDelay"), NanoRegenDelay); AimMoveScale = FD::Num(F, TEXT("aimMoveScale"), AimMoveScale);
	CityEdgeX = FD::Num(F, TEXT("cityEdgeX"), CityEdgeX); TracerSeconds = FD::Num(F, TEXT("tracerSeconds"), TracerSeconds);
	MuzzleOffset = FD::Vec3(F, TEXT("muzzleOffset"), MuzzleOffset);
	RecoilDegreesPerPoint = FD::Num(F, TEXT("recoilDegreesPerPoint"), RecoilDegreesPerPoint);
	RecoilRecoverFraction = FD::Num(F, TEXT("recoilRecoverFraction"), RecoilRecoverFraction);
	RecoilRecoverSeconds = FD::Num(F, TEXT("recoilRecoverSeconds"), RecoilRecoverSeconds);
	const TArray<TSharedPtr<FJsonValue>> PC = FAshfallCombatData::Get().WorldArray(TEXT("playerCombat"));
	if (PC.Num() > 0)
	{
		const TSharedPtr<FJsonObject> R = FD::Obj(PC[0]->AsObject(), TEXT("respawn"));
		PostRespawn = FD::Vec3(R, TEXT("position"), PostRespawn);
		PostYaw = FAshfallCombatData::UnityYawOf(FD::Quat(R, TEXT("rotation")));
	}
	// The player's Health (scene values: max 100, regen 8/s after 4 s, aim point 1.2 m, not an aim target).
	Health->bAimTarget = false;
	Health->AimOffsetUnity = FVector(0, 1.2, 0);
	Health->Health.RegenPerSecond = 8.f;
	Health->Health.RegenDelay = 4.f;
	Health->Health.AdjustIncomingDamage = [this](float In) { return MitigateDamage(In); };
	Health->Health.Damaged.AddUObject(this, &UAshfallPlayerCombat::OnDamaged);
	Health->Health.Died.AddUObject(this, &UAshfallPlayerCombat::OnDied);
	LoadSounds();
	Nano = Stats().NanoMax;
}

void UAshfallPlayerCombat::EndPlay(const EEndPlayReason::Type Reason)
{
	if (Health) { Health->Health.Damaged.RemoveAll(this); Health->Health.Died.RemoveAll(this); Health->Health.AdjustIncomingDamage = nullptr; }
	Super::EndPlay(Reason);
}

void UAshfallPlayerCombat::LoadSounds()
{
	using FD = FAshfallCombatData;
	const TSharedPtr<FJsonObject> A = FAshfallCombatData::Get().PlayerAudio();
	ShotClip = FAshfallCombatSound::Load(FD::Str(A, TEXT("shotClip"))); EmptyClip = FAshfallCombatSound::Load(FD::Str(A, TEXT("emptyClip")));
	HurtClip = FAshfallCombatSound::Load(FD::Str(A, TEXT("hurtClip"))); DrawClip = FAshfallCombatSound::Load(FD::Str(A, TEXT("drawClip")));
	ShotMech = FAshfallCombatSound::LoadAll(A, TEXT("shotMech")); ShotBody = FAshfallCombatSound::LoadAll(A, TEXT("shotBody")); ShotTail = FAshfallCombatSound::LoadAll(A, TEXT("shotTail"));
	EmptyClips = FAshfallCombatSound::LoadAll(A, TEXT("emptyClips")); DrawClips = FAshfallCombatSound::LoadAll(A, TEXT("drawClips")); HolsterClips = FAshfallCombatSound::LoadAll(A, TEXT("holsterClips"));
	MechGain = FD::Num(A, TEXT("mechGain"), MechGain); BodyGain = FD::Num(A, TEXT("bodyGain"), BodyGain); TailGain = FD::Num(A, TEXT("tailGain"), TailGain);
	CloseMechScale = FD::Num(A, TEXT("closeMechScale"), CloseMechScale); CloseTailScale = FD::Num(A, TEXT("closeTailScale"), CloseTailScale);
	const TArray<TSharedPtr<FJsonValue>>* Sets = nullptr;
	if (A.IsValid() && A->TryGetArrayField(TEXT("weaponSounds"), Sets))
	{
		for (const TSharedPtr<FJsonValue>& V : *Sets)
		{
			const TSharedPtr<FJsonObject> S = V->AsObject();
			if (FD::Str(S, TEXT("weaponId")) != AshfallPlayerCombatLocal::RifleId) continue;
			RifleMech = FAshfallCombatSound::LoadAll(S, TEXT("mech")); RifleBody = FAshfallCombatSound::LoadAll(S, TEXT("body")); RifleTail = FAshfallCombatSound::LoadAll(S, TEXT("tail"));
			RifleEmpty = FAshfallCombatSound::LoadAll(S, TEXT("empty")); RifleDraw = FAshfallCombatSound::LoadAll(S, TEXT("draw")); RifleHolster = FAshfallCombatSound::LoadAll(S, TEXT("holster"));
			RifleMechGain = FD::Num(S, TEXT("mechGain"), RifleMechGain); RifleBodyGain = FD::Num(S, TEXT("bodyGain"), RifleBodyGain); RifleTailGain = FD::Num(S, TEXT("tailGain"), RifleTailGain);
			RifleBurstTailScale = FD::Num(S, TEXT("burstTailScale"), RifleBurstTailScale); RiflePitch = FD::Vec2(S, TEXT("pitch"), RiflePitch);
		}
	}
}

// ------------------------------------------------------------------------------------------------ queries

FAshfallSessionCore* UAshfallPlayerCombat::Core() const
{
	UAshfallSessionSubsystem* S = UAshfallSessionSubsystem::Get(GetWorld());
	return S && S->GetCore().IsReady() ? &S->GetCore() : nullptr;
}

void UAshfallPlayerCombat::Notify(const FString& Text, const FString& Speaker) const
{
	if (FAshfallSessionCore* C = Core()) C->Notify(Text, Speaker);
}

float UAshfallPlayerCombat::Now() const { return GetWorld() ? float(GetWorld()->GetTimeSeconds()) : 0.f; }
bool UAshfallPlayerCombat::IsAlive() const { return Health && Health->Alive(); }
bool UAshfallPlayerCombat::InBerms() const { return FeetUnity().X < CityEdgeX; }

FVector UAshfallPlayerCombat::FeetUnity() const
{
	const AAshfallCharacter* C = Character.Get();
	return C ? FAshfallUnitySpace::PositionToUnity(C->GetFeetLocation()) : FVector::ZeroVector;
}

FVector UAshfallPlayerCombat::AimPointUnity() const { return FeetUnity() + FVector(0, 1.2, 0); }

FAshfallWeaponLoadout* UAshfallPlayerCombat::Loadout() const
{
	FAshfallSessionCore* C = Core();
	if (!C || !C->Crafting() || !C->Character()) return nullptr;
	const FAshfallCraftWeapon* W = C->Crafting()->FindWeapon(C->Character()->Equipped(ActiveSlotValue));
	return W ? C->Crafting()->GetLoadout(W->Id) : &C->Crafting()->Loadout();
}

FAshfallWeaponStats UAshfallPlayerCombat::Stats() const
{
	FAshfallSessionCore* C = Core();
	if (const FAshfallWeaponLoadout* L = Loadout()) return L->WithCharacter(C ? C->Character() : nullptr);
	FAshfallWeaponStats S = FAshfallWeaponStats::ScrapPistol();
	S.Damage = FallbackDamage; S.FireInterval = FallbackInterval; S.Range = FallbackRange; S.Recoil = FallbackRecoil; S.NanoMax = FallbackNanoMax;
	S.NanoPerShot = FallbackNanoPerShot; S.NanoRegen = FallbackNanoRegen; S.AimAssist = FallbackAimAssist; S.Spread = FallbackSpread;
	return FAshfallWeaponStatPipeline::ApplyCharacter(S, C ? C->Character() : nullptr);
}

bool UAshfallPlayerCombat::Automatic() const
{
	const FAshfallWeaponLoadout* L = Loadout();
	return L && L->WeaponId() == AshfallPlayerCombatLocal::RifleId;
}

bool UAshfallPlayerCombat::ActiveWeaponUsesAmmo() const
{
	const FAshfallWeaponLoadout* L = Loadout();
	return L ? FAshfallBermsBallistics::UsesBallisticAmmo(L->WeaponId()) : RifleActive();
}

float UAshfallPlayerCombat::EffectiveArmourPenetration() const
{
	FAshfallSessionCore* C = Core();
	const int32 Count = C ? C->Shop().Quantity(FAshfallBermsBallistics::ItemIdFor(ActiveAmmoKind)) : 0;
	return Stats().ArmourPenetration + (ActiveWeaponUsesAmmo() && Count > 0 ? FAshfallBermsBallistics::ArmourPenBonusFor(ActiveAmmoKind) : 0.f);
}

FAshfallPlayerProfile UAshfallPlayerCombat::Profile() const
{
	FAshfallPlayerProfile P;
	P.Stats = Stats();
	P.Health = Health ? Health->Max() : 100.f;
	P.NanoRegenDelay = NanoRegenDelay;
	FAshfallSessionCore* C = Core();
	const FAshfallCharacterModel* Model = C ? C->Character() : nullptr;
	P.Level = Model ? Model->Level() : 1;
	P.Mitigate = [Model](float In) { return FAshfallPlayerDamage::ComputePhysicalDamage(Model, In); };
	return P;
}

bool UAshfallPlayerCombat::SelectWeapon(const FString& Slot)
{
	FAshfallSessionCore* C = Core();
	if ((Slot != TEXT("primary") && Slot != TEXT("secondary")) || !C || !C->Character() || !C->Crafting()) return false;
	const FAshfallCraftWeapon* W = C->Crafting()->FindWeapon(C->Character()->Equipped(Slot));
	if (!W || !C->Crafting()->GetLoadout(W->Id)) return false;
	if (ActiveSlotValue != Slot) bArmed = false;
	ActiveSlotValue = Slot;
	return true;
}

bool UAshfallPlayerCombat::OnBench(const FString& Slot) const
{
	FAshfallSessionCore* C = Core();
	if (!C || !C->Crafting() || !C->Crafting()->OpenTicket() || !C->Character()) return false;
	const FAshfallCraftWeapon* W = C->Crafting()->FindWeapon(C->Character()->Equipped(Slot));
	return W && C->Crafting()->DrawBlockedByBench(W->Id);
}

// ------------------------------------------------------------------------------------------------ damage

float UAshfallPlayerCombat::MitigateDamage(float Incoming) const
{
	if (bIncomingEnvironmental) return Incoming;
	FAshfallSessionCore* C = Core();
	const FAshfallCharacterModel* Model = C ? C->Character() : nullptr;
	if (bIncomingRanged) return FAshfallBermsBallistics::ComputeRangedPhysicalDamage(Model, Incoming);
	return FAshfallPlayerDamage::ComputePhysicalDamage(Model, Incoming);
}

bool UAshfallPlayerCombat::TakeHit(float Amount, const FVector& FromUnity)
{
	if (DodgeInvulnerable()) return false;
	return Health && Health->Damage(Amount, FromUnity);
}

bool UAshfallPlayerCombat::TakeRangedBallisticHit(float Amount, const FVector& FromUnity)
{
	if (!Health || DodgeInvulnerable()) return false;
	bIncomingRanged = true;
	const bool bOk = Health->Damage(Amount, FromUnity);
	bIncomingRanged = false;
	return bOk;
}

bool UAshfallPlayerCombat::TakeEnvironmentalHit(float Amount, const FVector& FromUnity)
{
	if (!Health || Amount <= 0.f) return false;
	bIncomingEnvironmental = true;
	const bool bOk = Health->Damage(Amount, FromUnity);
	bIncomingEnvironmental = false;
	return bOk;
}

float UAshfallPlayerCombat::Heal(float Amount)
{
	if (!Health) return 0.f;
	const float Before = Health->Current();
	if (Amount >= 0.f) Health->Health.Heal(Amount);
	else Health->Health.Drain(-Amount, 1.f);
	return Health->Current() - Before;
}

float UAshfallPlayerCombat::Recharge(float NanoAmount, float Seconds, float Bonus)
{
	const float Max = Stats().NanoMax;
	const float Before = Nano;
	Nano = FMath::Min(Max, Nano + FMath::Max(0.f, NanoAmount));
	if (Seconds > 0.f)
	{
		const bool bOverclocked = Now() < OverclockUntil;
		if (!bOverclocked || Now() + Seconds > OverclockUntil) OverclockUntil = Now() + Seconds;
		OverclockBonus = FMath::Max(0.f, bOverclocked ? FMath::Max(OverclockBonus, Bonus) : Bonus);
	}
	return Nano - Before;
}

void UAshfallPlayerCombat::RestoreHealth()
{
	if (Health) Health->Health.Restore();
}

void UAshfallPlayerCombat::OnDamaged(float Amount, const FVector& From)
{
	FAshfallSessionCore* C = Core();
	const bool bRanged = bIncomingRanged;
	const bool bExposed = bRanged && FAshfallBermsBallistics::IsExposedToRanged(C ? C->Character() : nullptr);
	if (bExposed) ++ExposedHits;
	if (HurtClip) FAshfallCombatSound::Play2D(this, HurtClip, bExposed ? 1.f : .9f, bRanged ? (bExposed ? .88f : 1.18f) : 1.f);
	const FAshfallSettings& Settings = FAshfallSettings::Get();
	if (bRanged && !Settings.bReducedMotion)
	{
		const float Side = FMath::FRand() < .5f ? -1.f : 1.f;
		if (bExposed) Kick.Add(FAshfallBermsBallistics::ExposedHitKickDegrees, Side * FAshfallBermsBallistics::ExposedHitSideKickDegrees, .65f, FAshfallBermsBallistics::ExposedHitRecoverSeconds, .15f);
		else Kick.Add(FAshfallBermsBallistics::ArmouredHitKickDegrees, Side * FAshfallBermsBallistics::ArmouredHitSideKickDegrees, .8f, FAshfallBermsBallistics::ArmouredHitRecoverSeconds, 0.f);
	}
	Impulse.Add(FAshfallImpulseState::ForDamage(Amount, Health ? Health->Max() : 100.f, .22f, 1.1f));
}

void UAshfallPlayerCombat::OnDied()
{
	++Downs;
	bArmed = false;
	AAshfallCharacter* Ch = Character.Get();
	const FVector Where = FeetUnity();
	LastDownedAt = Where.ToString();
	// the nearest Warden waystation the player has found, else the gate post
	TArray<AAshfallWardenWaystation*> Stations = AAshfallWardenWaystation::AllIn(GetWorld());
	TArray<FAshfallRespawnCandidate> Candidates;
	for (AAshfallWardenWaystation* W : Stations) Candidates.Add({ W->PositionUnity(), W->Found() });
	const int32 Best = FAshfallKnockDown::NearestFound(Where, PostRespawn, Candidates);
	const AAshfallWardenWaystation* Station = Best != INDEX_NONE ? Stations[Best] : nullptr;
	// burn zones: what was carried outside Ward stays out there (read before the teleport)
	bool bLost = false;
	if (FAshfallSessionCore* C = Core())
	{
		FAshfallExpeditionDeath Death;
		if (FAshfallExpeditionLoss::ApplyDeath(Where.X, CityEdgeX, C->Shop(), C->Character(), C->Crafting(), C->Loot(), C->bSoldScrap, C->PrimerComplete(), Death) && Death.Lost.Num() > 0)
		{
			bLost = true;
			FAshfallLootDrops::SpawnCache(GetWorld(), Where, Death.Lost, TEXT("Dropped gear"), true);
			C->MarkDirty();
		}
		C->Notify(FAshfallKnockDown::Notice(Station ? Station->DisplayName : FString(), bLost), TEXT("Outer Berms"));
	}
	FVector SafeTo = Station ? Station->RespawnUnity : PostRespawn;
	const float Yaw = Station ? Station->RespawnYaw : PostYaw;
	if (Ch)
	{
		if (UWorld* W = GetWorld())
		{
			FHitResult GroundHit;
			FCollisionQueryParams Query(SCENE_QUERY_STAT(AshfallRespawnGround), false, Ch);
			const FVector TraceTop = FAshfallUnitySpace::PositionToUnreal(SafeTo + FVector(0.0, 1.8, 0.0));
			const FVector TraceBottom = FAshfallUnitySpace::PositionToUnreal(SafeTo - FVector(0.0, 4.0, 0.0));
			if (W->LineTraceSingleByChannel(GroundHit, TraceTop, TraceBottom, ECC_WorldStatic, Query))
			{
				SafeTo.Y = FMath::Max(SafeTo.Y, FAshfallUnitySpace::PositionToUnity(GroundHit.ImpactPoint).Y + 0.05);
			}
		}
		Ch->TeleportFeetTo(FAshfallUnitySpace::PositionToUnreal(SafeTo));
		Ch->SetActorRotation(FAshfallCombatData::ActorRotationForUnityYaw(Yaw));
	}
	Health->Health.Restore();
	Nano = Stats().NanoMax;
	OverclockUntil = -1.f;
	CombatOverchargeUntil = -99.f;
	Dodge.Reset();
	Kick.Clear();
	Downed.Broadcast();
}

// ------------------------------------------------------------------------------------------------ combat verbs

bool UAshfallPlayerCombat::TryDodge()
{
	AAshfallCharacter* Ch = Character.Get();
	UAshfallSessionSubsystem* Session = UAshfallSessionSubsystem::Get(GetWorld());
	FAshfallSessionCore* C = Core();
	if (!Ch || !Session || !C || !IsAlive() || Session->GetModal() != EAshfallModal::None) return false;
	if (InBerms() && bArmed && Nano < FAshfallCombatVerbs::DodgeNanoCost)
	{
		if (Now() > EmptyNotice) { EmptyNotice = Now() + 2.f; Notify(TEXT("Not enough nano charge to dodge.")); }
		return false;
	}
	const AAshfallPlayerController* PC = Cast<AAshfallPlayerController>(Ch->GetController());
	const FVector2D MoveVec = PC ? FVector2D(
		(PC->IsInputKeyDown(EKeys::D) ? 1.f : 0.f) - (PC->IsInputKeyDown(EKeys::A) ? 1.f : 0.f),
		(PC->IsInputKeyDown(EKeys::W) ? 1.f : 0.f) - (PC->IsInputKeyDown(EKeys::S) ? 1.f : 0.f)) : FVector2D::ZeroVector;
	const FRotator ViewRot(0.0, FAshfallUnitySpace::YawToUnreal(Ch->GetViewYaw()), 0.0);
	const FVector FwdUnity = FAshfallUnitySpace::DirectionToUnity(ViewRot.Vector());
	const FVector DirUnity = FAshfallCombatVerbs::DodgeDirection(MoveVec, FwdUnity);
	if (!Dodge.TryStart(Now(), DirUnity)) return false;
	if (InBerms() && bArmed)
	{
		Nano = FMath::Max(0.f, Nano - FAshfallCombatVerbs::DodgeNanoCost);
		LastShotTime = Now();
	}
	++Dodges;
	Impulse.Add(FAshfallImpulseState::ForVerb(EAshfallCombatVerbKind::Dodge, .2f, .28f, .36f, .24f));
	if (DrawClip) FAshfallCombatSound::Play2D(this, DrawClip, .45f);
	return true;
}

bool UAshfallPlayerCombat::TryShove()
{
	AAshfallCharacter* Ch = Character.Get();
	if (!Ch || !bArmed || !InBerms() || !IsAlive() || Now() < ShoveReadyAt) return false;
	ShoveReadyAt = Now() + FAshfallCombatVerbs::ShoveCooldown;
	const FRotator ViewRot(0.0, FAshfallUnitySpace::YawToUnreal(Ch->GetViewYaw()), 0.0);
	const FVector FwdUnity = FAshfallUnitySpace::DirectionToUnity(ViewRot.Vector());
	const FVector Me = FeetUnity();
	int32 HitCount = 0;
	for (AAshfallDroid* D : AAshfallDroid::ActiveIn(GetWorld()))
	{
		if (!D || !D->IsAliveDroid()) continue;
		const FVector Pos = D->PositionUnity();
		if (!FAshfallCombatVerbs::InShoveCone(Me, FwdUnity, Pos)) continue;
		D->ApplyShove(Pos - Me, FAshfallCombatVerbs::ShoveKnockback, FAshfallCombatVerbs::ShoveStaggerSeconds, FAshfallCombatVerbs::ShoveDamage);
		++HitCount;
	}
	++Shoves;
	Kick.Add(HitCount > 0 ? 3.5f : 1.8f, 0.f, .55f, .16f);
	Impulse.Add(FAshfallImpulseState::ForVerb(EAshfallCombatVerbKind::Shove, .2f, .28f, .36f, .24f));
	if (DrawClip) FAshfallCombatSound::Play2D(this, DrawClip, HitCount > 0 ? .85f : .55f);
	return true;
}

bool UAshfallPlayerCombat::TryNanoEmp()
{
	FAshfallSessionCore* C = Core();
	if (!C || !bArmed || !InBerms() || !IsAlive() || Now() < EmpReadyAt) return false;
	if (C->Device() && !C->Device()->Online(FAshfallLatticeModel::EmpPulse)) return false;
	const float Reduction = C->Character() ? FMath::Clamp(C->Character()->Stat(TEXT("nanoCostReduction")), 0.f, .75f) : 0.f;
	const float Cost = FAshfallCombatVerbs::EmpNanoCost * (1.f - Reduction);
	if (Nano < Cost)
	{
		if (Now() > EmptyNotice) { EmptyNotice = Now() + 2.f; Notify(FString::Printf(TEXT("Need %.0f nano charge for EMP Disruptor."), Cost)); }
		return false;
	}
	const float CpuSpeed = C->Character() ? FMath::Max(1.f, C->Character()->Stat(TEXT("latticeCpuSpeed"))) : 1.f;
	Nano -= Cost;
	LastShotTime = Now();
	EmpReadyAt = Now() + FAshfallCombatVerbs::EmpCooldown / CpuSpeed;
	const FVector Me = FeetUnity();
	int32 Affected = 0;
	for (AAshfallDroid* D : AAshfallDroid::ActiveIn(GetWorld()))
	{
		if (!D || !D->IsAliveDroid()) continue;
		if (!FAshfallCombatVerbs::InEmpRadius(Me, D->PositionUnity())) continue;
		D->ApplyEmp(FAshfallCombatVerbs::EmpStunSeconds, FAshfallCombatVerbs::EmpArmourStripFraction, FAshfallCombatVerbs::EmpArmourStripSeconds);
		++Affected;
	}
	++EmpPulses;
	if (AAshfallCharacter* Ch = Character.Get())
	{
		AAshfallCombatFx::Sparks(GetWorld(), Ch->GetActorLocation() + FVector(0, 0, 20.0), FVector::UpVector, FLinearColor(.4f, 3.f, 4.f), 18);
	}
	Kick.Add(2.8f, 0.f, .5f, .22f);
	Impulse.Add(FAshfallImpulseState::ForVerb(EAshfallCombatVerbKind::Emp, .2f, .28f, .36f, .24f));
	FAshfallCombatSound::Play2D(this, ShotClip, .65f);
	Notify(Affected > 0
		? FString::Printf(TEXT("EMP Disruptor pulsed — %d droid%s stunned and armour stripped."), Affected, Affected == 1 ? TEXT("") : TEXT("s"))
		: TEXT("EMP Disruptor pulsed (no droids in range)."));
	return true;
}

bool UAshfallPlayerCombat::TryNanoOvercharge()
{
	FAshfallSessionCore* C = Core();
	if (!C || !bArmed || !InBerms() || !IsAlive() || Now() < OverchargeReadyAt) return false;
	if (C->Device() && !C->Device()->Online(FAshfallLatticeModel::NanoOvercharge)) return false;
	const float Reduction = C->Character() ? FMath::Clamp(C->Character()->Stat(TEXT("nanoCostReduction")), 0.f, .75f) : 0.f;
	const float Cost = FAshfallCombatVerbs::OverchargeNanoCost * (1.f - Reduction);
	if (Nano < Cost)
	{
		if (Now() > EmptyNotice) { EmptyNotice = Now() + 2.f; Notify(FString::Printf(TEXT("Need %.0f nano charge for Nano Overcharge."), Cost)); }
		return false;
	}
	bool bEye = false;
	if (FAshfallCharacterModel* Model = C->Character())
	{
		FString Why;
		const FAshfallCharacterEquipment* Eye = Model->Equipment(Model->Equipped(TEXT("implant_eye")));
		bEye = Eye && Eye->OpticCombatLink && Model->IsOperating(TEXT("implant_eye"), Why);
	}
	const float CpuSpeed = C->Character() ? FMath::Max(1.f, C->Character()->Stat(TEXT("latticeCpuSpeed"))) : 1.f;
	const float Dur = FAshfallCombatVerbs::OverchargeSeconds(bEye);
	Nano -= Cost;
	LastShotTime = Now();
	CombatOverchargeUntil = Now() + Dur;
	OverchargeReadyAt = Now() + FAshfallCombatVerbs::OverchargeCooldown / CpuSpeed;
	++Overcharges;
	Impulse.Add(FAshfallImpulseState::ForVerb(EAshfallCombatVerbKind::Overcharge, .2f, .28f, .36f, .24f));
	if (DrawClip) FAshfallCombatSound::Play2D(this, DrawClip, .75f);
	Notify(bEye
		? FString::Printf(TEXT("Nano Overcharge + Optic Suite active (%.0f s): +armour pen, +fire rate, wider optic lock."), Dur)
		: TEXT("Nano Overcharge active (6 s): +armour pen, +fire rate, +20% damage."));
	return true;
}

// ------------------------------------------------------------------------------------------------ draw / fire

void UAshfallPlayerCombat::GivePistol()
{
	if (FAshfallSessionCore* C = Core())
	{
		FAshfallCharacterModel* Model = C->Character();
		if (Model && Model->Equipped(TEXT("secondary")) != FName(TEXT("scrap_pistol")) && C->Shop().Quantity(FName(TEXT("scrap_pistol"))) == 0)
		{
			FString Reason;
			if (!Model->TryGrantEquipped(FName(TEXT("scrap_pistol")), TEXT("secondary"), Reason)) UE_LOG(LogTemp, Warning, TEXT("Pistol reward could not grant equipment: %s"), *Reason);
		}
		C->MarkDirty();
	}
	bHasPistol = true;
	Nano = Stats().NanoMax;
	// Unity CarryKit.GrantHolster: the holster that comes with the pistol, once (flag carry:holster), into a free belt
	// holster socket, else into the pack.
	if (FAshfallSessionCore* C = Core())
	{
		FAshfallCharacterModel* Model = C->Character();
		const FName Holster(TEXT("belt_holster"));
		if (Model && !C->HasFlag(TEXT("carry:holster")) && Model->Modification(Holster))
		{
			if (C->Carry().WeaponReady(TEXT("secondary")) && !Model->Equipped(TEXT("secondary")).IsNone()) C->SetFlag(TEXT("carry:holster"));
			else
			{
				int32 Socket = INDEX_NONE;
				const TArray<FAshfallCharacterModificationSocket> Sockets = Model->ModificationSockets(TEXT("belt"));
				for (int32 I = 0; I < Sockets.Num(); ++I) { if (Sockets[I].Type == TEXT("belt_holster") && Model->InstalledModification(TEXT("belt"), I).IsNone()) { Socket = I; break; } }
				FString Reason;
				const bool bInPack = C->Shop().Spec(Holster) && C->Shop().TryApply({ TPair<FName, int32>(Holster, 1) }, 0, Reason);
				const bool bFitted = bInPack && Socket != INDEX_NONE && Model->TryInstallModification(TEXT("belt"), Socket, Holster, Reason);
				if (bInPack)
				{
					C->SetFlag(TEXT("carry:holster"));
					C->Notify(bFitted ? TEXT("A belt holster came with the pistol and is on your belt.") : TEXT("A belt holster came with the pistol. It is in your pack: fit it to a belt to draw the pistol."), TEXT("Field Pack"));
				}
			}
		}
	}
}

void UAshfallPlayerCombat::RestorePistol(bool bCarried)
{
	bHasPistol = bCarried;
	bArmed = false;
	if (bCarried)
	{
		if (FAshfallSessionCore* C = Core())
		{
			FAshfallCharacterModel* Model = C->Character();
			if (Model && Model->Equipped(TEXT("secondary")) != FName(TEXT("scrap_pistol")) && C->Shop().Quantity(FName(TEXT("scrap_pistol"))) == 0)
			{
				FString Reason;
				Model->TryGrantEquipped(FName(TEXT("scrap_pistol")), TEXT("secondary"), Reason);
			}
		}
	}
	Nano = Stats().NanoMax;
}

void UAshfallPlayerCombat::ToggleDraw(const FString& InSlot)
{
	const FString Slot = InSlot == TEXT("sidearm") ? FString(TEXT("secondary")) : InSlot;
	UAshfallSessionSubsystem* Session = UAshfallSessionSubsystem::Get(GetWorld());
	FAshfallSessionCore* C = Core();
	if (!Session || !C || Session->GetModal() != EAshfallModal::None) return;
	if (!bHasPistol) { Notify(TEXT("Complete the field primer before drawing a weapon.")); return; }
	FAshfallCharacterModel* Model = C->Character();
	if (Model && Model->Equipped(Slot).IsNone())
	{
		Notify(Slot == TEXT("primary") ? TEXT("No rifle equipped. Fit one in your loadout first.") : TEXT("Equip a weapon in your loadout first."));
		return;
	}
	if (!bArmed && !InBerms()) { Notify(TEXT("Wardens keep weapons holstered inside the walls."), TEXT("Ward")); return; }
	if (!bArmed && Model && !C->Carry().WeaponReady(Slot))
	{
		Notify(FString::Printf(TEXT("Your %s is packed away. Fit %s in your loadout to carry it ready."), Slot == TEXT("primary") ? TEXT("rifle") : TEXT("sidearm"),
			*FAshfallCarryMounts::Needs(Model->Data(), Model->Equipped(Slot))), TEXT("Field Pack"));
		return;
	}
	if (!bArmed && OnBench(Slot)) { Notify(TEXT("That weapon is on the bench. Finish or abandon the bench job first."), TEXT("Field Pack")); return; }
	if (Slot != ActiveSlotValue)
	{
		if (!SelectWeapon(Slot)) { Notify(Slot == TEXT("primary") ? TEXT("That rifle has no field pattern yet.") : TEXT("That weapon has no field pattern yet.")); return; }
		if (!InBerms()) return;
		bArmed = true;
	}
	else bArmed = !bArmed;
	const TArray<USoundBase*>& Own = RifleActive() ? (bArmed ? RifleDraw : RifleHolster) : (bArmed ? DrawClips : HolsterClips);
	USoundBase* Clip = Own.Num() > 0 ? Pick(Own, LastFoley) : (bArmed ? DrawClip : nullptr);
	FAshfallCombatSound::Play2D(this, Clip, .8f);
	const FString Name = RifleActive() ? TEXT("Field rifle") : TEXT("Scrap pistol");
	Notify(bArmed ? (RifleActive() ? TEXT("Field rifle drawn. Left mouse fires (hold for bursts); hold right mouse to aim.") : TEXT("Scrap pistol drawn. Left mouse fires; hold right mouse to aim.")) : Name + TEXT(" holstered."));
}

void UAshfallPlayerCombat::HolsterForBench()
{
	bArmed = false;
}

EAshfallRifleAmmo UAshfallPlayerCombat::CycleAmmo()
{
	if (!ActiveWeaponUsesAmmo()) return EAshfallRifleAmmo::Standard;
	FAshfallSessionCore* C = Core();
	auto Qty = [C](FName Id) { return C ? C->Shop().Quantity(Id) : 0; };
	ActiveAmmoKind = FAshfallBermsBallistics::NextAmmo(ActiveAmmoKind, Qty);
	const int32 Count = Qty(FAshfallBermsBallistics::ItemIdFor(ActiveAmmoKind));
	Notify(Count > 0 ? FString::Printf(TEXT("Rifle ammo: %s (%d)."), *FAshfallBermsBallistics::DisplayName(ActiveAmmoKind), Count)
		: FString::Printf(TEXT("Rifle ammo: %s (0 in pack — standard fallback)."), *FAshfallBermsBallistics::DisplayName(ActiveAmmoKind)));
	return ActiveAmmoKind;
}

UAshfallHealthComponent* UAshfallPlayerCombat::AimAssist(const FVector& OriginUe, const FVector& ForwardUe, float MaxDistanceCm, float RangeCm, float Degrees) const
{
	UAshfallHealthComponent* Best = nullptr;
	float BestAngle = Degrees;
	UWorld* World = GetWorld();
	for (UAshfallHealthComponent* H : UAshfallHealthComponent::Targets(World))
	{
		if (!H || !H->Alive() || H == Health) continue;
		const FVector To = H->AimPointUnreal() - OriginUe;
		const float D = float(To.Size());
		if (D > RangeCm || D > MaxDistanceCm + 250.f) continue;
		const float A = AshfallPlayerCombatLocal::Angle(ForwardUe, To);
		if (A >= BestAngle) continue;
		FHitResult Block;
		FCollisionQueryParams Params(SCENE_QUERY_STAT(AshfallAimAssist), false, GetOwner());
		AshfallPlayerCombatLocal::IgnoreTargetColliders(Params);
		if (World->LineTraceSingleByChannel(Block, OriginUe, H->AimPointUnreal(), ECC_Visibility, Params) && Block.GetActor() != H->GetOwner()) continue;
		Best = H; BestAngle = A;
	}
	return Best;
}

void UAshfallPlayerCombat::Fire()
{
	UWorld* World = GetWorld();
	AAshfallCharacter* Ch = Character.Get();
	FAshfallSessionCore* C = Core();
	if (!bArmed || Now() < NextFire || !IsAlive() || !World || !Ch || !C) return;
	const FAshfallWeaponStats S = Stats();
	FAshfallWeaponLoadout* L = Loadout();
	// Condition: a jammed weapon will not fire; a worn one may misfire (nothing fired, no nano spent).
	const FAshfallConditionRules* Rules = C->Crafting() && L && L->HasCondition() ? &C->Crafting()->Condition() : nullptr;
	if (Rules)
	{
		const EAshfallShotOutcome Outcome = FAshfallWeaponCondition::BeforeShot(L, Rules, FMath::FRand());
		if (Outcome != EAshfallShotOutcome::Fire)
		{
			const TArray<USoundBase*>& Clicks = RifleActive() && RifleEmpty.Num() > 0 ? RifleEmpty : EmptyClips;
			FAshfallCombatSound::Play2D(this, Clicks.Num() > 0 ? Pick(Clicks, LastEmpty) : EmptyClip, .7f);
			if (Now() > JamNotice)
			{
				JamNotice = Now() + (Outcome == EAshfallShotOutcome::Jammed ? 3.f : 1.f);
				const FString WeaponName = RifleActive() ? TEXT("Field rifle") : TEXT("Scrap pistol");
				Notify(Outcome == EAshfallShotOutcome::Jammed
					? FString::Printf(TEXT("%s jammed. Repair it with your Field Toolkit in the field pack, or overhaul it at the workbench."), *WeaponName)
					: FString::Printf(TEXT("%s misfired. Its condition is low: repair it in the field pack."), *WeaponName));
			}
			NextFire = Now() + S.FireInterval;
			return;
		}
	}
	if (Nano < S.NanoPerShot)
	{
		const TArray<USoundBase*>& Clicks = RifleActive() && RifleEmpty.Num() > 0 ? RifleEmpty : EmptyClips;
		FAshfallCombatSound::Play2D(this, Clicks.Num() > 0 ? Pick(Clicks, LastEmpty) : EmptyClip, .7f);
		if (Now() > EmptyNotice) { EmptyNotice = Now() + 3.f; Notify(TEXT("Nano charge depleted. Hold fire to let it refill.")); }
		NextFire = Now() + S.FireInterval;
		return;
	}
	EAshfallRifleAmmo ShotAmmo = EAshfallRifleAmmo::Standard;
	bool bConsumedAmmo = false;
	if (ActiveWeaponUsesAmmo())
	{
		bool bUsingStock = false;
		ShotAmmo = FAshfallBermsBallistics::ResolveActiveAmmo(ActiveAmmoKind, [C](FName Id) { return C->Shop().Quantity(Id); }, bUsingStock);
		if (bUsingStock)
		{
			FString Reason;
			if (C->Shop().TryApply({ TPair<FName, int32>(FAshfallBermsBallistics::ItemIdFor(ShotAmmo), -1) }, 0, Reason))
			{
				bConsumedAmmo = true;
				ActiveAmmoKind = ShotAmmo;
				C->MarkDirty();
			}
		}
	}
	const bool bOvercharged = IsOvercharged();
	bool bEye = false;
	if (bOvercharged && C->Character())
	{
		FString Why;
		const FAshfallCharacterEquipment* Eye = C->Character()->Equipment(C->Character()->Equipped(TEXT("implant_eye")));
		bEye = Eye && Eye->OpticCombatLink && C->Character()->IsOperating(TEXT("implant_eye"), Why);
	}
	NextFire = Now() + S.FireInterval * (bOvercharged ? FAshfallCombatVerbs::OverchargeFireIntervalScale : 1.f);
	Nano -= S.NanoPerShot;
	++ShotsFired;
	LastShotTime = Now();
	if (Rules) L->Wear(L->WearPerShot());

	// Camera ray, starting past the boom so geometry behind the player cannot block a shot.
	const APlayerController* PC = Cast<APlayerController>(Ch->GetController());
	const APlayerCameraManager* Cam = PC ? PC->PlayerCameraManager.Get() : nullptr;
	const FVector CamPos = Cam ? Cam->GetCameraLocation() : Ch->GetActorLocation();
	const FRotator CamRot = Cam ? Cam->GetCameraRotation() : Ch->GetActorRotation();
	const FVector Fwd = CamRot.Vector();
	const FVector Origin = CamPos + Fwd * Ch->GetCameraDistance();
	const float RangeCm = S.Range * 100.f;
	const bool bMoving = Ch->GetGroundSpeed() > FAshfallWeaponBallistics::MovingSpeed;
	float Cone = FAshfallWeaponBallistics::Cone(S.Spread, S.Accuracy, bAiming, bMoving)
		* (Rules ? FAshfallWeaponCondition::SpreadScale(Rules, L->Durability()) : 1.f);
	const float Since = Now() - HeatShot;
	const float HeatScale = FAshfallWeaponFeel::ScatterScale(FAshfallWeaponFeel::Decay(HeatValue, Since));
	Cone *= HeatScale;
	HeatValue = FAshfallWeaponFeel::HeatAfterShot(HeatValue, Since, S.ScatterGrowth);
	HeatShot = Now();
	LastCone = Cone;
	const FVector2D Scatter = FVector2D(FMath::FRandRange(-1.f, 1.f), FMath::FRandRange(-1.f, 1.f)).GetSafeNormal() * FMath::Sqrt(FMath::FRand()) * Cone;
	const FQuat CamQ = CamRot.Quaternion();
	const FVector Dir = (FQuat(CamQ.GetUpVector(), FMath::DegreesToRadians(Scatter.X)) * FQuat(CamQ.GetRightVector(), FMath::DegreesToRadians(-Scatter.Y))).RotateVector(Fwd).GetSafeNormal();
	FVector End = Origin + Dir * RangeCm;
	FHitResult Hit;
	FCollisionQueryParams Params(SCENE_QUERY_STAT(AshfallShot), false, Ch);
	AshfallPlayerCombatLocal::IgnoreTargetColliders(Params);
	UAshfallHealthComponent* Target = nullptr;
	const bool bHit = World->LineTraceSingleByChannel(Hit, Origin, End, ECC_Visibility, Params);
	if (bHit)
	{
		End = Hit.ImpactPoint;
		LastShotActor = Hit.GetActor() ? Hit.GetActor()->GetName() + TEXT("/") + (Hit.GetComponent() ? Hit.GetComponent()->GetName() : FString()) : FString();
		Target = Hit.GetActor() ? Hit.GetActor()->FindComponentByClass<UAshfallHealthComponent>() : nullptr;
		if (Target == Health) Target = nullptr;
	}
	LastShotEnd = FAshfallUnitySpace::PositionToUnity(End);
	const bool bDirect = Target && Target->Alive();
	if (!Target || !Target->Alive())
	{
		if (UAshfallHealthComponent* Assisted = AimAssist(Origin, Dir, bHit ? float(Hit.Distance) : RangeCm, RangeCm, S.AimAssist)) { Target = Assisted; End = Assisted->AimPointUnreal(); }
	}
	const FVector OriginU = FAshfallUnitySpace::PositionToUnity(Origin), DirU = FAshfallUnitySpace::DirectionToUnity(Dir);
	AAshfallDroid* Droid = Target && Target->Alive() ? Cast<AAshfallDroid>(Target->GetOwner()) : nullptr;
	float WeakAt = -1.f;
	const bool bWeakHit = Droid && Droid->WeakPointTest(OriginU, DirU, bDirect ? float(Hit.Distance) / 100.f : float(FVector::Dist(Origin, End)) / 100.f, WeakAt,
		FAshfallCombatVerbs::WeakPointRadiusScale(bOvercharged, bEye));
	// recoil from the pre-kick view, a random sideways step, the weapon's recovery time
	LastKickDegrees = S.Recoil * RecoilDegreesPerPoint;
	const float SideKick = FAshfallWeaponFeel::SideKick(S.SideKick, FMath::FRand(), FMath::FRand());
	LastSideKick = SideKick;
	const float Recover = S.Recovery > 0.f ? S.Recovery : RecoilRecoverSeconds;
	Kick.Add(LastKickDegrees, SideKick, RecoilRecoverFraction, Recover);
	const float BaseRecoil = L ? L->Base().Recoil : FallbackRecoil;
	Impulse.Add((Automatic() ? .11f : .2f) * FMath::Clamp((BaseRecoil > 0.f ? S.Recoil / BaseRecoil : 1.f) * (1.f + .35f * S.SideKick), .25f, 2.f));

	// presentation: muzzle flash and light, tracer, impact sparks, layered shot
	const FVector Muzzle = MuzzleUnreal();
	AAshfallCombatFx::Flash(World, Muzzle, FLinearColor(2.95f, 5.55f, 7.59f), 11.f, .045f, 400.f, 350.f);
	AAshfallCombatFx::Tracer(World, Muzzle, End, FLinearColor(.4f, 2.7f, 2.85f), 1.6f, FMath::Max(.05f, TracerSeconds));
	AAshfallCombatFx::Sparks(World, End, (Muzzle - End).GetSafeNormal(), FLinearColor(3.f, 2.2f, 1.2f), Target ? 7 : 3);
	PlayShot();

	if (!Target || !Target->Alive()) return;
	++Hits;
	const bool bCritical = S.CriticalChance > 0.f && FMath::FRand() < FMath::Clamp(S.CriticalChance / 100.f, 0.f, 1.f);
	const float AmmoScale = bConsumedAmmo ? FAshfallBermsBallistics::DamageScaleFor(ShotAmmo) : 1.f;
	float Damage = S.Damage * (bCritical ? FMath::Max(1.f, S.CriticalMultiplier) : 1.f) * AmmoScale * (bOvercharged ? FAshfallCombatVerbs::OverchargeDamageScale : 1.f);
	const FVector EndU = FAshfallUnitySpace::PositionToUnity(End);
	const float Distance = float(FVector::Dist(FeetUnity(), EndU));
	Damage *= FAshfallWeaponBallistics::Falloff(Distance, S.Range);
	if (Droid && bConsumedAmmo && FAshfallBermsBallistics::AppliesEmpStrip(ShotAmmo))
		Droid->ApplyEmp(FAshfallBermsBallistics::EmpRoundStunSeconds, FAshfallBermsBallistics::EmpRoundStripFraction, FAshfallBermsBallistics::EmpRoundStripSeconds);
	if (Droid && Droid->Record.IsValid())
	{
		const float Armour = FAshfallCombatVerbs::StrippedArmour(Droid->ThreatArmour, Droid->EffectiveArmourStrip(Now()));
		const float Pen = S.ArmourPenetration + (bConsumedAmmo ? FAshfallBermsBallistics::ArmourPenBonusFor(ShotAmmo) : 0.f) + (bOvercharged ? FAshfallCombatVerbs::OverchargeArmourPenBonus : 0.f);
		Damage = FAshfallWeaponBallistics::ArmourReduced(Damage, Armour, Pen);
	}
	LastHitDamage = Damage; LastHitDistance = Distance;
	const FVector Point = bWeakHit ? OriginU + DirU * WeakAt : EndU;
	if (bWeakHit) { ++WeakPointHits; Droid->NoteWeakPointHit(); Droid->MarkCriticalHit(); }
	const float Before = Target->Current();
	Target->Damage(Damage, Point, bWeakHit ? Droid->WeakPointMultiplier() : 1.f);
	if (Droid) Droid->ClearCriticalMark();
	const bool bKilled = !Target->Alive();
	if (bCritical || bWeakHit) ++CriticalHits;
	LastHit.Target = Target->GetOwner() ? Target->GetOwner()->GetName() : FString();
	LastHit.Point = Point; LastHit.Dealt = FMath::Max(0.f, Before - Target->Current());
	LastHit.bCritical = bCritical || bWeakHit; LastHit.bWeakPoint = bWeakHit; LastHit.bKilled = bKilled;
	LastHit.Zone = bWeakHit ? Droid->WeakPointLabel() : FString();
	bHasLastHit = true;
	if (bKilled && Droid) AwardKill(Droid);
}

void UAshfallPlayerCombat::AwardKill(AAshfallDroid* Droid)
{
	++Kills;
	const EAshfallThreatTier Tier = FAshfallDroidThreat::Estimate(FAshfallDroidProfile::FromRecord(Droid->Record), Profile()).Tier;
	LastKillTier = Tier;
	int32 Amount = FAshfallDroidThreat::AwardFor(Droid->ThreatExperience, Tier);
	FAshfallSessionCore* C = Core();
	FAshfallCharacterModel* Model = C ? C->Character() : nullptr;
	bool bLevelled = false;
	if (Amount > 0 && Model)
	{
		const int32 Before = Model->Level();
		FString Reason;
		if (Model->GrantExperience(Amount, Reason)) { ExperienceEarned += Amount; bLevelled = Model->Level() > Before; C->MarkDirty(); }
		else Amount = 0;
	}
	else if (!Model) Amount = 0;
	if (C && Amount > 0) C->Notify(FString::Printf(TEXT("+%d experience%s"), Amount, bLevelled ? TEXT(" · level up") : TEXT("")), TEXT("Outer Berms"));
	ExperienceAwarded.Broadcast(Droid, Amount, Tier);
}

USoundBase* UAshfallPlayerCombat::Pick(const TArray<USoundBase*>& Clips, int32& Last) const
{
	if (Clips.Num() == 0) return nullptr;
	const int32 I = FAshfallCombatAudio::PickIndex(Clips.Num(), Last, FMath::FRand(), FMath::FRand());
	if (!Clips.IsValidIndex(I)) return Clips[0];
	Last = I;
	return Clips[I];
}

void UAshfallPlayerCombat::PlayShot()
{
	const AAshfallCharacter* Ch = Character.Get();
	const bool bClose = bAiming || (Ch && Ch->IsFirstPerson());
	if (RifleActive() && RifleBody.Num() > 0)
	{
		const bool bInBurst = Now() - LastSetShot < Stats().FireInterval * 1.5f;
		LastSetShot = Now();
		const float Pitch = FMath::FRandRange(RiflePitch.X, FMath::Max(RiflePitch.X, RiflePitch.Y));
		FAshfallCombatSound::Play2D(this, Pick(RifleMech, LastMech), RifleMechGain * (bClose ? CloseMechScale : 1.f), Pitch);
		FAshfallCombatSound::Play2D(this, Pick(RifleBody, LastBody), RifleBodyGain, Pitch);
		FAshfallCombatSound::Play2D(this, Pick(RifleTail, LastTail), RifleTailGain * (bClose ? CloseTailScale : 1.f) * (bInBurst ? RifleBurstTailScale : 1.f), FMath::FRandRange(.96f, 1.04f));
		return;
	}
	if (ShotBody.Num() == 0) { FAshfallCombatSound::Play2D(this, ShotClip, 1.f, FMath::FRandRange(.95f, 1.05f)); return; }
	const float Pitch = FMath::FRandRange(.97f, 1.03f);
	if (ShotMech.Num() > 0) FAshfallCombatSound::Play2D(this, Pick(ShotMech, LastMech), MechGain * (bClose ? CloseMechScale : 1.f), Pitch);
	FAshfallCombatSound::Play2D(this, Pick(ShotBody, LastBody), BodyGain, Pitch);
	if (ShotTail.Num() > 0) FAshfallCombatSound::Play2D(this, Pick(ShotTail, LastTail), TailGain * (bClose ? CloseTailScale : 1.f), FMath::FRandRange(.96f, 1.04f));
}

// ------------------------------------------------------------------------------------------------ held weapons

void UAshfallPlayerCombat::EnsureHeldWeapons()
{
	AAshfallCharacter* Ch = Character.Get();
	USkeletalMeshComponent* Body = Ch ? Ch->GetMesh() : nullptr;
	if (PistolHolder || !Body || !Body->GetSkeletalMeshAsset() || !bArmed) return;
	const TSharedPtr<FJsonObject> Ws = FAshfallCombatData::Obj(FAshfallCombatData::Get().Weapons, TEXT("weapons"));
	// nothing is attached until both meshes and their materials have finished compiling (FAshfallCombatAssets)
	FAshfallCombatAssets::Warm();
	for (const TCHAR* Key : { TEXT("ScrapPistol"), TEXT("FieldRifle") })
	{
		if (!FAshfallCombatAssets::StaticReady(FAshfallCombatAssets::Static(FAshfallCombatData::Str(FAshfallCombatData::Obj(Ws, Key), TEXT("unrealStaticMesh"))))) return;
	}
	auto Make = [&](const TCHAR* Key, TObjectPtr<USceneComponent>& Holder, TObjectPtr<USceneComponent>& Muzzle)
	{
		const TSharedPtr<FJsonObject> W = FAshfallCombatData::Obj(Ws, Key);
		Holder = NewObject<USceneComponent>(Ch, NAME_None, RF_Transient);
		Holder->SetupAttachment(Body, FName(*FAshfallCombatData::Str(W, TEXT("parentBone"), TEXT("RightHand"))));
		Holder->SetVisibility(false);
		Holder->RegisterComponent();
		Holder->SetRelativeTransform(AshfallPlayerCombatLocal::UnityLocalToUnreal(FAshfallCombatData::Obj(W, TEXT("holderLocal"))));
		UStaticMeshComponent* M = NewObject<UStaticMeshComponent>(Ch, NAME_None, RF_Transient);
		M->SetupAttachment(Holder);
		M->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		M->SetVisibility(false);
		if (UStaticMesh* SM = FAshfallCombatAssets::Static(FAshfallCombatData::Str(W, TEXT("unrealStaticMesh")))) M->SetStaticMesh(SM);
		M->RegisterComponent();
		M->SetRelativeTransform(AshfallPlayerCombatLocal::UnityLocalToUnreal(FAshfallCombatData::Obj(W, TEXT("meshLocal"))));
		Muzzle = NewObject<USceneComponent>(Ch, NAME_None, RF_Transient);
		Muzzle->SetupAttachment(Holder);
		Muzzle->RegisterComponent();
		Muzzle->SetRelativeTransform(AshfallPlayerCombatLocal::UnityLocalToUnreal(FAshfallCombatData::Obj(W, TEXT("muzzleLocal"))));
		Holder->SetVisibility(false, true);
	};
	Make(TEXT("ScrapPistol"), PistolHolder, PistolMuzzle);
	Make(TEXT("FieldRifle"), RifleHolder, RifleMuzzle);
}

void UAshfallPlayerCombat::SetFirstPersonViewModel(UAshfallFirstPersonViewModel* InFp)
{
	FirstPersonView = InFp;
}

UAshfallFirstPersonViewModel* UAshfallPlayerCombat::GetFirstPersonViewModel() const
{
	return FirstPersonView.Get();
}

void UAshfallPlayerCombat::UpdateHeldWeapon()
{
	EnsureHeldWeapons();
	const bool bFp = FirstPersonView.IsValid() && FirstPersonView->IsVisible();
	const bool bPistol = bArmed && !RifleActive() && !bFp, bRifle = bArmed && RifleActive() && !bFp;
	if (PistolHolder && PistolHolder->IsVisible() != bPistol) PistolHolder->SetVisibility(bPistol, true);
	if (RifleHolder && RifleHolder->IsVisible() != bRifle) RifleHolder->SetVisibility(bRifle, true);
}

FVector UAshfallPlayerCombat::MuzzleUnreal() const
{
	FVector FpMuzzle;
	if (FirstPersonView.IsValid() && FirstPersonView->GetMuzzleWorld(FpMuzzle)) return FpMuzzle;
	const USceneComponent* M = RifleActive() ? RifleMuzzle.Get() : PistolMuzzle.Get();
	const USceneComponent* H = RifleActive() ? RifleHolder.Get() : PistolHolder.Get();
	if (M && H && H->IsVisible()) return M->GetComponentLocation();
	const AAshfallCharacter* Ch = Character.Get();
	if (!Ch) return FVector::ZeroVector;
	const float Yaw = FAshfallCombatData::UnityYawOfActor(Ch->GetActorRotation());
	const FVector Local = FQuat(FVector(0, 1, 0), FMath::DegreesToRadians(Yaw)).RotateVector(MuzzleOffset);
	return FAshfallUnitySpace::PositionToUnreal(FeetUnity() + Local);
}

// ------------------------------------------------------------------------------------------------ per frame

void UAshfallPlayerCombat::ApplyView(float Dt)
{
	AAshfallCharacter* Ch = Character.Get();
	if (!Ch) return;
	const FAshfallSettings& Settings = FAshfallSettings::Get();
	const FVector2D K = Kick.Step(Dt);
	// shake: remove last frame's offset, add this frame's (trauma squared, off under Reduced Motion)
	Impulse.Step(Dt);
	ShakeTime += Dt * 17.f;
	const float Amp = FAshfallImpulseState::Amplitude(Impulse.Shake(), Settings.CameraShake, Settings.bReducedMotion);
	const FVector2D Shake = Amp > 1e-4f ? FVector2D(FMath::PerlinNoise1D(ShakeTime + 11.f) * 1.6f, FMath::PerlinNoise1D(ShakeTime) * 2.2f) * Amp : FVector2D::ZeroVector;
	const FVector2D Delta = K * FVector2D(1.f, 1.f) + (Shake - ShakeApplied);
	ShakeApplied = Shake;
	if (Delta.IsNearlyZero(1e-5)) return;
	// Unity pitch is positive downwards: a kick up lowers it.
	Ch->SetViewAngles(Ch->GetViewYaw() + float(Delta.X), Ch->GetViewPitch() - float(Delta.Y));
}

void UAshfallPlayerCombat::TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction)
{
	Super::TickComponent(DeltaTime, TickType, ThisTickFunction);
	AAshfallCharacter* Ch = Character.Get();
	UAshfallSessionSubsystem* Session = UAshfallSessionSubsystem::Get(GetWorld());
	FAshfallSessionCore* C = Core();
	if (!Ch || !Health || !Session || !C) return;
	const FAshfallWeaponStats S = Stats();
	// vitality follows the character's health stat (C# OnCharacterChanged)
	if (C->Character())
	{
		const float MaxHealth = C->Character()->Stat(TEXT("health"));
		if (MaxHealth > 0.f && !FMath::IsNearlyEqual(MaxHealth, Health->Max())) Health->Health.SetMaximum(MaxHealth);
	}
	if (Nano > S.NanoMax) Nano = S.NanoMax;
	if (Now() < OverclockUntil) Nano = FMath::Min(S.NanoMax, Nano + S.NanoRegen * (1.f + OverclockBonus) * DeltaTime);
	else if (Now() - LastShotTime > NanoRegenDelay) Nano = FMath::Min(S.NanoMax, Nano + S.NanoRegen * DeltaTime);

	const bool bPlay = Session->GetModal() == EAshfallModal::None;
	if (bArmed && !InBerms())
	{
		bArmed = false;
		Notify(RifleActive() ? TEXT("Back inside the walls. Field rifle holstered.") : TEXT("Back inside the walls. Scrap pistol holstered."), TEXT("Ward"));
	}
	UpdateHeldWeapon();

	// input (raw key state; see the header)
	const AAshfallPlayerController* PC = Cast<AAshfallPlayerController>(Ch->GetController());
	const bool bInputOpen = bPlay && PC && !PC->IsModalOpen() && !PC->IsCursorFreed();
	const bool bFireKey = PC && (PC->IsInputKeyDown(EKeys::LeftMouseButton) || PC->IsInputKeyDown(EKeys::F));
	const bool bAimKey = PC && PC->IsInputKeyDown(EKeys::RightMouseButton);
	const bool bCycleKey = PC && PC->IsInputKeyDown(EKeys::T);
	const bool bDodgeKey = PC && PC->IsInputKeyDown(EKeys::C);
	const bool bShoveKey = PC && PC->IsInputKeyDown(EKeys::V);
	const bool bEmpKey = PC && PC->IsInputKeyDown(EKeys::Q);
	const bool bOverchargeKey = PC && PC->IsInputKeyDown(EKeys::X);
	const bool bFireHeld = (bFireKey || bQaFire);
	if (!bInputOpen && (bFireKey || bAimKey) && !bFirePrev) ++BlockedInputs;
	bAiming = bInputOpen && bArmed && (bAimKey || bQaAim);
	Ch->SetCombatAim(bAiming, bArmed, Dodge.Active(Now()));
	if (Dodge.Active(Now()))
	{
		if (UCharacterMovementComponent* Move = Ch->GetCharacterMovement())
		{
			const FVector DashUe = FAshfallUnitySpace::DirectionToUnreal(Dodge.Direction()) * (FAshfallCombatVerbs::DodgeSpeed * 100.f);
			Move->Velocity.X = DashUe.X;
			Move->Velocity.Y = DashUe.Y;
		}
	}
	// aiming slows the walk (C# motor.SpeedScale = aimMoveScale x movement speed stat)
	if (BaseWalk < 0.f) { BaseWalk = Ch->WalkSpeed; BaseRun = Ch->RunSpeed; }
	const float MoveStat = C->Character() ? FMath::Max(.1f, C->Character()->Stat(TEXT("movementSpeed"))) : 1.f;
	const float Scale = (bAiming ? AimMoveScale : 1.f) * MoveStat * FAshfallInteractHooks::PackSpeedScale(this);
	Ch->WalkSpeed = BaseWalk * Scale;
	Ch->RunSpeed = BaseRun * Scale;

	if (bPlay && IsAlive() && FAshfallBermsBallistics::ShouldWarnUnarmouredBand2(FeetUnity().X, C->Character(), bBand2Warned))
	{
		bBand2Warned = true;
		Notify(TEXT("Ossa [Radio]: You're pushing past the Depot with no chest armour — Gunner bolts will drop you fast. Craft a Field Vest at Brann's bench."), TEXT("Warden Ossa"));
	}
	if (bInputOpen && bDodgeKey && !bDodgePrev) TryDodge();
	if (bInputOpen && bArmed)
	{
		if (InBerms())
		{
			if (bShoveKey && !bShovePrev) TryShove();
			if (bEmpKey && !bEmpPrev) TryNanoEmp();
			if (bOverchargeKey && !bOverchargePrev) TryNanoOvercharge();
		}
		if (ActiveWeaponUsesAmmo() && bCycleKey && !bCyclePrev) CycleAmmo();
		if (bFireHeld && (!bFirePrev || Automatic())) Fire();
	}
	bFirePrev = bFireHeld;
	bCyclePrev = bCycleKey;
	bDodgePrev = bDodgeKey;
	bShovePrev = bShoveKey;
	bEmpPrev = bEmpKey;
	bOverchargePrev = bOverchargeKey;
	bQaFire = false;
	if (bPlay) ApplyView(DeltaTime);
}
