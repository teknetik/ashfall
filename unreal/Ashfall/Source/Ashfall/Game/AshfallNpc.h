// A colonist you can talk to (Unity NpcAgent.cs). Placed by the importer at each scene.json npc; the importer sets
// NpcId and the skeletal mesh on the component named "Mesh". Everything a person does (animation, walker route, look-at,
// arm pose, barks) comes from AAshfallPerson; this adds the conversation.
#pragma once

#include "CoreMinimal.h"
#include "Core/AshfallInteractable.h"
#include "Npc/AshfallPerson.h"
#include "AshfallNpc.generated.h"

struct FAshfallDialogueNode;

UCLASS()
class ASHFALL_API AAshfallNpc : public AAshfallPerson, public IAshfallInteractable
{
	GENERATED_BODY()

public:
	AAshfallNpc();

	/** NpcDefinition id, e.g. npc_mira (importer: npc_id). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ashfall")
	FName NpcId;

	/** Counts toward the city visit (first conversation hands over the definition's first-visit gift). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ashfall")
	bool bCountsForCityVisit = true;

	/** Unity GameSession.interactionRange was 2.4 m. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ashfall", meta = (Units = "cm"))
	float InteractionRadius = 240.f;

	/** Turn toward the player while a conversation is open, and back afterwards (the visual turns, as Unity's body). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ashfall|Facing")
	bool bFaceSpeaker = true;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ashfall|Facing", meta = (ClampMin = "0.1"))
	float FaceTurnRate = 6.f;

	/** Yaw of the character's visual front relative to actor +X (0: the Mesh component carries the import yaw). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ashfall|Facing")
	float VisualForwardYaw = 0.f;

	/** Unity NpcAgent.voiceGain. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ashfall|Voice", meta = (ClampMin = "0", ClampMax = "1"))
	float VoiceGain = 0.8f;

	/** A colonist whose character is not imported yet has no visible body: hide it and offer no prompt unless this is set. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ashfall")
	bool bInteractableWithoutMesh = false;

	// IAshfallInteractable
	virtual FText GetInteractionPrompt() const override;
	virtual FVector GetInteractionLocation() const override;
	virtual float GetInteractionRadius() const override;
	virtual int32 GetInteractionPriority() const override { return 200; }
	virtual bool RequiresFacingForInteraction() const override { return false; }
	virtual void Interact(class AAshfallCharacter* InteractInstigator) override;

	/** Plays the node's voice (stops any previous line or bark). A node without a voice is silent. */
	void Speak(const FAshfallDialogueNode& Node);
	void StopSpeaking();
	bool IsSpeaking() const;
	/** Set by the session while a conversation (or its counter) is open. */
	void SetTalking(bool bInTalking) { bTalking = bInTalking; }
	bool IsTalking() const { return bTalking; }
	FString GetNpcDisplayName() const;

	virtual bool IsTalkingColonist() const override { return true; }
	virtual bool IsInConversation() const override { return bTalking; }
	virtual FString GetDisplayName() const override { return GetNpcDisplayName(); }

	virtual void BeginPlay() override;
	virtual void Tick(float DeltaSeconds) override;

private:
	bool bTalking = false;
	float FacingNow = 0.f;
};
