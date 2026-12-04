#include "Assembly/AshfallBenchInput.h"

#include "EnhancedInputSubsystems.h"
#include "EnhancedPlayerInput.h"
#include "Engine/LocalPlayer.h"
#include "GameFramework/PlayerController.h"
#include "InputAction.h"
#include "InputMappingContext.h"
#include "InputModifiers.h"

namespace
{
	void Map(UInputMappingContext* C, UInputAction* A, const FKey& Key, bool bNegative = false, bool bOnY = false)
	{
		FEnhancedActionKeyMapping& M = C->MapKey(A, Key);
		if (bOnY) M.Modifiers.Add(NewObject<UInputModifierSwizzleAxis>(C));
		if (bNegative) M.Modifiers.Add(NewObject<UInputModifierNegate>(C));
	}
}

void UAshfallBenchInput::Build()
{
	if (Context) return;
	Context = NewObject<UInputMappingContext>(this, TEXT("IMC_Bench"), RF_Transient);
	auto Make = [&](const TCHAR* Name, EInputActionValueType Type)
	{
		UInputAction* A = NewObject<UInputAction>(this, FName(FString(TEXT("IA_Bench_")) + Name), RF_Transient);
		A->ValueType = Type;
		A->bConsumeInput = true;
		Actions.Add(Name, A);
		return A;
	};
	using T = EInputActionValueType;
	UInputAction* Pointer = Make(TEXT("Pointer"), T::Axis2D);   // read from the controller's mouse position
	UInputAction* Delta = Make(TEXT("Delta"), T::Axis2D);
	Map(Context, Delta, EKeys::Mouse2D);
	UInputAction* Navigate = Make(TEXT("Navigate"), T::Axis2D);
	Map(Context, Navigate, EKeys::W, false, true); Map(Context, Navigate, EKeys::S, true, true);
	Map(Context, Navigate, EKeys::Up, false, true); Map(Context, Navigate, EKeys::Down, true, true);
	Map(Context, Navigate, EKeys::Left, true); Map(Context, Navigate, EKeys::Right);
	Map(Context, Make(TEXT("Next"), T::Boolean), EKeys::Tab);
	Map(Context, Make(TEXT("Primary"), T::Boolean), EKeys::LeftMouseButton);
	UInputAction* PrimaryKey = Make(TEXT("PrimaryKey"), T::Boolean);
	Map(Context, PrimaryKey, EKeys::SpaceBar); Map(Context, PrimaryKey, EKeys::Enter);
	Map(Context, Make(TEXT("Scroll"), T::Axis1D), EKeys::MouseWheelAxis);
	UInputAction* Rotate = Make(TEXT("Rotate"), T::Axis1D);
	Map(Context, Rotate, EKeys::Q, true);  // Unity binds Q only (E is Shimmy)
	UInputAction* Flip = Make(TEXT("Flip"), T::Boolean);
	Map(Context, Flip, EKeys::MiddleMouseButton); Map(Context, Flip, EKeys::R);
	Map(Context, Make(TEXT("PutBack"), T::Boolean), EKeys::X);
	Map(Context, Make(TEXT("Look"), T::Boolean), EKeys::RightMouseButton);
	Map(Context, Make(TEXT("LookKey"), T::Boolean), EKeys::LeftShift);
	UInputAction* Zoom = Make(TEXT("Zoom"), T::Axis1D);
	Map(Context, Zoom, EKeys::C, true); Map(Context, Zoom, EKeys::Z);
	Map(Context, Make(TEXT("Hint"), T::Boolean), EKeys::H);
	Map(Context, Make(TEXT("Abandon"), T::Boolean), EKeys::BackSpace);
	UInputAction* Shimmy = Make(TEXT("Shimmy"), T::Axis1D);
	Map(Context, Shimmy, EKeys::A, true); Map(Context, Shimmy, EKeys::E); Map(Context, Shimmy, EKeys::D);
	Map(Context, Make(TEXT("Swivel"), T::Boolean), EKeys::V);
	// K pins the job's recipe (Unity reads Keyboard.kKey directly; an action here so it can be rebound)
	Map(Context, Make(TEXT("Pin"), T::Boolean), EKeys::K);
	UInputAction* Reset = Make(TEXT("ResetView"), T::Boolean);
	Map(Context, Reset, EKeys::G); Map(Context, Reset, EKeys::Home);
	(void)Pointer;
}

void UAshfallBenchInput::Enable(APlayerController* PC, bool bOn)
{
	Build();
	ULocalPlayer* LP = PC ? PC->GetLocalPlayer() : nullptr;
	UEnhancedInputLocalPlayerSubsystem* Sub = LP ? LP->GetSubsystem<UEnhancedInputLocalPlayerSubsystem>() : nullptr;
	if (!Sub) return;
	if (bOn) Sub->AddMappingContext(Context, 200); else Sub->RemoveMappingContext(Context);
	bPrimaryWas = bKeyWas = false;
}

FAshfallBenchInputFrame UAshfallBenchInput::Read(APlayerController* PC)
{
	FAshfallBenchInputFrame F;
	if (!PC) return F;
	float X = 0, Y = 0;
	if (PC->GetMousePosition(X, Y)) F.Pointer = FVector2D(X, Y);
	F.Delta = F.Pointer - LastPointer;
	LastPointer = F.Pointer;
	const UEnhancedPlayerInput* In = Cast<UEnhancedPlayerInput>(PC->PlayerInput);
	auto B = [&](const TCHAR* N) { const TObjectPtr<UInputAction>* A = Actions.Find(N); return In && A ? In->GetActionValue(*A).Get<bool>() : false; };
	auto Ax = [&](const TCHAR* N) { const TObjectPtr<UInputAction>* A = Actions.Find(N); return In && A ? In->GetActionValue(*A).Get<float>() : 0.f; };
	auto Ax2 = [&](const TCHAR* N) { const TObjectPtr<UInputAction>* A = Actions.Find(N); return In && A ? In->GetActionValue(*A).Get<FVector2D>() : FVector2D::ZeroVector; };
	auto Edge = [](bool bNow, bool& bWas) { const bool bDown = bNow && !bWas; bWas = bNow; return bDown; };
	const bool bPrimary = B(TEXT("Primary"));
	F.bPrimaryDown = bPrimary && !bPrimaryWas;
	F.bPrimaryUp = !bPrimary && bPrimaryWas;
	F.bPrimaryHeld = bPrimary;
	bPrimaryWas = bPrimary;
	F.bKeyPrimaryHeld = B(TEXT("PrimaryKey"));
	F.bKeyPrimaryDown = Edge(F.bKeyPrimaryHeld, bKeyWas);
	F.Navigate = Ax2(TEXT("Navigate"));
	F.bNext = Edge(B(TEXT("Next")), bNextWas);
	F.bFlip = Edge(B(TEXT("Flip")), bFlipWas);
	F.bPutBack = Edge(B(TEXT("PutBack")), bPutBackWas);
	F.bHint = Edge(B(TEXT("Hint")), bHintWas);
	F.bResetView = Edge(B(TEXT("ResetView")), bResetWas);
	F.bPin = Edge(B(TEXT("Pin")), bPinWas);
	F.bLookHeld = B(TEXT("Look")) || B(TEXT("LookKey"));
	F.bAbandonHeld = B(TEXT("Abandon"));
	F.bSwivelHeld = B(TEXT("Swivel"));
	F.Scroll = Ax(TEXT("Scroll"));
	F.Rotate = Ax(TEXT("Rotate"));
	F.Zoom = Ax(TEXT("Zoom"));
	F.Shimmy = Ax(TEXT("Shimmy"));
	return F;
}
