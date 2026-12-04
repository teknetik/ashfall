// The Unity "Bench" action map (Data/Controls.inputactions, 18 actions) as Enhanced Input objects made in C++, and one
// frame of bench input read from them (C# AssemblyInput / AssemblyInputFrame, the parts the port uses).
#pragma once

#include "CoreMinimal.h"
#include "UObject/Object.h"
#include "AshfallBenchInput.generated.h"

class UInputAction;
class UInputMappingContext;
class APlayerController;

/** One frame at the bench. Pointer in viewport pixels (y down). */
struct ASHFALL_API FAshfallBenchInputFrame
{
	FVector2D Pointer = FVector2D::ZeroVector;
	FVector2D Delta = FVector2D::ZeroVector;
	bool bPrimaryDown = false, bPrimaryHeld = false, bPrimaryUp = false;
	bool bKeyPrimaryHeld = false, bKeyPrimaryDown = false;
	FVector2D Navigate = FVector2D::ZeroVector;
	bool bNext = false, bFlip = false, bPutBack = false, bLookHeld = false, bHint = false, bAbandonHeld = false;
	bool bSwivelHeld = false, bResetView = false, bPin = false;
	float Scroll = 0.f, Rotate = 0.f, Zoom = 0.f, Shimmy = 0.f;
};

UCLASS(Transient)
class ASHFALL_API UAshfallBenchInput : public UObject
{
	GENERATED_BODY()
public:
	/** Builds the 18 Unity Bench actions (plus Pin on K, which Unity read directly) with the Unity bindings (mouse, WASD/arrows, Tab, Space/Enter, wheel, Q/E, middle/R, X,
	 *  right mouse/Shift, Z/C, H, Backspace, A/E/D, V, G/Home). */
	void Build();
	void Enable(APlayerController* PC, bool bOn);
	FAshfallBenchInputFrame Read(APlayerController* PC);

	UPROPERTY() TObjectPtr<UInputMappingContext> Context;
	UPROPERTY() TMap<FName, TObjectPtr<UInputAction>> Actions;

private:
	bool bPrimaryWas = false, bKeyWas = false;
	bool bNextWas = false, bFlipWas = false, bPutBackWas = false, bHintWas = false, bResetWas = false, bPinWas = false;
	FVector2D LastPointer = FVector2D::ZeroVector;
};
