// A searchable scrap heap in the Outer Berms (Unity Scripts/Loot/SalvageNode.cs): E starts a short search
// (FAshfallSalvageSearch), moving away or opening any window cancels it, a completed search rolls the node's loot table
// (FAshfallLootDrops::SearchHeap), and the heap is picked clean until its respawn timer runs out. A small ready light
// marks it while searchable. Placed by the importer's `combat` step; fields come from world.json by UnityPath.
#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "Core/AshfallInteractable.h"
#include "Game/AshfallLootBook.h"
#include "AshfallSalvageNode.generated.h"

class UPointLightComponent;
class UStaticMeshComponent;
class AAshfallCharacter;

UCLASS()
class ASHFALL_API AAshfallSalvageNode : public AActor, public IAshfallInteractable
{
	GENERATED_BODY()

public:
	AAshfallSalvageNode();

	UPROPERTY(EditAnywhere, Category = "Ashfall|Loot") FString UnityPath;
	UPROPERTY(EditAnywhere, Category = "Ashfall|Loot") FString DisplayName = TEXT("Scrap heap");
	UPROPERTY(EditAnywhere, Category = "Ashfall|Loot") FString LootTableId = TEXT("loot_scrap_heap");
	UPROPERTY(EditAnywhere, Category = "Ashfall|Loot") float SearchSeconds = 1.2f;
	UPROPERTY(EditAnywhere, Category = "Ashfall|Loot") float RespawnSeconds = 270.f;
	UPROPERTY(EditAnywhere, Category = "Ashfall|Loot") float CancelDistance = .6f;
	UPROPERTY(EditAnywhere, Category = "Ashfall|Loot") FString ReadyPrompt = TEXT("E · Search the scrap heap");
	UPROPERTY(EditAnywhere, Category = "Ashfall|Loot") FString SearchingPrompt = TEXT("Searching the heap… hold still");
	UPROPERTY(EditAnywhere, Category = "Ashfall|Loot") FString DepletedPrompt = TEXT("Picked clean · more scrap in {0}");
	UPROPERTY(EditAnywhere, Category = "Ashfall|Loot") FString ProgressLabel = TEXT("Searching the scrap heap…");

	bool LoadRecord(const TSharedPtr<class FJsonObject>& Record);
	const FAshfallSalvageSearch& Search() const { return *SearchPtr; }
	float Progress() const;
	/** The heap being searched now (the HUD shows its progress), or null. */
	static AAshfallSalvageNode* Searching;
	static int32 Completed;

	// IAshfallInteractable
	virtual FText GetInteractionPrompt() const override;
	virtual FVector GetInteractionLocation() const override { return GetActorLocation(); }
	virtual float GetInteractionRadius() const override { return 220.f; }
	virtual void Interact(AAshfallCharacter* Instigator) override;

	virtual void Tick(float DeltaSeconds) override;

protected:
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type Reason) override;

private:
	void Present();
	FVector PlayerUnity() const;
	float Now() const;

	UPROPERTY(VisibleAnywhere) TObjectPtr<UStaticMeshComponent> HeapMesh;
	UPROPERTY(VisibleAnywhere) TObjectPtr<UStaticMeshComponent> MarkerDisc;
	UPROPERTY(VisibleAnywhere) TObjectPtr<UPointLightComponent> ReadyLight;
	TUniquePtr<FAshfallSalvageSearch> SearchPtr;
};
