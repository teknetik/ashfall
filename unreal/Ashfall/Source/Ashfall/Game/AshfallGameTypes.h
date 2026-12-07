// Game data mirrored from the Unity ScriptableObjects (CityCatalog.cs, NpcDefinition.cs). Field names follow the C# fields;
// see port/README.md section 4. Loaded from JSON by FAshfallDataLoader.
#pragma once

#include "CoreMinimal.h"
#include "UObject/SoftObjectPath.h"
#include "AshfallGameTypes.generated.h"

/** Loot presentation tier (C# ItemRarity). */
UENUM(BlueprintType)
enum class EAshfallItemRarity : uint8
{
	Common,
	Uncommon,
	Rare
};

/** One catalog item (C# ItemSpec). */
USTRUCT(BlueprintType)
struct ASHFALL_API FAshfallItemSpec
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ashfall") FName Id;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ashfall") FString Name;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ashfall") FString Description;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ashfall") int32 BuyPrice = 0;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ashfall") int32 SellPrice = 0;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ashfall") int32 StartingQuantity = 0;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ashfall") TArray<FString> Tags;
	/** 0 = uncapped. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ashfall") int32 MaxStack = 0;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ashfall") bool bExcludeFromTrade = false;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ashfall") EAshfallItemRarity Rarity = EAshfallItemRarity::Common;
	/** Basic General buys this salvage but does not stock it. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ashfall") bool bSellOnly = false;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ashfall") FString IdentifyBy;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ashfall") FString Icon;
	/** Buy parts price at a counter; 0 = not stocked. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ashfall") int32 PartsPrice = 0;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ashfall") float WeightKg = 0.f;

	/** Case-sensitive, as C# Array.IndexOf (FString == ignores case). */
	bool HasTag(const FString& Tag) const
	{
		return Tags.ContainsByPredicate([&Tag](const FString& Candidate) { return Candidate.Equals(Tag, ESearchCase::CaseSensitive); });
	}
};

/** What a colonist's counter offers (C# ShopProfile). */
USTRUCT(BlueprintType)
struct ASHFALL_API FAshfallShopProfile
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ashfall") FString Title = TEXT("Basic General");
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ashfall") FString Subtitle;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ashfall") bool bSupplies = true;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ashfall") bool bParts = true;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ashfall") bool bSalvage = true;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ashfall") TArray<FString> StockTags;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ashfall") TArray<FString> ExcludeTags;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ashfall") bool bMagazines = false;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ashfall") TArray<FString> BuysMadeTags;
	/** Optional profession-based pricing multipliers (1.0 = catalog default). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ashfall") float BuyPriceScale = 1.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ashfall") float SellPriceScale = 1.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ashfall") float AlignedBuyPriceScale = 1.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ashfall") float AlignedSellPriceScale = 1.f;
	/** Items carrying any of these tags match this trader's profession and receive Aligned*PriceScale. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ashfall") TArray<FString> PreferredTags;
	/** Additional salvage tags this counter buys even when bSalvage is false. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ashfall") TArray<FString> ExtraBuyTags;

	/** C# ShopProfile.Stocks. */
	bool Stocks(const FAshfallItemSpec& Item) const;
	/** C# ShopProfile.BuysMade. */
	bool BuysMade(const FAshfallItemSpec& Item) const;
	/** True when Item carries any tag in PreferredTags. */
	bool IsAligned(const FAshfallItemSpec& Item) const;
	/** True when Item carries any tag in ExtraBuyTags. */
	bool BuysExtra(const FAshfallItemSpec& Item) const;
};

/** C# DialogueChoice. Action: "" (go to Next), "close", "shop", "fabricator", "lease_home". */
USTRUCT(BlueprintType)
struct ASHFALL_API FAshfallDialogueChoice
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ashfall") FString Id;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ashfall") FString Label;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ashfall") FString Next;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ashfall") FString Action;
	/** QuestConditions expression; empty = always offered. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ashfall") FString Requires;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ashfall") FString SetFlag;
};

/** C# DialogueNode. Voice is the exported asset path (Unity space); VoiceAsset is resolved by the contract's audio rule. */
USTRUCT(BlueprintType)
struct ASHFALL_API FAshfallDialogueNode
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ashfall") FString Id;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ashfall") FString Title;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ashfall") FString Text;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ashfall") FString Voice;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ashfall") FSoftObjectPath VoiceAsset;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ashfall") FString Mood;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ashfall") TArray<FAshfallDialogueChoice> Choices;
};

/** C# DialogueEntry: the first entry whose condition holds picks the opening node. */
USTRUCT(BlueprintType)
struct ASHFALL_API FAshfallDialogueEntry
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ashfall") FString Node;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ashfall") FString Requires;
};

/** C# NpcDefinition. */
USTRUCT(BlueprintType)
struct ASHFALL_API FAshfallNpcDefinition
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ashfall") FName Id;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ashfall") FString DisplayName;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ashfall") FString Role;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ashfall") TArray<FAshfallDialogueEntry> Entries;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ashfall") TArray<FAshfallDialogueNode> Nodes;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ashfall") FAshfallShopProfile Shop;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ashfall") FString FirstVisitGift;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ashfall") int32 FirstVisitGiftCount = 1;

	const FAshfallDialogueNode* FindNode(const FString& NodeId) const
	{
		return Nodes.FindByPredicate([&NodeId](const FAshfallDialogueNode& Node) { return Node.Id == NodeId; });
	}
};

/** C# ConsumableSpec: what using one carried unit does (from the hotbar). */
USTRUCT(BlueprintType)
struct ASHFALL_API FAshfallConsumableSpec
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ashfall") FName ItemId;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ashfall") float RestoreHealth = 0.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ashfall") float RestoreNano = 0.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ashfall") float OverclockSeconds = 0.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ashfall") float OverclockRegen = 0.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ashfall") float RestoreFood = 0.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ashfall") float RestoreWater = 0.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ashfall") FString HotbarLabel;
};

/** C# SurvivalRules (CityCatalog.survival): food and water tuning. */
USTRUCT(BlueprintType)
struct ASHFALL_API FAshfallSurvivalRules
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ashfall") bool bEnabled = true;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ashfall") float FoodMinutesToEmpty = 90.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ashfall") float WaterMinutesToEmpty = 60.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ashfall") float StartFood = 85.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ashfall") float StartWater = 85.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ashfall") float RunFoodScale = 1.25f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ashfall") float RunWaterScale = 1.6f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ashfall") float OutsideWaterScale = 1.5f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ashfall") float FoodPerSleptHour = 1.5f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ashfall") float WaterPerSleptHour = 2.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ashfall") float LowThreshold = 25.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ashfall") float LowRegenScale = .5f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ashfall") float StarvingHealthPerSecond = .25f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ashfall") float DehydratedHealthPerSecond = .5f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ashfall") float HealthFloor = .15f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ashfall") bool bDehydrationStopsSprint = true;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ashfall") float DownedMinimum = 30.f;
};

/** C# TravelNode (catalog Lattice Jack destinations). */
USTRUCT(BlueprintType)
struct ASHFALL_API FAshfallTravelNode
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ashfall") FString Id;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ashfall") FString Name;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ashfall") FString Description;
};

/** C# CityCatalog. */
USTRUCT(BlueprintType)
struct ASHFALL_API FAshfallCityCatalog
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ashfall") int32 StartingCredits = 25;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ashfall") TArray<FAshfallItemSpec> Items;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ashfall") TArray<FAshfallConsumableSpec> Consumables;
	/** Seconds between two uses of any consumable. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ashfall") float ConsumableCooldown = 1.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ashfall") FAshfallSurvivalRules Survival;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ashfall") TArray<FAshfallTravelNode> Destinations;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ashfall") float TransitionSeconds = 1.25f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ashfall") FString Notes;

	/** C# CityCatalog.Consumable. */
	const FAshfallConsumableSpec* Consumable(FName ItemId) const
	{
		if (ItemId.IsNone()) return nullptr;
		return Consumables.FindByPredicate([ItemId](const FAshfallConsumableSpec& C) { return C.ItemId == ItemId; });
	}

	const FAshfallItemSpec* FindItem(FName ItemId) const
	{
		return Items.FindByPredicate([ItemId](const FAshfallItemSpec& Item) { return Item.Id == ItemId; });
	}
};
