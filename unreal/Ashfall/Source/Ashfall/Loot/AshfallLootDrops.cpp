#include "Loot/AshfallLootDrops.h"

#include "Combat/AshfallCombatRules.h"
#include "Core/AshfallUnitySpace.h"
#include "Game/AshfallCraftingCatalog.h"
#include "Game/AshfallCraftingModel.h"
#include "Game/AshfallCraftingText.h"
#include "Game/AshfallFieldOrders.h"
#include "Game/AshfallSessionSubsystem.h"
#include "Game/AshfallShopModel.h"
#include "Loot/AshfallSalvageCache.h"
#include "Engine/World.h"

bool FAshfallLootDrops::bLootWindow = false;
int32 FAshfallLootDrops::LootEvents = 0;
FString FAshfallLootDrops::LastLoot;
TFunction<bool(AAshfallSalvageCache*)> FAshfallLootDrops::OpenLootWindow;

namespace AshfallLootDropsLocal
{
	FAshfallSessionCore* Core(UWorld* World)
	{
		UAshfallSessionSubsystem* S = UAshfallSessionSubsystem::Get(World);
		return S && S->GetCore().IsReady() ? &S->GetCore() : nullptr;
	}

	const FAshfallLootTable* Table(FAshfallSessionCore& C, const FString& Id)
	{
		return C.Crafting() ? C.Crafting()->Data().FindLootTable(Id) : nullptr;
	}

	/** Ground under a point (Unity space), ignoring pawns (droids, player). */
	FVector Ground(UWorld* World, const FVector& At)
	{
		FHitResult Hit;
		const FVector Top = FAshfallUnitySpace::PositionToUnreal(At + FVector(0, 2.5, 0));
		const FVector Bottom = FAshfallUnitySpace::PositionToUnreal(At - FVector(0, 5.5, 0));
		if (World && World->LineTraceSingleByObjectType(Hit, Top, Bottom, FCollisionObjectQueryParams(ECC_WorldStatic))) return FAshfallUnitySpace::PositionToUnity(Hit.ImpactPoint);
		return At;
	}

	/** C# SalvageCache.FindSpot, simplified: the point itself, then rings out to 1.5 m, at least 0.8 m from other caches. */
	FVector FindSpot(UWorld* World, const FVector& Near)
	{
		TArray<FVector> Others;
		for (AAshfallSalvageCache* C : AAshfallSalvageCache::ActiveIn(World)) Others.Add(C->PositionUnity());
		auto Clear = [&Others](const FVector& P) { for (const FVector& O : Others) { if (FVector(O.X - P.X, 0, O.Z - P.Z).Size() < .8) return false; } return true; };
		if (Clear(Near)) return Ground(World, Near);
		for (float R = .5f; R <= 1.501f; R += .5f)
		{
			for (int32 I = 0; I < 8; ++I)
			{
				const float A = I * PI / 4.f + R * 1.7f;
				const FVector C = Near + FVector(FMath::Cos(A) * R, 0, FMath::Sin(A) * R);
				if (Clear(C)) return Ground(World, C);
			}
		}
		return Ground(World, Near);
	}
}

FString FAshfallLootDrops::Describe(const TArray<FAshfallItemStack>& Stacks, const FAshfallShopModel* Shop)
{
	TArray<FString> Parts;
	for (const FAshfallItemStack& S : Stacks)
	{
		const FAshfallItemSpec* Spec = Shop ? Shop->Spec(S.ItemId) : nullptr;
		Parts.Add(FString::Printf(TEXT("%s \u00D7%d"), Spec && !Spec->Name.IsEmpty() ? *Spec->Name : *S.ItemId.ToString(), S.Quantity));
	}
	return FString::Join(Parts, TEXT(", "));
}

AAshfallSalvageCache* FAshfallLootDrops::SpawnCache(UWorld* World, const FVector& NearUnity, const TArray<FAshfallItemStack>& Items, const FString& Source, bool bRecovery)
{
	if (!World) return nullptr;
	if (!bRecovery)
	{
		TArray<AAshfallSalvageCache*> Live;
		TArray<TPair<float, bool>> Rows;
		for (AAshfallSalvageCache* C : AAshfallSalvageCache::ActiveIn(World))
		{
			if (C->NeverExpires()) continue;
			Live.Add(C);
			Rows.Emplace(C->SpawnedAt(), C->Rarity() == EAshfallItemRarity::Rare);
		}
		for (const int32 I : FAshfallSalvageCacheRules::EvictionOrder(Rows, MaxCaches - 1)) { if (Live.IsValidIndex(I)) Live[I]->Despawn(); }
	}
	const FVector At = AshfallLootDropsLocal::FindSpot(World, NearUnity);
	FActorSpawnParameters Params;
	Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	Params.ObjectFlags |= RF_Transient;
	const FRotator R(0.0, bRecovery ? 0.0 : FMath::FRandRange(0.f, 360.f), 0.0);
	AAshfallSalvageCache* Cache = World->SpawnActor<AAshfallSalvageCache>(AAshfallSalvageCache::StaticClass(), FTransform(R, FAshfallUnitySpace::PositionToUnreal(At)), Params);
	if (Cache) Cache->Fill(Items, Source, CacheLifetimeSeconds, bRecovery);
	return Cache;
}

bool FAshfallLootDrops::DropLoot(UWorld* World, const FString& TableId, const FVector& AtUnity, const FString& Source)
{
	FAshfallSessionCore* C = AshfallLootDropsLocal::Core(World);
	if (!C || !C->Loot() || !C->Crafting()) return false;
	const FAshfallLootTable* T = AshfallLootDropsLocal::Table(*C, TableId);
	if (!T) { UE_LOG(LogTemp, Warning, TEXT("Unknown loot table %s; nothing dropped."), *TableId); return true; }
	const TArray<FAshfallItemStack> Rolled = C->Loot()->Roll(T);
	++LootEvents;
	LastLoot = TEXT("Dropped: ") + Describe(Rolled, &C->Shop());
	C->MarkDirty();
	if (Rolled.Num() == 0) return true;
	SpawnCache(World, AtUnity, Rolled, Source);
	return true;
}

void FAshfallLootDrops::SearchHeap(UWorld* World, const FString& TableId, const FVector& AtUnity, const FString& Source)
{
	FAshfallSessionCore* C = AshfallLootDropsLocal::Core(World);
	if (!C || !C->Loot()) return;
	const FAshfallLootTable* T = AshfallLootDropsLocal::Table(*C, TableId);
	if (!T) { UE_LOG(LogTemp, Warning, TEXT("Unknown loot table %s"), *TableId); return; }
	const TArray<FAshfallItemStack> Rolled = C->Loot()->Roll(T);
	++LootEvents;
	C->MarkDirty();
	const FString What = (Source.IsEmpty() ? FString(TEXT("heap")) : Source).ToLower();
	if (Rolled.Num() == 0)
	{
		LastLoot = TEXT("Nothing useful");
		C->Record(FString::Printf(TEXT("Nothing useful in this %s."), *What), TEXT("Field Pack"));
		return;
	}
	FAshfallSalvageContents Contents(Rolled);
	if (bLootWindow && OpenLootWindow)
	{
		if (AAshfallSalvageCache* Found = SpawnCache(World, AtUnity, Contents.Stacks(), Source))
		{
			LastLoot = TEXT("Found: ") + Describe(Contents.Stacks(), &C->Shop());
			C->Record(FString::Printf(TEXT("%s (%s)."), *LastLoot, *What), TEXT("Field Pack"));
			if (OpenLootWindow(Found)) return;
			Found->TakeAll();
			return;
		}
	}
	Collect(World, Contents, Source, AtUnity);
	if (!Contents.Empty()) SpawnCache(World, AtUnity, Contents.Stacks(), Source);
}

FAshfallLootPickup FAshfallLootDrops::Collect(UWorld* World, FAshfallSalvageContents& Contents, const FString& Source, const FVector& AtUnity)
{
	FAshfallLootPickup P;
	P.Source = Source; P.Position = AtUnity;
	FAshfallSessionCore* C = AshfallLootDropsLocal::Core(World);
	if (!C || !C->Crafting()) return P;
	Contents.Collect(C->Shop(), P.Taken, P.Left);
	TArray<const FAshfallCraftRecipe*> Found;
	for (const FAshfallItemStack& S : P.Taken)
	{
		if (C->Loot()) C->Loot()->MarkCollected(S.ItemId);
		Found.Append(C->Crafting()->Acquire(S.ItemId));
	}
	if (P.Taken.Num() > 0 && C->Orders()) C->Orders()->MarkDirty();
	P.Discovered = Found.Num();
	LastLoot = (P.Taken.Num() > 0 ? TEXT("Collected: ") + Describe(P.Taken, &C->Shop()) : FString(TEXT("Collected nothing")))
		+ (P.Left.Num() > 0 ? TEXT(" · pack full, left in the cache: ") + Describe(P.Left, &C->Shop()) : FString());
	C->Record(LastLoot + (Found.Num() > 0 ? TEXT(" ") + FAshfallCraftingText::Discovered(Found) : FString()), TEXT("Field Pack"));
	C->Notify(LastLoot, TEXT("Field Pack"));
	C->MarkDirty();
	return P;
}

FAshfallLootPickup FAshfallLootDrops::Take(UWorld* World, FAshfallSalvageContents& Contents, FName ItemId, int32 Count, const FString& Source, const FVector& AtUnity, FString& OutReason)
{
	FAshfallLootPickup P;
	P.Source = Source; P.Position = AtUnity;
	OutReason = TEXT("not_ready");
	FAshfallSessionCore* C = AshfallLootDropsLocal::Core(World);
	if (!C || !C->Crafting()) return P;
	const int32 Want = FMath::Min(Count, Contents.Quantity(ItemId));
	const int32 Moved = Contents.Take(C->Shop(), ItemId, Count, OutReason);
	TArray<const FAshfallCraftRecipe*> Found;
	if (Moved > 0)
	{
		P.Taken.Emplace(ItemId, Moved);
		if (C->Loot()) C->Loot()->MarkCollected(ItemId);
		Found = C->Crafting()->Acquire(ItemId);
		if (C->Orders()) C->Orders()->MarkDirty();
	}
	if (Want - Moved > 0) P.Left.Emplace(ItemId, Want - Moved);
	P.Discovered = Found.Num();
	if (Moved < 1) return P;
	LastLoot = TEXT("Collected: ") + Describe(P.Taken, &C->Shop()) + (P.Left.Num() > 0 ? TEXT(" · pack full, left in the cache: ") + Describe(P.Left, &C->Shop()) : FString());
	C->Record(LastLoot + (Found.Num() > 0 ? TEXT(" ") + FAshfallCraftingText::Discovered(Found) : FString()), TEXT("Field Pack"));
	C->MarkDirty();
	return P;
}
