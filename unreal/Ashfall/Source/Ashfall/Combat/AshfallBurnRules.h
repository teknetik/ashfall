// Engine-free burn-zone rules: translation of the pure parts of Unity Scripts/BurnZones/BurnRules.cs (BurnRules, DoseRing,
// BurnMath, ExpeditionLoss) and of Expedition.cs (OnDowned's decision of what a death outside Ward takes, and the field
// treatment count). Plain C++, Unity space (metres, +Y up, +Z forward). The world parts of Expedition (heat and dose
// ticking, crumbs, dropped-kit caches, save rows, sortie renewal) are not here.
#pragma once

#include "CoreMinimal.h"
#include "Game/AshfallLootBook.h"   // FAshfallItemStack

struct FAshfallItemSpec;
struct FAshfallCraftingCatalog;
class FAshfallShopModel;
class FAshfallCharacterModel;
class FAshfallCraftingModel;
class FAshfallLootBook;

enum class EAshfallBurnHazardKind : uint8 { Heat, Fire, Jet, Gas, Nanite, Span, Overhead };
enum class EAshfallBurnCycle : uint8 { Off, Warn, On };
/** An unstable piece's state for this sortie. */
enum class EAshfallBurnCondition : uint8 { Sound, Weak, Failing };

/** C# BurnRules: every number of the burn-zone rules, with the C# defaults (field names as C#). */
struct ASHFALL_API FAshfallBurnRules
{
	// Heat
	float HeatRise = 22, HeatCool = 14, HeatHurtAt = 70, HeatHurt = 3, HeatMaxHurt = 8;
	// Nanite contamination
	float HealPenaltyPer25 = .12f;
	float DoseLethalHurt = 4, CarriedCrustDose = .08f;
	// Fire, jets and gas
	float FireDamage = 14, BurnSeconds = 3, BurnDamage = 4, JetDamage = 22;
	float GasChoke = 6, GasBlast = 34, GasBlastRadius = 5, GasRearm = 12, GasFuse = .35f;
	// Unstable structures
	float SoundChance = .3f, WeakChance = .4f;
	float CollapseWarn = 1.3f, SpanDamage = 22, OverheadDamage = 38;
	float FailingSpanWarn = .06f;
	float WeakSpanWarn = .1f;
	// Expedition
	int32 Treatments = 3;
	/** Outside Ward the body recovers by itself only this far. */
	float FieldRecovery = .35f;
	float LoadSlowFrom = .7f, LoadSlowTo = .78f;
	float SortieCooldown = 180;
	// Noise
	float NoiseDecay = 2.5f, NoiseWork = 1.8f, NoiseShot = 12, NoiseBlast = 70, RespondAt = 80, ResponderSpacing = 35;
	int32 PaidResponders = 3;
	// Inspection
	float InspectRange = 16, InspectSeconds = .7f;
};

/** C# DoseRing. */
struct ASHFALL_API FAshfallDoseRing
{
	float Radius = 0, Rate = 0;
};

/** C# BurnMath. */
struct ASHFALL_API FAshfallBurnMath
{
	/** 1 inside the inner radius, falling smoothly to 0 at the edge. */
	static float Falloff(float Distance, float Inner, float Radius);
	static float StepHeat(float Heat, float Exposure, float Dt, const FAshfallBurnRules& R);
	static float HeatDamage(float Heat, const FAshfallBurnRules& R);
	/** Dose per second: the innermost ring that contains the point. */
	static float DoseRate(const TArray<FAshfallDoseRing>& Rings, float Distance);
	/** 0 clean, 1 glitter, 2 amber, 3 black glass. */
	static int32 Band(const TArray<FAshfallDoseRing>& Rings, float Distance);
	/** Fraction of maximum vitality that treatment can reach at this dose. */
	static float HealCeiling(float Dose, const FAshfallBurnRules& R);
	static EAshfallBurnCycle Cycle(float Time, float Off, float Warn, float On, float Phase);
	/** FNV-1a over the id's UTF-16 code units, then one SplitMix64 double: stable on every platform. */
	static float Roll(int32 Seed, const FString& Id);
	static EAshfallBurnCondition Condition(int32 Seed, const FString& Id, const FAshfallBurnRules& R);
	/** Seconds until a span gives way once stood on; unset = it holds (C# null). */
	static TOptional<float> SpanFailsIn(EAshfallBurnCondition C, float PackKg, float WeakKg, const FAshfallBurnRules& R);
	static bool OverheadStarts(EAshfallBurnCondition C, float Under, float Dwell);
	/** How far passive recovery may climb (Health.RegenCeiling). */
	static float RecoveryCeiling(bool bOutside, bool bPrimerDone, bool bInPrimerArea, float HealCeilingValue, const FAshfallBurnRules& R);
	static float LoadSpeed(float PackKg, float PackRoomKg, const FAshfallBurnRules& R);
	static float SegmentDistance(const FVector& A, const FVector& B, const FVector& P);
	/** Size: X = x extent, Y = z extent. */
	static bool InBox(const FVector& Point, const FVector& Centre, const FVector2D& Size);
	static float Flat(const FVector& A, const FVector& B);
};

/** C# ExpeditionDeath. */
struct ASHFALL_API FAshfallExpeditionDeath
{
	TArray<FAshfallItemStack> Lost;
	/** One-time parts that drop again (their LootBook collected mark was forgotten). */
	TArray<FName> Returning;
};

/** C# ExpeditionLoss: what a death outside Ward takes and what it leaves. */
struct ASHFALL_API FAshfallExpeditionLoss
{
	static const TCHAR* IssueSidearm;   // "scrap_pistol"
	static const TCHAR* IssuePack;      // "field_backpack"
	static const TCHAR* IssueTool;      // "field_toolkit"
	static const TCHAR* CityCoil;       // "scrap_coil"
	static const TCHAR* IssueImplant;   // "targeting_implant_mk1"
	static const TCHAR* IssueBelt;      // "webbing_belt"
	/** C# PlayerCombat.cityEdgeX default: a death at x >= this is inside Ward and costs nothing. */
	static constexpr float DefaultCityEdgeX = -58.3f;

	/** Pack units kept on death: key items, the issue tool/sidearm/pack (one each), one coil until the sale, the starting
	 * implant until the primer is done. */
	static int32 KeepFromPack(const FAshfallItemSpec* Item, int32 Carried, bool bSoldScrap, bool bPrimerDone = true);
	static bool KeepEquipped(const FString& Slot, FName ItemId, bool bOnBench);
	/** The starter holster and pouches stay fitted to the kept issue belt. */
	static bool KeepModule(const FString& Slot, FName ItemId);
	/** One-time parts that must drop again once lost. Data null = empty. */
	static TSet<FName> Rearm(const FAshfallCraftingCatalog* Data, const TArray<FName>& Lost);

	/**
	 * C# Expedition.OnDowned without the world parts (dropped-kit cache, crumbs, body reset, notices): the pack keeps only
	 * what KeepFromPack allows, worn equipment goes unless KeepEquipped, a lost weapon takes its fitted mods, an empty
	 * storage slot gets the issue pack back, and lost one-time parts are forgotten by the loot book.
	 * Returns false (C# null) when WhereX >= CityEdgeX: a death inside the walls costs nothing.
	 */
	static bool ApplyDeath(float WhereX, float CityEdgeX, FAshfallShopModel& Shop, FAshfallCharacterModel* Character, FAshfallCraftingModel* Model,
		FAshfallLootBook* Loot, bool bSoldScrap, bool bPrimerDone, FAshfallExpeditionDeath& OutDeath);
};

/** C# Expedition's field treatment count (TreatmentsUsed, TreatmentRefusal, CountTreatment). */
class ASHFALL_API FAshfallExpeditionTreatments
{
public:
	FAshfallBurnRules Rules;
	bool bOutside = false;
	/** BurnMath.HealCeiling(dose) while outside, else 1 (C# Expedition.HealCeiling). */
	float HealCeilingValue = 1.f;
	int32 Used() const { return UsedValue; }
	int32 Left() const { return FMath::Max(0, Rules.Treatments - UsedValue); }
	/** Empty when a treatment may be used now (C# null); otherwise why not. */
	FString Refusal(float Health, float Max) const;
	void Count() { if (bOutside) UsedValue++; }
	void Reset() { UsedValue = 0; }
private:
	int32 UsedValue = 0;
};
