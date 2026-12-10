#include "Combat/AshfallPlayerCombat.h"

#include "Combat/AshfallBurnRules.h"
#include "Combat/AshfallCombatData.h"
#include "Combat/AshfallCombatFx.h"
#include "Combat/AshfallCombatPlaces.h"
#include "Combat/AshfallDroid.h"
#include "Combat/AshfallFirstPersonViewModel.h"
#include "Combat/AshfallHealthComponent.h"
#include "Combat/AshfallReconDrone.h"
#include "Companion/AshfallPip.h"
#include "Core/AshfallUnitySpace.h"
#include "Game/AshfallCarryMounts.h"
#include "Game/AshfallCharacterModel.h"
#include "Game/AshfallCraftingModel.h"
#include "Game/AshfallCraftingText.h"
#include "Game/AshfallFieldOrders.h"
#include "Game/AshfallLatticeModel.h"
#include "Game/AshfallSessionSubsystem.h"
#include "Game/AshfallWeaponLoadout.h"
#include "Interact/AshfallInteractHooks.h"
#include "Loot/AshfallLootDrops.h"
#include "Player/AshfallCharacter.h"
#include "Player/AshfallPlayerController.h"
#include "UI/Anchor/AshfallAnchorWristRig.h"
#include "UI/AshfallSettings.h"
#include "UI/Stations/AshfallStationModels.h"
#include "UI/Stations/AshfallStations.h"
#include "Camera/PlayerCameraManager.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "InputCoreTypes.h"
#include "Materials/MaterialInterface.h"
#include UE_INLINE_GENERATED_CPP_BY_NAME(AshfallPlayerCombat)

namespace AshfallPlayerCombatLocal
{
	const TCHAR* const RifleId = TEXT("weapon_field_rifle");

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
	WeaponNano = Stats().NanoMax;
	LatticeNano = LatticeNanoMax;
}

void UAshfallPlayerCombat::EndPlay(const EEndPlayReason::Type Reason)
{
	CancelNanoCast();
	if (bShieldEffectApplied)
	{
		bShieldEffectApplied = false;
		if (FAshfallSessionCore* C = Core(); C && C->Character())
		{
			C->Character()->SetEffects(TEXT("nano:aegis"), nullptr);
		}
	}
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
	HitTickClip = FAshfallCombatSound::Load(TEXT("/Game/Ashfall/Ported/Audio/UI/hit_tick"));
	HitCritClip = FAshfallCombatSound::Load(TEXT("/Game/Ashfall/Ported/Audio/UI/hit_critical"));
	HitKillClip = FAshfallCombatSound::Load(TEXT("/Game/Ashfall/Ported/Audio/UI/hit_kill"));
	ShieldClangClip = FAshfallCombatSound::Load(TEXT("/Game/Ashfall/Ported/Audio/ElevenLabs/Combat/target_clang"));
	OverheatClip = FAshfallCombatSound::Load(TEXT("/Game/Ashfall/Ported/Audio/BurnZones/jet_tell"));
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
bool UAshfallPlayerCombat::InBerms() const
{
	const AAshfallCharacter* C = Character.Get();
	return C && (-C->GetActorLocation().X < CityEdgeX * 100.0);
}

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

int32 UAshfallPlayerCombat::ActiveAmmoCount() const
{
	if (!ActiveWeaponUsesAmmo()) return -1;
	FAshfallSessionCore* C = Core();
	return C ? C->Shop().Quantity(FAshfallBermsBallistics::ItemIdFor(ActiveAmmoKind)) : 0;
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
	if ((Character.IsValid() && Character->IsGodMode()) || DodgeInvulnerable()) return false;
	return Health && Health->Damage(Amount, FromUnity);
}

bool UAshfallPlayerCombat::TakeRangedBallisticHit(float Amount, const FVector& FromUnity)
{
	if ((Character.IsValid() && Character->IsGodMode()) || !Health || DodgeInvulnerable()) return false;
	bIncomingRanged = true;
	const bool bOk = Health->Damage(Amount, FromUnity);
	bIncomingRanged = false;
	return bOk;
}

bool UAshfallPlayerCombat::TakeEnvironmentalHit(float Amount, const FVector& FromUnity)
{
	if ((Character.IsValid() && Character->IsGodMode()) || !Health || Amount <= 0.f) return false;
	bIncomingEnvironmental = true;
	const bool bOk = Health->Damage(Amount, FromUnity);
	bIncomingEnvironmental = false;
	return bOk;
}

float UAshfallPlayerCombat::Heal(float Amount)
{
	if (!Health) return 0.f;
	if (Amount < 0.f && Character.IsValid() && Character->IsGodMode()) return 0.f;
	const float Before = Health->Current();
	if (Amount >= 0.f) Health->Health.Heal(Amount);
	else Health->Health.Drain(-Amount, 1.f);
	const float Delta = Health->Current() - Before;
	if (Delta >= 0.5f && GetWorld())
	{
		AAshfallCharacter* Ch = Character.Get();
		const FVector Anchor = Ch ? Ch->GetFeetLocation() + FVector(0.0, 0.0, 198.0) : FVector::ZeroVector;
		FAshfallCombatNumberEvent Ev;
		Ev.World = GetWorld();
		Ev.TargetActor = Ch;
		Ev.WorldLocation = Anchor;
		Ev.LocalOffset = Ch ? (Anchor - Ch->GetActorLocation()) : FVector(0.0, 0.0, 108.0);
		Ev.Amount = Delta;
		Ev.Kind = EAshfallCombatNumberKind::PlayerHeal;
		UAshfallHealthComponent::BroadcastCombatNumber(Ev);
	}
	return Delta;
}

float UAshfallPlayerCombat::ComputeLatticeNanoRegenRate(float CharNanoRegenStat, float TimeSinceCast, bool bOverclocked, float InOverclockBonus)
{
	const float BaseSlow = FMath::Max(0.5f, CharNanoRegenStat * 0.5f);
	if (bOverclocked)
	{
		return BaseSlow + 10.f * (1.f + FMath::Max(0.f, InOverclockBonus));
	}
	if (TimeSinceCast < FAshfallCombatVerbs::NanoCastRegenDelay)
	{
		return 0.f;
	}
	return BaseSlow;
}

float UAshfallPlayerCombat::Recharge(float NanoAmount, float Seconds, float Bonus)
{
	const float Max = LatticeNanoMax;
	const float Before = LatticeNano;
	LatticeNano = FMath::Min(Max, LatticeNano + FMath::Max(0.f, NanoAmount));
	if (NanoAmount >= 10000.f)
	{
		WeaponNano = Stats().NanoMax;
	}
	if (Seconds > 0.f)
	{
		const bool bOverclocked = Now() < OverclockUntil;
		if (!bOverclocked || Now() + Seconds > OverclockUntil) OverclockUntil = Now() + Seconds;
		OverclockBonus = FMath::Max(0.f, bOverclocked ? FMath::Max(OverclockBonus, Bonus) : Bonus);
	}
	return LatticeNano - Before;
}

void UAshfallPlayerCombat::RestoreHealth()
{
	if (Health) Health->Health.Restore();
}

void UAshfallPlayerCombat::OnDamaged(float Amount, const FVector& From)
{
	if (IsRemoteControllingDroid()) ReleaseRemoteDroid();
	if (IsPilotingReconDrone()) RecallReconDrone();
	if (Amount >= 0.5f && GetWorld())
	{
		AAshfallCharacter* Ch = Character.Get();
		const FVector Anchor = Ch ? Ch->GetFeetLocation() + FVector(0.0, 0.0, 198.0) : FVector::ZeroVector;
		FAshfallCombatNumberEvent Ev;
		Ev.World = GetWorld();
		Ev.TargetActor = Ch;
		Ev.WorldLocation = Anchor;
		Ev.LocalOffset = Ch ? (Anchor - Ch->GetActorLocation()) : FVector(0.0, 0.0, 108.0);
		Ev.Amount = Amount;
		Ev.Kind = EAshfallCombatNumberKind::PlayerDamage;
		UAshfallHealthComponent::BroadcastCombatNumber(Ev);
	}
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
		if (FAshfallExpeditionLoss::ApplyDeath(Where.X, FAshfallBermsBallistics::Band2StartX, C->Shop(), C->Character(), C->Crafting(), C->Loot(), C->bSoldScrap, C->PrimerComplete(), Death))
		{
			if (Death.Lost.Num() > 0)
			{
				bLost = true;
				FAshfallLootDrops::SpawnCache(GetWorld(), Where, Death.Lost, TEXT("Dropped gear"), true);
				C->MarkDirty();
			}
			if (UAshfallStations* StationsUi = UAshfallStations::Get(GetWorld()))
			{
				AshfallStations::FKnockdown Down;
				Down.Lost = Death.Lost;
				Down.Returning = Death.Returning;
				StationsUi->ShowKnockdown(Down);
			}
		}
		C->Notify(FAshfallKnockDown::Notice(Station ? Station->DisplayName : FString(), bLost), TEXT("Outer Berms"));
	}
	FVector SafeToUe = FAshfallUnitySpace::PositionToUnreal(Station ? Station->RespawnUnity : PostRespawn);
	const float Yaw = Station ? Station->RespawnYaw : PostYaw;
	if (Ch)
	{
		if (UWorld* W = GetWorld())
		{
			FHitResult GroundHit;
			FCollisionQueryParams Query(SCENE_QUERY_STAT(AshfallRespawnGround), false, Ch);
			const FVector TraceTop = SafeToUe + FVector(0.0, 0.0, 180.0);
			const FVector TraceBottom = SafeToUe - FVector(0.0, 0.0, 400.0);
			if (W->LineTraceSingleByChannel(GroundHit, TraceTop, TraceBottom, ECC_WorldStatic, Query))
			{
				SafeToUe.Z = FMath::Max(SafeToUe.Z, GroundHit.ImpactPoint.Z + 5.0);
			}
		}
		Ch->TeleportFeetTo(SafeToUe);
		Ch->SetActorRotation(FAshfallCombatData::ActorRotationForUnityYaw(Yaw));
	}
	Health->Health.Restore();
	WeaponNano = Stats().NanoMax;
	LatticeNano = LatticeNanoMax;
	OverclockUntil = -1.f;
	CombatOverchargeUntil = -99.f;
	ShieldUntil = -99.f;
	HotUntil = -99.f;
	NextHotTickAt = -99.f;
	LastNanoCastTime = -99.f;
	if (bShieldEffectApplied)
	{
		bShieldEffectApplied = false;
		if (FAshfallSessionCore* C = Core(); C && C->Character())
		{
			C->Character()->SetEffects(TEXT("nano:aegis"), nullptr);
		}
	}
	Dodge.Reset();
	Kick.Clear();
	ReleaseRemoteDroid();
	RecallReconDrone();
	CancelNanoCast();
	ClearTargets();
	Downed.Broadcast();
}

void UAshfallPlayerCombat::ResetForNewGame()
{
	ReleaseRemoteDroid();
	RecallReconDrone();
	CancelNanoCast();
	ClearTargets();
	bHasPistol = false;
	bArmed = false;
	bAiming = false;
	bBand2Warned = false;
	ActiveSlotValue = TEXT("secondary");
	bSelfTargeted = false;
	OverclockUntil = -1.f;
	CombatOverchargeUntil = -99.f;
	ShieldUntil = -99.f;
	HotUntil = -99.f;
	NextHotTickAt = -99.f;
	LastNanoCastTime = -99.f;
	ShoveReadyAt = -99.f;
	EmpReadyAt = -99.f;
	SnareReadyAt = -99.f;
	OverchargeReadyAt = -99.f;
	ShieldReadyAt = -99.f;
	HotReadyAt = -99.f;
	RepairReadyAt = -99.f;
	HijackReadyAt = -99.f;
	DroneReadyAt = -99.f;
	if (bShieldEffectApplied)
	{
		bShieldEffectApplied = false;
		if (FAshfallSessionCore* C = Core(); C && C->Character())
		{
			C->Character()->SetEffects(TEXT("nano:aegis"), nullptr);
		}
	}
	if (Health) Health->Health.Restore();
	WeaponNano = Stats().NanoMax;
	LatticeNano = LatticeNanoMax;
	Dodge.Reset();
	Kick.Clear();
}

// ------------------------------------------------------------------------------------------------ combat verbs

bool UAshfallPlayerCombat::TryDodge()
{
	AAshfallCharacter* Ch = Character.Get();
	UAshfallSessionSubsystem* Session = UAshfallSessionSubsystem::Get(GetWorld());
	FAshfallSessionCore* C = Core();
	if (!Ch || !Session || !C || !IsAlive() || Session->GetModal() != EAshfallModal::None) return false;
	if (InBerms() && bArmed && WeaponNano < FAshfallCombatVerbs::DodgeNanoCost)
	{
		if (Now() > EmptyNotice) { EmptyNotice = Now() + 2.f; Notify(TEXT("Not enough weapon charge to dodge.")); }
		return false;
	}
	const AAshfallPlayerController* PC = Cast<AAshfallPlayerController>(Ch->GetController());
	FVector2D MoveVec = PC ? FVector2D(
		(PC->IsInputKeyDown(EKeys::D) ? 1.f : 0.f) - (PC->IsInputKeyDown(EKeys::A) ? 1.f : 0.f),
		(PC->IsInputKeyDown(EKeys::W) ? 1.f : 0.f) - (PC->IsInputKeyDown(EKeys::S) ? 1.f : 0.f)) : FVector2D::ZeroVector;
	if (PC && MoveVec.IsNearlyZero())
	{
		const FVector2D Stick(PC->GetInputAnalogKeyState(EKeys::Gamepad_LeftX), PC->GetInputAnalogKeyState(EKeys::Gamepad_LeftY));
		if (Stick.SizeSquared() > 0.0225f) MoveVec = Stick;
	}
	const FVector FwdUnity = FAshfallCombatData::UnityForward(Ch->GetViewYaw());
	const FVector DirUnity = FAshfallCombatVerbs::DodgeDirection(MoveVec, FwdUnity);
	const float DodgingSkill = C->Character() ? FMath::Max(0.f, C->Character()->Stat(TEXT("dodging"))) : 0.f;
	const float DodgeCooldown = FMath::Max(0.75f, FAshfallCombatVerbs::DodgeCooldown - DodgingSkill * 0.01f);
	const float DodgeInvuln = FAshfallCombatVerbs::DodgeInvulnerableDuration + FMath::Clamp(DodgingSkill * 0.0015f, 0.f, 0.10f);
	if (!Dodge.TryStart(Now(), DirUnity, FAshfallCombatVerbs::DodgeDuration, DodgeInvuln, DodgeCooldown)) return false;
	if (InBerms() && bArmed)
	{
		WeaponNano = FMath::Max(0.f, WeaponNano - FAshfallCombatVerbs::DodgeNanoCost);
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
	const FRotator ViewRot = Ch->GetController() ? Ch->GetControlRotation() : FAshfallCombatData::ActorRotationForUnityYaw(Ch->GetViewYaw());
	const FVector FwdUe = FVector(ViewRot.Vector().X, ViewRot.Vector().Y, 0.0).GetSafeNormal();
	const FVector MeUe = Ch->GetFeetLocation();
	const float ShoveRangeCm = FAshfallCombatVerbs::ShoveRange * 100.f;
	int32 HitCount = 0;
	for (AAshfallDroid* D : AAshfallDroid::ActiveIn(GetWorld()))
	{
		if (!D || !D->IsAliveDroid()) continue;
		const FVector DroidUe = D->GetFeetLocation();
		const FVector FlatToUe(DroidUe.X - MeUe.X, DroidUe.Y - MeUe.Y, 0.0);
		const float DistCm = float(FlatToUe.Size());
		if (DistCm > ShoveRangeCm) continue;
		if (DistCm >= 25.f && !FwdUe.IsNearlyZero() && AshfallPlayerCombatLocal::Angle(FwdUe, FlatToUe / DistCm) > FAshfallCombatVerbs::ShoveHalfAngle) continue;
		D->ApplyShove(FAshfallUnitySpace::DirectionToUnity(FlatToUe), FAshfallCombatVerbs::ShoveKnockback, FAshfallCombatVerbs::ShoveStaggerSeconds, FAshfallCombatVerbs::ShoveDamage);
		++HitCount;
	}
	++Shoves;
	Kick.Add(HitCount > 0 ? 3.5f : 1.8f, 0.f, .55f, .16f);
	Impulse.Add(FAshfallImpulseState::ForVerb(EAshfallCombatVerbKind::Shove, .2f, .28f, .36f, .24f));
	if (DrawClip) FAshfallCombatSound::Play2D(this, DrawClip, HitCount > 0 ? .85f : .55f);
	return true;
}

namespace AshfallPlayerCombatLocal
{
	bool IsValidTarget(const AAshfallDroid* Droid)
	{
		return Droid && Droid->IsAliveDroid() && !Droid->IsHidden() && !Droid->IsParked();
	}
}

AAshfallDroid* UAshfallPlayerCombat::GetPrimaryTarget() const
{
	AAshfallDroid* D = PrimaryTarget.Get();
	return AshfallPlayerCombatLocal::IsValidTarget(D) ? D : nullptr;
}

AAshfallDroid* UAshfallPlayerCombat::GetSecondaryTarget() const
{
	AAshfallDroid* D = SecondaryTarget.Get();
	return AshfallPlayerCombatLocal::IsValidTarget(D) ? D : nullptr;
}

AAshfallDroid* UAshfallPlayerCombat::GetNanoTarget() const
{
	if (AAshfallDroid* Sec = GetSecondaryTarget()) return Sec;
	return GetPrimaryTarget();
}

void UAshfallPlayerCombat::SetPrimaryTarget(AAshfallDroid* Droid)
{
	if (AshfallPlayerCombatLocal::IsValidTarget(Droid))
	{
		PrimaryTarget = Droid;
	}
	else if (!Droid)
	{
		PrimaryTarget.Reset();
	}
}

void UAshfallPlayerCombat::ClearTargets()
{
	PrimaryTarget.Reset();
	SecondaryTarget.Reset();
	bSelfTargeted = false;
}

void UAshfallPlayerCombat::SelectSelfTarget()
{
	if (!IsAlive()) return;
	const bool bWasSelf = bSelfTargeted;
	bSelfTargeted = true;
	SecondaryTarget.Reset();
	if (HitTickClip)
	{
		FAshfallCombatSound::Play2D(this, HitTickClip, 0.28f, 1.45f);
	}
	if (!bWasSelf)
	{
		Notify(TEXT("Target locked: Self (F1)."), TEXT("Lattice"));
	}
}

AAshfallDroid* UAshfallPlayerCombat::TargetUnderCrosshair(float MaxDistCm)
{
	UWorld* World = GetWorld();
	const AAshfallCharacter* Ch = Character.Get();
	if (!World || !Ch || !IsAlive()) return nullptr;
	const APlayerController* PC = Cast<AAshfallPlayerController>(Ch->GetController());
	const APlayerCameraManager* Cam = PC ? PC->PlayerCameraManager.Get() : nullptr;
	const FVector CamLoc = Cam ? Cam->GetCameraLocation() : Ch->GetActorLocation() + FVector(0.0, 0.0, 150.0);
	const FVector CamFwd = Cam ? Cam->GetCameraRotation().Vector() : Ch->GetActorRotation().Vector();
	AAshfallDroid* Best = nullptr;
	float BestDot = 0.90f;
	for (AAshfallDroid* D : AAshfallDroid::ActiveIn(World))
	{
		if (!AshfallPlayerCombatLocal::IsValidTarget(D)) continue;
		const FVector To = (D->GetFeetLocation() + FVector(0.0, 0.0, 90.0)) - CamLoc;
		const float Dist = float(To.Size());
		if (Dist < 10.f || Dist > MaxDistCm) continue;
		const float Dot = float(FVector::DotProduct(CamFwd, To / Dist));
		if (Dot > BestDot)
		{
			BestDot = Dot;
			Best = D;
		}
	}
	if (Best)
	{
		PrimaryTarget = Best;
		SecondaryTarget = Best;
		bSelfTargeted = false;
		if (HitTickClip)
		{
			FAshfallCombatSound::Play2D(this, HitTickClip, 0.25f, 1.25f);
		}
	}
	return Best;
}

AAshfallDroid* UAshfallPlayerCombat::CycleSecondaryTarget()
{
	UWorld* World = GetWorld();
	AAshfallCharacter* Ch = Character.Get();
	if (!World || !Ch || (!bArmed && !InBerms()) || !IsAlive()) return nullptr;

	const APlayerController* PC = Cast<AAshfallPlayerController>(Ch->GetController());
	const APlayerCameraManager* Cam = PC ? PC->PlayerCameraManager.Get() : nullptr;
	const FVector OriginUe = Cam ? Cam->GetCameraLocation() : Ch->GetActorLocation() + FVector(0.0, 0.0, 150.0);
	const FRotator ViewRot = Cam ? Cam->GetCameraRotation() : Ch->GetActorRotation();
	const FVector FwdUe = ViewRot.Vector();
	const FVector RightUe = FRotationMatrix(ViewRot).GetUnitAxis(EAxis::Y);
	const float MaxDistCm = 4500.f;

	struct FCandidate
	{
		AAshfallDroid* Droid = nullptr;
		float Dot = 0.f;
		float ScreenX = 0.f;
		float Dist = 0.f;
		bool bIsPrimary = false;
	};
	TArray<FCandidate> FrontCandidates;
	TArray<FCandidate> AllCandidates;

	AAshfallDroid* CurPrimary = GetPrimaryTarget();
	for (AAshfallDroid* D : AAshfallDroid::ActiveIn(World))
	{
		if (!AshfallPlayerCombatLocal::IsValidTarget(D)) continue;
		const FVector To = (D->GetFeetLocation() + FVector(0.0, 0.0, 100.0)) - OriginUe;
		const float Dist = float(To.Size());
		if (Dist < 10.f || Dist > MaxDistCm) continue;
		const FVector Dir = To / Dist;
		const float Dot = float(FVector::DotProduct(FwdUe, Dir));
		const float Side = float(FVector::DotProduct(RightUe, Dir));
		FCandidate C{ D, Dot, Side, Dist, D == CurPrimary };
		AllCandidates.Add(C);
		if (Dot > 0.15f)
		{
			FrontCandidates.Add(C);
		}
	}

	TArray<FCandidate>& Pool = FrontCandidates.Num() > 0 ? FrontCandidates : AllCandidates;
	if (Pool.Num() == 0)
	{
		SecondaryTarget.Reset();
		return nullptr;
	}

	// Put non-primary targets first (ordered left-to-right across the view) so Tab immediately picks a secondary CC target.
	const bool bPreferOther = Pool.Num() > 1;
	Pool.Sort([bPreferOther](const FCandidate& A, const FCandidate& B)
	{
		if (bPreferOther && A.bIsPrimary != B.bIsPrimary) return !A.bIsPrimary;
		if (!FMath::IsNearlyEqual(A.ScreenX, B.ScreenX, 0.05f)) return A.ScreenX < B.ScreenX;
		return A.Dist < B.Dist;
	});

	AAshfallDroid* CurSec = GetSecondaryTarget();
	int32 NextIdx = 0;
	for (int32 I = 0; I < Pool.Num(); ++I)
	{
		if (Pool[I].Droid == CurSec)
		{
			NextIdx = (I + 1) % Pool.Num();
			break;
		}
	}
	AAshfallDroid* Chosen = Pool[NextIdx].Droid;
	SecondaryTarget = Chosen;
	bSelfTargeted = false;
	if (HitTickClip)
	{
		FAshfallCombatSound::Play2D(this, HitTickClip, 0.25f, 1.25f);
	}
	return Chosen;
}

UAshfallAnchorWristRig* UAshfallPlayerCombat::EnsureWristRig() const
{
	AAshfallCharacter* Ch = Character.Get();
	if (!Ch) return nullptr;
	UAshfallAnchorWristRig* Rig = Ch->FindComponentByClass<UAshfallAnchorWristRig>();
	if (!Rig)
	{
		Rig = NewObject<UAshfallAnchorWristRig>(Ch, NAME_None, RF_Transient);
		Rig->Setup(Ch);
		Rig->RegisterComponent();
	}
	else
	{
		Rig->Setup(Ch);
	}
	return Rig;
}

FVector UAshfallPlayerCombat::NanoEmitterUnreal() const
{
	if (const AAshfallCharacter* Ch = Character.Get())
	{
		if (const UAshfallAnchorWristRig* Rig = Ch->FindComponentByClass<UAshfallAnchorWristRig>())
		{
			FVector EmitterWorld;
			if (Rig->GetEmitterWorldLocation(EmitterWorld))
			{
				return EmitterWorld;
			}
		}
	}
	return MuzzleUnreal();
}

FLinearColor UAshfallPlayerCombat::NanoAccentColor(const FString& ProgramId)
{
	if (ProgramId == FAshfallLatticeModel::NanoSnare) return FLinearColor(0.20f, 2.8f, 2.0f);
	if (ProgramId == FAshfallLatticeModel::EmpPulse) return FLinearColor(0.35f, 2.8f, 4.0f);
	if (ProgramId == FAshfallLatticeModel::NanoOvercharge) return FLinearColor(3.2f, 1.8f, 0.35f);
	if (ProgramId == FAshfallLatticeModel::NanoAegis) return FLinearColor(0.35f, 2.8f, 4.0f);
	return FLinearColor(0.25f, 3.2f, 1.9f);
}

bool UAshfallPlayerCombat::BeginNanoCast(const FString& ProgramId, AAshfallDroid* Target)
{
	if (NanoCast.Active()) return false;
	const FAshfallSessionCore* C = Core();
	const float CpuSpeed = (C && C->Character()) ? FMath::Max(1.f, C->Character()->Stat(TEXT("latticeCpuSpeed"))) : 1.f;
	const float CastSec = FAshfallCombatVerbs::NanoCastSeconds(ProgramId, CpuSpeed);
	if (CastSec <= 0.f) return false;
	NanoCast.Start(ProgramId, Now(), CastSec);
	PendingCastTarget = Target;
	const FLinearColor Accent = NanoAccentColor(ProgramId);
	if (UAshfallAnchorWristRig* Rig = EnsureWristRig())
	{
		Rig->StartNanoCast(CastSec, Accent);
	}
	if (HitTickClip)
	{
		FAshfallCombatSound::Play2D(this, HitTickClip, 0.25f, 0.92f);
	}
	return true;
}

void UAshfallPlayerCombat::CancelNanoCast()
{
	if (!NanoCast.Active()) return;
	NanoCast.Reset();
	PendingCastTarget.Reset();
	if (const AAshfallCharacter* Ch = Character.Get())
	{
		if (UAshfallAnchorWristRig* Rig = Ch->FindComponentByClass<UAshfallAnchorWristRig>())
		{
			Rig->CancelNanoCast();
		}
	}
}

void UAshfallPlayerCombat::CompleteNanoCast()
{
	const FString ProgramId = NanoCast.CurrentProgram();
	AAshfallDroid* Target = PendingCastTarget.Get();
	NanoCast.Reset();
	PendingCastTarget.Reset();
	if (!IsAlive())
	{
		if (const AAshfallCharacter* Ch = Character.Get())
		{
			if (UAshfallAnchorWristRig* Rig = Ch->FindComponentByClass<UAshfallAnchorWristRig>()) Rig->CancelNanoCast();
		}
		return;
	}
	const FLinearColor Accent = NanoAccentColor(ProgramId);
	if (UAshfallAnchorWristRig* Rig = EnsureWristRig())
	{
		Rig->TriggerNanoThrust(Accent);
	}
	++NanoCasts;

	if (ProgramId == FAshfallLatticeModel::EmpPulse) ExecuteNanoEmp(Target);
	else if (ProgramId == FAshfallLatticeModel::NanoSnare) ExecuteNanoSnare(Target);
	else if (ProgramId == FAshfallLatticeModel::NanoOvercharge) ExecuteNanoOvercharge();
	else if (ProgramId == FAshfallLatticeModel::NanoAegis) ExecuteNanoShield();
	else if (ProgramId == FAshfallLatticeModel::NanoMend) ExecuteNanoHot();
	else if (ProgramId == FAshfallLatticeModel::NanoRepair) ExecuteNanoRepair();
}

bool UAshfallPlayerCombat::TryNanoEmp()
{
	FAshfallSessionCore* C = Core();
	if (!C || !bArmed || !InBerms() || !IsAlive() || Now() < EmpReadyAt || NanoCast.Active()) return false;
	if (C->Device() && !C->Device()->Online(FAshfallLatticeModel::EmpPulse)) return false;
	const float Reduction = C->Character() ? FMath::Clamp(C->Character()->Stat(TEXT("nanoCostReduction")), 0.f, .75f) : 0.f;
	const float Cost = FAshfallCombatVerbs::EmpNanoCost * (1.f - Reduction);
	if (LatticeNano < Cost)
	{
		if (Now() > EmptyNotice) { EmptyNotice = Now() + 2.f; Notify(FString::Printf(TEXT("Need %.0f nano charge for EMP Disruptor."), Cost)); }
		return false;
	}
	return BeginNanoCast(FAshfallLatticeModel::EmpPulse, GetNanoTarget());
}

void UAshfallPlayerCombat::ExecuteNanoEmp(AAshfallDroid* Target)
{
	FAshfallSessionCore* C = Core();
	if (!C || !InBerms() || !IsAlive()) return;
	const float Reduction = C->Character() ? FMath::Clamp(C->Character()->Stat(TEXT("nanoCostReduction")), 0.f, .75f) : 0.f;
	const float Cost = FAshfallCombatVerbs::EmpNanoCost * (1.f - Reduction);
	if (LatticeNano < Cost)
	{
		if (Now() > EmptyNotice) { EmptyNotice = Now() + 2.f; Notify(FString::Printf(TEXT("Need %.0f nano charge for EMP Disruptor."), Cost)); }
		return;
	}
	const float CpuSpeed = C->Character() ? FMath::Max(1.f, C->Character()->Stat(TEXT("latticeCpuSpeed"))) : 1.f;
	LatticeNano -= Cost;
	LastNanoCastTime = Now();
	EmpReadyAt = Now() + FAshfallCombatVerbs::EmpCooldown / CpuSpeed;
	const AAshfallCharacter* Ch = Character.Get();
	const FVector MeUe = Ch ? Ch->GetFeetLocation() : FVector::ZeroVector;
	const double RadiusCm = double(FAshfallCombatVerbs::EmpRadius) * 100.0;
	const double RadiusSqCm = RadiusCm * RadiusCm;
	const double CastRangeCm = double(FAshfallCombatVerbs::EmpCastRange) * 100.0;
	const double CastRangeSqCm = CastRangeCm * CastRangeCm;
	const FLinearColor EmpCol = NanoAccentColor(FAshfallLatticeModel::EmpPulse);
	TSet<AAshfallDroid*> StunnedSet;
	AAshfallDroid* Focused = AshfallPlayerCombatLocal::IsValidTarget(Target) ? Target : GetNanoTarget();
	if (Focused && FVector::DistSquared2D(MeUe, Focused->GetFeetLocation()) <= CastRangeSqCm)
	{
		Focused->ApplyEmp(FAshfallCombatVerbs::EmpStunSeconds, FAshfallCombatVerbs::EmpArmourStripFraction, FAshfallCombatVerbs::EmpArmourStripSeconds);
		StunnedSet.Add(Focused);
		if (Ch)
		{
			const FVector Start = NanoEmitterUnreal();
			const FVector End = Focused->GetFeetLocation() + FVector(0.0, 0.0, 100.0);
			AAshfallCombatFx::NanoPulse(GetWorld(), Start, End, EmpCol, 0.28f);
		}
	}
	for (AAshfallDroid* D : AAshfallDroid::ActiveIn(GetWorld()))
	{
		if (!D || !D->IsAliveDroid() || StunnedSet.Contains(D)) continue;
		if (FVector::DistSquared2D(MeUe, D->GetFeetLocation()) > RadiusSqCm) continue;
		D->ApplyEmp(FAshfallCombatVerbs::EmpStunSeconds, FAshfallCombatVerbs::EmpArmourStripFraction, FAshfallCombatVerbs::EmpArmourStripSeconds);
		StunnedSet.Add(D);
	}
	const int32 Affected = StunnedSet.Num();
	++EmpPulses;
	if (Ch)
	{
		const FVector PulseOrigin = Ch->GetActorLocation() + FVector(0, 0, 20.0);
		AAshfallCombatFx::NanoRingWave(GetWorld(), PulseOrigin, EmpCol, float(RadiusCm), 0.35f);
		AAshfallCombatFx::Sparks(GetWorld(), PulseOrigin, FVector::UpVector, EmpCol, 18);
	}
	Kick.Add(2.8f, 0.f, .5f, .22f);
	Impulse.Add(FAshfallImpulseState::ForVerb(EAshfallCombatVerbKind::Emp, .2f, .28f, .36f, .24f));
	FAshfallCombatSound::Play2D(this, ShotClip, .65f);
	if (Affected == 1 && Focused && StunnedSet.Contains(Focused))
	{
		const FString TargetName = Focused->GetDisplayName().IsEmpty() ? Focused->GetDroidId() : Focused->GetDisplayName();
		Notify(FString::Printf(TEXT("EMP Disruptor stunned %s (%.1f s)."), *TargetName, FAshfallCombatVerbs::EmpStunSeconds));
	}
	else
	{
		Notify(Affected > 0
			? FString::Printf(TEXT("EMP Disruptor pulsed — %d target%s stunned and armour stripped."), Affected, Affected == 1 ? TEXT("") : TEXT("s"))
			: TEXT("EMP Disruptor pulsed (no targets in range)."));
	}
}

bool UAshfallPlayerCombat::TryNanoSnare()
{
	FAshfallSessionCore* C = Core();
	if (!C || !InBerms() || !IsAlive() || NanoCast.Active()) return false;
	if (C->Device() && !C->Device()->Online(FAshfallLatticeModel::NanoSnare)) return false;
	if (Now() < SnareReadyAt)
	{
		if (Now() > EmptyNotice) { EmptyNotice = Now() + 1.2f; Notify(FString::Printf(TEXT("Lattice Snare recharging (%.1f s)."), SnareReadyAt - Now()), TEXT("Lattice")); }
		return false;
	}
	if (bSelfTargeted)
	{
		if (Now() > EmptyNotice) { EmptyNotice = Now() + 1.5f; Notify(TEXT("Cannot snare yourself. Press Tab to target a hostile."), TEXT("Lattice")); }
		return false;
	}
	const AAshfallCharacter* Ch = Character.Get();
	if (!Ch) return false;
	const FVector MeUe = Ch->GetFeetLocation();
	const double SnareRangeCm = double(FAshfallCombatVerbs::SnareRange) * 100.0;
	const double SnareRangeSqCm = SnareRangeCm * SnareRangeCm;

	AAshfallDroid* Target = GetNanoTarget();
	if (Target && FVector::DistSquared2D(MeUe, Target->GetFeetLocation()) > SnareRangeSqCm)
	{
		Target = nullptr;
	}
	if (!Target)
	{
		const APlayerController* PC = Cast<AAshfallPlayerController>(Ch->GetController());
		const APlayerCameraManager* Cam = PC ? PC->PlayerCameraManager.Get() : nullptr;
		const FVector CamLoc = Cam ? Cam->GetCameraLocation() : Ch->GetActorLocation();
		const FVector CamFwd = Cam ? Cam->GetCameraRotation().Vector() : Ch->GetActorRotation().Vector();
		float BestDot = 0.85f;
		for (AAshfallDroid* D : AAshfallDroid::ActiveIn(GetWorld()))
		{
			if (!AshfallPlayerCombatLocal::IsValidTarget(D)) continue;
			if (FVector::DistSquared2D(MeUe, D->GetFeetLocation()) > SnareRangeSqCm) continue;
			const FVector To = (D->GetFeetLocation() + FVector(0.0, 0.0, 90.0)) - CamLoc;
			const float Dist = float(To.Size());
			if (Dist < 10.f) continue;
			const float Dot = float(FVector::DotProduct(CamFwd, To / Dist));
			if (Dot > BestDot)
			{
				BestDot = Dot;
				Target = D;
			}
		}
	}
	if (!Target)
	{
		if (Now() > EmptyNotice) { EmptyNotice = Now() + 1.5f; Notify(TEXT("No hostile target in snare range (Tab to cycle targets).")); }
		return false;
	}
	const float Reduction = C->Character() ? FMath::Clamp(C->Character()->Stat(TEXT("nanoCostReduction")), 0.f, .75f) : 0.f;
	const float Cost = FAshfallCombatVerbs::SnareNanoCost * (1.f - Reduction);
	if (LatticeNano < Cost)
	{
		if (Now() > EmptyNotice) { EmptyNotice = Now() + 2.f; Notify(FString::Printf(TEXT("Need %.0f nano charge for Lattice Snare. Use a Nanostim to replenish."), Cost)); }
		return false;
	}
	return BeginNanoCast(FAshfallLatticeModel::NanoSnare, Target);
}

void UAshfallPlayerCombat::ExecuteNanoSnare(AAshfallDroid* Target)
{
	FAshfallSessionCore* C = Core();
	const AAshfallCharacter* Ch = Character.Get();
	if (!C || !Ch || !InBerms() || !IsAlive()) return;
	const FVector MeUe = Ch->GetFeetLocation();
	const double SnareRangeCm = double(FAshfallCombatVerbs::SnareRange) * 100.0;
	const double SnareRangeSqCm = SnareRangeCm * SnareRangeCm;
	AAshfallDroid* Resolved = (AshfallPlayerCombatLocal::IsValidTarget(Target) && FVector::DistSquared2D(MeUe, Target->GetFeetLocation()) <= SnareRangeSqCm)
		? Target : GetNanoTarget();
	if (Resolved && FVector::DistSquared2D(MeUe, Resolved->GetFeetLocation()) > SnareRangeSqCm)
	{
		Resolved = nullptr;
	}
	if (!Resolved)
	{
		if (Now() > EmptyNotice) { EmptyNotice = Now() + 1.5f; Notify(TEXT("Target moved out of snare range.")); }
		return;
	}
	const float Reduction = C->Character() ? FMath::Clamp(C->Character()->Stat(TEXT("nanoCostReduction")), 0.f, .75f) : 0.f;
	const float Cost = FAshfallCombatVerbs::SnareNanoCost * (1.f - Reduction);
	if (LatticeNano < Cost)
	{
		if (Now() > EmptyNotice) { EmptyNotice = Now() + 2.f; Notify(FString::Printf(TEXT("Need %.0f nano charge for Lattice Snare. Use a Nanostim to replenish."), Cost)); }
		return;
	}
	const float CpuSpeed = C->Character() ? FMath::Max(1.f, C->Character()->Stat(TEXT("latticeCpuSpeed"))) : 1.f;
	LatticeNano -= Cost;
	LastNanoCastTime = Now();
	SnareReadyAt = Now() + FAshfallCombatVerbs::SnareCooldown / CpuSpeed;
	Resolved->ApplySnare(FAshfallCombatVerbs::SnareDuration, FAshfallCombatVerbs::SnareSpeedScale);
	++Snares;
	const FVector Start = NanoEmitterUnreal();
	const FVector End = Resolved->GetFeetLocation() + FVector(0.0, 0.0, 90.0);
	const FLinearColor SnareCol = NanoAccentColor(FAshfallLatticeModel::NanoSnare);
	AAshfallCombatFx::NanoPulse(GetWorld(), Start, End, SnareCol, 0.30f);
	Kick.Add(1.8f, 0.f, .5f, .18f);
	Impulse.Add(FAshfallImpulseState::ForVerb(EAshfallCombatVerbKind::Emp, .15f, .2f, .25f, .18f));
	if (DrawClip) FAshfallCombatSound::Play2D(this, DrawClip, .7f, 1.25f);
	const FString TargetName = Resolved->GetDisplayName().IsEmpty() ? Resolved->GetDroidId() : Resolved->GetDisplayName();
	Notify(FString::Printf(TEXT("Lattice Snare slowed %s (%.0f s)."), *TargetName, FAshfallCombatVerbs::SnareDuration), TEXT("Lattice"));
}

bool UAshfallPlayerCombat::TryNanoOvercharge()
{
	FAshfallSessionCore* C = Core();
	if (!C || !bArmed || !InBerms() || !IsAlive() || Now() < OverchargeReadyAt || NanoCast.Active()) return false;
	if (C->Device() && !C->Device()->Online(FAshfallLatticeModel::NanoOvercharge)) return false;
	const float Reduction = C->Character() ? FMath::Clamp(C->Character()->Stat(TEXT("nanoCostReduction")), 0.f, .75f) : 0.f;
	const float Cost = FAshfallCombatVerbs::OverchargeNanoCost * (1.f - Reduction);
	if (LatticeNano < Cost)
	{
		if (Now() > EmptyNotice) { EmptyNotice = Now() + 2.f; Notify(FString::Printf(TEXT("Need %.0f nano charge for Nano Overcharge."), Cost)); }
		return false;
	}
	return BeginNanoCast(FAshfallLatticeModel::NanoOvercharge);
}

void UAshfallPlayerCombat::ExecuteNanoOvercharge()
{
	FAshfallSessionCore* C = Core();
	if (!C || !InBerms() || !IsAlive()) return;
	const float Reduction = C->Character() ? FMath::Clamp(C->Character()->Stat(TEXT("nanoCostReduction")), 0.f, .75f) : 0.f;
	const float Cost = FAshfallCombatVerbs::OverchargeNanoCost * (1.f - Reduction);
	if (LatticeNano < Cost)
	{
		if (Now() > EmptyNotice) { EmptyNotice = Now() + 2.f; Notify(FString::Printf(TEXT("Need %.0f nano charge for Nano Overcharge."), Cost)); }
		return;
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
	LatticeNano -= Cost;
	LastNanoCastTime = Now();
	CombatOverchargeUntil = Now() + Dur;
	OverchargeReadyAt = Now() + FAshfallCombatVerbs::OverchargeCooldown / CpuSpeed;
	++Overcharges;
	const FLinearColor Col = NanoAccentColor(FAshfallLatticeModel::NanoOvercharge);
	AAshfallCombatFx::Flash(GetWorld(), NanoEmitterUnreal(), Col, 14.f, 0.16f, 450.f, 220.f);
	if (const AAshfallCharacter* Ch = Character.Get())
	{
		AAshfallCombatFx::NanoRingWave(GetWorld(), Ch->GetActorLocation() + FVector(0.0, 0.0, 20.0), Col, 160.f, 0.30f);
		AAshfallCombatFx::Sparks(GetWorld(), Ch->GetActorLocation() + FVector(0.0, 0.0, 40.0), FVector::UpVector, Col, 12);
	}
	Impulse.Add(FAshfallImpulseState::ForVerb(EAshfallCombatVerbKind::Overcharge, .2f, .28f, .36f, .24f));
	if (DrawClip) FAshfallCombatSound::Play2D(this, DrawClip, .75f);
	Notify(bEye
		? FString::Printf(TEXT("Nano Overcharge + Optic Suite active (%.0f s): +armour pen, +fire rate, wider optic lock."), Dur)
		: TEXT("Nano Overcharge active (6 s): +armour pen, +fire rate, +20% damage."));
}

bool UAshfallPlayerCombat::TryNanoShield()
{
	FAshfallSessionCore* C = Core();
	if (!C || !IsAlive() || NanoCast.Active()) return false;
	if (C->Device() && !C->Device()->Online(FAshfallLatticeModel::NanoAegis)) return false;
	if (Now() < ShieldReadyAt)
	{
		if (Now() > EmptyNotice) { EmptyNotice = Now() + 1.2f; Notify(FString::Printf(TEXT("Lattice Shield recharging (%.1f s)."), ShieldReadyAt - Now()), TEXT("Lattice")); }
		return false;
	}
	const float Reduction = C->Character() ? FMath::Clamp(C->Character()->Stat(TEXT("nanoCostReduction")), 0.f, .75f) : 0.f;
	const float Cost = FAshfallCombatVerbs::ShieldNanoCost * (1.f - Reduction);
	if (LatticeNano < Cost)
	{
		if (Now() > EmptyNotice) { EmptyNotice = Now() + 2.f; Notify(FString::Printf(TEXT("Need %.0f nano for Lattice Shield. Use a Nanostim to replenish."), Cost), TEXT("Lattice")); }
		return false;
	}
	return BeginNanoCast(FAshfallLatticeModel::NanoAegis);
}

void UAshfallPlayerCombat::ExecuteNanoShield()
{
	FAshfallSessionCore* C = Core();
	if (!C || !IsAlive()) return;
	const float Reduction = C->Character() ? FMath::Clamp(C->Character()->Stat(TEXT("nanoCostReduction")), 0.f, .75f) : 0.f;
	const float Cost = FAshfallCombatVerbs::ShieldNanoCost * (1.f - Reduction);
	if (LatticeNano < Cost)
	{
		if (Now() > EmptyNotice) { EmptyNotice = Now() + 2.f; Notify(FString::Printf(TEXT("Need %.0f nano for Lattice Shield. Use a Nanostim to replenish."), Cost), TEXT("Lattice")); }
		return;
	}
	const float CpuSpeed = C->Character() ? FMath::Max(1.f, C->Character()->Stat(TEXT("latticeCpuSpeed"))) : 1.f;
	LatticeNano -= Cost;
	LastNanoCastTime = Now();
	ShieldReadyAt = Now() + FAshfallCombatVerbs::ShieldCooldown / CpuSpeed;
	ShieldUntil = Now() + FAshfallCombatVerbs::ShieldDuration;
	++ShieldsCast;
	if (FAshfallCharacterModel* Model = C->Character())
	{
		const TArray<FAshfallCharacterModifier> Mods = {
			{ TEXT("armour"), FAshfallCombatVerbs::ShieldArmourBonus, 0.f },
			{ TEXT("physicalResistance"), FAshfallCombatVerbs::ShieldPhysicalResistBonus, 0.f }
		};
		Model->SetEffects(TEXT("nano:aegis"), &Mods);
		bShieldEffectApplied = true;
	}
	const FLinearColor Col = NanoAccentColor(FAshfallLatticeModel::NanoAegis);
	AAshfallCombatFx::Flash(GetWorld(), NanoEmitterUnreal(), Col, 14.f, 0.16f, 450.f, 220.f);
	if (const AAshfallCharacter* Ch = Character.Get())
	{
		const FVector Torso = Ch->GetActorLocation() + FVector(0.0, 0.0, 40.0);
		AAshfallCombatFx::NanoRingWave(GetWorld(), Torso, Col, 165.f, 0.34f);
		AAshfallCombatFx::Sparks(GetWorld(), Torso, FVector::UpVector, Col, 16);
		AAshfallCombatFx::Flash(GetWorld(), Torso, Col, 8.f, .12f, 280.f, 260.f);
	}
	if (USoundBase* Clip = ShieldClangClip ? ShieldClangClip : DrawClip)
	{
		FAshfallCombatSound::Play2D(this, Clip, 0.55f, 1.25f);
	}
	Notify(FString::Printf(TEXT("Lattice Shield active (%.0f s): +%d armour, +%d%% physical resistance."),
		FAshfallCombatVerbs::ShieldDuration, FMath::RoundToInt(FAshfallCombatVerbs::ShieldArmourBonus),
		FMath::RoundToInt(FAshfallCombatVerbs::ShieldPhysicalResistBonus * 100.f)), TEXT("Lattice"));
}

bool UAshfallPlayerCombat::TryNanoHot()
{
	FAshfallSessionCore* C = Core();
	if (!C || !IsAlive() || NanoCast.Active()) return false;
	if (C->Device() && !C->Device()->Online(FAshfallLatticeModel::NanoMend)) return false;
	if (Now() < HotReadyAt)
	{
		if (Now() > EmptyNotice) { EmptyNotice = Now() + 1.2f; Notify(FString::Printf(TEXT("Nano Mend recharging (%.1f s)."), HotReadyAt - Now()), TEXT("Lattice")); }
		return false;
	}
	const float Reduction = C->Character() ? FMath::Clamp(C->Character()->Stat(TEXT("nanoCostReduction")), 0.f, .75f) : 0.f;
	const float Cost = FAshfallCombatVerbs::HotNanoCost * (1.f - Reduction);
	if (LatticeNano < Cost)
	{
		if (Now() > EmptyNotice) { EmptyNotice = Now() + 2.f; Notify(FString::Printf(TEXT("Need %.0f nano for Nano Mend. Use a Nanostim to replenish."), Cost), TEXT("Lattice")); }
		return false;
	}
	return BeginNanoCast(FAshfallLatticeModel::NanoMend);
}

void UAshfallPlayerCombat::ExecuteNanoHot()
{
	FAshfallSessionCore* C = Core();
	if (!C || !IsAlive()) return;
	const float Reduction = C->Character() ? FMath::Clamp(C->Character()->Stat(TEXT("nanoCostReduction")), 0.f, .75f) : 0.f;
	const float Cost = FAshfallCombatVerbs::HotNanoCost * (1.f - Reduction);
	if (LatticeNano < Cost)
	{
		if (Now() > EmptyNotice) { EmptyNotice = Now() + 2.f; Notify(FString::Printf(TEXT("Need %.0f nano for Nano Mend. Use a Nanostim to replenish."), Cost), TEXT("Lattice")); }
		return;
	}
	const float CpuSpeed = C->Character() ? FMath::Max(1.f, C->Character()->Stat(TEXT("latticeCpuSpeed"))) : 1.f;
	LatticeNano -= Cost;
	LastNanoCastTime = Now();
	HotReadyAt = Now() + FAshfallCombatVerbs::HotCooldown / CpuSpeed;
	HotUntil = Now() + FAshfallCombatVerbs::HotDuration;
	NextHotTickAt = Now() + FAshfallCombatVerbs::HotTickInterval;
	++HotsCast;
	Heal(FAshfallCombatVerbs::HotHealPerTick * C->HealingScale());
	const FLinearColor Col = NanoAccentColor(FAshfallLatticeModel::NanoMend);
	AAshfallCombatFx::Flash(GetWorld(), NanoEmitterUnreal(), Col, 14.f, 0.16f, 450.f, 220.f);
	if (const AAshfallCharacter* Ch = Character.Get())
	{
		AAshfallCombatFx::NanoRingWave(GetWorld(), Ch->GetActorLocation() + FVector(0.0, 0.0, 20.0), Col, 150.f, 0.30f);
		AAshfallCombatFx::Sparks(GetWorld(), Ch->GetActorLocation() + FVector(0.0, 0.0, 25.0), FVector::UpVector, Col, 14);
	}
	if (DrawClip)
	{
		FAshfallCombatSound::Play2D(this, DrawClip, 0.6f, 1.35f);
	}
	Notify(FString::Printf(TEXT("Nano Mend active (%.0f s): restoring health over time."), FAshfallCombatVerbs::HotDuration), TEXT("Lattice"));
}

bool UAshfallPlayerCombat::TryNanoRepair()
{
	FAshfallSessionCore* C = Core();
	if (!C || !IsAlive() || NanoCast.Active()) return false;
	if (C->Device() && !C->Device()->Online(FAshfallLatticeModel::NanoRepair)) return false;
	if (Now() < RepairReadyAt)
	{
		if (Now() > EmptyNotice) { EmptyNotice = Now() + 1.2f; Notify(FString::Printf(TEXT("Nano Repair recharging (%.1f s)."), RepairReadyAt - Now()), TEXT("Lattice")); }
		return false;
	}
	const float Reduction = C->Character() ? FMath::Clamp(C->Character()->Stat(TEXT("nanoCostReduction")), 0.f, .75f) : 0.f;
	const float Cost = FAshfallCombatVerbs::RepairNanoCost * (1.f - Reduction);
	if (LatticeNano < Cost)
	{
		if (Now() > EmptyNotice) { EmptyNotice = Now() + 2.f; Notify(FString::Printf(TEXT("Need %.0f nano for Nano Repair. Use a Nanostim to replenish."), Cost), TEXT("Lattice")); }
		return false;
	}
	return BeginNanoCast(FAshfallLatticeModel::NanoRepair);
}

void UAshfallPlayerCombat::ExecuteNanoRepair()
{
	FAshfallSessionCore* C = Core();
	if (!C || !IsAlive()) return;
	const float Reduction = C->Character() ? FMath::Clamp(C->Character()->Stat(TEXT("nanoCostReduction")), 0.f, .75f) : 0.f;
	const float Cost = FAshfallCombatVerbs::RepairNanoCost * (1.f - Reduction);
	if (LatticeNano < Cost)
	{
		if (Now() > EmptyNotice) { EmptyNotice = Now() + 2.f; Notify(FString::Printf(TEXT("Need %.0f nano for Nano Repair. Use a Nanostim to replenish."), Cost), TEXT("Lattice")); }
		return;
	}
	const float CpuSpeed = C->Character() ? FMath::Max(1.f, C->Character()->Stat(TEXT("latticeCpuSpeed"))) : 1.f;
	LatticeNano -= Cost;
	LastNanoCastTime = Now();
	RepairReadyAt = Now() + FAshfallCombatVerbs::RepairCooldown / CpuSpeed;
	++RepairsCast;
	const float Gained = Heal(FAshfallCombatVerbs::RepairHealAmount * C->HealingScale());
	const FLinearColor Col = NanoAccentColor(FAshfallLatticeModel::NanoRepair);
	AAshfallCombatFx::Flash(GetWorld(), NanoEmitterUnreal(), Col, 14.f, 0.16f, 450.f, 220.f);
	if (const AAshfallCharacter* Ch = Character.Get())
	{
		AAshfallCombatFx::NanoRingWave(GetWorld(), Ch->GetActorLocation() + FVector(0.0, 0.0, 20.0), Col, 150.f, 0.30f);
		AAshfallCombatFx::Sparks(GetWorld(), Ch->GetActorLocation() + FVector(0.0, 0.0, 25.0), FVector::UpVector, Col, 14);
	}
	if (DrawClip) FAshfallCombatSound::Play2D(this, DrawClip, 0.65f, 1.15f);
	Notify(FString::Printf(TEXT("Nano Repair restored +%d health."), FMath::RoundToInt(Gained)), TEXT("Lattice"));
}

bool UAshfallPlayerCombat::TryRunLatticeProgram(const FString& ProgramId)
{
	if (ProgramId == FAshfallLatticeModel::NanoAegis) return TryNanoShield();
	if (ProgramId == FAshfallLatticeModel::NanoMend) return TryNanoHot();
	if (ProgramId == FAshfallLatticeModel::NanoSnare) return TryNanoSnare();
	if (ProgramId == FAshfallLatticeModel::NanoRepair) return TryNanoRepair();
	if (ProgramId == FAshfallLatticeModel::EmpPulse) return TryNanoEmp();
	if (ProgramId == FAshfallLatticeModel::NanoOvercharge) return TryNanoOvercharge();
	if (ProgramId == FAshfallLatticeModel::NanoHijack) return TryNanoHijack();
	if (ProgramId == FAshfallLatticeModel::ReconDrone) return TryToggleReconDrone();
	return false;
}

float UAshfallPlayerCombat::ProgramCooldownRemaining(const FString& ProgramId) const
{
	const float N = Now();
	if (ProgramId == FAshfallLatticeModel::NanoAegis) return FMath::Max(0.f, ShieldReadyAt - N);
	if (ProgramId == FAshfallLatticeModel::NanoMend) return FMath::Max(0.f, HotReadyAt - N);
	if (ProgramId == FAshfallLatticeModel::NanoSnare) return FMath::Max(0.f, SnareReadyAt - N);
	if (ProgramId == FAshfallLatticeModel::NanoRepair) return FMath::Max(0.f, RepairReadyAt - N);
	if (ProgramId == FAshfallLatticeModel::EmpPulse) return FMath::Max(0.f, EmpReadyAt - N);
	if (ProgramId == FAshfallLatticeModel::NanoOvercharge) return FMath::Max(0.f, OverchargeReadyAt - N);
	if (ProgramId == FAshfallLatticeModel::NanoHijack) return FMath::Max(0.f, HijackReadyAt - N);
	if (ProgramId == FAshfallLatticeModel::ReconDrone) return FMath::Max(0.f, DroneReadyAt - N);
	return 0.f;
}

float UAshfallPlayerCombat::ProgramCooldownFraction(const FString& ProgramId) const
{
	const float Rem = ProgramCooldownRemaining(ProgramId);
	if (Rem <= 0.f) return 0.f;
	const FAshfallSessionCore* C = Core();
	const float CpuSpeed = (C && C->Character()) ? FMath::Max(1.f, C->Character()->Stat(TEXT("latticeCpuSpeed"))) : 1.f;
	float Base = 1.f;
	if (ProgramId == FAshfallLatticeModel::NanoAegis) Base = FAshfallCombatVerbs::ShieldCooldown;
	else if (ProgramId == FAshfallLatticeModel::NanoMend) Base = FAshfallCombatVerbs::HotCooldown;
	else if (ProgramId == FAshfallLatticeModel::NanoSnare) Base = FAshfallCombatVerbs::SnareCooldown;
	else if (ProgramId == FAshfallLatticeModel::NanoRepair) Base = FAshfallCombatVerbs::RepairCooldown;
	else if (ProgramId == FAshfallLatticeModel::EmpPulse) Base = FAshfallCombatVerbs::EmpCooldown;
	else if (ProgramId == FAshfallLatticeModel::NanoOvercharge) Base = FAshfallCombatVerbs::OverchargeCooldown;
	else if (ProgramId == FAshfallLatticeModel::NanoHijack) Base = FAshfallTacticalRules::HijackCooldown;
	else if (ProgramId == FAshfallLatticeModel::ReconDrone) Base = 4.f;
	return FMath::Clamp(Rem / FMath::Max(0.1f, Base / CpuSpeed), 0.f, 1.f);
}

bool UAshfallPlayerCombat::IsProgramActive(const FString& ProgramId) const
{
	if (ProgramId == FAshfallLatticeModel::NanoAegis) return IsShieldActive();
	if (ProgramId == FAshfallLatticeModel::NanoMend) return IsHotActive();
	if (ProgramId == FAshfallLatticeModel::NanoOvercharge) return IsOvercharged();
	if (ProgramId == FAshfallLatticeModel::NanoHijack) return IsRemoteControllingDroid();
	if (ProgramId == FAshfallLatticeModel::ReconDrone) return IsPilotingReconDrone();
	return false;
}

bool UAshfallPlayerCombat::IsRemoteControllingDroid() const
{
	AAshfallDroid* D = RemoteControlledDroid.Get();
	return D && D->IsAliveDroid() && D->IsHacked() && D->IsRemoteControlled();
}

AAshfallDroid* UAshfallPlayerCombat::GetRemoteDroid() const
{
	AAshfallDroid* D = RemoteControlledDroid.Get();
	return (D && D->IsAliveDroid() && D->IsHacked()) ? D : nullptr;
}

void UAshfallPlayerCombat::ReleaseRemoteDroid()
{
	if (AAshfallDroid* D = RemoteControlledDroid.Get())
	{
		D->ReleaseRemoteControl();
		RemoteControlledDroid.Reset();
		if (AAshfallCharacter* Ch = Character.Get())
		{
			Ch->SetInputBlocked(false);
			Ch->BlendToFollowCamera(0.25f);
		}
		if (D->IsAliveDroid() && D->IsHacked())
		{
			Notify(FString::Printf(TEXT("Override link autonomous — %s will continue fighting for %.0fs."), *D->GetDisplayName(), D->HackRemainingSeconds()), TEXT("Lattice"));
		}
	}
}

bool UAshfallPlayerCombat::TryNanoHijack()
{
	if (IsRemoteControllingDroid())
	{
		ReleaseRemoteDroid();
		return true;
	}
	if (IsPilotingReconDrone())
	{
		RecallReconDrone();
	}
	FAshfallSessionCore* C = Core();
	if (!C || !InBerms() || !IsAlive() || NanoCast.Active()) return false;
	const FAshfallLatticeModel* Dev = C->Device();
	if (!Dev || !Dev->Online(FAshfallLatticeModel::NanoHijack))
	{
		Notify(TEXT("Lattice Override is offline — craft & install the Override Chip in Diagnostics (N)."), TEXT("Lattice"));
		return false;
	}
	if (Now() < HijackReadyAt)
	{
		Notify(FString::Printf(TEXT("Lattice Override recharging (%.1fs)."), HijackReadyAt - Now()), TEXT("Lattice"));
		return false;
	}
	const float NanoSkill = C->Character() ? C->Character()->Stat(TEXT("nanotechnology")) : 0.f;
	const float MaxDistM = FAshfallTacticalRules::HijackRange(NanoSkill);
	AAshfallDroid* Target = GetNanoTarget();
	if (!Target) Target = TargetUnderCrosshair(MaxDistM * 100.f);
	if (!Target || !Target->IsAliveDroid())
	{
		Notify(TEXT("Look at a droid or cycle targets (Tab) before running Lattice Override."), TEXT("Lattice"));
		return false;
	}
	const float DistM = float(FVector::Dist(FeetUnity(), Target->GetUnityPos()));
	if (DistM > MaxDistM)
	{
		Notify(FString::Printf(TEXT("Target out of override range (%.0f m max)."), MaxDistM), TEXT("Lattice"));
		return false;
	}
	if (!FAshfallTacticalRules::CanHijack(Target->IsOrganic(), Target->ThreatLevel, Target->IsAliveDroid()))
	{
		Notify(TEXT("Cannot override organic beasts — mechanical droids only."), TEXT("Lattice"));
		return false;
	}
	const float Reduction = C->Character() ? FMath::Clamp(C->Character()->Stat(TEXT("nanoCostReduction")), 0.f, .75f) : 0.f;
	const float Cost = FAshfallTacticalRules::HijackCost * (1.f - Reduction);
	if (LatticeNano < Cost)
	{
		Notify(FString::Printf(TEXT("Not enough Lattice nano (need %.0f)."), Cost), TEXT("Lattice"));
		return false;
	}
	const float CpuSpeed = C->Character() ? FMath::Max(1.f, C->Character()->Stat(TEXT("latticeCpuSpeed"))) : 1.f;
	LatticeNano -= Cost;
	LastNanoCastTime = Now();
	HijackReadyAt = Now() + FAshfallTacticalRules::HijackCooldown / CpuSpeed;
	const bool bUnalerted = !Target->IsHostileState();
	const float DurationS = FAshfallTacticalRules::HijackDuration(NanoSkill, bUnalerted, Target->ThreatLevel);
	if (!Target->BeginHack(DurationS, true))
	{
		return false;
	}
	RemoteControlledDroid = Target;
	if (AAshfallCharacter* Ch = Character.Get())
	{
		Ch->SetInputBlocked(true);
		Ch->BlendViewTo(Target, 0.28f);
	}
	AAshfallCombatFx::NanoPulse(GetWorld(), NanoEmitterUnreal(), FAshfallUnitySpace::PositionToUnreal(Target->WeakPointCentre()), FLinearColor(0.25f, 3.2f, 2.8f), 0.35f);
	Notify(FString::Printf(TEXT("Override link established on %s (%.0fs) — LMB attack, E overload blast, H release."), *Target->GetDisplayName(), DurationS), TEXT("Lattice"));
	return true;
}

bool UAshfallPlayerCombat::IsPilotingReconDrone() const
{
	return ReconDrone.IsValid() && !ReconDrone->IsActorBeingDestroyed();
}

void UAshfallPlayerCombat::RecallReconDrone()
{
	if (AAshfallReconDrone* D = ReconDrone.Get())
	{
		D->Destroy();
		ReconDrone.Reset();
		if (AAshfallCharacter* Ch = Character.Get())
		{
			Ch->SetInputBlocked(false);
			Ch->BlendToFollowCamera(0.25f);
		}
		Notify(TEXT("Recon drone recalled."), TEXT("Lattice"));
	}
}

bool UAshfallPlayerCombat::TryToggleReconDrone()
{
	if (IsPilotingReconDrone())
	{
		RecallReconDrone();
		return true;
	}
	if (IsRemoteControllingDroid()) ReleaseRemoteDroid();
	FAshfallSessionCore* C = Core();
	AAshfallCharacter* Ch = Character.Get();
	if (!C || !Ch || !InBerms() || !IsAlive() || NanoCast.Active()) return false;
	const FAshfallLatticeModel* Dev = C->Device();
	if (!Dev || !Dev->Online(FAshfallLatticeModel::ReconDrone))
	{
		Notify(TEXT("Air Recon Drone is offline — craft & install the Drone Chip in Diagnostics (N)."), TEXT("Lattice"));
		return false;
	}
	if (Now() < DroneReadyAt)
	{
		Notify(FString::Printf(TEXT("Recon drone cooling down (%.1fs)."), DroneReadyAt - Now()), TEXT("Lattice"));
		return false;
	}
	if (AAshfallReconDrone* Spawned = GetWorld()->SpawnActor<AAshfallReconDrone>())
	{
		ReconDrone = Spawned;
		DroneReadyAt = Now() + 3.f;
		Spawned->Launch(Ch, Ch->GetFeetLocation(), Ch->GetViewYaw());
		Ch->SetInputBlocked(true);
		Ch->BlendViewTo(Spawned, 0.25f);
		Notify(TEXT("Recon drone launched — WASD/Space/Ctrl fly, LMB lure, B Pip sabotage, Y recall."), TEXT("Recon Drone"));
		return true;
	}
	return false;
}

bool UAshfallPlayerCombat::TryPipStealthSabotage()
{
	if (!InBerms() || !IsAlive()) return false;
	AAshfallPip* Pip = nullptr;
	if (TActorIterator<AAshfallPip> It(GetWorld()); It)
	{
		Pip = *It;
	}
	if (!Pip)
	{
		Notify(TEXT("Pip is not active in the world."), TEXT("Pip"));
		return false;
	}
	FString Msg;
	if (Pip->IsChargeArmed())
	{
		return Pip->DetonateBreachCharge(Msg);
	}
	const AAshfallCharacter* Ch = Character.Get();
	const APlayerController* PC = Ch ? Cast<APlayerController>(Ch->GetController()) : nullptr;
	FVector CamLoc = Ch ? Ch->GetActorLocation() + FVector(0.0, 0.0, 65.0) : FVector::ZeroVector;
	FVector CamDir = Ch ? Ch->GetActorForwardVector() : FVector::ForwardVector;
	if (PC && PC->PlayerCameraManager)
	{
		CamLoc = PC->PlayerCameraManager->GetCameraLocation();
		CamDir = PC->PlayerCameraManager->GetCameraRotation().Vector();
	}
	FHitResult Hit;
	FCollisionQueryParams Params(SCENE_QUERY_STAT(AshfallPipSabotageTrace), false, Ch);
	const FVector End = CamLoc + CamDir * (FAshfallTacticalRules::SabotageMaxRangeM * 100.f);
	const FVector TargetUe = GetWorld()->LineTraceSingleByChannel(Hit, CamLoc, End, ECC_Visibility, Params) ? Hit.ImpactPoint : End;
	return Pip->CommitStealthSabotage(FAshfallUnitySpace::PositionToUnity(TargetUe), Msg);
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
	WeaponNano = Stats().NanoMax;
	LatticeNano = LatticeNanoMax;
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
	WeaponNano = Stats().NanoMax;
	LatticeNano = LatticeNanoMax;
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

void UAshfallPlayerCombat::CycleOrToggleWeapon()
{
	const FString Other = (ActiveSlotValue == TEXT("primary")) ? TEXT("secondary") : TEXT("primary");
	if (!bArmed)
	{
		ToggleDraw(ActiveSlotValue);
		if (!bArmed) ToggleDraw(Other);
		return;
	}
	FAshfallSessionCore* C = Core();
	const FAshfallCraftWeapon* W = (C && C->Character() && C->Crafting()) ? C->Crafting()->FindWeapon(C->Character()->Equipped(Other)) : nullptr;
	const bool bHasOther = W && C->Crafting()->GetLoadout(W->Id) && !OnBench(Other);
	ToggleDraw(bHasOther ? Other : ActiveSlotValue);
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

float UAshfallPlayerCombat::ComputeRuntimeShotCone(float BaseConeDegrees, bool bAiming)
{
	return FMath::Max(0.f, BaseConeDegrees) * (bAiming ? 0.55f : 0.72f);
}

FVector2D UAshfallPlayerCombat::ComputeShotScatter(float ConeDegrees, float AngleRadians, float RadialUnit01)
{
	const float R = FMath::Pow(FMath::Clamp(RadialUnit01, 0.f, 1.f), 1.25f) * FMath::Max(0.f, ConeDegrees);
	return FVector2D(FMath::Cos(AngleRadians) * R, FMath::Sin(AngleRadians) * R);
}

UAshfallHealthComponent* UAshfallPlayerCombat::AimAssist(const FVector& OriginUe, const FVector& ForwardUe, float MaxDistanceCm, float RangeCm, float Degrees) const
{
	(void)MaxDistanceCm;
	UAshfallHealthComponent* Best = nullptr;
	float BestAngle = Degrees;
	UWorld* World = GetWorld();
	for (UAshfallHealthComponent* H : UAshfallHealthComponent::Targets(World))
	{
		if (!H || !H->Alive() || H == Health) continue;
		const FVector To = H->AimPointUnreal() - OriginUe;
		const float D = float(To.Size());
		if (D > RangeCm) continue;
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
	if (WeaponNano < S.NanoPerShot)
	{
		const TArray<USoundBase*>& Clicks = RifleActive() && RifleEmpty.Num() > 0 ? RifleEmpty : EmptyClips;
		FAshfallCombatSound::Play2D(this, Clicks.Num() > 0 ? Pick(Clicks, LastEmpty) : EmptyClip, .7f);
		if (Now() > EmptyNotice) { EmptyNotice = Now() + 3.f; Notify(TEXT("Pistol charge depleted. Hold fire to let it refill.")); }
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
	WeaponNano -= S.NanoPerShot;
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
		* (Ch->IsCrouching() ? 0.80f : 1.f)
		* (Rules ? FAshfallWeaponCondition::SpreadScale(Rules, L->Durability()) : 1.f)
		* FAshfallInteractHooks::PackSteadyScale(World);
	const float Since = Now() - HeatShot;
	const float HeatScale = FAshfallWeaponFeel::ScatterScale(FAshfallWeaponFeel::Decay(HeatValue, Since));
	Cone *= HeatScale;
	HeatValue = FAshfallWeaponFeel::HeatAfterShot(HeatValue, Since, S.ScatterGrowth);
	HeatShot = Now();
	if (HeatValue >= 0.75f && Now() >= NextOverheatAudio && OverheatClip)
	{
		NextOverheatAudio = Now() + 1.5f;
		FAshfallCombatSound::Play2D(this, OverheatClip, 0.45f, 1.35f);
	}
	Cone = ComputeRuntimeShotCone(Cone, bAiming);
	LastCone = Cone;
	const FVector2D Scatter = ComputeShotScatter(Cone, FMath::FRandRange(0.f, 2.f * PI), FMath::FRand());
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
		const float AssistDeg = S.AimAssist * (bAiming ? 0.55f : 0.42f);
		if (UAshfallHealthComponent* Assisted = AimAssist(Origin, Dir, bHit ? float(Hit.Distance) : RangeCm, RangeCm, AssistDeg)) { Target = Assisted; End = Assisted->AimPointUnreal(); }
	}
	AAshfallDroid* Droid = Target && Target->Alive() ? Cast<AAshfallDroid>(Target->GetOwner()) : nullptr;
	float WeakAt = -1.f;
	bool bWeakHit = false;
	FVector WeakPointU = FVector::ZeroVector;
	if (Droid)
	{
		const FVector OriginU = FAshfallUnitySpace::PositionToUnity(Origin), DirU = FAshfallUnitySpace::DirectionToUnity(Dir);
		bWeakHit = Droid->WeakPointTest(OriginU, DirU, bDirect ? float(Hit.Distance) / 100.f : float(FVector::Dist(Origin, End)) / 100.f, WeakAt,
			FAshfallCombatVerbs::WeakPointRadiusScale(bOvercharged, bEye));
		if (bWeakHit) WeakPointU = OriginU + DirU * WeakAt;
	}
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

	if (FAshfallFieldOrders* Orders = C->Orders())
	{
		Orders->OnShot(FAshfallUnitySpace::DirectionToUnity(Dir), FeetUnity(), C->Now());
	}

	if (!Target || !Target->Alive()) return;
	++Hits;
	const bool bCritical = S.CriticalChance > 0.f && FMath::FRand() < FMath::Clamp(S.CriticalChance / 100.f, 0.f, 1.f);
	const float AmmoScale = bConsumedAmmo ? FAshfallBermsBallistics::DamageScaleFor(ShotAmmo) : 1.f;
	float Damage = S.Damage * (bCritical ? FMath::Max(1.f, S.CriticalMultiplier) : 1.f) * AmmoScale * (bOvercharged ? FAshfallCombatVerbs::OverchargeDamageScale : 1.f);
	const float Distance = float(FVector::Dist(Ch->GetFeetLocation(), End)) / 100.f;
	Damage *= FAshfallWeaponBallistics::Falloff(Distance, S.Range);
	if (Droid && bConsumedAmmo && FAshfallBermsBallistics::AppliesEmpStrip(ShotAmmo))
		Droid->ApplyEmp(FAshfallBermsBallistics::EmpRoundStunSeconds, FAshfallBermsBallistics::EmpRoundStripFraction, FAshfallBermsBallistics::EmpRoundStripSeconds);
	bool bArmouredHit = false;
	if (Droid && Droid->Record.IsValid())
	{
		const float Armour = FAshfallCombatVerbs::StrippedArmour(Droid->ThreatArmour, Droid->EffectiveArmourStrip(Now()));
		const float Pen = S.ArmourPenetration + (bConsumedAmmo ? FAshfallBermsBallistics::ArmourPenBonusFor(ShotAmmo) : 0.f) + (bOvercharged ? FAshfallCombatVerbs::OverchargeArmourPenBonus : 0.f);
		bArmouredHit = Armour > Pen + 0.05f;
		Damage = FAshfallWeaponBallistics::ArmourReduced(Damage, Armour, Pen);
	}
	LastHitDamage = Damage; LastHitDistance = Distance;
	const FVector Point = bWeakHit ? WeakPointU : FAshfallUnitySpace::PositionToUnity(End);
	if (bWeakHit) { ++WeakPointHits; Droid->NoteWeakPointHit(); }
	if (Droid && (bWeakHit || bCritical)) { Droid->MarkCriticalHit(); }
	const float Before = Target->Current();
	Target->Damage(Damage, Point, bWeakHit ? Droid->WeakPointMultiplier() : 1.f);
	if (Droid) Droid->ClearCriticalMark();
	const float Dealt = FMath::Max(0.f, Before - Target->Current());
	if (!Droid && Dealt >= 0.5f && Target->GetOwner() && GetWorld())
	{
		const FVector Anchor = End + FVector(0.0, 0.0, 28.0);
		FAshfallCombatNumberEvent Ev;
		Ev.World = GetWorld();
		Ev.TargetActor = Target->GetOwner();
		Ev.WorldLocation = Anchor;
		Ev.LocalOffset = Anchor - Target->GetOwner()->GetActorLocation();
		Ev.Amount = Dealt;
		Ev.Kind = bCritical ? EAshfallCombatNumberKind::EnemyCritical : EAshfallCombatNumberKind::EnemyDamage;
		UAshfallHealthComponent::BroadcastCombatNumber(Ev);
	}
	const bool bKilled = !Target->Alive();
	if (bCritical || bWeakHit) ++CriticalHits;
	if (bKilled && HitKillClip)
	{
		FAshfallCombatSound::Play2D(this, HitKillClip, 0.55f, FMath::FRandRange(0.97f, 1.03f));
	}
	else if ((bWeakHit || bCritical) && HitCritClip)
	{
		FAshfallCombatSound::Play2D(this, HitCritClip, 0.6f, bWeakHit ? 1.08f : 1.f);
	}
	else if (FAshfallSettings::Get().bHitMarkers && HitTickClip)
	{
		FAshfallCombatSound::Play2D(this, HitTickClip, 0.38f, FMath::FRandRange(0.96f, 1.04f));
	}
	if (bArmouredHit && ShieldClangClip)
	{
		FAshfallCombatSound::Play2D(this, ShieldClangClip, 0.42f, FMath::FRandRange(0.94f, 1.08f));
	}
	LastHit.Target = Target->GetOwner() ? Target->GetOwner()->GetName() : FString();
	LastHit.Point = Point; LastHit.Dealt = FMath::Max(0.f, Before - Target->Current());
	LastHit.bCritical = bCritical || bWeakHit; LastHit.bWeakPoint = bWeakHit; LastHit.bKilled = bKilled;
	LastHit.Zone = bWeakHit ? Droid->WeakPointLabel() : FString();
	bHasLastHit = true;
	if (Droid)
	{
		if (bKilled)
		{
			if (PrimaryTarget.Get() == Droid) PrimaryTarget.Reset();
			if (SecondaryTarget.Get() == Droid) SecondaryTarget.Reset();
			AwardKill(Droid);
		}
		else
		{
			SetPrimaryTarget(Droid);
		}
	}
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

bool UAshfallPlayerCombat::ResolveThirdPersonWeaponMount(
	const USkeletalMeshComponent* Body,
	FName ConfiguredBone,
	bool bIsRifle,
	const FTransform& LegacyHolderLocal,
	FName& OutAttachBone,
	FTransform& OutHolderRelative)
{
	if (Body && !ConfiguredBone.IsNone() && (Body->GetBoneIndex(ConfiguredBone) != INDEX_NONE || Body->DoesSocketExist(ConfiguredBone)))
	{
		OutAttachBone = ConfiguredBone;
		OutHolderRelative = LegacyHolderLocal;
		return true;
	}
	const FName MetaHumanHandR(TEXT("hand_r"));
	if (Body && (Body->GetBoneIndex(MetaHumanHandR) != INDEX_NONE || Body->DoesSocketExist(MetaHumanHandR)))
	{
		OutAttachBone = MetaHumanHandR;
		// MetaHuman hand_r axes: -X fingers, +Y palm, +Z thumb-side.
		// Holder axes: +Y barrel forward, +Z weapon up, +X weapon left -> Yaw +90 aligns barrel to -X and top to +Z.
		const FVector GripOffset = bIsRifle ? FVector(-9.0, 3.0, 0.5) : FVector(-8.5, 2.8, 0.5);
		OutHolderRelative = FTransform(FRotator(0.0, 90.0, 0.0), GripOffset, FVector::OneVector);
		return true;
	}
	OutAttachBone = ConfiguredBone;
	OutHolderRelative = LegacyHolderLocal;
	return false;
}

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
	auto Make = [&](const TCHAR* Key, bool bIsRifle, TObjectPtr<USceneComponent>& Holder, TObjectPtr<USceneComponent>& Muzzle)
	{
		const TSharedPtr<FJsonObject> W = FAshfallCombatData::Obj(Ws, Key);
		const FName ConfiguredBone(*FAshfallCombatData::Str(W, TEXT("parentBone"), TEXT("RightHand")));
		const FTransform LegacyHolderLocal = FAshfallCombatData::UnityLocalToUnreal(FAshfallCombatData::Obj(W, TEXT("holderLocal")));
		FName AttachBone = ConfiguredBone;
		FTransform HolderRelative = LegacyHolderLocal;
		ResolveThirdPersonWeaponMount(Body, ConfiguredBone, bIsRifle, LegacyHolderLocal, AttachBone, HolderRelative);
		Holder = NewObject<USceneComponent>(Ch, NAME_None, RF_Transient);
		Holder->SetupAttachment(Body, AttachBone);
		Holder->SetVisibility(false);
		Holder->RegisterComponent();
		Holder->SetRelativeTransform(HolderRelative);
		UStaticMeshComponent* M = NewObject<UStaticMeshComponent>(Ch, NAME_None, RF_Transient);
		M->SetupAttachment(Holder);
		M->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		M->SetVisibility(false);
		if (UStaticMesh* SM = FAshfallCombatAssets::Static(FAshfallCombatData::Str(W, TEXT("unrealStaticMesh")))) M->SetStaticMesh(SM);
		M->RegisterComponent();
		M->SetRelativeTransform(FAshfallCombatData::UnityLocalToUnreal(FAshfallCombatData::Obj(W, TEXT("meshLocal"))));
		Muzzle = NewObject<USceneComponent>(Ch, NAME_None, RF_Transient);
		Muzzle->SetupAttachment(Holder);
		Muzzle->RegisterComponent();
		Muzzle->SetRelativeTransform(FAshfallCombatData::UnityLocalToUnreal(FAshfallCombatData::Obj(W, TEXT("muzzleLocal"))));
		Holder->SetVisibility(false, true);
	};
	Make(TEXT("ScrapPistol"), false, PistolHolder, PistolMuzzle);
	Make(TEXT("FieldRifle"), true, RifleHolder, RifleMuzzle);
	BuildPistolModAttachments(Ch, PistolHolder, PistolModMeshes);
}

void UAshfallPlayerCombat::BuildPistolModAttachments(AActor* Owner, USceneComponent* Holder, TMap<FString, TObjectPtr<UStaticMeshComponent>>& OutMeshes)
{
	if (!Owner || !Holder || OutMeshes.Num() > 0) return;
	UStaticMesh* Cyl = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Cylinder.Cylinder"), nullptr, LOAD_NoWarn | LOAD_Quiet);
	UStaticMesh* Box = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Cube.Cube"), nullptr, LOAD_NoWarn | LOAD_Quiet);
	UMaterialInterface* MatMetal = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Ashfall/Ported/Combat/Weapons/_SM_ScrapPistol/M_pistol.M_pistol"), nullptr, LOAD_NoWarn | LOAD_Quiet);
	UMaterialInterface* MatGlass = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Ashfall/Ported/Combat/Weapons/_SM_ScrapPistol/glass_cell.glass_cell"), nullptr, LOAD_NoWarn | LOAD_Quiet);
	if (!Cyl || !Box) return;

	auto AddPart = [&](const TCHAR* Slot, UStaticMesh* Mesh, UMaterialInterface* Mat, const FVector& Loc, const FRotator& Rot, const FVector& Scale)
	{
		UStaticMeshComponent* C = NewObject<UStaticMeshComponent>(Owner, NAME_None, RF_Transient);
		C->SetupAttachment(Holder);
		C->SetStaticMesh(Mesh);
		if (Mat) C->SetMaterial(0, Mat);
		C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		C->SetGenerateOverlapEvents(false);
		C->SetCastShadow(false);
		C->SetRelativeLocationAndRotation(Loc, Rot);
		C->SetRelativeScale3D(Scale);
		C->SetVisibility(false);
		C->RegisterComponent();
		OutMeshes.Add(Slot, C);
	};
	// PistolHolder axes: +Y forward along barrel, +Z up, grip origin at (0,0,0), muzzle at (0, 21.4, 3.0) cm.
	AddPart(TEXT("grip"), Box, MatMetal, FVector(0.0, 0.2, -1.2), FRotator(0.0, 0.0, -12.0), FVector(0.032, 0.044, 0.078));
	AddPart(TEXT("barrel"), Cyl, MatMetal, FVector(0.0, 17.5, 3.1), FRotator(0.0, 0.0, 90.0), FVector(0.022, 0.022, 0.095));
	AddPart(TEXT("cell"), Cyl, MatGlass ? MatGlass : MatMetal, FVector(2.3, 8.5, 2.4), FRotator(0.0, 0.0, 90.0), FVector(0.018, 0.018, 0.055));
}

void UAshfallPlayerCombat::SyncPistolModAttachments(const FAshfallWeaponLoadout* Loadout, const TMap<FString, TObjectPtr<UStaticMeshComponent>>& Meshes, bool bHolderVisible)
{
	if (Meshes.Num() == 0) return;
	UMaterialInterface* MatMetal = nullptr;
	UMaterialInterface* MatEmissive = nullptr;
	UMaterialInterface* MatGlass = nullptr;
	const bool bIsPistol = Loadout && Loadout->WeaponId() == TEXT("weapon_scrap_pistol");
	for (const TPair<FString, TObjectPtr<UStaticMeshComponent>>& KV : Meshes)
	{
		UStaticMeshComponent* Comp = KV.Value.Get();
		if (!Comp) continue;
		const FName Fitted = (bHolderVisible && bIsPistol) ? Loadout->Fitted(KV.Key) : NAME_None;
		const bool bShow = bHolderVisible && !Fitted.IsNone();
		if (Comp->IsVisible() != bShow) Comp->SetVisibility(bShow);
		if (!bShow) continue;
		const FString Id = Fitted.ToString();
		const bool bMk2 = Id.Contains(TEXT("gyro")) || Id.Contains(TEXT("lattice")) || Id.Contains(TEXT("overclocked"));
		if (bMk2)
		{
			if (!MatEmissive) MatEmissive = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Ashfall/Ported/Combat/Weapons/_SM_ScrapPistol/M_pistol_emissive.M_pistol_emissive"), nullptr, LOAD_NoWarn | LOAD_Quiet);
			if (MatEmissive && Comp->GetMaterial(0) != MatEmissive) Comp->SetMaterial(0, MatEmissive);
		}
		else if (KV.Key == TEXT("cell"))
		{
			if (!MatGlass) MatGlass = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Ashfall/Ported/Combat/Weapons/_SM_ScrapPistol/glass_cell.glass_cell"), nullptr, LOAD_NoWarn | LOAD_Quiet);
			if (MatGlass && Comp->GetMaterial(0) != MatGlass) Comp->SetMaterial(0, MatGlass);
		}
		else
		{
			if (!MatMetal) MatMetal = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Ashfall/Ported/Combat/Weapons/_SM_ScrapPistol/M_pistol.M_pistol"), nullptr, LOAD_NoWarn | LOAD_Quiet);
			if (MatMetal && Comp->GetMaterial(0) != MatMetal) Comp->SetMaterial(0, MatMetal);
		}
	}
}

void UAshfallPlayerCombat::SyncPistolMods()
{
	const bool bFp = FirstPersonView.IsValid() && FirstPersonView->IsVisible();
	const bool bPistol = bArmed && !RifleActive() && !bFp;
	SyncPistolModAttachments(Loadout(), PistolModMeshes, bPistol);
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
	const AAshfallCharacter* Ch = Character.Get();
	USkeletalMeshComponent* Body = Ch ? Ch->GetMesh() : nullptr;
	if (Body && Body->GetSkeletalMeshAsset())
	{
		auto VerifyMount = [&](USceneComponent* Holder, const TCHAR* Key, bool bIsRifle)
		{
			if (!Holder) return;
			const FName CurrentSocket = Holder->GetAttachSocketName();
			if (Holder->GetAttachParent() == Body && !CurrentSocket.IsNone() && (Body->GetBoneIndex(CurrentSocket) != INDEX_NONE || Body->DoesSocketExist(CurrentSocket)))
			{
				return;
			}
			const TSharedPtr<FJsonObject> Ws = FAshfallCombatData::Obj(FAshfallCombatData::Get().Weapons, TEXT("weapons"));
			const TSharedPtr<FJsonObject> W = FAshfallCombatData::Obj(Ws, Key);
			const FName ConfiguredBone(*FAshfallCombatData::Str(W, TEXT("parentBone"), TEXT("RightHand")));
			const FTransform LegacyHolderLocal = FAshfallCombatData::UnityLocalToUnreal(FAshfallCombatData::Obj(W, TEXT("holderLocal")));
			FName AttachBone = ConfiguredBone;
			FTransform HolderRelative = LegacyHolderLocal;
			if (ResolveThirdPersonWeaponMount(Body, ConfiguredBone, bIsRifle, LegacyHolderLocal, AttachBone, HolderRelative))
			{
				Holder->AttachToComponent(Body, FAttachmentTransformRules::SnapToTargetNotIncludingScale, AttachBone);
				Holder->SetRelativeTransform(HolderRelative);
			}
		};
		VerifyMount(PistolHolder, TEXT("ScrapPistol"), false);
		VerifyMount(RifleHolder, TEXT("FieldRifle"), true);
	}
	const bool bFp = FirstPersonView.IsValid() && FirstPersonView->IsVisible();
	const bool bPistol = bArmed && !RifleActive() && !bFp, bRifle = bArmed && RifleActive() && !bFp;
	if (PistolHolder && PistolHolder->IsVisible() != bPistol) PistolHolder->SetVisibility(bPistol, true);
	if (RifleHolder && RifleHolder->IsVisible() != bRifle) RifleHolder->SetVisibility(bRifle, true);
	SyncPistolMods();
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
	const FVector LocalUe(MuzzleOffset.Z * 100.0, MuzzleOffset.X * 100.0, MuzzleOffset.Y * 100.0);
	return Ch->GetFeetLocation() + FRotator(0.0, Ch->GetActorRotation().Yaw, 0.0).RotateVector(LocalUe);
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
	// Weapon capacitor recharges independently from Lattice program charge.
	if (WeaponNano > S.NanoMax) WeaponNano = S.NanoMax;
	if (Now() - LastShotTime > NanoRegenDelay)
	{
		WeaponNano = FMath::Min(S.NanoMax, WeaponNano + S.NanoRegen * DeltaTime);
	}
	// Lattice nano charge regenerates much slower so nano cells / nanostims stay valuable.
	if (LatticeNano > LatticeNanoMax) LatticeNano = LatticeNanoMax;
	const float CharNanoRegen = C->Character() ? FMath::Max(1.f, C->Character()->Stat(TEXT("nanoRegeneration"))) : 2.f;
	const float LatticeRate = ComputeLatticeNanoRegenRate(CharNanoRegen, Now() - LastNanoCastTime, Now() < OverclockUntil, OverclockBonus);
	if (LatticeRate > 0.f)
	{
		LatticeNano = FMath::Min(LatticeNanoMax, LatticeNano + LatticeRate * DeltaTime);
	}
	while (IsAlive() && Now() < HotUntil && Now() >= NextHotTickAt)
	{
		NextHotTickAt += FAshfallCombatVerbs::HotTickInterval;
		Heal(FAshfallCombatVerbs::HotHealPerTick * C->HealingScale());
		AAshfallCombatFx::Sparks(GetWorld(), Ch->GetActorLocation() + FVector(0.0, 0.0, 20.0), FVector::UpVector, FLinearColor(.25f, 3.2f, 1.9f), 8);
	}
	if (bShieldEffectApplied && (!IsAlive() || Now() >= ShieldUntil))
	{
		bShieldEffectApplied = false;
		if (C->Character())
		{
			C->Character()->SetEffects(TEXT("nano:aegis"), nullptr);
		}
		if (IsAlive())
		{
			Notify(TEXT("Lattice Shield faded."), TEXT("Lattice"));
		}
	}

	const bool bPlay = Session->GetModal() == EAshfallModal::None;
	if (NanoCast.Active())
	{
		const FString& CurProg = NanoCast.CurrentProgram();
		const bool bBermsOnly = CurProg == FAshfallLatticeModel::NanoSnare || CurProg == FAshfallLatticeModel::EmpPulse || CurProg == FAshfallLatticeModel::NanoOvercharge;
		if (!IsAlive() || !bPlay || (bBermsOnly && !InBerms()))
		{
			CancelNanoCast();
		}
		else if (NanoCast.IsReadyToComplete(Now()))
		{
			CompleteNanoCast();
		}
	}
	if (bArmed && !InBerms())
	{
		bArmed = false;
		ClearTargets();
		Notify(RifleActive() ? TEXT("Back inside the walls. Field rifle holstered.") : TEXT("Back inside the walls. Scrap pistol holstered."), TEXT("Ward"));
	}
	{
		const FVector MyFeet = Ch->GetFeetLocation();
		const double MaxKeepSq = 6500.0 * 6500.0;
		if (AAshfallDroid* P = PrimaryTarget.Get(); !AshfallPlayerCombatLocal::IsValidTarget(P) || FVector::DistSquared2D(MyFeet, P->GetFeetLocation()) > MaxKeepSq)
		{
			PrimaryTarget.Reset();
		}
		if (AAshfallDroid* Sec = SecondaryTarget.Get(); !AshfallPlayerCombatLocal::IsValidTarget(Sec) || FVector::DistSquared2D(MyFeet, Sec->GetFeetLocation()) > MaxKeepSq)
		{
			SecondaryTarget.Reset();
		}
	}
	UpdateHeldWeapon();

	// input (raw key state; see the header)
	const AAshfallPlayerController* PC = Cast<AAshfallPlayerController>(Ch->GetController());
	const bool bInputOpen = bPlay && PC && !PC->IsModalOpen() && !PC->IsCursorFreed();
	const bool bFireKey = PC && (PC->IsInputKeyDown(EKeys::LeftMouseButton) || PC->IsInputKeyDown(EKeys::F)
		|| PC->IsInputKeyDown(EKeys::Gamepad_RightTrigger) || PC->GetInputAnalogKeyState(EKeys::Gamepad_RightTriggerAxis) > 0.25f);
	const bool bAimKey = PC && (PC->IsInputKeyDown(EKeys::RightMouseButton)
		|| PC->IsInputKeyDown(EKeys::Gamepad_LeftTrigger) || PC->GetInputAnalogKeyState(EKeys::Gamepad_LeftTriggerAxis) > 0.25f);
	const bool bCycleKey = PC && (PC->IsInputKeyDown(EKeys::T) || PC->IsInputKeyDown(EKeys::Gamepad_DPad_Left));
	const bool bDodgeKey = PC && (PC->IsInputKeyDown(EKeys::C) || PC->IsInputKeyDown(EKeys::Gamepad_FaceButton_Right));
	const bool bShoveKey = PC && (PC->IsInputKeyDown(EKeys::V) || (bArmed && InBerms() && !Ch->GetInteractionTarget() && PC->IsInputKeyDown(EKeys::Gamepad_FaceButton_Left)));
	const bool bEmpKey = PC && (PC->IsInputKeyDown(EKeys::Q) || PC->IsInputKeyDown(EKeys::Gamepad_LeftShoulder));
	const bool bSnareKey = PC && PC->IsInputKeyDown(EKeys::G);
	const bool bOverchargeKey = PC && (PC->IsInputKeyDown(EKeys::X) || PC->IsInputKeyDown(EKeys::Gamepad_RightShoulder));
	const bool bHijackKey = PC && PC->IsInputKeyDown(EKeys::H);
	const bool bDroneKey = PC && PC->IsInputKeyDown(EKeys::Y);
	const bool bSabotageKey = PC && PC->IsInputKeyDown(EKeys::B);
	const bool bWeaponKey = bInputOpen && !Ch->IsInputBlocked() && PC && PC->IsInputKeyDown(EKeys::Gamepad_FaceButton_Top);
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

	if (bPlay && IsAlive() && FAshfallBermsBallistics::ShouldWarnUnarmouredBand2(float(-Ch->GetActorLocation().X / 100.0), C->Character(), bBand2Warned))
	{
		bBand2Warned = true;
		Notify(TEXT("Ossa [Radio]: You're pushing past the Depot with no chest armour — Gunner bolts will drop you fast. Craft a Field Vest at Brann's bench."), TEXT("Warden Ossa"));
	}
	if (!bInputOpen || Ch->IsInputBlocked())
	{
		WeaponKeyHoldSeconds = 0.f;
		bWeaponHoldHolstered = false;
	}
	else if (bWeaponKey)
	{
		WeaponKeyHoldSeconds += DeltaTime;
		if (bArmed && !bWeaponHoldHolstered && WeaponKeyHoldSeconds >= 0.45f)
		{
			ToggleDraw(ActiveSlotValue);
			bWeaponHoldHolstered = true;
		}
	}
	else if (bWeaponKeyPrev)
	{
		if (!bWeaponHoldHolstered) CycleOrToggleWeapon();
		WeaponKeyHoldSeconds = 0.f;
		bWeaponHoldHolstered = false;
	}
	if (RemoteControlledDroid.IsValid() && !IsRemoteControllingDroid())
	{
		ReleaseRemoteDroid();
	}
	if (ReconDrone.IsValid() && !IsPilotingReconDrone())
	{
		RecallReconDrone();
	}

	if (IsRemoteControllingDroid())
	{
		Ch->SetInputBlocked(true);
		AAshfallPlayerController* MutPC = Cast<AAshfallPlayerController>(Ch->GetController());
		const bool bEscape = MutPC && MutPC->IsInputKeyDown(EKeys::Escape);
		if (!bInputOpen || !IsAlive() || !InBerms() || (bHijackKey && !bHijackPrev) || bEscape)
		{
			ReleaseRemoteDroid();
		}
		else
		{
			float MouseDx = 0.f, MouseDy = 0.f;
			if (MutPC) MutPC->GetInputMouseDelta(MouseDx, MouseDy);
			const FVector2D MoveAx(
				(MutPC && MutPC->IsInputKeyDown(EKeys::D) ? 1.f : 0.f) - (MutPC && MutPC->IsInputKeyDown(EKeys::A) ? 1.f : 0.f),
				(MutPC && MutPC->IsInputKeyDown(EKeys::W) ? 1.f : 0.f) - (MutPC && MutPC->IsInputKeyDown(EKeys::S) ? 1.f : 0.f));
			const bool bRemoteFire = MutPC && MutPC->IsInputKeyDown(EKeys::LeftMouseButton) && !bFirePrev;
			const bool bOverload = MutPC && MutPC->IsInputKeyDown(EKeys::E);
			RemoteControlledDroid->DriveRemoteControl(DeltaTime, MoveAx, FVector2D(MouseDx, MouseDy), bRemoteFire, bOverload);
		}
	}
	else if (IsPilotingReconDrone())
	{
		Ch->SetInputBlocked(true);
		AAshfallPlayerController* MutPC = Cast<AAshfallPlayerController>(Ch->GetController());
		const bool bEscape = MutPC && MutPC->IsInputKeyDown(EKeys::Escape);
		if (!bInputOpen || !IsAlive() || !InBerms() || (bDroneKey && !bDronePrev) || bEscape)
		{
			RecallReconDrone();
		}
		else
		{
			float MouseDx = 0.f, MouseDy = 0.f;
			if (MutPC) MutPC->GetInputMouseDelta(MouseDx, MouseDy);
			const FVector2D MoveAx(
				(MutPC && MutPC->IsInputKeyDown(EKeys::D) ? 1.f : 0.f) - (MutPC && MutPC->IsInputKeyDown(EKeys::A) ? 1.f : 0.f),
				(MutPC && MutPC->IsInputKeyDown(EKeys::W) ? 1.f : 0.f) - (MutPC && MutPC->IsInputKeyDown(EKeys::S) ? 1.f : 0.f));
			const float VertAx = (MutPC && MutPC->IsInputKeyDown(EKeys::SpaceBar) ? 1.f : 0.f) - (MutPC && MutPC->IsInputKeyDown(EKeys::LeftControl) ? 1.f : 0.f);
			const bool bBoost = MutPC && MutPC->IsInputKeyDown(EKeys::LeftShift);
			const bool bLure = MutPC && MutPC->IsInputKeyDown(EKeys::LeftMouseButton) && !bFirePrev;
			const bool bSab = bSabotageKey && !bSabotagePrev;
			ReconDrone->DriveDrone(DeltaTime, MoveAx, VertAx, FVector2D(MouseDx, MouseDy), bBoost, bLure, bSab);
		}
	}
	else
	{
		if (bInputOpen && PC && PC->PlayerCameraManager && InBerms())
		{
			const bool bHasSensor = C->Device() && C->Device()->Has(EAshfallLatticeCapability::ThreatAnalysis);
			const float MaxSpotCm = FAshfallTacticalRules::SpotRange(false, bHasSensor) * 100.f;
			const FVector CamLoc = PC->PlayerCameraManager->GetCameraLocation();
			const FVector CamFwd = PC->PlayerCameraManager->GetCameraRotation().Vector();
			for (AAshfallDroid* Droid : AAshfallDroid::ActiveIn(GetWorld()))
			{
				if (!Droid || !Droid->IsAliveDroid() || Droid->IsTagged()) continue;
				const FVector TargetPt = Droid->GetFeetLocation() + FVector(0.0, 0.0, 95.0);
				const FVector ToDroid = TargetPt - CamLoc;
				const float DistCm = float(ToDroid.Size());
				if (DistCm < 50.f || DistCm > MaxSpotCm) continue;
				if (FVector::DotProduct(CamFwd, ToDroid / DistCm) < FAshfallTacticalRules::FootSpotCos) continue;
				FHitResult SpotHit;
				FCollisionQueryParams QParams(SCENE_QUERY_STAT(AshfallFootSpot), false, Ch);
				QParams.AddIgnoredActor(Droid);
				if (!GetWorld()->LineTraceSingleByChannel(SpotHit, CamLoc, TargetPt, ECC_WorldStatic, QParams))
				{
					if (Droid->StepSpotProgress(DeltaTime, FAshfallTacticalRules::SpotLockSeconds))
					{
						if (HitTickClip) FAshfallCombatSound::Play2D(this, HitTickClip, 0.25f, 1.35f);
						Notify(FString::Printf(TEXT("Tagged %s (Lv %d) on compass & map."), *Droid->GetDisplayName(), Droid->ThreatLevel), TEXT("Tactical"));
						break;
					}
				}
			}
		}
		if (bInputOpen && InBerms() && bHijackKey && !bHijackPrev) TryNanoHijack();
		if (bInputOpen && InBerms() && bDroneKey && !bDronePrev) TryToggleReconDrone();
		if (bInputOpen && InBerms() && bSabotageKey && !bSabotagePrev) TryPipStealthSabotage();
		if (bInputOpen && bDodgeKey && !bDodgePrev) TryDodge();
		if (bInputOpen && InBerms() && bCycleKey && !bCyclePrev && (!bArmed || !ActiveWeaponUsesAmmo()))
		{
			TargetUnderCrosshair();
		}
		if (bInputOpen && InBerms() && bSnareKey && !bSnarePrev) TryNanoSnare();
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
	}
	bFirePrev = bFireHeld;
	bCyclePrev = bCycleKey;
	bDodgePrev = bDodgeKey;
	bShovePrev = bShoveKey;
	bEmpPrev = bEmpKey;
	bSnarePrev = bSnareKey;
	bOverchargePrev = bOverchargeKey;
	bHijackPrev = bHijackKey;
	bDronePrev = bDroneKey;
	bSabotagePrev = bSabotageKey;
	bWeaponKeyPrev = bWeaponKey;
	bQaFire = false;
	if (bPlay) ApplyView(DeltaTime);
}
