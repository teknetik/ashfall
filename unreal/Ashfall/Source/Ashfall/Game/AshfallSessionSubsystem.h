// The slice's session: credits and pack, story flags, conversations and the counter. Mirrors the dialogue and trade flow
// of Unity Scripts/GameSession.cs (Interact, Choose, Trade, SellSalvage, BuyPart, Close, FirstVisitGift) and the dev.*
// adjustments of Scripts/DevBridgeCommands.cs. Contract: port/README.md section 5.
#pragma once

#include "CoreMinimal.h"
#include "Subsystems/GameInstanceSubsystem.h"
#include "Dom/JsonObject.h"
#include "Game/AshfallGameTypes.h"
#include "Game/AshfallQuestConditions.h"
#include "Game/AshfallSessionCore.h"
#include "Game/AshfallShopModel.h"
#include "Containers/Ticker.h"
#include "AshfallSessionSubsystem.generated.h"

class AAshfallNpc;

/** Which screen holds the player (Unity CityState Play / Dialogue / Shop / Paused). */
UENUM(BlueprintType)
enum class EAshfallModal : uint8
{
	None,
	Dialogue,
	Shop,
	Paused,
	/** Session-core windows (appended; Unity CityState names). */
	Inventory,
	Journal,
	Map,
	Stash,
	Rest,
	Fabricator,
	Assembly,
	Loot,
	MainMenu,
	/** The Anchor's device applications (Unity CityState Lattice / Slate): Diagnostics and Assistant (Field Slate). */
	Lattice,
	Slate
};

DECLARE_MULTICAST_DELEGATE_TwoParams(FAshfallModalChangedEvent, EAshfallModal /*Previous*/, EAshfallModal /*Current*/);
/** Dialogue node, choices, credits, pack or flags changed. */
DECLARE_MULTICAST_DELEGATE(FAshfallSessionChangedEvent);
DECLARE_MULTICAST_DELEGATE_TwoParams(FAshfallNoticeEvent, const FString& /*Text*/, const FString& /*Speaker*/);
/** A counter action finished (true = traded). The UI flashes a refusal on false. */
DECLARE_MULTICAST_DELEGATE_OneParam(FAshfallTradeEvent, bool /*bSucceeded*/);

UCLASS()
class ASHFALL_API UAshfallSessionSubsystem : public UGameInstanceSubsystem
{
	GENERATED_BODY()

public:
	/** Unity GameSession.MaxChoices: the dialogue shows at most this many responses. */
	static constexpr int32 MaxChoices = 4;

	static UAshfallSessionSubsystem* Get(const UObject* WorldContext);
	/** Per-user persistent save directory outside the packaged build tree so saves survive rebuilds. */
	static FString ResolvePersistentSaveDirectory();
	/** One-time non-destructive migration from a build-local legacy save folder into TargetDir. */
	static bool MigrateLegacySaveIfNeeded(const FString& LegacyDir, const FString& TargetDir, const FString& SaveFileName = TEXT("ward-save.json"));

	// USubsystem
	virtual void Initialize(FSubsystemCollectionBase& Collection) override;
	virtual void Deinitialize() override;

	// ---- Contract API
	bool IsModalOpen() const { return Modal != EAshfallModal::None; }
	int32 GetCredits() const { return Core.Shop().GetCredits(); }
	/** Merges Unity NativeQa's "session" fields and the conversation part of "interaction" into the snapshot. */
	void AppendQaSnapshot(const TSharedRef<FJsonObject>& Snapshot) const;
	/**
	 * dev.item.grant {itemId, quantity 1-99}, dev.item.remove {itemId, quantity}, dev.credits.grant {amount 1-10000},
	 * dev.credits.remove {amount}, dev.credits.set {amount 0-1000000}. Returns false for names this area does not own;
	 * true when handled, with OutError empty on success.
	 */
	bool HandleQaCommand(const FString& Name, const TSharedPtr<FJsonObject>& Args, FString& OutError);

	/** Developer menu & console helpers for granting or setting hero credits immediately (no modal restriction). */
	bool DevGrantCredits(int32 Amount, FString& OutMessage, bool bNotify = true);
	bool DevSetCredits(int32 Amount, FString& OutMessage, bool bNotify = true);

	// ---- Data
	/** Reloads the catalog and every npc_*.json from Directory (defaults to FAshfallDataLoader::JsonDirectory()). Resets the pack. */
	bool LoadData(const FString& Directory = FString());
	bool IsDataLoaded() const { return bDataLoaded; }
	const FAshfallCityCatalog& GetCatalog() const { return Catalog; }
	const FAshfallNpcDefinition* FindNpcDefinition(FName NpcId) const { return Npcs.Find(NpcId); }
	const FAshfallShopModel& GetShop() const { return Core.Shop(); }
	/**
	 * Every model of the session (character, hotbar, carry, locks, locker, survival, crafting, loot, orders, journal,
	 * radio, save). Queries and events per screen: port/NOTES-session.md. Mutating calls that need the session state
	 * (Play / a window) go through the subsystem methods below.
	 */
	FAshfallSessionCore& GetCore() { return Core; }
	const FAshfallSessionCore& GetCore() const { return Core; }

	// ---- State
	EAshfallModal GetModal() const { return Modal; }
	/** Unity CityState name for the current modal: Play, Dialogue, Shop or Paused. */
	FString GetStateName() const;
	void SetFlag(const FString& FlagId);
	const TSet<FString>& GetFlags() const { return Core.GetFlags(); }
	const FString& GetLastNotice() const { return Core.GetNotice(); }

	// ---- Conversation
	/** Unity GameSession.Interact for a colonist. False when another screen is open or the NPC has no definition. */
	bool StartConversation(AAshfallNpc* Npc);
	/** Opens a remote Lattice radio conversation with a registered NPC definition (no physical actor required). */
	bool StartRemoteConversation(FName NpcId, const FString& OptionalStartNode = FString());
	bool IsRemoteConversation() const { return Modal == EAshfallModal::Dialogue && !ActiveNpc.IsValid() && !ActiveNpcId.IsNone(); }
	/** Unity GameSession.Choose: index into GetDialogueChoices(). */
	void ChooseDialogue(int32 Index);
	AAshfallNpc* GetActiveNpc() const { return ActiveNpc.Get(); }
	const FAshfallNpcDefinition* GetActiveDefinition() const;
	const FAshfallDialogueNode* GetDialogueNode() const;
	const FString& GetDialogueNodeId() const { return DialogueNodeId; }
	/** The current node's choices whose conditions hold, at most MaxChoices. */
	TArray<FAshfallDialogueChoice> GetDialogueChoices() const;

	// ---- Counter
	const FAshfallShopProfile& GetActiveShopProfile() const;
	/** Display name of the colonist at the counter ("Mira" when none). */
	FString GetVendorName() const;
	/** The trade button (Unity MerchantPanel.Trade): routes to BuyPart, SellSalvage or Trade as the panel does. */
	bool TradeItem(FName ItemId, bool bSelling);
	/** Sell every carried unit of a salvage item (MerchantPanel.SellStack). */
	bool SellAllSalvage(FName ItemId);
	/** Sell every carried unit of any sellable item at the active counter. */
	bool SellAllItem(FName ItemId);
	bool Trade(FName ItemId, bool bBuy);
	bool SellSalvage(FName ItemId, int32 Count);
	bool BuyPart(FName ItemId);

	// ---- Screens
	/** Unity GameSession.Close: leaves the dialogue or counter, or resumes from pause. */
	void CloseModal();
	/** The assembly bench took over (benches agent: Assembly/AshfallAssemblyBench): the conversation ends and the modal is Assembly; CloseModal leaves it. */
	void OpenBenchModal();
	void OpenPause();
	/** Escape in play opens the pause screen; anywhere else it closes the open screen. */
	void HandleCancel();

	// ---- Play (routed through the core with the session-state checks of C# GameSession)
	/** Hotbar key 1-9, 0 = 10. Only in play. */
	void UseHotbar(int32 Slot);
	/** Use one carried consumable (only in play). */
	bool UseItem(FName ItemId);
	/** Assign a pack item to hotbar slot 3-0. */
	bool AssignHotbar(int32 Slot, FName ItemId);
	/** Assign an installed Lattice program to hotbar slot 3-0. */
	bool AssignHotbarProgram(int32 Slot, const FString& ProgramId);
	bool ToggleLock(FName ItemId);
	/** Discard Count units of a carried item (the Anchor's Drop; Unity had none). Refused for locked items. */
	bool DropItem(FName ItemId, int32 Count);
	/** Locker window: open it (leased home only), move, close with CloseModal. */
	bool OpenStash();
	bool MoveStash(FName ItemId, int32 Count, bool bStore);
	/** Bunk window: open it (leased home only); Rest(hour < 0 = just get up) closes it. */
	bool OpenRest();
	void Rest(float Hour);
	/** Loot and Fabricator, opened by the interface's stations (port/NOTES-stations.md hook): only from play. */
	bool OpenStationModal(EAshfallModal Window) { if (Modal != EAshfallModal::None || (Window != EAshfallModal::Loot && Window != EAshfallModal::Fabricator)) { return false; } SetModal(Window); return true; }
	/** Inventory/journal style personal windows (Unity CityState Inventory, Journal, Map, ...). Toggle from play. */
	void TogglePersonalWindow(EAshfallModal Window);
	/** Start menu. Continue restores the save (false and a new game when it cannot be read). */
	bool ContinueGame();
	void StartNewGame();
	bool SaveNow(const FString& Reason) { return Core.SaveNow(Reason); }
	/** Sprinting and outside-the-walls drains for survival (set by the character / expedition each frame). */
	bool bPlayerRunning = false;
	bool bPlayerOutside = false;
	/** True while a serialized radio voice clip is currently playing. */
	bool IsRadioVoiceActive() const;

	// ---- Events (native; the UI is C++)
	FAshfallModalChangedEvent OnModalChanged;
	FAshfallSessionChangedEvent OnChanged;
	FAshfallNoticeEvent OnNotice;
	FAshfallTradeEvent OnTradeFinished;
	/** QA extension points for other areas (combat; port/NOTES-combat.md): offered every command HandleQaCommand does not
	 * own (set bHandled), and called at the end of AppendQaSnapshot. */
	TMulticastDelegate<void(const FString&, const TSharedPtr<FJsonObject>&, bool&, FString&)> QaCommandExtensions;
	TMulticastDelegate<void(const TSharedRef<FJsonObject>&)> QaSnapshotExtensions;

	bool HasFlag(const FString& FlagId) const;
	bool HasItem(const FString& ItemId) const;
	/** The story state dialogue conditions read (flags and carried items; the slice has no orders or crafting). */
	const IAshfallQuestState& GetQuestState() const { return Core.QuestState(); }

private:
	/** Adapter kept as a member so the UObject does not inherit a plain C++ interface. */
	struct FQuestState : public IAshfallQuestState
	{
		const UAshfallSessionSubsystem* Owner = nullptr;
		virtual bool HasFlag(const FString& FlagId) const override { return Owner && Owner->HasFlag(FlagId); }
		virtual bool HasItem(const FString& ItemId) const override { return Owner && Owner->HasItem(ItemId); }
		// Everything else from the core's story state (benches agent, 2 Dec: without these every "primer", "pistol",
		// "order:", "stage:", "bench" condition read false, so Brann and Torr never offered "Use the bench.")
		virtual bool IsPrimerComplete() const override { return Owner && Owner->GetQuestState().IsPrimerComplete(); }
		virtual bool HasPistol() const override { return Owner && Owner->GetQuestState().HasPistol(); }
		virtual FString GetCurrentOrderId() const override { return Owner ? Owner->GetQuestState().GetCurrentOrderId() : FString(); }
		virtual EAshfallOrderStage GetStage() const override { return Owner ? Owner->GetQuestState().GetStage() : EAshfallOrderStage::NotStarted; }
		virtual bool IsCurrentReported() const override { return Owner && Owner->GetQuestState().IsCurrentReported(); }
		virtual bool KnowsRecipe(const FString& RecipeId) const override { return Owner && Owner->GetQuestState().KnowsRecipe(RecipeId); }
		virtual bool IsBenchOpen() const override { return Owner && Owner->GetQuestState().IsBenchOpen(); }
		virtual bool HandMade(const FString& RecipeId) const override { return Owner && Owner->GetQuestState().HandMade(RecipeId); }
		virtual EAshfallOrderStage GetErrandStage(const FString& ErrandId) const override { return Owner ? Owner->GetQuestState().GetErrandStage(ErrandId) : EAshfallOrderStage::NotStarted; }
	};

	void SetModal(EAshfallModal NewModal);
	void Notify(const FString& Text, const FString& Speaker = TEXT("System"));
	void SpeakCurrentNode();
	void StopActiveVoice();
	void StopRadioVoice();
	void UpdateRadioVoice(UWorld* World);
	void FirstVisitGift(const FAshfallNpcDefinition& Who);
	bool DevAdjustable() const;

	FAshfallCityCatalog Catalog;
	TMap<FName, FAshfallNpcDefinition> Npcs;
	FAshfallSessionCore Core;
	FTSTicker::FDelegateHandle TickHandle;
	bool Tick(float DeltaSeconds);
	void CheckHillVisit();
	bool bDataLoaded = false;

	EAshfallModal Modal = EAshfallModal::None;
	TWeakObjectPtr<AAshfallNpc> ActiveNpc;
	UPROPERTY(Transient) TObjectPtr<class UAudioComponent> RemoteVoiceComponent;
	UPROPERTY(Transient) TObjectPtr<class UAudioComponent> RadioVoiceComponent;
	uint64 LastRadioVoiceSequence = 0;
	bool bRadioVoicePaused = false;
	FName ActiveNpcId;
	FString DialogueNodeId = TEXT("greeting");
	FQuestState QuestState;
};
