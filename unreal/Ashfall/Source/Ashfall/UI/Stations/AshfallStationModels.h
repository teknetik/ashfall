// Engine-free models behind the station and system screens (no UObject, no world), so the rules can be tested without a
// player: the counter's search and categories, the stat bars and the field pack readout (Unity MerchantPanel,
// TradeStationKit.PackReadout), the loot window's takes (Unity LootPanel), the Lattice Jack sector grid (Unity
// LatticeGridPresenter + GameSession.SelectDestination), the video keep-or-revert preview (Unity GameSettings), the photo
// mode controls (Unity PhotoModeModel.PhotoControls), the knock-down card (Unity BurnHud.FillDeathCard) and the bench
// HUD (step list, prompt, faults and grade read from the bench session).
#pragma once

#include "CoreMinimal.h"
#include "Game/AshfallGameTypes.h"
#include "Game/AshfallLootBook.h"

class FAshfallShopModel;
class FAshfallCharacterModel;
class FAshfallLatticeModel;
class FAshfallAssemblySession;
class FAshfallCraftingModel;
class FAshfallFieldOrders;
class FAshfallJobBoardModel;
struct FAshfallTravelNode;

namespace AshfallStations
{
	// ---- Counter ---------------------------------------------------------------------------------------------------

	/** Unity MerchantStock.Category: Mods, Implants, Equipment, Supplies, else Parts. */
	ASHFALL_API FString Category(const FAshfallItemSpec& Item);
	/** Unity MerchantStock.Items search: the trimmed text in the name or description, ignoring case; blank matches all. */
	ASHFALL_API bool MatchesSearch(const FAshfallItemSpec& Item, const FString& Search);
	/** Search and category ("All" = every category), keeping the order. */
	ASHFALL_API TArray<const FAshfallItemSpec*> Filter(const TArray<const FAshfallItemSpec*>& Items, const FString& Search, const FString& InCategory);
	/** Hand-made goods carry this tag (Unity MerchantStock.MadeTag). */
	ASHFALL_API bool IsMade(const FAshfallItemSpec& Item);

	/** One stat bar of the counter's inspector (Unity MerchantPanel.BuildCompareAndBars): WATER +35, FOOD +20, STACK 3 / 10. */
	struct FStatBar
	{
		FString Label;
		FString Value;
		float Fill = 0.f;
	};
	ASHFALL_API TArray<FStatBar> CounterBars(const FAshfallItemSpec& Item, const FAshfallConsumableSpec* Consumable, int32 Quantity, bool bSelling);

	struct FShopDetailRow
	{
		FString Label;
		FString Value;
		bool bAccent = false;
	};

	struct FShopCompareRow
	{
		FString Label;
		FString CurrentValue;
		FString CandidateValue;
		FString DeltaText;
		/** +1 better, -1 worse, 0 neutral. */
		int32 Direction = 0;
	};

	struct FShopItemDetail
	{
		TArray<FShopDetailRow> InfoRows;
		FString CompareHeading;
		FString EquippedName;
		bool bSameAsEquipped = false;
		TArray<FShopCompareRow> CompareRows;
	};

	ASHFALL_API FShopItemDetail BuildShopItemDetail(
		const FAshfallItemSpec& Item,
		const FAshfallCharacterModel* Character,
		const FAshfallShopModel* Pack,
		const FAshfallLatticeModel* Lattice,
		bool bSelling);

	/** The field pack readout (Unity TradeStationKit.PackReadout): 10 / 40 SLOTS, 19.7 / 30 kg + meter, 44.0 / 30 kg OVER. */
	struct FPackReadout
	{
		bool bHasCharacter = false;
		FString Slots;
		FString Pack;
		FString Carry;
		float PackFill = 0.f;
		bool bSlotsOver = false;
		bool bPackOver = false;
		bool bCarryOver = false;
	};
	ASHFALL_API FPackReadout Pack(const FAshfallShopModel& Shop, const FAshfallCharacterModel* Character);
	/** The same figures from plain numbers (tests, and screens without a character model). */
	ASHFALL_API FPackReadout Pack(float PackKg, int32 SlotsUsed, int32 SlotCapacity, float StorageKg, float CarriedKg, float CarryCapacityKg, bool bHasCharacter);

	/** Unity TradeStationKit.NoticeLine.LooksRefused: a refusal is shown amber with the warning icon. */
	ASHFALL_API bool LooksRefused(const FString& Message);

	/** "Scrap Coil ×2, Copper Filament ×1" with the pack's names. */
	ASHFALL_API FString Describe(const TArray<FAshfallItemStack>& Stacks, const FAshfallShopModel* Shop);

	// ---- Home locker ------------------------------------------------------------------------------------------------

	/**
	 * Unity StashPanel.IsSalvage: anything a schematic takes (by id or tag) or a trader buys as salvage, never a
	 * consumable, wearable gear or a tool a schematic needs.
	 */
	ASHFALL_API bool IsSalvage(const FAshfallItemSpec* Item, bool bConsumable, bool bEquipment, const struct FAshfallCraftingCatalog* Recipes);

	struct FStoreMany
	{
		int32 Kinds = 0;
		int32 Units = 0;
		bool bRefused = false;
		FString Text;
	};
	/**
	 * Unity StashPanel.StoreMany: whole stacks into the locker, skipping locked kinds, stopping when the locker is full
	 * (its 60-stack rule lives in FAshfallStashModel); says what was stored and what was skipped. What: "items" or
	 * "salvage"; None: the text when there is nothing to store.
	 */
	ASHFALL_API FStoreMany StoreMany(const TArray<TPair<FName, int32>>& Candidates, TFunctionRef<bool(FName)> IsLocked,
		TFunctionRef<bool(FName, int32, FString&)> Store, int32 Capacity, const FString& What, const FString& None, TFunctionRef<FString(FName)> NameOf);

	// ---- Loot window ------------------------------------------------------------------------------------------------

	/**
	 * What the loot window shows and does for one cache (Unity LootPanel). Engine-free: the takes go through the
	 * world's cache when the hooks are set (combat's AAshfallSalvageCache logs pickups and reveals schematics), else
	 * straight through the contents and the pack.
	 */
	class ASHFALL_API FAshfallLootWindow
	{
	public:
		FString Source;
		FAshfallSalvageContents* Contents = nullptr;
		FAshfallShopModel* Shop = nullptr;
		/** World hooks (combat): units moved; nullptr = take directly from Contents into Shop. */
		TFunction<int32(FName /*Id*/, int32 /*Count*/, FString& /*OutReason*/)> TakeHook;
		TFunction<int32()> TakeAllHook;

		/** Stacks inside, rarest first then by name (as Unity's grid). */
		TArray<FAshfallItemStack> Inside() const;
		/** "SCRAP HEAP" */
		FString Heading() const;
		/** "· 4 stacks · 6 items" */
		FString Counts() const;
		/** "Micro Capacitor · 1 in the cache · 0.35 kg each" */
		FString SelectionLine(FName Id) const;

		struct FResult
		{
			int32 Units = 0;
			bool bEmptied = false;
			bool bRefused = false;
			FString Text;
		};
		/** Take everything that fits (R). */
		FResult TakeAll();
		/** Up to Count of one item (Count MAX_int32 = the stack). */
		FResult Take(FName Id, int32 Count);
	};

	// ---- Lattice Jack sector grid -----------------------------------------------------------------------------------

	struct FGridNode
	{
		FString Id;
		FString Name;
		FString Description;
		bool bFastTravel = false;
		FString TerminalId;
		bool bUnavailable = false;
		FString Reason;
	};

	/**
	 * The sector lattice opened at Ward's Lattice Jack (Unity GameSession CityState.Grid + LatticeGridPresenter): the
	 * signal fills over the catalog's transition seconds, then the catalog's sector nodes can be linked (a link is all
	 * the slice offers there) and unlocked Outer Berms relays can be travelled to after a confirmation.
	 */
	class ASHFALL_API FAshfallSectorGrid
	{
	public:
		void Open(const TArray<FAshfallTravelNode>& Destinations, const TSet<FString>& UnlockedTerminals, float TransitionSeconds);
		void Tick(float Dt);
		float Progress() const { return ProgressValue; }
		bool Ready() const { return ProgressValue >= 1.f; }
		const TArray<FGridNode>& Nodes() const { return NodeList; }
		const FString& Linked() const { return LinkedId; }
		/** Combat engaged: relays are unavailable with this reason (empty = none). */
		void SetCombatBlock(const FString& Reason);

		enum class ESelect : uint8 { Ignored, Linked, ConfirmTravel, Unavailable };
		/** A node was chosen: links a sector, or asks to confirm travel to a relay. */
		ESelect Select(int32 Index, FString& OutNotice);
		/** The relay waiting for confirmation (empty = none). */
		const FString& PendingTravel() const { return PendingTerminal; }
		void CancelTravel() { PendingTerminal.Reset(); }
		/** Confirms the pending travel; returns the terminal id to travel to (empty = nothing pending). */
		FString ConfirmTravel();

	private:
		TArray<FGridNode> NodeList;
		float ProgressValue = 0.f;
		float Seconds = 1.25f;
		FString LinkedId;
		FString PendingTerminal;
		FString CombatReason;
	};

	// ---- Video keep-or-revert ---------------------------------------------------------------------------------------

	/** The video values the preview snapshots (a copy of FAshfallSettings' video fields). */
	struct FVideoValues
	{
		FIntPoint Resolution = FIntPoint(0, 0);
		bool bFullscreen = false;
		int32 Preset = 2, RenderScale = 100, Shadows = 3, LumenQuality = 2, EffectsQuality = 2, AntiAliasing = 2, Textures = 0, FrameLimit = 60;
		bool bPostProcessing = true, bVSync = false;
		bool operator==(const FVideoValues& O) const;
		bool operator!=(const FVideoValues& O) const { return !(*this == O); }
	};

	/**
	 * Unity GameSettings' video preview: Apply tries the draft for 15 seconds; Keep saves it; Revert (or the timeout,
	 * or leaving Settings) restores the last confirmed values. Pure: the caller supplies the clock (seconds).
	 */
	class ASHFALL_API FAshfallVideoPreview
	{
	public:
		static constexpr float PreviewSeconds = 15.f;
		/** The last confirmed values (what is saved). */
		FVideoValues Confirmed;
		FVideoValues Draft;
		FString Message;

		bool HasChanges() const { return Draft != Confirmed; }
		bool Previewing() const { return bPreviewing; }
		/** Seconds left (ceil), and the precise fraction 1..0 for the meter. */
		int32 SecondsRemaining(double Now) const;
		float Fraction(double Now) const;
		/** True when the preview started (there were changes). */
		bool Apply(double Now);
		bool Keep();
		bool Revert();
		/** Per frame: true when the timeout reverted. */
		bool Tick(double Now);
		void Discard() { if (!bPreviewing) { Draft = Confirmed; Message = TEXT("Changes discarded."); } }

	private:
		bool bPreviewing = false;
		double Deadline = 0.0;
	};

	// ---- Photo mode -------------------------------------------------------------------------------------------------

	enum class EPhotoRow : uint8 { FieldOfView, Roll, DepthOfField, FocusDistance, Aperture, Exposure, TimeOfDay, Player, Hud, Capture, Exit, Count };

	/** Unity PhotoControls: the photo panel's rows, values and their keyboard steps. */
	class ASHFALL_API FAshfallPhotoControls
	{
	public:
		static constexpr float MinFieldOfView = 15, MaxFieldOfView = 90, MaxRoll = 45, MinFocus = .3f, MaxFocus = 80, MinAperture = 1.4f, MaxAperture = 22, MaxExposure = 3;
		float FieldOfView = 50, Roll = 0, FocusDistance = 5, Aperture = 4, Exposure = 0, Hour = 12;
		bool bDepthOfField = false, bPlayerVisible = true, bHudVisible = false;
		int32 Selected = 0;

		static int32 RowCount() { return int32(EPhotoRow::Count); }
		EPhotoRow SelectedRow() const { return EPhotoRow(FMath::Clamp(Selected, 0, RowCount() - 1)); }
		void MoveSelection(int32 Direction);
		/** One arrow step (coarse with Shift); true when a value changed. Toggles flip either way. */
		bool Adjust(EPhotoRow Row, int32 Direction, bool bCoarse);
		static bool IsToggle(EPhotoRow Row) { return Row == EPhotoRow::DepthOfField || Row == EPhotoRow::Player || Row == EPhotoRow::Hud; }
		static bool IsAction(EPhotoRow Row) { return Row == EPhotoRow::Capture || Row == EPhotoRow::Exit; }
		static bool IsSlider(EPhotoRow Row) { return !IsToggle(Row) && !IsAction(Row); }
		static FString Label(EPhotoRow Row);
		FString Value(EPhotoRow Row) const;
		/** Slider fraction 0..1 (focus and aperture on a log scale). */
		float Fraction(EPhotoRow Row) const;
	};

	// ---- Knock-down card --------------------------------------------------------------------------------------------

	/** What a knock-down outside Ward cost (Unity ExpeditionDeath). */
	struct FKnockdown
	{
		TArray<FAshfallItemStack> Lost;
		TArray<FName> Returning;
	};

	/** The card's text (Unity BurnHud.FillDeathCard). */
	struct FKnockdownCard
	{
		TArray<TPair<int32, FString>> Rows;   // n, name
		FString More;                          // "and 2 more" (empty = none)
		bool bEmpty = false;                   // "You carried nothing they could take."
		FString Kept;
		FString Found;
	};
	ASHFALL_API FKnockdownCard KnockdownCard(const FKnockdown& Down, const FAshfallShopModel* Shop, bool bCompact);
	/** Seconds the card stays up (Unity BurnHud.deathSeconds). */
	constexpr float KnockdownSeconds = 14.f;

	// ---- Bench HUD --------------------------------------------------------------------------------------------------

	enum class EStepLook : uint8 { Done, Active, Open, Locked, Recovery };

	struct FBenchStep
	{
		FString Id;
		FString Label;
		EStepLook Look = EStepLook::Locked;
		int32 Done = 0;
		int32 Total = 0;
		int32 Faults = 0;
	};

	/** Everything the bench HUD draws, read from one bench session (no world). */
	struct FBenchHud
	{
		FString Title;          // the recipe's craft id as a title
		FString Stage;          // "Stage 2 of 5 · Fit the grip"
		int32 StageIndex = 0;
		int32 StageCount = 0;
		TArray<FBenchStep> Steps;
		FString Prompt;         // what to do next ("Drag the pistol onto the black work mat and let go")
		FString Verb;           // MOUSE line for the next action's verb
		FString Keys;           // KEYS line
		FString Tool;           // wanted tool, if any
		int32 Faults = 0;
		float Score = 1.f;
		FString Grade;          // ROUGH / STANDARD / FINE
		FString Waiting;        // waiting-for-parts notice
		FString Notice;
		bool bFirstBuild = false;
	};
	ASHFALL_API FBenchHud BenchHud(const FAshfallAssemblySession& Session, const FString& ActionLine);
	/** Unity bench verb help (MOUSE / KEYS) for a verb name. */
	ASHFALL_API void VerbHelp(uint8 Verb, FString& OutMouse, FString& OutKeys);
	ASHFALL_API FString GradeName(EAshfallCraftQuality Quality);
	/** Concise "Used in: ..." summary of known recipes, active field orders, and active jobs that use ItemId. */
	ASHFALL_API FString KnownUsesLine(FName ItemId, const FAshfallCraftingModel* Crafting, const FAshfallFieldOrders* Orders, const FAshfallItemSpec* Spec = nullptr, const FAshfallJobBoardModel* Jobs = nullptr);
}
