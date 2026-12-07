#include "Player/AshfallPlayerController.h"

#include "Ashfall.h"
#include "EnhancedInputComponent.h"
#include "EnhancedInputSubsystems.h"
#include "Engine/LocalPlayer.h"
#include "Game/AshfallSessionSubsystem.h"
#include "HAL/PlatformApplicationMisc.h"
#include "InputAction.h"
#include "InputActionValue.h"
#include "InputMappingContext.h"
#include "InputModifiers.h"
#include "Player/AshfallCharacter.h"

namespace
{
	UInputAction* MakeAction(UObject* Outer, const TCHAR* Name, EInputActionValueType Type, bool bConsume = true)
	{
		UInputAction* Action = NewObject<UInputAction>(Outer, FName(Name), RF_Transient);
		Action->ValueType = Type;
		Action->bConsumeInput = bConsume;
		return Action;
	}

	/** Maps a key onto one direction of a 2D action (Unity "2DVector" composite parts). */
	void MapDirection(UInputMappingContext* Context, UInputAction* Action, const FKey& Key, bool bOnY, bool bNegative)
	{
		FEnhancedActionKeyMapping& Mapping = Context->MapKey(Action, Key);
		if (bOnY)
		{
			// Default swizzle order YXZ puts the 1D key value on Y.
			Mapping.Modifiers.Add(NewObject<UInputModifierSwizzleAxis>(Context));
		}
		if (bNegative)
		{
			Mapping.Modifiers.Add(NewObject<UInputModifierNegate>(Context));
		}
	}

	void AddRadialDeadZone(UInputMappingContext* Context, FEnhancedActionKeyMapping& Mapping, float Lower = 0.15f)
	{
		UInputModifierDeadZone* DeadZone = NewObject<UInputModifierDeadZone>(Context);
		DeadZone->LowerThreshold = Lower;
		DeadZone->UpperThreshold = 1.0f;
		DeadZone->Type = EDeadZoneType::Radial;
		Mapping.Modifiers.Add(DeadZone);
	}
}

AAshfallPlayerController::AAshfallPlayerController()
{
	bShowMouseCursor = false;
}

AAshfallCharacter* AAshfallPlayerController::GetAshfallCharacter() const
{
	return Cast<AAshfallCharacter>(GetPawn());
}

void AAshfallPlayerController::CreateInputObjects()
{
	if (GameplayContext)
	{
		return;
	}

	// Unity map "Gameplay" (slice subset).
	MoveAction = MakeAction(this, TEXT("IA_Move"), EInputActionValueType::Axis2D);
	LookAction = MakeAction(this, TEXT("IA_Look"), EInputActionValueType::Axis2D);
	LookGamepadAction = MakeAction(this, TEXT("IA_LookGamepad"), EInputActionValueType::Axis2D);
	RunAction = MakeAction(this, TEXT("IA_Run"), EInputActionValueType::Boolean);
	SprintToggleAction = MakeAction(this, TEXT("IA_SprintToggle"), EInputActionValueType::Boolean);
	JumpAction = MakeAction(this, TEXT("IA_Jump"), EInputActionValueType::Boolean);
	InteractAction = MakeAction(this, TEXT("IA_Interact"), EInputActionValueType::Boolean);
	ZoomAction = MakeAction(this, TEXT("IA_Zoom"), EInputActionValueType::Axis1D);
	CameraZoomCycleAction = MakeAction(this, TEXT("IA_CameraZoomCycle"), EInputActionValueType::Boolean);
	QuickHealAction = MakeAction(this, TEXT("IA_QuickHeal"), EInputActionValueType::Boolean);
	FreeCursorAction = MakeAction(this, TEXT("IA_FreeCursor"), EInputActionValueType::Boolean);

	GameplayContext = NewObject<UInputMappingContext>(this, TEXT("IMC_Gameplay"), RF_Transient);
	// Move: WASD, arrow keys, and DualSense Left Stick.
	MapDirection(GameplayContext, MoveAction, EKeys::W, true, false);
	MapDirection(GameplayContext, MoveAction, EKeys::S, true, true);
	MapDirection(GameplayContext, MoveAction, EKeys::A, false, true);
	MapDirection(GameplayContext, MoveAction, EKeys::D, false, false);
	MapDirection(GameplayContext, MoveAction, EKeys::Up, true, false);
	MapDirection(GameplayContext, MoveAction, EKeys::Down, true, true);
	MapDirection(GameplayContext, MoveAction, EKeys::Left, false, true);
	MapDirection(GameplayContext, MoveAction, EKeys::Right, false, false);
	AddRadialDeadZone(GameplayContext, GameplayContext->MapKey(MoveAction, EKeys::Gamepad_Left2D), 0.18f);
	GameplayContext->MapKey(LookAction, EKeys::Mouse2D);
	AddRadialDeadZone(GameplayContext, GameplayContext->MapKey(LookGamepadAction, EKeys::Gamepad_Right2D));
	GameplayContext->MapKey(RunAction, EKeys::LeftShift);
	GameplayContext->MapKey(SprintToggleAction, EKeys::Gamepad_LeftThumbstick);
	GameplayContext->MapKey(JumpAction, EKeys::SpaceBar);
	GameplayContext->MapKey(JumpAction, EKeys::Gamepad_FaceButton_Bottom);
	GameplayContext->MapKey(InteractAction, EKeys::E);
	GameplayContext->MapKey(InteractAction, EKeys::Gamepad_FaceButton_Left);
	GameplayContext->MapKey(ZoomAction, EKeys::MouseWheelAxis);
	GameplayContext->MapKey(CameraZoomCycleAction, EKeys::Gamepad_RightThumbstick);
	GameplayContext->MapKey(QuickHealAction, EKeys::Gamepad_DPad_Down);
	GameplayContext->MapKey(FreeCursorAction, EKeys::LeftAlt);

	// Unity map "UI" (always on) plus the dialogue choice keys 1-6 (Unity CompanionChoice1-6 / Slot1-6 keys).
	CancelAction = MakeAction(this, TEXT("IA_Cancel"), EInputActionValueType::Boolean, false);
	// Escape must still reach OnCancelPressed while SetGamePaused holds the pause screen.
	CancelAction->bTriggerWhenPaused = true;
	DevMenuAction = MakeAction(this, TEXT("IA_DevMenu"), EInputActionValueType::Boolean, false);
	DevMenuAction->bTriggerWhenPaused = true;
	UiContext = NewObject<UInputMappingContext>(this, TEXT("IMC_UI"), RF_Transient);
	UiContext->MapKey(CancelAction, EKeys::Escape);
	UiContext->MapKey(CancelAction, EKeys::Gamepad_Special_Right);
	UiContext->MapKey(DevMenuAction, EKeys::F9);
	const FKey NumberKeys[] = { EKeys::One, EKeys::Two, EKeys::Three, EKeys::Four, EKeys::Five, EKeys::Six };
	for (int32 Index = 0; Index < static_cast<int32>(UE_ARRAY_COUNT(NumberKeys)); ++Index)
	{
		UInputAction* Choice = MakeAction(this, *FString::Printf(TEXT("IA_Choice%d"), Index + 1), EInputActionValueType::Boolean, false);
		UiContext->MapKey(Choice, NumberKeys[Index]);
		ChoiceActions.Add(Choice);
	}
}

void AAshfallPlayerController::SetupInputComponent()
{
	Super::SetupInputComponent();
	CreateInputObjects();

	UEnhancedInputComponent* Input = Cast<UEnhancedInputComponent>(InputComponent);
	if (!Input)
	{
		UE_LOG(LogAshfall, Error, TEXT("%s: no UEnhancedInputComponent (check DefaultInputComponentClass in DefaultInput.ini)."), *GetName());
		return;
	}

	Input->BindAction(MoveAction, ETriggerEvent::Triggered, this, &AAshfallPlayerController::OnMove);
	Input->BindAction(MoveAction, ETriggerEvent::Completed, this, &AAshfallPlayerController::OnMoveCompleted);
	Input->BindAction(MoveAction, ETriggerEvent::Canceled, this, &AAshfallPlayerController::OnMoveCompleted);
	Input->BindAction(LookAction, ETriggerEvent::Triggered, this, &AAshfallPlayerController::OnLook);
	Input->BindAction(LookGamepadAction, ETriggerEvent::Triggered, this, &AAshfallPlayerController::OnLookGamepad);
	Input->BindAction(RunAction, ETriggerEvent::Started, this, &AAshfallPlayerController::OnRunStarted);
	Input->BindAction(RunAction, ETriggerEvent::Completed, this, &AAshfallPlayerController::OnRunCompleted);
	Input->BindAction(SprintToggleAction, ETriggerEvent::Started, this, &AAshfallPlayerController::OnSprintToggle);
	Input->BindAction(JumpAction, ETriggerEvent::Started, this, &AAshfallPlayerController::OnJump);
	Input->BindAction(InteractAction, ETriggerEvent::Started, this, &AAshfallPlayerController::OnInteract);
	Input->BindAction(ZoomAction, ETriggerEvent::Triggered, this, &AAshfallPlayerController::OnZoom);
	Input->BindAction(CameraZoomCycleAction, ETriggerEvent::Started, this, &AAshfallPlayerController::OnCameraZoomCycle);
	Input->BindAction(QuickHealAction, ETriggerEvent::Started, this, &AAshfallPlayerController::OnQuickHeal);
	Input->BindAction(FreeCursorAction, ETriggerEvent::Started, this, &AAshfallPlayerController::OnFreeCursorStarted);
	Input->BindAction(FreeCursorAction, ETriggerEvent::Completed, this, &AAshfallPlayerController::OnFreeCursorCompleted);
	Input->BindAction(CancelAction, ETriggerEvent::Started, this, &AAshfallPlayerController::OnCancel);
	Input->BindAction(DevMenuAction, ETriggerEvent::Started, this, &AAshfallPlayerController::OnDeveloperToggle);
	for (int32 Index = 0; Index < ChoiceActions.Num(); ++Index)
	{
		const int32 Number = Index + 1;
		Input->BindAction(ChoiceActions[Index].Get(), ETriggerEvent::Started, this, &AAshfallPlayerController::OnNumber, Number);
	}

	if (UEnhancedInputLocalPlayerSubsystem* Subsystem = ULocalPlayer::GetSubsystem<UEnhancedInputLocalPlayerSubsystem>(GetLocalPlayer()))
	{
		Subsystem->AddMappingContext(UiContext, 1);
		Subsystem->AddMappingContext(GameplayContext, 0);
		bGameplayContextAdded = true;
	}
	ApplyInputState(true);
}

void AAshfallPlayerController::OnPossess(APawn* InPawn)
{
	Super::OnPossess(InPawn);
	if (AAshfallCharacter* Character = GetAshfallCharacter())
	{
		Character->SetInputBlocked(bModalApplied);
	}
}

void AAshfallPlayerController::SetModalOpen(bool bOpen)
{
	bModalRequested = bOpen;
	ApplyInputState(false);
}

void AAshfallPlayerController::PlayerTick(float DeltaTime)
{
	if (LookSettleFrames > 0)
	{
		--LookSettleFrames;
	}
	ApplyInputState(false);
	Super::PlayerTick(DeltaTime);
	if (AAshfallCharacter* Character = GetAshfallCharacter())
	{
		if (bGamepadSprintToggled)
		{
			if (bModalApplied || Character->GetMoveInput().SizeSquared() < 0.01f)
			{
				SprintIdleSeconds += DeltaTime;
				if (bModalApplied || SprintIdleSeconds > 0.25f)
				{
					bGamepadSprintToggled = false;
					SprintIdleSeconds = 0.f;
					Character->SetRunHeld(bRunKeyHeld);
				}
			}
			else
			{
				SprintIdleSeconds = 0.f;
			}
		}
		Character->ApplyMovementInput(DeltaTime);
	}
	else if (bGamepadSprintToggled)
	{
		bGamepadSprintToggled = false;
		SprintIdleSeconds = 0.f;
	}
}

void AAshfallPlayerController::ApplyInputState(bool bForce)
{
	bool bSessionModal = false;
	if (const UAshfallSessionSubsystem* Session = UAshfallSessionSubsystem::Get(this))
	{
		bSessionModal = Session->IsModalOpen();
	}
	const bool bModal = bModalRequested || bSessionModal;

	if (bModal != bModalApplied || bForce || !bStateInitialised)
	{
		bModalApplied = bModal;
		if (UEnhancedInputLocalPlayerSubsystem* Subsystem = ULocalPlayer::GetSubsystem<UEnhancedInputLocalPlayerSubsystem>(GetLocalPlayer()))
		{
			if (bModal && bGameplayContextAdded)
			{
				Subsystem->RemoveMappingContext(GameplayContext);
				bGameplayContextAdded = false;
			}
			else if (!bModal && !bGameplayContextAdded && GameplayContext)
			{
				Subsystem->AddMappingContext(GameplayContext, 0);
				bGameplayContextAdded = true;
			}
		}
		if (bModal)
		{
			bFreeCursorHeld = false;
			bRunKeyHeld = false;
			bGamepadSprintToggled = false;
			SprintIdleSeconds = 0.f;
		}
		if (AAshfallCharacter* Character = GetAshfallCharacter())
		{
			Character->SetInputBlocked(bModal);
		}
	}

	// Unity GameInput.Update: locked while gameplay input is on, Free Cursor is not held and the window has focus.
	const bool bFocused = FPlatformApplicationMisc::IsThisApplicationForeground();
	const bool bWantLocked = !bModalApplied && !bFreeCursorHeld && bFocused;
	if (bWantLocked != bCursorLocked || bForce || !bStateInitialised)
	{
		SetCursorLocked(bWantLocked);
	}
	bStateInitialised = true;
}

void AAshfallPlayerController::SetCursorLocked(bool bLocked)
{
	if (bLocked && !bCursorLocked)
	{
		LookSettleFrames = 2;
	}
	bCursorLocked = bLocked;
	if (!IsLocalPlayerController())
	{
		return;
	}
	if (bLocked)
	{
		FInputModeGameOnly Mode;
		Mode.SetConsumeCaptureMouseDown(false);
		SetInputMode(Mode);
		SetShowMouseCursor(false);
	}
	else
	{
		FInputModeGameAndUI Mode;
		Mode.SetLockMouseToViewportBehavior(EMouseLockMode::DoNotLock);
		Mode.SetHideCursorDuringCapture(false);
		SetInputMode(Mode);
		SetShowMouseCursor(true);
	}
}

void AAshfallPlayerController::OnMove(const FInputActionValue& Value)
{
	if (AAshfallCharacter* Character = GetAshfallCharacter())
	{
		Character->SetMoveInput(Value.Get<FVector2D>());
	}
}

void AAshfallPlayerController::OnMoveCompleted(const FInputActionValue& Value)
{
	if (AAshfallCharacter* Character = GetAshfallCharacter())
	{
		Character->SetMoveInput(FVector2D::ZeroVector);
	}
}

void AAshfallPlayerController::OnLook(const FInputActionValue& Value)
{
	if (!bCursorLocked || LookSettleFrames > 0)
	{
		return;
	}
	if (AAshfallCharacter* Character = GetAshfallCharacter())
	{
		Character->AddLookInput(Value.Get<FVector2D>());
	}
}

void AAshfallPlayerController::OnLookGamepad(const FInputActionValue& Value)
{
	if (bModalApplied || IsInputKeyDown(EKeys::Gamepad_DPad_Up))
	{
		return;
	}
	if (AAshfallCharacter* Character = GetAshfallCharacter())
	{
		const float Dt = GetWorld() ? GetWorld()->GetDeltaSeconds() : (1.f / 60.f);
		Character->AddGamepadLookInput(Value.Get<FVector2D>(), Dt);
	}
}

void AAshfallPlayerController::OnRunStarted(const FInputActionValue& Value)
{
	bRunKeyHeld = true;
	if (AAshfallCharacter* Character = GetAshfallCharacter())
	{
		Character->SetRunHeld(true);
	}
}

void AAshfallPlayerController::OnRunCompleted(const FInputActionValue& Value)
{
	bRunKeyHeld = false;
	if (AAshfallCharacter* Character = GetAshfallCharacter())
	{
		Character->SetRunHeld(bGamepadSprintToggled);
	}
}

void AAshfallPlayerController::OnSprintToggle(const FInputActionValue& Value)
{
	bGamepadSprintToggled = !bGamepadSprintToggled;
	SprintIdleSeconds = 0.f;
	if (AAshfallCharacter* Character = GetAshfallCharacter())
	{
		Character->SetRunHeld(bRunKeyHeld || bGamepadSprintToggled);
	}
}

void AAshfallPlayerController::OnJump(const FInputActionValue& Value)
{
	if (AAshfallCharacter* Character = GetAshfallCharacter())
	{
		Character->RequestJump();
	}
}

void AAshfallPlayerController::OnInteract(const FInputActionValue& Value)
{
	if (AAshfallCharacter* Character = GetAshfallCharacter())
	{
		Character->TryInteract();
	}
}

void AAshfallPlayerController::OnZoom(const FInputActionValue& Value)
{
	// Unity GameInput.Zoom: with a free cursor the wheel belongs to the HUD.
	if (!bCursorLocked)
	{
		return;
	}
	if (AAshfallCharacter* Character = GetAshfallCharacter())
	{
		Character->AddZoomInput(Value.Get<float>());
	}
}

void AAshfallPlayerController::OnCameraZoomCycle(const FInputActionValue& Value)
{
	if (AAshfallCharacter* Character = GetAshfallCharacter())
	{
		Character->ToggleFirstPerson();
	}
}

void AAshfallPlayerController::OnQuickHeal(const FInputActionValue& Value)
{
	OnNumberKeyPressed.Broadcast(3);
}

void AAshfallPlayerController::OnFreeCursorStarted(const FInputActionValue& Value)
{
	bFreeCursorHeld = true;
	ApplyInputState(false);
}

void AAshfallPlayerController::OnFreeCursorCompleted(const FInputActionValue& Value)
{
	bFreeCursorHeld = false;
	ApplyInputState(false);
}

void AAshfallPlayerController::OnCancel(const FInputActionValue& Value)
{
	OnCancelPressed.Broadcast();
}

void AAshfallPlayerController::OnDeveloperToggle(const FInputActionValue& Value)
{
	OnDeveloperTogglePressed.Broadcast();
}

void AAshfallPlayerController::OnNumber(const FInputActionValue& Value, int32 Number)
{
	OnNumberKeyPressed.Broadcast(Number);
}
