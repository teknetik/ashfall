// A physical salvage drop at a wreck or beside a searched heap (Unity Scripts/Loot/SalvageCache.cs): the cache mesh with a
// core glow and a small light pool by the best rarity inside (rare breathes unless Reduced Motion), collected with E,
// whatever the pack cannot hold stays inside, empty caches go, uncollected ones expire after their lifetime (recovery
// caches never). Contents and Take/TakeAll are public for the interface agent's loot window.
#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "Core/AshfallInteractable.h"
#include "Game/AshfallLootBook.h"
#include "AshfallSalvageCache.generated.h"

class UStaticMeshComponent;
class UPointLightComponent;
class UMaterialInstanceDynamic;
class AAshfallCharacter;

UCLASS(NotPlaceable)
class ASHFALL_API AAshfallSalvageCache : public AActor, public IAshfallInteractable
{
	GENERATED_BODY()

public:
	AAshfallSalvageCache();

	void Fill(const TArray<FAshfallItemStack>& Items, const FString& InSource, float LifetimeSeconds, bool bInNeverExpires);
	FAshfallSalvageContents* Contents() const { return ContentsPtr.Get(); }
	const FString& Source() const { return SourceName; }
	EAshfallItemRarity Rarity() const { return RarityValue; }
	float SpawnedAt() const { return SpawnedAtValue; }
	bool NeverExpires() const { return bNeverExpires; }
	/** Loot window: one item (up to Count) / everything that fits. Both refresh or remove the cache. */
	int32 Take(FName ItemId, int32 Count, FString& OutReason);
	int32 TakeAll();
	/** After a take: an empty cache goes, otherwise glow and prompt follow what is left. */
	void AfterTake();
	void Despawn();
	FVector PositionUnity() const;
	/** C# SalvageCache.Active. */
	static TArray<AAshfallSalvageCache*> ActiveIn(const UWorld* World);
	static int32 Collected;

	// IAshfallInteractable
	virtual FText GetInteractionPrompt() const override;
	virtual FVector GetInteractionLocation() const override { return GetActorLocation(); }
	virtual float GetInteractionRadius() const override { return 200.f; }
	virtual void Interact(AAshfallCharacter* Instigator) override;

	virtual void Tick(float DeltaSeconds) override;

protected:
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type Reason) override;

private:
	void Refresh();
	void ApplyGlow(float Scale);
	FLinearColor GlowColour() const;

	UPROPERTY(VisibleAnywhere) TObjectPtr<UStaticMeshComponent> Box;
	UPROPERTY(VisibleAnywhere) TObjectPtr<UStaticMeshComponent> CoreGlow;
	UPROPERTY(VisibleAnywhere) TObjectPtr<UPointLightComponent> Pool;
	UPROPERTY(Transient) TObjectPtr<UMaterialInstanceDynamic> GlowMid;
	TUniquePtr<FAshfallSalvageContents> ContentsPtr;
	FString SourceName;
	EAshfallItemRarity RarityValue = EAshfallItemRarity::Common;
	float SpawnedAtValue = 0.f, Lifetime = 600.f;
	bool bNeverExpires = false;
};
