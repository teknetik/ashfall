// Crafting: schematics known, timed crafts, fitting mods into weapon slots, weapon condition (field repair, bench overhaul),
// hands-on bench jobs (the ticket side: reserved inputs, waiting stages, completion, abandoning), crafted quality of carried
// parts, the recipe pin, and the save rows. Translation of Unity Scripts/Crafting/CraftingModel.cs, CraftingModel.Assembly.cs
// and CraftingModel.Pin.cs. Every change to the pack goes through one FAshfallShopModel::TryApply (or the character's
// TryTransferAttachment when attachment mass moves), so a failed step changes nothing. Plain C++: no UObject, no world.
//
// Ownership: the model keeps a shared reference to the catalog (tests and tools may edit it, as C# keeps the reference),
// copies the item specs, and keeps references to the pack, the character and the reserve, which must outlive it.
// Reason codes are the C# strings ("ok", "missing_ingredients", ...); FAshfallCraftingText turns them into words.
#pragma once

#include "CoreMinimal.h"
#include "Dom/JsonObject.h"
#include "Game/AshfallCharacterCatalog.h"
#include "Game/AshfallCraftTimer.h"
#include "Game/AshfallCraftingCatalog.h"
#include "Game/AshfallGameTypes.h"
#include "Game/AshfallLootBook.h"
#include "Game/AshfallWeaponLoadout.h"

class FAshfallShopModel;
class FAshfallCharacterModel;
class FAshfallStashModel;

/** What a completed craft paid out (C# CraftAward). */
struct ASHFALL_API FAshfallCraftAward
{
	FString RecipeId;
	FString Skill;
	int32 Xp = 0;
	int32 Levels = 0;
	int32 SkillPoints = 0;
	/** Fractional skill points gained from use. */
	float SkillGain = 0.f;
};

/** What is on the bench for one hands-on job (C# AssemblyTicket). */
struct ASHFALL_API FAshfallAssemblyTicket
{
	FString RecipeId;
	FString StationId;
	/** Empty for a job whose output fits no weapon (armour). */
	FString WeaponId;
	/** Reserved from the pack (and locker), not yet consumed; sorted by item id (ordinal). */
	TArray<FAshfallItemStack> Inputs;
	/** Bench stages whose inputs are not reserved yet. */
	TArray<FString> Waiting;
	/** True when an unfinished job was reopened. */
	bool bResumed = false;
};

/** What the bench reports when a job is finished (C# AssemblyResult). */
struct ASHFALL_API FAshfallAssemblyResult
{
	FString RecipeId;
	EAshfallCraftQuality Quality = EAshfallCraftQuality::Standard;
	float Score = 0.f;
	int32 Faults = 0;
	float Seconds = 0.f;
	TArray<FAshfallItemStack> Byproducts;
};

/** C# RecipePartProgress: one line of the pinned recipe. */
struct ASHFALL_API FAshfallRecipePartProgress
{
	FAshfallCraftIngredient Input;
	int32 Carried = 0;
	int32 Locker = 0;
	int32 Needed = 0;
	/** "1 carried · 0 in locker · 1 still needed". */
	FString Counts() const;
	static bool Matches(const FAshfallCraftIngredient& Input, const FAshfallItemSpec* Item);
};

// ---- Save rows (C# CraftingState and friends; JSON uses the C# field names) -----------------------------------------

struct ASHFALL_API FAshfallWeaponLoadoutState
{
	FString WeaponId;
	TArray<FAshfallSlotEntry> Fitted;
	int32 ConditionVersion = 0;
	float Durability = 0.f;
	float MaxDurability = 0.f;
	int32 Repairs = 0;
};

struct ASHFALL_API FAshfallQualityEntry
{
	FName ItemId;
	int32 Rough = 0;
	int32 Fine = 0;
};

struct ASHFALL_API FAshfallBenchTicketState
{
	FString RecipeId;
	FString StationId;
	FString WeaponId;
	TArray<FAshfallItemStack> Inputs;
	FString StageId;
	FString StageLabel;
	/** Absent in saves before 23 Nov 2026 = none. */
	TArray<FString> Waiting;
};

struct ASHFALL_API FAshfallCraftingState
{
	TArray<FString> Known;
	FString PinnedRecipe;
	TArray<FAshfallCountEntry> Crafted;
	int32 Crafts = 0;
	/** v1 saves: the default weapon's slots. */
	TArray<FAshfallSlotEntry> Fitted;
	TArray<FAshfallWeaponLoadoutState> Weapons;
	/** Unset = a save from before the bench (C# null): crafted bench recipes then count as made by hand. */
	TOptional<TArray<FString>> HandMade;
	TArray<FAshfallQualityEntry> CarriedQuality;
	/** Unset or an empty recipe id = no open job. */
	TOptional<FAshfallBenchTicketState> Bench;
	TArray<FString> BenchFinished;

	/** C# field names (JsonUtility shape). Optional rows are written only when set. */
	TSharedRef<FJsonObject> ToJson() const;
	static FAshfallCraftingState FromJson(const TSharedPtr<FJsonObject>& Object);
	FString ToJsonString() const;
	static bool FromJsonString(const FString& Text, FAshfallCraftingState& OutState, FString& OutError);
};

class ASHFALL_API FAshfallCraftingModel
{
public:
	using FChange = TPair<FName, int32>;

	/**
	 * C# constructor. HasWeapon: whether the default weapon is in hand (combat's hasPistol). WeaponId: the default loadout
	 * (empty = weapon_scrap_pistol, else the first weapon). Requires at least one weapon in the catalog.
	 */
	FAshfallCraftingModel(TSharedRef<const FAshfallCraftingCatalog> InData, const TArray<FAshfallItemSpec>& InItems, FAshfallShopModel& InPack,
		TFunction<bool()> InHasWeapon, const FString& WeaponId = FString(), FAshfallCharacterModel* InCharacter = nullptr);
	~FAshfallCraftingModel();
	FAshfallCraftingModel(const FAshfallCraftingModel&) = delete;
	FAshfallCraftingModel& operator=(const FAshfallCraftingModel&) = delete;

	const FAshfallCraftingCatalog& Data() const { return *DataRef; }
	FAshfallCharacterModel* Character() const { return CharacterPtr; }
	FAshfallShopModel& Pack() const { return PackRef; }
	const TArray<FAshfallItemSpec>& Items() const { return ItemList; }
	/** The default weapon's loadout (the scrap pistol). */
	FAshfallWeaponLoadout& Loadout() const { return *DefaultLoadout; }
	TArray<FAshfallWeaponLoadout*> Loadouts() const;
	/** Known recipe ids (unordered). */
	const TSet<FString>& KnownRecipes() const { return Known; }
	const TMap<FString, int32>& CraftCounts() const { return Crafted; }
	int32 Crafts() const { return CraftsValue; }
	float BaseRecoil() const { return Loadout().Base().Recoil; }
	float RecoilStat() const { return Loadout().Stats().Recoil; }

	/** Parts kept outside the pack (the leased home's locker). The pack is always used first; null or closed = pack alone. */
	FAshfallStashModel* Reserve = nullptr;
	/** Unset = open. */
	TFunction<bool()> ReserveOpen;
	/** Whether the hands-on bench can run this recipe's job here; unset = yes. */
	TFunction<bool(const FString&)> HandsOnAvailable;

	/** Raised after a committed craft, fit, removal, unlock or restore. */
	TMulticastDelegate<void()> Changed;

	// ---- Lookups
	float FittedWeightKg() const;
	const FAshfallCraftRecipe* Recipe(const FString& RecipeId) const;
	const FAshfallItemSpec* Item(FName ItemId) const;
	FAshfallWeaponLoadout* GetLoadout(const FString& WeaponId) const;
	/** The weapon definition made into this item, or null. */
	const FAshfallCraftWeapon* FindWeapon(FName ItemId) const;
	bool HasWeapon(const FString& WeaponId) const;
	int32 CraftCount(const FString& RecipeId) const;
	bool Knows(const FString& RecipeId) const;

	// ---- Schematic unlocks (each returns the newly known recipes, in catalog order)
	TArray<const FAshfallCraftRecipe*> Acquire(FName ItemId);
	TArray<const FAshfallCraftRecipe*> OrderStarted(const FString& OrderId);
	TArray<const FAshfallCraftRecipe*> MagazineRecipes(FName MagazineId) const;
	bool OwnsMagazine(FName MagazineId) const;
	TArray<const FAshfallCraftRecipe*> ReadMagazine(FName MagazineId);
	/** A colonist's dialogue node ran ("npc_ossa:servo_look"). */
	TArray<const FAshfallCraftRecipe*> Identify(const FString& TopicId);
	bool NeedsIdentification(const FString& RecipeId) const;
	/** A carried item this schematic would use that someone has to identify first, or null. */
	const FAshfallItemSpec* UnidentifiedCarried(const FString& RecipeId) const;
	bool NeedsIdentifying(FName ItemId) const;
	/** Direct schematic reward. False when unknown or already known. */
	bool Unlock(const FString& RecipeId);

	// ---- Crafting
	bool CanCraft(const FString& RecipeId, const FString& StationId, FString& OutReason) const;
	/** The timed fabrication in progress (one at a time), or null. Nothing is reserved while it runs. */
	const FAshfallCraftJob* Job() const { return CraftJob.Get(); }
	float CraftSeconds(const FString& RecipeId) const;
	/** An instant schematic commits now (Job stays null); a timed one validates and starts the timer (reason "started"). */
	bool BeginCraft(const FString& RecipeId, const FString& StationId, float Now, FString& OutReason);
	/** Completes the job when due: validates again and commits in one transaction. None while running. */
	EAshfallCraftTick TickCraft(float Now, TSharedPtr<FAshfallCraftJob>& OutJob, FString& OutReason);
	/** Stops the job; nothing was consumed. False when nothing was running. */
	bool CancelCraft(TSharedPtr<FAshfallCraftJob>& OutJob);
	/** What the last committed craft paid out, or null. */
	const FAshfallCraftAward* LastAward() const { return LastAwardValue.GetPtrOrNull(); }
	/** Skill points from use for a craft made CraftsBefore times already (halving, capped, nothing under 0.05). */
	float UseGain(const FAshfallCraftRecipe* InRecipe, int32 CraftsBefore) const;
	/** The instant transaction (used by the timer's completion and by tests). */
	bool TryCraft(const FString& RecipeId, const FString& StationId, FString& OutReason);

	// ---- Fitting
	bool TryFit(FName ItemId, FString& OutReason) { return TryFit(Loadout().WeaponId(), ItemId, OutReason); }
	bool CanFit(const FString& WeaponId, FName ItemId, FString& OutReason, const FString& StationId = FString()) const;
	bool TryFit(const FString& WeaponId, FName ItemId, FString& OutReason, const FString& StationId = FString());
	bool TryRemove(const FString& Slot, FString& OutReason) { return TryRemove(Loadout().WeaponId(), Slot, OutReason); }
	bool TryRemove(const FString& WeaponId, const FString& Slot, FString& OutReason);
	/** The weapon was lost outside Ward: its fitted mods went with it. Returns them. */
	TArray<FAshfallItemStack> LoseWeapon(const FString& WeaponId);

	// ---- Display helpers
	/** Have for one ingredient line (pack plus open reserve; tag lines count every matching item). */
	int32 Available(const FAshfallCraftIngredient& Input) const;
	int32 FromReserve(const FAshfallCraftIngredient& Input) const;
	/** "Requires Engineering 35." style reason, or empty when met. */
	FString UnmetRequirement(const FAshfallCraftRecipe* InRecipe) const;
	TArray<FString> MissingTools(const TArray<FString>& Tools, const FString& StationId) const;
	/** "bench", "carried" or "missing". */
	FString ToolState(const FString& Tool, const FString& StationId) const;
	TArray<const FAshfallItemSpec*> ToolItems(const FString& Tool) const;
	/** A dialogue node gift ("npc_brann:toolkit"): once, only while not carried and the flag unset. OutFlag = flag to record. */
	const FAshfallItemSpec* Gift(const FString& TopicId, TFunctionRef<bool(const FString&)> HasFlag, FString& OutFlag);

	// ---- Condition: field repair and bench overhaul
	const FAshfallConditionRules& Condition() const { return DataRef->Condition; }
	/** The field repair in progress, or null. RecipeId holds the weapon id. */
	const FAshfallCraftJob* RepairJob() const { return RepairJobValue.Get(); }
	bool CanFieldRepair(const FString& WeaponId, FString& OutReason) const;
	float RepairGain(const FString& WeaponId) const;
	bool BeginRepair(const FString& WeaponId, float Now, FString& OutReason);
	/** OutAmount = condition actually restored. */
	EAshfallCraftTick TickRepair(float Now, TSharedPtr<FAshfallCraftJob>& OutJob, FString& OutReason, float& OutAmount);
	bool CancelRepair(TSharedPtr<FAshfallCraftJob>& OutJob);
	bool CanOverhaul(const FString& WeaponId, const FString& StationId, FString& OutReason) const;
	bool TryOverhaul(const FString& WeaponId, const FString& StationId, FString& OutReason);

	// ---- Hands-on bench jobs (CraftingModel.Assembly.cs)
	bool FinishedAtBench(const FString& RecipeId) const { return BenchFinished.Contains(RecipeId); }
	bool FinishedAnyAtBench() const { return BenchFinished.Num() > 0; }
	/** The unfinished bench job, also after loading a save; null = none. */
	const FAshfallAssemblyTicket* OpenTicket() const { return OpenTicketValue.GetPtrOrNull(); }
	/** Opaque bench-system blob (saved as WardSaveData.benchJob) and the last stage it reported. */
	FString AssemblyBlob;
	FString AssemblyStageId;
	FString AssemblyStageLabel;
	const FAshfallAssemblyResult* LastAssembly() const { return LastAssemblyValue.GetPtrOrNull(); }
	bool LastAssemblyFitted() const { return bLastAssemblyFitted; }
	const TSet<FString>& HandMadeRecipes() const { return HandMadeSet; }
	bool HasAssembly(const FString& RecipeId) const;
	bool HandMade(const FString& RecipeId) const { return HandMadeSet.Contains(RecipeId); }
	/** QA dev.craft.handmade and fixtures. */
	bool MarkHandMade(const FString& RecipeId);
	/** The recipe has a bench job and the bench can run it here: the timer is refused. */
	bool NeedsHandMade(const FString& RecipeId) const;
	bool OnBench(const FString& WeaponId) const;
	bool CanDrawWhileWaiting(const FString& WeaponId) const;
	bool DrawBlockedByBench(const FString& WeaponId) const { return OnBench(WeaponId) && !CanDrawWhileWaiting(WeaponId); }
	bool OnBenchRecipe(const FString& RecipeId) const;
	/** The carried weapon a recipe's job works on, or empty. */
	FString BenchWeaponFor(const FString& RecipeId) const;
	bool MakesWeaponMod(const FString& RecipeId) const;
	bool CanCraftOnTimer(const FString& RecipeId, const FString& StationId, FString& OutReason) const;
	bool CanBeginAssembly(const FString& RecipeId, const FString& StationId, FString& OutReason) const;
	/** Reserves the inputs needed from the start (and later stages when all there). Returns the open ticket (resumed when
	 * it was already open for this recipe) or null with the reason. */
	const FAshfallAssemblyTicket* BeginAssembly(const FString& RecipeId, const FString& StationId, FString& OutReason);
	/** Finishes the open job: used inputs, the part made at the result's quality and fitted (or packed), by-products. */
	bool CompleteAssembly(const FAshfallAssemblyResult* Result, FString& OutReason);
	/** Gives up the open job: reserved inputs return except SpentInputs (one id per unit used up). */
	bool AbandonAssembly(const TArray<FName>* SpentInputs, FString& OutReason);
	/** The inputs of the open job's later stages not yet on the bench. */
	TArray<FAshfallCraftIngredient> AssemblyWaitingFor() const;
	/** Reserves waiting stages (Due: which; unset = all). True when no due stage still waits. */
	bool TopUpAssembly(FString& OutReason, TFunction<bool(const FString&)> Due = nullptr);
	/** CharacterModel.SlotLocked for this model: the slot holding the weapon on the bench is locked. */
	TFunction<FString(const FString&)> SlotLockFor(FAshfallCharacterModel* InCharacter);
	/** "On Brann's bench", the waiting text, or empty. */
	FString BenchStateFor(const FString& WeaponId) const;

	// ---- Developer operations (dev.craft.*)
	bool DevFit(const FString& WeaponId, FName ItemId, EAshfallCraftQuality Q, FString& OutReason);
	bool DevStrip(const FString& WeaponId, const FString& Slot, FString& OutReason);

	// ---- Crafted quality of carried parts
	int32 CarriedQuality(FName ItemId, EAshfallCraftQuality Q);
	EAshfallCraftQuality TakeForEquip(FName ItemId);
	void ReturnFromEquip(FName ItemId, EAshfallCraftQuality Q) { AddCarried(ItemId, Q, 1); }
	EAshfallCraftQuality BestCarried(FName ItemId);
	bool TrySpendGradedPart(FName ItemId, FName FittingPart, int32 Fee, FString& OutReason);

	// ---- Handling
	FAshfallWeaponHandling HandlingFor(const FString& WeaponId = FString(), FName WithModId = NAME_None, EAshfallCraftQuality Q = EAshfallCraftQuality::Standard) const;
	FAshfallWeaponHandling HandlingWithout(const FString& WeaponId, const FString& Slot) const;

	// ---- The pin (CraftingModel.Pin.cs)
	const FString& PinnedRecipeId() const { return PinnedRecipeIdValue; }
	const FAshfallCraftRecipe* PinnedRecipe() const { return PinnedRecipeIdValue.IsEmpty() ? nullptr : Recipe(PinnedRecipeIdValue); }
	/** A single known schematic can be pinned; empty clears the pin. False when unchanged or unknown. */
	bool SetPinnedRecipe(const FString& RecipeId);
	TArray<FAshfallRecipePartProgress> PartsFor(const FAshfallCraftRecipe* InRecipe) const;
	TArray<FAshfallCraftIngredient> PendingInputs(const FAshfallCraftRecipe* InRecipe) const;
	TArray<const FAshfallItemSpec*> MatchingItems(const FAshfallCraftIngredient& Input) const;

	// ---- Save
	FAshfallCraftingState Capture();
	/** Null = a new game. Unknown recipe ids, unfit mods and unknown bench jobs are skipped and returned. */
	TArray<FString> Restore(const FAshfallCraftingState* State);

private:
	using FUsed = TArray<TPair<FName, int32>>;
	bool ReserveActive() const;
	int32 ReserveQuantity(FName Id) const;
	void ReserveConsume(FName Id, int32 Count);
	int32 Pool(FName Id) const;
	float Weight(FName Id) const;
	bool ValidateCraft(const FString& RecipeId, const FString& StationId, FUsed& OutUsed, FString& OutReason,
		TFunction<bool(const FAshfallCraftIngredient&)> Include = nullptr) const;
	TArray<const FAshfallCraftRecipe*> UnlockWhere(const TCHAR* Type, const FString& Id);
	void Award(const FAshfallCraftRecipe& InRecipe, int32 CraftsBefore);
	bool Meets(const TArray<FAshfallCraftRequirement>& Requirements) const;
	bool ToolProvided(const FString& Tool, const FString& StationId, FName& OutCarried) const;
	bool HasTools(const TArray<FString>& Tools, const FString& StationId = FString()) const;
	TArray<FName> CarriedTools(const TArray<FString>& Tools, const FString& StationId) const;
	bool ValidateOverhaul(const FString& WeaponId, const FString& StationId, FUsed& OutUsed, FString& OutReason) const;
	/** Splits a use into the pack delta (negative) and what the reserve must supply; false when the reserve cannot. */
	bool SplitUse(const FUsed& Used, TArray<FChange>& OutDelta, FUsed& OutFromReserve) const;
	void ConsumeReserve(const FUsed& FromReserve);
	bool ApplyPackOrAttachment(const TArray<FChange>& Delta, float AttachmentDelta, bool bAttachment, FString& OutReason);

	bool ValidateAssembly(const FString& RecipeId, const FString& StationId, FUsed& OutUsed, FString& OutWeaponId, FString& OutReason) const;
	bool ReserveStage(FAshfallAssemblyTicket& Ticket, const FString& Stage, const FString& StationId, FString& OutReason);
	void AddCarried(FName ItemId, EAshfallCraftQuality Q, int32 N);
	void TakeCarried(FName ItemId, EAshfallCraftQuality Q);
	void ReconcileCarried(FName ItemId);
	void CaptureAssembly(FAshfallCraftingState& State);
	void RestoreAssembly(const FAshfallCraftingState* State, TArray<FString>& Skipped);
	static TArray<FAshfallSlotEntry> CaptureSlots(const FAshfallWeaponLoadout& InLoadout);
	static TArray<FString> LateStages(const FAshfallCraftRecipe* InRecipe);

	TSharedRef<const FAshfallCraftingCatalog> DataRef;
	TArray<FAshfallItemSpec> ItemList;
	FAshfallShopModel& PackRef;
	TFunction<bool()> HasWeaponFn;
	FAshfallCharacterModel* CharacterPtr;
	TSet<FString> Known;
	TMap<FString, int32> Crafted;
	TArray<TUniquePtr<FAshfallWeaponLoadout>> LoadoutList;
	FAshfallWeaponLoadout* DefaultLoadout = nullptr;
	int32 CraftsValue = 0;
	TSharedPtr<FAshfallCraftJob> CraftJob;
	TSharedPtr<FAshfallCraftJob> RepairJobValue;
	TOptional<FAshfallCraftAward> LastAwardValue;
	FString PinnedRecipeIdValue;

	TSet<FString> HandMadeSet;
	TSet<FString> BenchFinished;
	/** Item to {rough, fine} carried units. */
	TMap<FName, TPair<int32, int32>> CarriedQualityMap;
	TOptional<FAshfallAssemblyTicket> OpenTicketValue;
	TOptional<FAshfallAssemblyResult> LastAssemblyValue;
	bool bLastAssemblyFitted = false;
};

/**
 * The dev.craft.* developer operations (C# CraftDevCommands.cs; development players only). The session maps the QA mailbox
 * command to Execute after its own checks (crafting model ready, game in Play/Paused/Inventory/Shop: C# "adjustable").
 *   dev.craft.handmade {recipeId}                 record a hands-on recipe as made by hand          -> Model.MarkHandMade
 *   dev.craft.fit {itemId, quality?, weaponId?}   grant one mod and fit it at Rough/Standard/Fine   -> Model.DevFit
 *   dev.craft.strip {slot, weaponId?}             empty a slot, discarding its mod                  -> Model.DevStrip
 *   dev.craft.heat {}                             cool the drawn weapon (combat; the session acts on bOutCoolWeapon)
 * Ids must match ^[a-z][a-z0-9_]{1,63}$. weaponId defaults to the default loadout. Failure codes as C#: unknown_weapon,
 * unknown_recipe, invalid_argument, refused, unknown_action. OutNotice is the C# Session.DevChanged text on success.
 */
struct ASHFALL_API FAshfallCraftDevCommands
{
	static bool Handles(const FString& Action) { return Action.StartsWith(TEXT("dev.craft."), ESearchCase::CaseSensitive); }
	static bool IsId(const FString& Text);
	static bool Execute(FAshfallCraftingModel& Model, const FString& Action, const TMap<FString, FString>& Args, FString& OutCode, FString& OutError,
		FString& OutNotice, bool& bOutCoolWeapon);
};

