#pragma once

#include "CoreMinimal.h"
#include "GameFramework/PlayerController.h"
#include "AshfallPlayerController.generated.h"

class AAshfallCharacter;
class UInputAction;
class UInputMappingContext;
struct FInputActionValue;

/** A number key 1-6 was pressed (dialogue choices). Fires whether or not a modal window is open. */
DECLARE_MULTICAST_DELEGATE_OneParam(FAshfallNumberKeyPressed, int32 /*Number*/);
/** Escape (Unity UI map "Cancel"): pause or close the open window. Fires whether or not a modal window is open. */
DECLARE_MULTICAST_DELEGATE(FAshfallCancelPressed);

/**
 * Enhanced Input built entirely in C++ (no input assets): actions and mapping contexts are created at run time with
 * the keys of the Unity Gameplay and UI maps (Assets/AthenHill/Data/Controls.inputactions).
 *
 * Cursor (Unity GameInput): in play the cursor is locked and hidden and the mouse always turns the camera; holding
 * Left Alt (FreeCursor) or any modal window frees it. A modal window also removes the gameplay mapping context, so
 * movement, jump, interact and zoom stop; the UI context (Escape, 1-6) stays on.
 */
UCLASS()
class ASHFALL_API AAshfallPlayerController : public APlayerController
{
	GENERATED_BODY()

public:
	AAshfallPlayerController();

	/** Frees/locks the cursor and blocks gameplay input. UAshfallSessionSubsystem::IsModalOpen() is also honoured. */
	UFUNCTION(BlueprintCallable, Category = "Ashfall|Input")
	void SetModalOpen(bool bOpen);

	UFUNCTION(BlueprintPure, Category = "Ashfall|Input")
	bool IsModalOpen() const { return bModalApplied; }

	/** True while the mouse turns the camera (cursor locked, no modal, Free Cursor not held). */
	UFUNCTION(BlueprintPure, Category = "Ashfall|Input")
	bool IsLooking() const { return bCursorLocked; }

	/** True while Left Alt frees the cursor in play. */
	UFUNCTION(BlueprintPure, Category = "Ashfall|Input")
	bool IsCursorFreed() const { return bFreeCursorHeld && !bModalApplied; }

	AAshfallCharacter* GetAshfallCharacter() const;

	FAshfallNumberKeyPressed OnNumberKeyPressed;
	FAshfallCancelPressed OnCancelPressed;

	/** Created at run time; exposed for UI code that wants to bind more triggers to the same actions. */
	UInputAction* GetCancelAction() const { return CancelAction; }

protected:
	virtual void SetupInputComponent() override;
	virtual void PlayerTick(float DeltaTime) override;
	virtual void OnPossess(APawn* InPawn) override;

private:
	void CreateInputObjects();
	void ApplyInputState(bool bForce);
	void SetCursorLocked(bool bLocked);

	void OnMove(const FInputActionValue& Value);
	void OnMoveCompleted(const FInputActionValue& Value);
	void OnLook(const FInputActionValue& Value);
	void OnRunStarted(const FInputActionValue& Value);
	void OnRunCompleted(const FInputActionValue& Value);
	void OnJump(const FInputActionValue& Value);
	void OnInteract(const FInputActionValue& Value);
	void OnZoom(const FInputActionValue& Value);
	void OnFreeCursorStarted(const FInputActionValue& Value);
	void OnFreeCursorCompleted(const FInputActionValue& Value);
	void OnCancel(const FInputActionValue& Value);
	void OnNumber(const FInputActionValue& Value, int32 Number);

	UPROPERTY(Transient) TObjectPtr<UInputMappingContext> GameplayContext;
	UPROPERTY(Transient) TObjectPtr<UInputMappingContext> UiContext;
	UPROPERTY(Transient) TObjectPtr<UInputAction> MoveAction;
	UPROPERTY(Transient) TObjectPtr<UInputAction> LookAction;
	UPROPERTY(Transient) TObjectPtr<UInputAction> RunAction;
	UPROPERTY(Transient) TObjectPtr<UInputAction> JumpAction;
	UPROPERTY(Transient) TObjectPtr<UInputAction> InteractAction;
	UPROPERTY(Transient) TObjectPtr<UInputAction> ZoomAction;
	UPROPERTY(Transient) TObjectPtr<UInputAction> FreeCursorAction;
	UPROPERTY(Transient) TObjectPtr<UInputAction> CancelAction;
	UPROPERTY(Transient) TArray<TObjectPtr<UInputAction>> ChoiceActions;

	bool bModalRequested = false;
	bool bModalApplied = false;
	bool bGameplayContextAdded = false;
	bool bFreeCursorHeld = false;
	bool bCursorLocked = false;
	bool bStateInitialised = false;
	/** Unity GameInput.settleFrames: the lock's recentring shows up as one large delta, so look is ignored briefly. */
	int32 LookSettleFrames = 0;
};
