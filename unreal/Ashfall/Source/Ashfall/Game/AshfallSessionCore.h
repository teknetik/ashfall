// The engine-free hub of the session (C# GameSession minus the scene, plus WardSaveGame and the model parts of
// DevBridgeCommands / CraftDevCommands / PlaytestUiQa). It owns every model, applies the rules that join them (consumables,
// hotbar, carry mounts, locks, locker, lease, rest, survival, radio, notices and log), saves and restores everything,
// and answers dev.* commands. UAshfallSessionSubsystem wraps one of these and adds conversations, counters and the world.
// Plain C++: tests drive it directly (Tests/AshfallSessionHubTests.cpp).
#pragma once

#include "CoreMinimal.h"
#include "Dom/JsonObject.h"
#include "Game/AshfallCharacterCatalog.h"
#include "Game/AshfallCraftingCatalog.h"
#include "Game/AshfallFieldOrderSet.h"
#include "Game/AshfallGameTypes.h"
#include "Game/AshfallJobBoard.h"
#include "Game/AshfallLatticeModel.h"
#include "Game/AshfallQuestConditions.h"
#include "Game/AshfallRadioQueue.h"
#include "Game/AshfallQuestJournal.h"
#include "Game/AshfallShopModel.h"
#include "Save/AshfallSaveFile.h"

class FAshfallCharacterModel;
class FAshfallCraftingModel;
class FAshfallCraftTimer;
class FAshfallFieldOrders;
class FAshfallHotbarModel;
class FAshfallItemLocks;
class FAshfallLootBook;
class FAshfallQuestJournal;
class FAshfallStashModel;
class FAshfallSurvivalModel;
struct FAshfallCarryReport;

/** Engine pieces the hub asks about; every hook may be unset (then: no combat, no clock). */
struct FAshfallSessionHooks
{
	/** Player health: current, maximum, alive. Unset = no combat (medkits never heal). */
	TFunction<bool(float& OutCurrent, float& OutMax)> Health;
	/** Heal by Amount; returns the health actually gained. */
	TFunction<float(float Amount)> Heal;
	/** Restore full health (the bunk). */
	TFunction<void()> RestoreHealth;
	/** Whether a nano weapon is carried (PlayerCombat.hasPistol). Unset = the save/primer flag bHasPistol. */
	TFunction<bool()> HasNanoWeapon;
	/** Recharge(restoreNano, overclockSeconds, overclockRegen); returns the nano gained. */
	TFunction<float(float Nano, float OverclockSeconds, float OverclockRegen)> Recharge;
	/** Hotbar 1/2: draw or holster the weapon of that slot ("primary"/"sidearm"). */
	TFunction<void(const FString& WeaponSlot)> ToggleDraw;
	/** Run an online Lattice nanoprogram from the hotbar. Returns true if cast succeeded. */
	TFunction<bool(const FString& ProgramId)> RunProgram;
	/** The day clock: current hour and set it (the bunk). */
	TFunction<float()> GetHour;
	TFunction<void(float Hour)> SetHour;
	/** A UI cue: "trade", "unavailable" (C# CitySoundCue names). */
	TFunction<void(const FString& Cue)> Cue;
	/** Colonist display name by NPC id (notices). */
	TFunction<FString(const FString& NpcId)> NpcName;
	/** Play a field-order radio voice clip (Unity asset path) after Delay seconds. */
	TFunction<void(const FString& /*Clip*/, float /*Delay*/)> PlayOrderVoice;
};

class ASHFALL_API FAshfallSessionCore
{
public:
	/** C# WardHome flags and lease. */
	static constexpr const TCHAR* AskedFlag = TEXT("home_asked");
	static constexpr const TCHAR* LeasedFlag = TEXT("home_leased");
	static constexpr const TCHAR* StoredFlag = TEXT("home_stored");
	static constexpr const TCHAR* RestedFlag = TEXT("home_rested");
	int32 LeasePrice = 40;
	int32 LockerSlots = 60;
	/** WardSaveGame.fileName. */
	FString SaveFileName = TEXT("ward-save.json");

	FAshfallSessionCore();
	~FAshfallSessionCore();
	FAshfallSessionCore(const FAshfallSessionCore&) = delete;
	FAshfallSessionCore& operator=(const FAshfallSessionCore&) = delete;

	// ---- Data and lifetime
	/** Loads city_catalog, character_catalog, ward_crafting, ward_field_orders and lattice_catalog (optional) from Dir, then NewSession(). */
	bool LoadData(const FString& Dir, FString& OutError);
	/** Fresh models from the loaded data (a new game's state). LootSeed 0 = a fresh seed from the clock. */
	void NewSession(uint64 LootSeed = 0);
	bool IsReady() const { return bReady; }

	FAshfallSessionHooks Hooks;

	// ---- Models (valid once ready)
	const FAshfallCityCatalog& Catalog() const { return CityData; }
	FAshfallShopModel& Shop() { return Pack; }
	const FAshfallShopModel& Shop() const { return Pack; }
	FAshfallCharacterModel* Character() const { return CharacterModel.Get(); }
	FAshfallCraftingModel* Crafting() const { return CraftingModel.Get(); }
	FAshfallCraftTimer* CraftTimer() const { return Timer.Get(); }
	FAshfallLootBook* Loot() const { return LootModel.Get(); }
	FAshfallLatticeModel* Device() const { return LatticeModel.Get(); }
	FAshfallHotbarModel* Quickbar() const { return Hotbar.Get(); }
	FAshfallItemLocks& Locks() const { return *LocksModel; }
	FAshfallStashModel& Stash() const { return *StashModel; }
	FAshfallSurvivalModel* Survival() const { return SurvivalModel.Get(); }
	FAshfallFieldOrders* Orders() const { return OrdersModel.Get(); }
	FAshfallJobBoardModel* Jobs() const { return JobBoardModel.Get(); }
	FAshfallQuestJournal* Journal() const { return JournalModel.Get(); }
	FAshfallRadioQueue& RadioLine() { return Radio; }
	const FAshfallRadioQueue& RadioLine() const { return Radio; }
	const IAshfallQuestState& QuestState() const { return Quest; }
	/** Back loadout: which weapons and hotbar items have a mount (rebuilt after the loadout or hotbar changes). */
	const FAshfallCarryReport& Carry();

	// ---- Events (native; the UI is C++)
	/** Anything a screen shows changed. */
	TMulticastDelegate<void()> Changed;
	/** A banner notice (text, speaker). */
	TMulticastDelegate<void(const FString&, const FString&)> NoticeRaised;
	/** A story flag was recorded. */
	TMulticastDelegate<void(const FString&)> FlagSet;
	/** A consumable was used. */
	TMulticastDelegate<void(FName)> ItemUsed;
	/** A successful write (reason). */
	TMulticastDelegate<void(const FString&)> Saved;

	// ---- Notices, radio and log (C# Notify, Radio, Record)
	void Notify(const FString& Text, const FString& Speaker = TEXT("System"));
	void RadioSay(const FString& Text, const FString& Speaker, float GapBefore = 0.f, const FString& Tag = FString(), bool bUrgent = false, const FString& VoiceClip = FString());
	void Record(const FString& Text, const FString& Speaker = TEXT("System"));
	const FString& GetNotice() const { return Notice; }
	const TArray<FString>& GetLog() const { return Log; }
	int32 GetLogRevision() const { return LogRevision; }

	// ---- Story state
	bool HasFlag(const FString& Id) const { return !Id.IsEmpty() && Flags.Contains(Id); }
	void SetFlag(const FString& Id);
	/** Erases a story flag (C# Flags.Remove; the cargo run's stand-down). */
	void ClearFlag(const FString& Id);
	const TSet<FString>& GetFlags() const { return Flags; }
	/** City visit checklist (C# CityVisitState). */
	bool bVisitedHill = false;
	bool bBoughtFlask = false;
	bool bSoldScrap = false;
	bool bLinked = false;
	static bool IsAtHillTree(const FVector& PlayerFeetCm);
	static bool IsInInfirmaryClinic(const FVector& PlayerUnity);
	bool IsInfirmaryClinicActive() const { return bInInfirmaryClinic; }
	bool MarkHillVisited();
	TSet<FString> Spoken;
	FString SelectedDestination;
	FString LastDiscovery;
	/** BermsTutorial step name; the primer is complete at "Complete". The pistol is carried from "Draw" on. */
	FString BermsStep = TEXT("Approach");
	bool PrimerComplete() const { return BermsStep == TEXT("Complete"); }
	bool HasPistol() const;
	void SetBermsStep(const FString& Step);
	TSet<FString> UnlockedTerminals;
	FString LastTerminalId;
	/** C# Objective (the city visit line). */
	FString CityObjective() const;

	// ---- Play rules
	/** C# UseItem: one unit of a consumable (heal x Healing efficiency, recharge, eat, drink). Refused with a notice. */
	bool UseItem(FName Id);
	/** Healing efficiency (1 without the derived stat). */
	float HealingScale() const;
	/** C# UseHotbar: 1/2 draw, 3-0 use the assigned item (needs a carry mount). */
	void UseHotbar(int32 Slot);
	/** C# AssignHotbar with the carry-mount check. */
	bool AssignHotbar(int32 Slot, FName ItemId);
	/** Assign an installed Lattice nanoprogram to hotbar slot 3-0. */
	bool AssignHotbarProgram(int32 Slot, const FString& ProgramId);
	/** Food or water bought onto the first free item slot; returns " On hotbar N." or "". */
	FString PlaceProvisionOnHotbar(FName Id);
	/** Discard Count units (clamped to what is carried). Refused for a locked item, with a notice. */
	bool DropItem(FName Id, int32 Count);
	/** BermsTutorial.GuidanceTarget / GuidanceLabel as journal target keys: Ossa, the arms locker, the first contact, the depot. */
	static void PrimerGuidance(const FString& Step, FString& OutKey, FString& OutLabel);
	/** C# ToggleLock: returns the new state. */
	bool ToggleLock(FName Id);
	/** Locker window move (pack <-> locker). */
	bool MoveStash(FName Id, int32 Count, bool bStore);
	bool IsLeased() const { return HasFlag(LeasedFlag); }
	/** Dialogue action lease_home. Speaker = the colonist ("Linn"). */
	bool LeaseHome(const FString& Speaker);
	/** C# GameSession.BuyMagazine (Field Supply's shelf): credits for the issue's schematics on the field slate; says why not. */
	bool BuyMagazine(FName Id, const struct FAshfallShopProfile& Profile, const FString& Vendor, FString& OutMessage);
	/** C# CraftingSession.Update's timing half, called by the session tick: bAtBench = the Fabricator is open, bRepairState = Play or Inventory. */
	void DriveCraftTimer(bool bAtBench, bool bRepairState);
	/** Bunk: rest until Hour (< 0 = just get up). Survival sleep, health and nano, the rested flag, a save. */
	void Rest(float Hour);
	/** Field rewards (C# Reward). */
	void Reward(int32 Credits, FName ItemId, int32 Quantity, const FString& Speaker, const FString& Text);
	/** Every dialogue node shown: identify schematics and node gifts (C# SpeakDialogue minus the voice). */
	void DialogueNodeShown(const FString& NpcId, const FString& NodeId, const FString& DisplayName);
	/** A counter trade completed (soldScrap / boughtFlask / provisions onto the hotbar). Returns the words to append. */
	FString AfterTrade(FName Id, bool bBuy);
	/** A conversation started with NpcId (orders count report visits; city visit). */
	void Talked(const FString& NpcId, bool bCountsForCityVisit);

	/**
	 * Per frame. Dt = unscaled seconds. bPlaying = CityState.Play (drains, radio clock). Health is drained through the
	 * Health/Heal hooks when a meter is empty.
	 */
	void Tick(float Dt, bool bPlaying, bool bRunning = false, bool bOutside = false, const TOptional<FVector>& PlayerPosition = TOptional<FVector>());
	float Now() const { return Clock; }
	/** Rebuilds the journal's missions from the live state (Tick does it every 0.25 s). */
	void RebuildJournal();

	// ---- Save and Continue (C# WardSaveGame)
	FString SaveDirectory;
	FString SavePath() const;
	bool HasSave() const;
	bool HasSavedPlayerPose() const { return bHasSavedPlayerPose; }
	bool IsSavedPlayerPosePending() const { return bSavedPlayerPosePending; }
	const FVector& SavedPlayerFeetUnity() const { return SavedPlayerFeetUnityValue; }
	float SavedPlayerYawUnity() const { return SavedPlayerYawUnityValue; }
	float SavedPlayerPitchUnity() const { return SavedPlayerPitchUnityValue; }
	void UpdateLivePlayerPose(const FVector& FeetUnity, float YawUnity, float PitchUnity);
	void MarkSavedPlayerPoseApplied() { bSavedPlayerPosePending = false; }
	void ClearSavedPlayerPose();
	FAshfallSaveData Capture() const;
	/** Restores a parsed save; returns what could not be restored (unknown ids, damaged sections). */
	TArray<FString> Apply(const FAshfallSaveData& Data);
	bool SaveNow(const FString& Reason);
	/** Start-menu Continue: false (and a new game with a notice) when the save cannot be read. */
	bool Continue();
	/** Start-menu New Game: keeps the previous save as .previous.json, then starts and saves. */
	void NewGame();
	/** "Field order 3/13 · Plate Carrier · 37 cr · saved 2 Dec 00:41", or empty without a save. */
	FString Summary() const;
	/** The menu summary's date ("2 Dec 05:18") for a local time. */
	static FString SavedWhen(const FDateTime& LocalTime);
	/** C# HasStarted: autosave only writes after the game started. */
	bool bStarted = false;
	void MarkDirty() { if (!bApplying) bDirty = true; }
	bool IsDirty() const { return bDirty; }
	/** Writes once when dirty (call once per frame, late). */
	void AutosaveIfDirty();
	int32 SaveCount = 0;
	FString LastSaveReason;
	FString LastSaveError;

	// ---- Extension points for systems outside the session (vehicles, Pip): their save sections and journal missions.
	/** Capture returns the section (null = omit); Apply gets it on Continue (null = absent) and on NewSession (null). */
	struct FSaveSection
	{
		TFunction<TSharedPtr<FJsonValue>()> Capture;
		TFunction<void(const TSharedPtr<FJsonValue>&)> Apply;
	};
	void RegisterSaveSection(const FString& Name, FSaveSection Section) { SaveSections.Add(Name, MoveTemp(Section)); }
	void UnregisterSaveSection(const FString& Name) { SaveSections.Remove(Name); }
	/** Missions appended after the home (C# cargo, Pip, winding, journey AddMissions). */
	void RegisterMissionSource(const FString& Owner, TFunction<void(TArray<FAshfallMission>&)> Add) { MissionSources.Add(Owner, MoveTemp(Add)); }
	void UnregisterMissionSource(const FString& Owner) { MissionSources.Remove(Owner); }
	/** BermsJourney.CanDispatchPip for the journal's auto-tracking (unset = false). */
	TFunction<bool()> CanDispatchPip;
	/** Extra QA: fields merged into the snapshot's "session" object, and dev commands tried before the session's own. */
	TMap<FString, TFunction<void(const TSharedRef<FJsonObject>&)>> SnapshotContributors;
	TMap<FString, TFunction<bool(const FString& Name, const TSharedPtr<FJsonObject>& Args, FString& OutError)>> CommandHandlers;

	// ---- Developer commands (C# DevBridgeCommands, CraftDevCommands, PlaytestUiQa model parts)
	/**
	 * dev.item.grant/remove {itemId, quantity 1-99}, dev.credits.grant/remove {amount 1-10000}, dev.credits.set
	 * {amount 0-1000000}, dev.ui.xp {amount 1-10000}, dev.survival.set {food?, water? 0-100}, dev.recipe.identify
	 * {topic | recipeId}, dev.weapon.condition {weaponId?, full? | durability?, maxDurability?, repairs?},
	 * dev.carry.equip {itemId, slot}, dev.carry.fit {itemId, slot, socketIndex}, dev.carry.remove {slot, socketIndex},
	 * dev.craft.* (FAshfallCraftDevCommands), dev.ui.save, dev.save {reason?}, dev.interaction.resetCityVisit.
	 * Returns false when the name is not one of these. bAdjustable = the session allows adjustments now (C#: Play,
	 * Paused, Inventory or Shop). OutError = "code: message" on failure, empty on success.
	 */
	bool HandleDevCommand(const FString& Name, const TSharedPtr<FJsonObject>& Args, bool bAdjustable, FString& OutError);
	/** Session fields for snapshot.json (merged into "session" by the subsystem). */
	void AppendSnapshot(const TSharedRef<FJsonObject>& Session) const;

private:
	struct FQuest : public IAshfallQuestState
	{
		const FAshfallSessionCore* Owner = nullptr;
		virtual bool IsPrimerComplete() const override;
		virtual bool HasPistol() const override;
		virtual FString GetCurrentOrderId() const override;
		virtual EAshfallOrderStage GetStage() const override;
		virtual bool IsCurrentReported() const override;
		virtual bool HasFlag(const FString& FlagId) const override;
		virtual bool HasItem(const FString& ItemId) const override;
		virtual bool KnowsRecipe(const FString& RecipeId) const override;
		virtual bool IsBenchOpen() const override;
		virtual bool HandMade(const FString& RecipeId) const override;
		virtual EAshfallOrderStage GetErrandStage(const FString& ErrandId) const override;
	};

	void BuildModels(uint64 LootSeed);
	void HookModels();
	void AddLog(const FString& Speaker, const FString& Text);
	void CueSound(const FString& Cue) const { if (Hooks.Cue) Hooks.Cue(Cue); }
	bool KnownItem(FName Id) const { return CityData.FindItem(Id) != nullptr; }
	FString ItemName(FName Id) const;
	void ResetCityVisit();

	bool bReady = false;
	FAshfallCityCatalog CityData;
	FAshfallCharacterCatalog CharacterData;
	TSharedPtr<const FAshfallCraftingCatalog> CraftingData;
	TSharedPtr<const FAshfallFieldOrderSet> OrderData;
	FAshfallLatticeCatalog LatticeData;
	FAshfallJobBoardCatalog JobBoardData;

	FAshfallShopModel Pack;
	TUniquePtr<FAshfallCharacterModel> CharacterModel;
	TUniquePtr<FAshfallCraftingModel> CraftingModel;
	TUniquePtr<FAshfallCraftTimer> Timer;
	TUniquePtr<FAshfallLootBook> LootModel;
	TUniquePtr<FAshfallLatticeModel> LatticeModel;
	TUniquePtr<FAshfallHotbarModel> Hotbar;
	TUniquePtr<FAshfallItemLocks> LocksModel;
	TUniquePtr<FAshfallStashModel> StashModel;
	TUniquePtr<FAshfallSurvivalModel> SurvivalModel;
	TUniquePtr<FAshfallFieldOrders> OrdersModel;
	TUniquePtr<FAshfallJobBoardModel> JobBoardModel;
	TUniquePtr<FAshfallQuestJournal> JournalModel;
	TUniquePtr<FAshfallCarryReport> CarryCache;
	FAshfallRadioQueue Radio;
	FQuest Quest;

	TSet<FString> Flags;
	FString Notice;
	float NoticeTime = 0.f;
	TArray<FString> Log;
	int32 LogRevision = 0;
	float Clock = 0.f;
	float ConsumableReady = 0.f;
	float JournalTimer = 0.f;
	FString SavedTracked;
	bool bDirty = false;
	bool bApplying = false;
	bool bInInfirmaryClinic = false;
	bool bHasSavedPlayerPose = false;
	bool bSavedPlayerPosePending = false;
	FVector SavedPlayerFeetUnityValue = FVector::ZeroVector;
	float SavedPlayerYawUnityValue = 0.f;
	float SavedPlayerPitchUnityValue = 8.f;
	/** Raw sections this build does not own (map, expedition, vehicles, pip ...), passed through to the next save. */
	TMap<FString, TSharedPtr<FJsonValue>> Passthrough;
	TMap<FString, FSaveSection> SaveSections;
	TMap<FString, TFunction<void(TArray<FAshfallMission>&)>> MissionSources;
};
