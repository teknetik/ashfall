// The engine-free part of Unity YardMuleVehicle (+ .Expedition): tuning, durable state (condition, torque motor and its
// winding grade, nano-cell charge, three expedition upgrades), every service transaction (repair, motor/winding fit,
// recharge, expedition fit), impact damage, the throttle/steer/torque law of ApplyDrive and the journey charge use.
// The actor (AAshfallVehicle) owns one, feeds it world facts and applies the forces it returns. Unity space throughout.
#pragma once

#include "CoreMinimal.h"
#include "Vehicles/AshfallVehicleRules.h"

class FAshfallSessionCore;

enum class EAshfallMuleUpgrade : uint8 { Handling, Range, Speed };

/** C# MuleUpgradeWorkOrder (the world post is the actor's business: pass its distance). */
struct ASHFALL_API FAshfallMuleUpgradeOrder
{
	FString Id, Title, Recipe, Brief, Reward;
	FName Part, Donor;
	EAshfallMuleUpgrade Kind = EAshfallMuleUpgrade::Handling;
	int32 FittingCredits = 10;
};

/** World facts the model asks for (the actor fills them; tests set them directly). */
struct ASHFALL_API FAshfallVehicleWorld
{
	/** Session started, CityState.Play, not in photo mode. */
	bool bPlaying = true;
	bool bOccupied = false;
	bool bAutoBrakeActive = false;
	float SpeedMps = 0.f;
	/** A crate is in the player's hands or being handled. */
	bool bCargoBlocks = false;
	/** Player feet to the vehicle (metres); used by recharge. */
	float PlayerDistance = 0.f;
};

/** What ApplyDrive puts on each wheel this step. */
struct ASHFALL_API FAshfallDriveOutput
{
	float Steer = 0.f;
	float Throttle = 0.f;
	float TorquePerWheel = 0.f;
	float BrakeTorque = 0.f;
	/** Front wheels' steer angles (degrees): index 0 left, 1 right. */
	float SteerLeft = 0.f;
	float SteerRight = 0.f;
	float SpeedCap = 0.f;
};

class ASHFALL_API FAshfallVehicleModel
{
public:
	// ---- Tuning (C# serialized fields; the importer copies the scene values)
	FString VehicleId = TEXT("yard_mule");
	FString DisplayName = TEXT("Yard Mule");
	float AxleReference = 2.04f, HalfTrack = .69f;
	float BaseMass = 700, MotorTorque = 1093.75f, BrakeTorque = 3000;
	float MaxForwardSpeed = 7.5f, MaxReverseSpeed = 3.75f;
	float MaxSteerAngle = 24, SteeringWheelDegrees = 65, SteerRate = 90, AntiRoll = 4200;
	float MaxExitSpeed = .35f, EntryRange = 2.8f;
	FVector SavedEnvelopeCentre = FVector(80, 1, 32.5), SavedEnvelopeSize = FVector(40, 4, 65);
	float BaseRangeMetres = 240, UpgradedRangeMetres = 400, CellRangeMetres = 250, UpgradedForwardSpeed = 11.25f;
	FVector JourneyEnvelopeCentre = FVector(-205, 1, 5), JourneyEnvelopeSize = FVector(650, 28, 180);
	/** FirstRobotEncounter.westRoad (the rescue road); zero size = none. */
	FVector RescueRoadCentre = FVector(-69, 0, -5), RescueRoadSize = FVector::ZeroVector;

	/** The session (shop, crafting, flags, notices). Null = service unavailable. */
	FAshfallSessionCore* Session = nullptr;

	/** Durable change, after the commit (C# Changed): the save owner coalesces these. */
	TMulticastDelegate<void()> Changed;

	// ---- Identity and state
	bool IsPrimary() const { return VehicleId == TEXT("yard_mule"); }
	bool IsPersonalMule() const { return VehicleId == TEXT("personal_mule"); }
	bool IsMuleVariant() const { return IsPrimary() || IsPersonalMule(); }
	FString ShortName() const { return IsMuleVariant() ? FString(TEXT("Mule")) : DisplayName; }
	float Condition() const { return ConditionValue; }
	bool MotorUpgraded() const { return bMotorUpgraded; }
	bool HasFittedWinding() const { return bMotorUpgraded && WindingBonusPercent > 0; }
	int32 PullBonusPercent() const { return HasFittedWinding() ? WindingBonusPercent : bMotorUpgraded ? 15 : 0; }
	bool HasBetterWinding() const;
	bool Parked(const FAshfallVehicleWorld& W) const { return W.SpeedMps <= MaxExitSpeed; }

	// ---- Modular state (Bay 1 personal Mule & Pip hardpoint)
	const FAshfallMuleModularState& Modular() const { return ModularState; }
	FAshfallMuleModularState& MutableModular() { return ModularState; }
	bool IsOwned() const { return !ModularState.bUseModular || ModularState.bOwned; }
	void SetOwned(bool bInOwned);
	bool IsRoadworthy() const { return ModularState.IsRoadworthy(); }
	bool HasPipBracket() const { return ModularState.PipMount == TEXT("pip_bracket"); }
	bool HasWeaponMount() const { return ModularState.WeaponMount == TEXT("pintle_pulse"); }
	bool TryInstallPart(EAshfallMuleSlot Slot, FName VariantId, FString& OutMessage);
	bool TryInstallItem(EAshfallMuleSlot Slot, FName ItemId, FString& OutMessage);
	bool TryRemovePart(EAshfallMuleSlot Slot, FString& OutMessage);
	bool ToggleHood();
	bool ToggleCassette();

	bool HandlingUpgraded() const { return IsPrimary() && bHandling; }
	bool RangeUpgraded() const { return IsPrimary() && bRange; }
	bool SpeedUpgraded() const { return IsPrimary() && bSpeed; }
	bool ExpeditionReady() const { return HandlingUpgraded() && RangeUpgraded() && SpeedUpgraded(); }
	bool HasUpgrade(EAshfallMuleUpgrade Kind) const;
	float FuelMetres() const { return IsMuleVariant() ? ((ModularState.bUseModular && ModularState.PowerCell == TEXT("none")) ? 0.f : Fuel) : TNumericLimits<float>::Max(); }
	float FuelCapacity() const { return (RangeUpgraded() ? UpgradedRangeMetres : BaseRangeMetres) + (ModularState.PowerCell == TEXT("high_cap") ? 160.f : 0.f); }
	float ForwardSpeedLimit() const { return (SpeedUpgraded() ? UpgradedForwardSpeed : MaxForwardSpeed) + (ModularState.Engine == TEXT("tuned") ? 2.0f : 0.f); }
	float GripMultiplier() const { return 1.f + 0.06f * float(ModularState.AllTerrainWheelCount()); }
	float TorqueMultiplier() const { return (1.f + 0.01f * PullBonusPercent()) * (ModularState.Engine == TEXT("tuned") ? 1.25f : 1.f); }
	FString FuelReadout() const;
	FString DrivingPrompt(const FAshfallVehicleWorld& W) const;
	FString EntryPrompt(bool bSessionStarted) const;

	// ---- Transactions (each commits atomically or changes nothing)
	bool CanService(const FAshfallVehicleWorld& W, FString& OutWhy) const;
	bool TryRepair(const FAshfallVehicleWorld& W, FString& OutMessage);
	bool TryUpgradeMotor(const FAshfallVehicleWorld& W, FString& OutMessage);
	bool TryRecharge(const FAshfallVehicleWorld& W, FString& OutMessage);
	/** PostDistance: Mule to the order's workshop post (metres); negative = no post. */
	bool TryFitExpeditionUpgrade(const FAshfallVehicleWorld& W, const FAshfallMuleUpgradeOrder& Order, float PostDistance, FString& OutMessage);
	/** C# ApplyImpact (relative contact speed, game time). */
	void ApplyImpact(float Speed, float Now);
	/** Test/QA: set condition directly (C# private field). */
	void SetConditionForTest(float Value) { ConditionValue = Value; }

	// ---- Drive (C# ApplyDrive minus the WheelCollider writes)
	/** SignedSpeed: velocity along the vehicle's forward (m/s). Updates the steer state. */
	FAshfallDriveOutput Drive(const FVector2D& Move, bool bBraking, float SignedSpeed, float Speed, float FixedDt, int32 WheelCount);
	float SteerState() const { return Steer; }
	float AppliedThrottle() const { return Throttle; }
	float AntiRollStiffness() const { return AntiRoll * (HandlingUpgraded() ? 1.35f : 1.f) * (1.f + 0.05f * float(ModularState.AllTerrainWheelCount())); }
	/** C# ConsumeJourneyFuel: Distance = flat metres since the last step. Returns true when the 10 m band changed. */
	bool ConsumeJourney(float Distance, float FixedDt, bool bPlayInput, bool bOccupied, bool bParked, float LoadedMassKg);
	/** C# ExpeditionUpdate's low-charge notice: true once per charge (below 25 m while driving). */
	bool TakeLowChargeNotice(bool bOccupied, bool bPlayInput);

	// ---- Save
	FAshfallVehicleState Capture(const FVector& Position, float Yaw) const;
	/** C# Restore minus the pose: condition, motor, winding, expedition. Fires no Changed. */
	void Restore(const FAshfallVehicleState* State);
	/** C# ValidPoseForThisVehicle (Mule: yard, journey or rescue road; others: their own envelope). */
	bool ValidPoseForThisVehicle(const FAshfallVehicleState* State) const;

private:
	bool FitWinding(FString& OutMessage);
	bool HasFlag(const FString& Flag) const;

	float ConditionValue = 100.f;
	bool bMotorUpgraded = false;
	int32 WindingBonusPercent = 0;
	float Fuel = 240.f;
	bool bHandling = false, bRange = false, bSpeed = false;
	FAshfallMuleModularState ModularState;
	float Steer = 0.f, Throttle = 0.f;
	float LastCollision = -100.f;
	int32 LastFuelBand = -1;
	bool bLowFuelAnnounced = false;
};
