#pragma once

#include "CoreMinimal.h"
#include "UObject/Interface.h"
#include "AshfallInteractable.generated.h"

class AAshfallCharacter;

UINTERFACE(MinimalAPI, BlueprintType)
class UAshfallInteractable : public UInterface
{
	GENERATED_BODY()
};

/**
 * Something the player can use with the Interact key (Unity: NPCs, counters, stations).
 * AAshfallCharacter finds the best one in reach and facing each frame; only actors that implement this in C++ are found.
 */
class ASHFALL_API IAshfallInteractable
{
	GENERATED_BODY()

public:
	/** Text for the interaction prompt, e.g. "Talk to Mira". */
	virtual FText GetInteractionPrompt() const = 0;

	/** World location (cm) the reach and facing tests measure to. */
	virtual FVector GetInteractionLocation() const = 0;

	/** Reach in cm, measured horizontally from the player's feet. */
	virtual float GetInteractionRadius() const { return 250.f; }

	/** Tier priority (Unity GameSession.Prompt/Interact): driven vehicle 300 > colonist 200 > Lattice Jack 100 > world 0. */
	virtual int32 GetInteractionPriority() const { return 0; }

	/** False for Unity targets that use pure reach without a view-facing cone (colonists, Lattice Jack, driven vehicle). */
	virtual bool RequiresFacingForInteraction() const { return true; }

	virtual void Interact(class AAshfallCharacter* Instigator) = 0;
};
