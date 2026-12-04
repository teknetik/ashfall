// The colonist's authoritative stats, skills, levels, equipment and installed components. Translation of Unity
// Scripts/CharacterModel.cs; its Edit Mode tests are ported in Tests/AshfallCharacterTests.cpp. Plain C++: no UObject.
// Inventory and equipment commit together (through FAshfallShopModel::TryApply) before observers are notified.
#pragma once

#include "CoreMinimal.h"
#include "Game/AshfallCharacterCatalog.h"

class FAshfallShopModel;

/** C# CharacterState (save rows). Version 2. */
struct ASHFALL_API FAshfallCharacterState
{
	static constexpr int32 CurrentVersion = 2;
	int32 Version = CurrentVersion;
	int32 Level = 1;
	int32 Experience = 0;
	int32 AttributePoints = 0;
	int32 SkillPoints = 0;
	TArray<FAshfallCountEntry> Attributes;
	TArray<FAshfallCountEntry> Skills;
	/** Skill progress from use not yet a whole point, in thousandths. */
	TArray<FAshfallCountEntry> UseProgress;
	TArray<FAshfallSlotEntry> Equipped;
	TArray<FAshfallCharacterModificationEntry> Modifications;

	/** JSON with the C# field names (JsonUtility shape). */
	TSharedRef<FJsonObject> ToJson() const;
	static FAshfallCharacterState FromJson(const TSharedPtr<FJsonObject>& Object);
};

/** C# CharacterStatBreakdown. */
struct ASHFALL_API FAshfallCharacterStatBreakdown
{
	float BaseValue = 0.f;
	float Progression = 0.f;
	float Dependencies = 0.f;
	float Flat = 0.f;
	float Percent = 0.f;
	float FinalValue = 0.f;
};

class ASHFALL_API FAshfallCharacterModel
{
public:
	using FChange = TPair<FName, int32>;
	using FStats = TMap<FString, FAshfallCharacterStatBreakdown>;
	using FLoadout = TMap<FString, FName>;

	/** Keeps references to both: the catalog and the pack must outlive the model (C# keeps the references). */
	FAshfallCharacterModel(const FAshfallCharacterCatalog& InData, FAshfallShopModel& InPack);
	FAshfallCharacterModel(const FAshfallCharacterModel&) = delete;
	FAshfallCharacterModel& operator=(const FAshfallCharacterModel&) = delete;

	/** Sets Pack.CapacityFailure to this model's CapacityFailure (C#: pack.CapacityFailure = model.CapacityFailure). */
	void HookPackCapacity();

	const FAshfallCharacterCatalog& Data() const { return *DataPtr; }
	int32 Level() const { return LevelValue; }
	int32 Experience() const { return ExperienceValue; }
	int32 AttributePoints() const { return AttributePointsValue; }
	int32 SkillPoints() const { return SkillPointsValue; }
	const FLoadout& EquippedItems() const { return EquippedMap; }

	TMulticastDelegate<void()> Changed;

	/** Takes the best carried unit's quality out of the crafting record as a piece is worn; unset = Standard. */
	TFunction<EAshfallCraftQuality(FName)> TakeQuality;
	/** Gives a piece's quality back to the crafting record as it returns to the pack. */
	TFunction<void(FName, EAshfallCraftQuality)> ReturnQuality;
	/** Installation policy for facility items; unset = facility items refused. */
	TFunction<bool(const FAshfallCharacterEquipment&, const FString&)> InstallationAllowed;
	/** Slot id to a player-facing lock reason, or empty when free (the Steady Hands bench). */
	TFunction<FString(const FString&)> SlotLocked;

	EAshfallCraftQuality EquippedQuality(const FString& Slot) const;

	const FAshfallCharacterEquipment* Equipment(FName ItemId) const { return DataPtr->FindEquipment(ItemId); }
	const FAshfallCharacterModification* Modification(FName ItemId) const { return DataPtr->FindModification(ItemId); }
	int32 PackSlotsUsed() const;
	int32 PackSlotCapacity() const { return SlotCapacity(Calculated); }

	TArray<FAshfallCharacterModificationSocket> ModificationSockets(const FString& EquipmentSlot) const;
	/** None when the socket is empty. */
	FName InstalledModification(const FString& EquipmentSlot, int32 SocketIndex) const;
	bool CanInstallModification(const FString& EquipmentSlot, int32 SocketIndex, FName ItemId, FString& OutReason) const;
	bool TryInstallModification(const FString& EquipmentSlot, int32 SocketIndex, FName ItemId, FString& OutReason);
	bool TryRemoveModification(const FString& EquipmentSlot, int32 SocketIndex, FString& OutReason);

	/** None when the slot is empty. */
	FName Equipped(const FString& Slot) const;
	int32 BaseAttribute(const FString& Id) const;
	int32 TrainedSkill(const FString& Id) const;
	float Attribute(const FString& Id) const { return Stat(Id); }
	float Skill(const FString& Id) const { return Stat(Id); }
	float Stat(const FString& Id) const;
	/** A copy: changing it does not change the model. */
	FAshfallCharacterStatBreakdown Breakdown(const FString& Id) const;

	float PackWeight() const;
	float CarryWeight() const;
	float PackWeightKg() const { return PackWeight(); }
	float CarriedWeightKg() const { return CarryWeight(); }
	float CarryCapacityKg() const { return CarryCapacity(); }
	float CarryCapacity() const { return Stat(TEXT("carryCapacity")); }
	float StorageCapacity() const { return Stat(TEXT("storageCapacity")); }
	bool Overburdened() const;
	/** Weapon attachments' mass (crafting): counted in CarryWeight. */
	void BindAttachmentWeight(TFunction<float()> Source);
	/** C# internal: a pack change that also moves attachment mass by AttachmentDelta (crafting fits or removes a mod). */
	bool TryTransferAttachment(const TArray<FChange>& Changes, float AttachmentDelta, FString& OutReason);

	bool Accepts(FName ItemId, const FString& Slot) const;
	bool Meets(const TArray<FAshfallCharacterRequirement>& Requirements, FString& OutReason) const;
	bool IsOperating(const FString& Slot, FString& OutReason) const;
	bool CanEquip(FName ItemId, const FString& Slot, FString& OutReason) const;
	/** C# internal: stats with the slot emptied (requirements for fitting into it). */
	FStats StatsBeforeFit(const FString& Slot) const;
	bool TryEquip(FName ItemId, const FString& Slot, FString& OutReason);
	/** Every installed component as (equipment slot, socket index, item id). */
	TArray<FAshfallCharacterModificationEntry> InstalledModifications() const;
	/** Reward grant of a component into an empty socket; never replaces or takes from the pack. */
	bool TryGrantModification(const FString& EquipmentSlot, int32 SocketIndex, FName ItemId, FString& OutReason);
	/** Tutorial/reward grant into an empty slot; ignores pack space. */
	bool TryGrantEquipped(FName ItemId, const FString& Slot, FString& OutReason);
	bool TryUnequip(const FString& Slot, FString& OutReason);
	bool TryMove(const FString& Source, const FString& Destination, FString& OutReason);
	bool TryUpgradeImplant(const FString& Slot, FString& OutReason);
	/**
	 * A death outside Ward: everything equipped that Keep does not name goes, with what was fitted to it. Returns what
	 * went as (item, count) stacks. KeepModule(slot, componentId): components on kept equipment that stay fitted.
	 */
	TArray<TPair<FName, int32>> LoseEquipment(TFunction<bool(const FString&, FName)> Keep, TFunction<bool(const FString&, FName)> KeepModule = nullptr);
	bool IsEquipped(FName ItemId) const;
	void NotifyInventoryReplaced() { Changed.Broadcast(); }
	bool CanApplyInventory(const TArray<FChange>& Changes, FString& OutReason) const;
	/** Empty string when the projected pack fits (C# null), else the player-facing reason. */
	FString CapacityFailure(const TMap<FName, int32>& FuturePack) const;

	bool TryRaiseAttribute(const FString& Id, FString& OutReason);
	int32 SkillTrainingCap(const FString& Id) const;
	bool IsSkillCappedByAttributes(const FString& Id) const;
	FString SkillCapReason(const FString& Id) const;
	bool TryRaiseSkill(const FString& Id, FString& OutReason);
	/** Skill progress from use; returns false for an unknown skill or a non-positive/non-finite amount. */
	bool GrantSkillUse(const FString& Id, float Amount, int32& OutWhole);
	float SkillUseProgress(const FString& Id) const;
	bool GrantExperience(int32 Amount, FString& OutReason);
	/** Modifiers from a stable source (weather, a buff); nullptr removes the source. */
	void SetEffects(const FString& Source, const TArray<FAshfallCharacterModifier>* Modifiers);
	void Recalculate();

	FAshfallCharacterState Capture() const;
	/** nullptr = a new colonist. Returns ids that could not be restored. */
	TArray<FString> Restore(const FAshfallCharacterState* State);

private:
	void Reset();
	bool IsCoreSlot(const FString& Slot) const;
	void FillMissingCoreSlots();
	int32 SlotCapacity(const FStats& Values) const;
	static FString ModificationKey(const FString& Slot, int32 Index);
	static bool SplitKey(const FString& Key, FString& OutSlot, int32& OutIndex);
	TArray<FAshfallCharacterModificationSocket> Sockets(FName ItemId, const FString& Slot) const;
	bool AcceptsModification(FName HostId, const FString& Slot, int32 Index, FName ItemId) const;
	void ReturnModifications(const FString& Slot, FLoadout& Next, TArray<FChange>& Changes) const;
	float ModificationWeight(const FLoadout& Installed) const;
	float ItemWeight(FName Id) const;
	float AttachmentWeight() const;
	bool MeetsIn(const TArray<FAshfallCharacterRequirement>& Requirements, const FStats& Values, FString& OutReason) const;
	bool CanInstall(const FAshfallCharacterEquipment& Item, const FString& Slot, const FStats& Values, FString& OutReason) const;
	bool Locked(const FString& Slot, FString& OutReason) const;
	bool Commit(const FLoadout& Next, const TArray<FChange>& Changes, int32 CreditDelta, FString& OutReason,
		const FLoadout* NextMods = nullptr, const TMap<FString, EAshfallCraftQuality>* NextQuality = nullptr);
	FString CapacityReason(double PackWeight, int32 PackSlots, const FStats& Values, const FLoadout& Loadout, const FLoadout& Installed) const;
	bool CanStore(const TArray<FChange>& Changes, const FStats& Values, const FLoadout& Loadout, FString& OutReason, const FLoadout* Installed = nullptr) const;
	FStats Calculate(const FLoadout& Loadout, bool bIncludeEquipment = true, const FLoadout* Installed = nullptr) const;
	const FAshfallCharacterSkill* FindSkill(const FString& Id) const;

	const FAshfallCharacterCatalog* DataPtr;
	FAshfallShopModel* Pack;
	TMap<FString, int32> AttributesMap;
	TMap<FString, int32> SkillsMap;
	TMap<FString, int32> UseProgressMap;
	FLoadout EquippedMap;
	TMap<FString, EAshfallCraftQuality> EquippedQualityMap;
	const TMap<FString, EAshfallCraftQuality>* PendingQuality = nullptr;
	FLoadout ModificationsMap;
	TMap<FString, TArray<FAshfallCharacterModifier>> Effects;
	FStats Calculated;
	const FStats* PendingValues = nullptr;
	const FLoadout* PendingEquipment = nullptr;
	const FLoadout* PendingModifications = nullptr;
	TFunction<float()> AttachmentWeightSource;
	float PendingAttachmentDelta = 0.f;
	int32 LevelValue = 1;
	int32 ExperienceValue = 0;
	int32 AttributePointsValue = 0;
	int32 SkillPointsValue = 0;
};
