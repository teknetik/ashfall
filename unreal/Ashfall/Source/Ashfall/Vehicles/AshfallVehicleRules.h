// Engine-free vehicle rules translated from Unity KaraveenVehicles: YardMuleState (the save record), MuleEnergy,
// KaraveenVehicleSaves (additional vehicle records), and the static drive maths of YardMuleVehicle (DriveAxes, Ackermann,
// winding grades, saved-pose envelopes). Everything here is in Unity space (metres, Unity axes), like the save and QA.
#pragma once

#include "CoreMinimal.h"
#include "Dom/JsonObject.h"
#include "Game/AshfallCharacterCatalog.h"

/** Modular component slots on Karaveen Yard Mules (personal customizable Mule + Pip hardpoint). */
enum class EAshfallMuleSlot : uint8
{
	WheelFL = 0,
	WheelFR,
	WheelRL,
	WheelRR,
	Engine,
	PowerCell,
	Bed,
	Armor,
	WeaponMount,
	LuggageRack,
	PipMount,
	Count
};

/** Durable modular configuration and physical hatch states for a Yard Mule. */
struct ASHFALL_API FAshfallMuleModularState
{
	/** Canonical credit price to purchase the Bay 1 starter Yard Mule chassis from Kess. */
	static constexpr int32 StarterMulePrice = 2725;

	bool bUseModular = false;
	bool bOwned = true;
	FName Wheels[4] = { TEXT("stock"), TEXT("stock"), TEXT("stock"), TEXT("stock") };
	FName Engine = TEXT("stock");
	FName PowerCell = TEXT("standard");
	FName Bed = TEXT("flatbed");
	FName Armor = TEXT("none");
	FName WeaponMount = TEXT("none");
	FName LuggageRack = TEXT("none");
	FName PipMount = TEXT("none");
	bool bHoodOpen = false;
	bool bCassetteExtracted = false;
	bool bTailgateOpen = false;

	static FAshfallMuleModularState DefaultPersonalStarter();
	static FAshfallMuleModularState DefaultYardLoaner();

	bool HasWheel(int32 Index) const;
	int32 WheelCountInstalled() const;
	int32 AllTerrainWheelCount() const;
	bool IsRoadworthy() const;
	FString MissingRoadworthySummary() const;
	int32 UpgradeCount() const;

	FName GetSlot(EAshfallMuleSlot Slot) const;
	void SetSlot(EAshfallMuleSlot Slot, FName Variant);

	static FName SlotId(EAshfallMuleSlot Slot);
	static FString SlotDisplayName(EAshfallMuleSlot Slot);
	static FString VariantDisplayName(EAshfallMuleSlot Slot, FName Variant);
	static TOptional<EAshfallMuleSlot> SlotFromId(const FString& Id);
	static FName ItemIdForPart(EAshfallMuleSlot Slot, FName Variant);
	static bool VariantForItem(EAshfallMuleSlot Slot, FName ItemId, FName& OutVariant);
	static TArray<FName> CandidateItemsForSlot(EAshfallMuleSlot Slot);
	static bool IsRemovableVariant(EAshfallMuleSlot Slot, FName Variant);

	TSharedRef<FJsonObject> ToJson() const;
	static FAshfallMuleModularState FromJson(const TSharedPtr<FJsonObject>& Object);
};

/** C# YardMuleState (WardSaveData.yardMule and vehicles[].state). Field defaults are the C# initialisers. */
struct ASHFALL_API FAshfallVehicleState
{
	int32 Version = 1;
	FVector Position = FVector::ZeroVector;
	float Yaw = 0.f;
	float Condition = 100.f;
	bool bMotorUpgraded = false;
	/** Older installed motors used 15%; 0 = an original factory motor. */
	int32 WindingBonusPercent = 0;
	int32 EnergyVersion = 0;
	float FuelMetres = 0.f;
	bool bHandlingUpgraded = false;
	bool bRangeUpgraded = false;
	bool bSpeedUpgraded = false;
	TOptional<FAshfallMuleModularState> Modular;

	TSharedRef<FJsonObject> ToJson() const;
	/** Missing fields keep the C# defaults (JsonUtility). Null object = default record. Non-finite numbers are kept (validated later). */
	static FAshfallVehicleState FromJson(const TSharedPtr<FJsonObject>& Object);
};

/** C# KaraveenVehicleRecord. */
struct ASHFALL_API FAshfallVehicleRecord
{
	FString Id;
	TOptional<FAshfallVehicleState> State;
};

namespace AshfallVehicleRules
{
	/** C# MuleEnergy.Restore: no energy record = full; non-finite = empty; else clamped. */
	ASHFALL_API float RestoreEnergy(float Saved, float Capacity, bool bHasEnergyRecord);
	/** C# MuleEnergy.Spend. */
	ASHFALL_API float SpendEnergy(float Remaining, float Distance, float LoadFactor = 1.f);

	/** C# YardMuleVehicle.DriveAxes: restores the digital diagonal of a normalised keyboard composite. */
	ASHFALL_API FVector2D DriveAxes(const FVector2D& Move, bool bIndependentDigitalAxes);
	/** C# AckermannDegrees (Mule geometry constants .69 / 2.04). Side -1 left, +1 right. */
	ASHFALL_API float AckermannDegrees(float CentreRadians, int32 Side);
	/** C# SteeringDegrees with this vehicle's geometry. */
	ASHFALL_API float SteeringDegrees(float CentreRadians, int32 Side, float HalfTrack, float AxleReference);
	/** C# WindingBonus: 10 + 5 x grade. */
	ASHFALL_API int32 WindingBonus(EAshfallCraftQuality Grade);
	ASHFALL_API bool Finite(const FVector& V);
	/** C# Bounds.Contains (inclusive), centre and full size. */
	ASHFALL_API bool BoundsContain(const FVector& Centre, const FVector& Size, const FVector& Point);
	/** C# YardMuleVehicle.ValidSavedPose: the original Mule yard envelope (x 60..100, z 0..65, y -1..3), version 1, finite. */
	ASHFALL_API bool ValidSavedPose(const FAshfallVehicleState* State);

	/** C# KaraveenVehicleSaves.UniqueState: exact (case-sensitive) id, exactly one record, never "yard_mule". */
	ASHFALL_API const FAshfallVehicleState* UniqueState(const TArray<FAshfallVehicleRecord>& Records, const FString& Id);
	ASHFALL_API TArray<TSharedPtr<FJsonValue>> RecordsToJson(const TArray<FAshfallVehicleRecord>& Records);
	ASHFALL_API TArray<FAshfallVehicleRecord> RecordsFromJson(const TArray<TSharedPtr<FJsonValue>>& Values);

	/** C# YardMuleService constants. */
	inline const TCHAR* WorkOrder = TEXT("karaveen_mule_winding");
	inline const TCHAR* CoilRecipe = TEXT("recipe_wound_coil");
	inline const TCHAR* CoilItem = TEXT("wound_coil");
	inline const TCHAR* StatorItem = TEXT("mule_stator_core");
	inline const TCHAR* StatorTable = TEXT("loot_wreck_carcass");
	inline const TCHAR* FactoryRefit = TEXT("karaveen_mule_factory_refit");
	inline constexpr int32 FittingFee = 20;
	ASHFALL_API const FString& SalvageObjective();
}
