#include "Photo/AshfallPhotoCamera.h"

#include "Camera/CameraComponent.h"
#include "Camera/PlayerCameraManager.h"
#include "Components/PostProcessComponent.h"
#include "Core/AshfallCommandLine.h"
#include "Core/AshfallUnitySpace.h"
#include "Engine/Engine.h"
#include "Engine/GameViewportClient.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Framework/Application/IInputProcessor.h"
#include "Framework/Application/SlateApplication.h"
#include "GameFramework/PlayerController.h"
#include "HAL/FileManager.h"
#include "HighResScreenshot.h"
#include "Interact/AshfallInteractRules.h"
#include "Kismet/GameplayStatics.h"
#include "Misc/Paths.h"
#include "Player/AshfallCharacter.h"
#include "UI/Stations/AshfallOverlayWidgets.h"
#include "UnrealClient.h"
#include "World/AshfallDayCycle.h"
#include "World/AshfallTimeSubsystem.h"

DEFINE_LOG_CATEGORY_STATIC(LogAshfallPhoto, Log, All);

/** Reads the flight keys, the mouse and the wheel while photo mode is up (Unity's Photo action map). */
class FAshfallPhotoInput : public IInputProcessor
{
public:
	TSet<FKey> Down;
	FVector2D Look = FVector2D::ZeroVector;
	float Wheel = 0.f;
	bool bReset = false, bCapture = false, bToggleOrbit = false;
	bool Held(const FKey& K) const { return Down.Contains(K); }

	virtual void Tick(const float DeltaTime, FSlateApplication& SlateApp, TSharedRef<ICursor> Cursor) override {}
	virtual bool HandleKeyDownEvent(FSlateApplication& SlateApp, const FKeyEvent& E) override
	{
		const FKey K = E.GetKey();
		Down.Add(K);
		if ((K == EKeys::R || K == EKeys::Gamepad_RightThumbstick) && !E.IsRepeat()) bReset = true;
		if ((K == EKeys::O || K == EKeys::Gamepad_FaceButton_Left) && !E.IsRepeat()) bToggleOrbit = true;
		if (K == EKeys::Gamepad_FaceButton_Bottom && !E.IsRepeat()) { bCapture = true; return true; }
		// Space rises (Unity Photo/Rise); the panel's Submit is Enter only, so the panel must not see it.
		return K == EKeys::SpaceBar;
	}
	virtual bool HandleKeyUpEvent(FSlateApplication& SlateApp, const FKeyEvent& E) override
	{
		Down.Remove(E.GetKey());
		return E.GetKey() == EKeys::SpaceBar;
	}
	virtual bool HandleMouseMoveEvent(FSlateApplication& SlateApp, const FPointerEvent& E) override
	{
		if (!Held(EKeys::LeftAlt)) Look += FVector2D(E.GetCursorDelta());
		return false;
	}
	virtual bool HandleMouseButtonDownEvent(FSlateApplication& SlateApp, const FPointerEvent& E) override
	{
		// The capture click only counts while the cursor is locked; with Left Alt held the mouse works the panel.
		if (E.GetEffectingButton() == EKeys::LeftMouseButton && !Held(EKeys::LeftAlt))
		{
			bCapture = true;
			return true;
		}
		return false;
	}
	virtual bool HandleMouseWheelOrGestureEvent(FSlateApplication& SlateApp, const FPointerEvent& E, const FPointerEvent* Gesture) override
	{
		Wheel += E.GetWheelDelta();
		return false;
	}
	virtual const TCHAR* GetDebugName() const override { return TEXT("AshfallPhotoInput"); }
};

namespace
{
	float ViewAspect(const UWorld* World)
	{
		if (World && World->GetGameViewport())
		{
			FVector2D Size;
			World->GetGameViewport()->GetViewportSize(Size);
			if (Size.X > 1 && Size.Y > 1) return float(Size.X / Size.Y);
		}
		return 16.f / 9.f;
	}
}

AAshfallPhotoCamera::AAshfallPhotoCamera()
{
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	Lens = CreateDefaultSubobject<UCameraComponent>(TEXT("Lens"));
	Lens->SetupAttachment(RootComponent);
	Lens->bConstrainAspectRatio = false;
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.TickGroup = TG_PostUpdateWork;
	SetTickableWhenPaused(true);
	Tags.Add(TEXT("interact.photoCamera"));
}

FVector AAshfallPhotoCamera::PositionUnity() const
{
	return FAshfallUnitySpace::PositionToUnity(GetActorLocation());
}

float AAshfallPhotoCamera::YawUnity() const
{
	return FAshfallUnitySpace::YawToUnity(Yaw);
}

void AAshfallPhotoCamera::Begin(UAshfallPhotoWidget* InWidget)
{
	if (bActive) return;
	APlayerController* PC = UGameplayStatics::GetPlayerController(this, 0);
	if (!PC || !PC->PlayerCameraManager) return;
	Widget = InWidget;
	bActive = true;
	ViewBefore = PC->GetViewTarget();
	StartLocation = PC->PlayerCameraManager->GetCameraLocation();
	StartRotation = PC->PlayerCameraManager->GetCameraRotation();
	StartFovVertical = FAshfallUnitySpace::HorizontalToVerticalFov(PC->PlayerCameraManager->GetFOVAngle(), ViewAspect(GetWorld()));
	StartPositionUnity = FAshfallUnitySpace::PositionToUnity(StartLocation);
	Yaw = StartRotation.Yaw;
	Pitch = FMath::Clamp(float(FRotator::NormalizeAxis(StartRotation.Pitch)), -89.f, 89.f);
	SetActorLocationAndRotation(StartLocation, FRotator(Pitch, Yaw, 0.f));

	AAshfallCharacter* Player = Cast<AAshfallCharacter>(PC->GetPawn());
	// Native QA fix (Unity, 19 Nov 2026): opened from first person the free camera starts inside the colonist's head, so
	// the colonist starts hidden there; the Colonist row still shows it once the camera has moved away.
	const bool bStartedInside = Player && (Player->IsFirstPerson() || Player->IsBodyHidden());
	ColonistHidden.Reset();
	if (Player)
	{
		TArray<UPrimitiveComponent*> Prims;
		Player->GetComponents(Prims, true);
		for (UPrimitiveComponent* P : Prims) ColonistHidden.Add({ P, P->bHiddenInGame != 0 });
	}
	if (UAshfallPhotoWidget* W = Widget.Get())
	{
		AshfallStations::FAshfallPhotoControls& C = W->Controls;
		C.FieldOfView = FMath::Clamp(StartFovVertical, AshfallStations::FAshfallPhotoControls::MinFieldOfView, AshfallStations::FAshfallPhotoControls::MaxFieldOfView);
		C.Roll = 0.f;
		C.Aperture = DefaultAperture;
		C.bDepthOfField = false;
		C.bHudVisible = false;
		C.bPlayerVisible = !bStartedInside;
		// DefaultFocus: third person, the colonist is the subject; first person, whatever the view centre rests on.
		float Focus = 10.f;
		if (Player && !Player->IsFirstPerson())
		{
			Focus = float(FVector::Dist(StartLocation, Player->GetFeetLocation() + FVector(0, 0, 150))) / 100.f;
		}
		else if (GetWorld())
		{
			FHitResult Hit;
			FCollisionQueryParams Q(SCENE_QUERY_STAT(AshfallPhotoFocus), false, Player);
			if (GetWorld()->LineTraceSingleByChannel(Hit, StartLocation, StartLocation + StartRotation.Vector() * 8000.0, ECC_Camera, Q)) Focus = Hit.Distance / 100.f;
		}
		C.FocusDistance = FMath::Clamp(Focus, AshfallStations::FAshfallPhotoControls::MinFocus, AshfallStations::FAshfallPhotoControls::MaxFocus);
	}
	if (const UAshfallTimeSubsystem* Clock = GetWorld()->GetSubsystem<UAshfallTimeSubsystem>()) HourBefore = AppliedHour = Clock->GetHour();
	bColonistShown = true;
	ApplyColonist(Widget.IsValid() ? Widget->Controls.bPlayerVisible : true);
	ApplyLens();
	PC->SetViewTarget(this);

	// The page set the cursor free (GameAndUI); the look needs it locked: the viewport captures the mouse and reports
	// raw movement while the panel keeps the keyboard (its keys stay with it).
	FInputModeGameOnly Mode;
	Mode.SetConsumeCaptureMouseDown(false);
	PC->SetInputMode(Mode);
	PC->SetShowMouseCursor(false);
	if (UAshfallPhotoWidget* W = Widget.Get()) W->SetUserFocus(PC);

	Input = MakeShared<FAshfallPhotoInput>();
	bCursorReleased = false;
	bOrbitMode = false;
	OrbitDistance = 320.f;
	if (FSlateApplication::IsInitialized()) FSlateApplication::Get().RegisterInputPreProcessor(Input);
	UE_LOG(LogAshfallPhoto, Log, TEXT("Photo camera on at %s (fov %.1f vertical)."), *StartPositionUnity.ToString(), StartFovVertical);
}

void AAshfallPhotoCamera::End()
{
	if (!bActive) return;
	bActive = false;
	bCursorReleased = false;
	bOrbitMode = false;
	if (Input.IsValid() && FSlateApplication::IsInitialized()) FSlateApplication::Get().UnregisterInputPreProcessor(Input);
	Input.Reset();
	APlayerController* PC = UGameplayStatics::GetPlayerController(this, 0);
	if (PC)
	{
		AActor* Back = ViewBefore.IsValid() ? ViewBefore.Get() : PC->GetPawn();
		if (Back) PC->SetViewTarget(Back);
	}
	for (const TPair<TWeakObjectPtr<UPrimitiveComponent>, bool>& P : ColonistHidden)
	{
		if (P.Key.IsValid()) P.Key->SetHiddenInGame(P.Value);
	}
	ColonistHidden.Reset();
	// Unity's ledger puts the hour back as it was when photo mode opened.
	if (UAshfallTimeSubsystem* Clock = GetWorld() ? GetWorld()->GetSubsystem<UAshfallTimeSubsystem>() : nullptr)
	{
		if (HourBefore >= 0.f && !FMath::IsNearlyEqual(Clock->GetHour(), HourBefore, 0.001f))
		{
			Clock->SetHour(HourBefore);
			for (TActorIterator<AAshfallDayCycle> It(GetWorld()); It; ++It) It->ApplyNow();
		}
	}
	CaptureStage = 0;
	GetHighResScreenshotConfig().SetFilename(FString());
	Widget.Reset();
	UE_LOG(LogAshfallPhoto, Log, TEXT("Photo camera off."));
}

void AAshfallPhotoCamera::EndPlay(const EEndPlayReason::Type Reason)
{
	End();
	Super::EndPlay(Reason);
}

void AAshfallPhotoCamera::ResetView()
{
	SetActorLocation(StartLocation);
	Yaw = StartRotation.Yaw;
	Pitch = FMath::Clamp(float(FRotator::NormalizeAxis(StartRotation.Pitch)), -89.f, 89.f);
	if (UAshfallPhotoWidget* W = Widget.Get())
	{
		W->Controls.Roll = 0.f;
		W->Controls.FieldOfView = FMath::Clamp(StartFovVertical, AshfallStations::FAshfallPhotoControls::MinFieldOfView, AshfallStations::FAshfallPhotoControls::MaxFieldOfView);
	}
}

void AAshfallPhotoCamera::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	if (!bActive) return;
	const float Dt = FMath::Min(float(FApp::GetDeltaTime()), .1f);
	if (Input.IsValid())
	{
		if (APlayerController* PC = UGameplayStatics::GetPlayerController(this, 0))
		{
			const bool bWantFree = Input->Held(EKeys::LeftAlt);
			if (bWantFree != bCursorReleased)
			{
				bCursorReleased = bWantFree;
				PC->SetShowMouseCursor(bWantFree);
				if (bWantFree)
				{
					FInputModeGameAndUI FreeMode;
					FreeMode.SetHideCursorDuringCapture(false);
					PC->SetInputMode(FreeMode);
				}
				else
				{
					FInputModeGameOnly LockMode;
					LockMode.SetConsumeCaptureMouseDown(false);
					PC->SetInputMode(LockMode);
					if (UAshfallPhotoWidget* W = Widget.Get()) W->SetUserFocus(PC);
				}
			}
		}
		if (Input->bToggleOrbit)
		{
			Input->bToggleOrbit = false;
			bOrbitMode = !bOrbitMode;
			const APlayerController* PC = UGameplayStatics::GetPlayerController(this, 0);
			const AAshfallCharacter* Player = PC ? Cast<AAshfallCharacter>(PC->GetPawn()) : nullptr;
			const FVector Anchor = Player ? Player->GetFeetLocation() + FVector(0, 0, 150) : StartLocation;
			OrbitDistance = FMath::Clamp(float(FVector::Dist(GetActorLocation(), Anchor)), 120.f, MaxDistance * 100.f);
			if (UAshfallPhotoWidget* W = Widget.Get())
			{
				W->Status = bOrbitMode
					? TEXT("Orbit mode (O for free-fly). Hold Left Alt for cursor.")
					: TEXT("Free-fly mode (O for orbit). Hold Left Alt for cursor.");
			}
		}
		if (Input->bReset) { Input->bReset = false; ResetView(); }
		if (FMath::Abs(Input->Wheel) > .01f && Widget.IsValid())
		{
			AshfallStations::FAshfallPhotoControls& C = Widget->Controls;
			C.FieldOfView = FMath::Clamp(C.FieldOfView - FMath::Sign(Input->Wheel) * ZoomStep, AshfallStations::FAshfallPhotoControls::MinFieldOfView, AshfallStations::FAshfallPhotoControls::MaxFieldOfView);
		}
		Input->Wheel = 0.f;
		if (Input->bCapture)
		{
			Input->bCapture = false;
			if (Widget.IsValid()) Widget->Activate(AshfallStations::EPhotoRow::Capture);
		}
	}
	if (CaptureStage == 0) Fly(Dt);
	ApplyLens();
	TickCapture();
}

void AAshfallPhotoCamera::Fly(float Dt)
{
	APlayerController* PC = UGameplayStatics::GetPlayerController(this, 0);
	AAshfallCharacter* Player = PC ? Cast<AAshfallCharacter>(PC->GetPawn()) : nullptr;
	FVector2D Move = FVector2D::ZeroVector;
	float Vertical = 0.f;
	bool bFast = false, bSlow = false;
	if (Input.IsValid())
	{
		const float Scale = Player ? Player->LookSensitivity * Player->SensitivityScale : .13f;
		const bool bInvert = Player && Player->bInvertY;
		Yaw += float(Input->Look.X) * Scale;
		Pitch = FMath::Clamp(Pitch - float(Input->Look.Y) * Scale * (bInvert ? -1.f : 1.f), -89.f, 89.f);
		Input->Look = FVector2D::ZeroVector;
		Move.X = (Input->Held(EKeys::D) ? 1.f : 0.f) - (Input->Held(EKeys::A) ? 1.f : 0.f);
		Move.Y = (Input->Held(EKeys::W) ? 1.f : 0.f) - (Input->Held(EKeys::S) ? 1.f : 0.f);
		Vertical = (Input->Held(EKeys::SpaceBar) || Input->Held(EKeys::E) ? 1.f : 0.f) - (Input->Held(EKeys::C) || Input->Held(EKeys::Q) ? 1.f : 0.f);
		bFast = Input->Held(EKeys::LeftShift);
		bSlow = Input->Held(EKeys::LeftControl);
	}
	if (PC)
	{
		auto Stick2D = [PC](const FKey& XKey, const FKey& YKey)
		{
			const FVector2D S(PC->GetInputAnalogKeyState(XKey), PC->GetInputAnalogKeyState(YKey));
			const float Mag = static_cast<float>(S.Size());
			return Mag > 0.15f ? S / FMath::Max(1.f, Mag) : FVector2D::ZeroVector;
		};
		const FVector2D L = Stick2D(EKeys::Gamepad_LeftX, EKeys::Gamepad_LeftY);
		if (!L.IsZero()) Move = (Move + L).GetClampedToMaxSize(1.0);
		const FVector2D R = Stick2D(EKeys::Gamepad_RightX, EKeys::Gamepad_RightY);
		if (!R.IsZero())
		{
			const float SensScale = Player ? Player->SensitivityScale : 1.f;
			const bool bInvert = Player && Player->bInvertY;
			Yaw += float(R.X) * 140.f * SensScale * Dt;
			Pitch = FMath::Clamp(Pitch + float(R.Y) * 100.f * SensScale * (bInvert ? -1.f : 1.f) * Dt, -89.f, 89.f);
		}
		const float TrigVert = PC->GetInputAnalogKeyState(EKeys::Gamepad_RightTriggerAxis) - PC->GetInputAnalogKeyState(EKeys::Gamepad_LeftTriggerAxis);
		if (FMath::Abs(TrigVert) > 0.05f) Vertical = FMath::Clamp(Vertical + TrigVert, -1.f, 1.f);
		if (PC->IsInputKeyDown(EKeys::Gamepad_LeftThumbstick)) bFast = true;
		if (Widget.IsValid())
		{
			const float ZoomDir = (PC->IsInputKeyDown(EKeys::Gamepad_LeftShoulder) ? 1.f : 0.f) - (PC->IsInputKeyDown(EKeys::Gamepad_RightShoulder) ? 1.f : 0.f);
			if (ZoomDir != 0.f)
			{
				AshfallStations::FAshfallPhotoControls& C = Widget->Controls;
				C.FieldOfView = FMath::Clamp(C.FieldOfView + ZoomDir * 40.f * Dt, AshfallStations::FAshfallPhotoControls::MinFieldOfView, AshfallStations::FAshfallPhotoControls::MaxFieldOfView);
			}
		}
	}
	if (QaSeconds > 0.f)
	{
		Move = QaMoveValue;
		Vertical = QaVertical;
		QaSeconds -= Dt;
	}
	const bool bDevFly = Player && Player->IsGhostMode();
	const float BaseSpeed = bDevFly ? (Player->GetFlySpeedCms() / 100.f) : MoveSpeed;
	const float Speed = AshfallPhotoFlight::Speed(BaseSpeed, bFast, bSlow, FastMultiplier, SlowMultiplier);
	FVector Position = GetActorLocation();
	if (bOrbitMode)
	{
		const FVector Anchor = Player ? Player->GetFeetLocation() + FVector(0, 0, 150) : StartLocation;
		const float MaxOrbitDist = bDevFly ? 50000.f : MaxDistance * 100.f;
		OrbitDistance = FMath::Clamp(OrbitDistance - float(Move.Y) * Speed * 100.f * Dt, 120.f, MaxOrbitDist);
		Yaw += float(Move.X) * 65.f * Dt;
		Pitch = FMath::Clamp(Pitch - Vertical * 45.f * Dt, -85.f, 85.f);
		const FVector Desired = Anchor - FRotator(Pitch, Yaw, 0.f).Vector() * OrbitDistance;
		Position = bDevFly ? Desired : Sweep(Anchor, Desired);
	}
	else
	{
		const FRotationMatrix ViewBasis(FRotator(Pitch, Yaw, 0.f));
		FVector Dir = ViewBasis.GetUnitAxis(EAxis::Y) * Move.X + ViewBasis.GetUnitAxis(EAxis::X) * Move.Y + FVector::UpVector * Vertical;
		if (Dir.SizeSquared() > 1.0)
		{
			Dir = Dir.GetSafeNormal();
		}
		const FVector Step = Dir * (Speed * 100.f * FMath::Max(0.f, Dt));
		if (Step.SizeSquared() > 1e-6)
		{
			if (bDevFly)
			{
				Position += Step;
			}
			else
			{
				const FVector Anchor = Player ? Player->GetFeetLocation() + FVector(0, 0, 150) : StartLocation;
				Position = Sweep(Position, AshfallPhotoFlight::ClampToAnchor(Anchor, Position + Step, MaxDistance * 100.f));
			}
		}
	}
	const float Roll = Widget.IsValid() ? Widget->Controls.Roll : 0.f;
	SetActorLocationAndRotation(Position, FRotator(Pitch, Yaw, Roll));
}

FVector AAshfallPhotoCamera::Sweep(const FVector& FromIn, const FVector& ToIn) const
{
	// Moves as far as the world allows, then slides once along what it hit, so the camera never leaves the world.
	FVector From = FromIn, To = ToIn;
	const UWorld* World = GetWorld();
	if (!World) return To;
	FCollisionQueryParams Q(SCENE_QUERY_STAT(AshfallPhotoSweep), false, this);
	if (APawn* Pawn = UGameplayStatics::GetPlayerPawn(this, 0)) Q.AddIgnoredActor(Pawn);
	const FCollisionShape Sphere = FCollisionShape::MakeSphere(CollisionRadius * 100.f);
	for (int32 Pass = 0; Pass < 2; ++Pass)
	{
		const FVector D = To - From;
		const double Length = D.Size();
		if (Length < 1e-3) return From;
		FHitResult Hit;
		if (!World->SweepSingleByChannel(Hit, From, To, FQuat::Identity, ECC_Camera, Sphere, Q)) return To;
		const FVector Reached = From + D / Length * FMath::Max(0.0, Hit.Distance - 2.0);
		const FVector Rest = FVector::VectorPlaneProject(To - Reached, Hit.ImpactNormal);
		From = Reached;
		To = Reached + Rest;
	}
	return From;
}

void AAshfallPhotoCamera::ApplyLens()
{
	UAshfallPhotoWidget* W = Widget.Get();
	if (!W) return;
	const AshfallStations::FAshfallPhotoControls& C = W->Controls;
	AppliedFovHorizontal = FAshfallUnitySpace::VerticalToHorizontalFov(C.FieldOfView, ViewAspect(GetWorld()));
	Lens->SetFieldOfView(AppliedFovHorizontal);
	FPostProcessSettings& P = Lens->PostProcessSettings;
	bDepthOfFieldApplied = C.bDepthOfField;
	P.bOverride_DepthOfFieldFocalDistance = C.bDepthOfField;
	P.DepthOfFieldFocalDistance = C.bDepthOfField ? C.FocusDistance * 100.f : 0.f;
	P.bOverride_DepthOfFieldFstop = C.bDepthOfField;
	P.DepthOfFieldFstop = C.Aperture;
	// Unity TransientVolume.SetExposure(SceneExposure + exposure): the day cycle's bias plus the panel's stops.
	float SceneBias = 0.f;
	for (TActorIterator<AAshfallDayCycle> It(GetWorld()); It; ++It)
	{
		TArray<UPostProcessComponent*> Pps;
		It->GetComponents(Pps);
		for (const UPostProcessComponent* Pp : Pps)
		{
			if (Pp->Settings.bOverride_AutoExposureBias) SceneBias = Pp->Settings.AutoExposureBias;
		}
	}
	P.bOverride_AutoExposureBias = !FMath::IsNearlyZero(C.Exposure);
	P.AutoExposureBias = SceneBias + C.Exposure;
	if (C.bPlayerVisible != bColonistShown) ApplyColonist(C.bPlayerVisible);
	if (!FMath::IsNearlyEqual(C.Hour, AppliedHour, 1e-4f))
	{
		if (UAshfallTimeSubsystem* Clock = GetWorld()->GetSubsystem<UAshfallTimeSubsystem>()) Clock->SetHour(C.Hour);
		// The day cycle does not tick while the game is paused: apply the new hour now.
		for (TActorIterator<AAshfallDayCycle> It(GetWorld()); It; ++It) It->ApplyNow();
		AppliedHour = C.Hour;
	}
}

void AAshfallPhotoCamera::ApplyColonist(bool bVisible)
{
	// Unity: follow.ShowPlayerForPhoto() (the first-person hide is lifted), then renderers on only with the Colonist row.
	bColonistShown = bVisible;
	for (const TPair<TWeakObjectPtr<UPrimitiveComponent>, bool>& P : ColonistHidden)
	{
		if (!P.Key.IsValid()) continue;
		P.Key->SetHiddenInGame(P.Key->IsA<UMeshComponent>() ? !bVisible : P.Value);
	}
}

FString AAshfallPhotoCamera::OutputFolder() const
{
	FString Qa;
	if (FAshfallCommandLine::GetValue(TEXT("athen-qa"), Qa) && !Qa.IsEmpty()) return FPaths::Combine(Qa, TEXT("photos"));
	return AshfallPhotoFiles::DefaultFolder(FolderName);
}

bool AAshfallPhotoCamera::StartCapture(FString& OutPath)
{
	if (!bActive || CaptureStage != 0) return false;
	const FString Folder = OutputFolder();
	IFileManager::Get().MakeDirectory(*Folder, true);
	PendingStem = AshfallPhotoFiles::Stem(Folder, FDateTime::Now(), Supersample, [](const FString& P) { return IFileManager::Get().FileExists(*P); });
	LastPath = PendingStem + TEXT(".png");
	LastSupersampledPath.Reset();
	LastError.Reset();
	// One frame without the panel and the interface: the request leaves the UI out.
	FScreenshotRequest::RequestScreenshot(LastPath, false, false);
	CaptureStage = 1;
	CaptureStarted = FPlatformTime::Seconds();
	OutPath = LastPath;
	return true;
}

void AAshfallPhotoCamera::TickCapture()
{
	if (CaptureStage == 0) return;
	const double Age = FPlatformTime::Seconds() - CaptureStarted;
	auto Done = [](const FString& Path) { return IFileManager::Get().FileSize(*Path) > 0; };
	if (CaptureStage == 1)
	{
		if (Done(LastPath))
		{
			++Captures;
			if (Supersample > 1)
			{
				LastSupersampledPath = AshfallPhotoFiles::SupersampledPath(PendingStem, Supersample);
				if (GEngine && GEngine->GameViewport && GEngine->GameViewport->Viewport)
				{
					FViewport* Viewport = GEngine->GameViewport->Viewport;
					const FIntPoint Size = Viewport->GetSizeXY();
					FHighResScreenshotConfig& Cfg = GetHighResScreenshotConfig();
					Cfg.SetFilename(LastSupersampledPath);
					Cfg.SetResolution(Size.X * Supersample, Size.Y * Supersample, 1.0f);
					Viewport->TakeHighResScreenShot();
				}
				CaptureStage = 2;
				CaptureStarted = FPlatformTime::Seconds();
			}
			else
			{
				CaptureStage = 0;
				if (Widget.IsValid()) Widget->Status = TEXT("Saved ") + LastPath;
			}
		}
		else if (Age > 10.0)
		{
			LastError = TEXT("the screenshot was not written");
			CaptureStage = 0;
			if (Widget.IsValid()) Widget->Status = TEXT("Capture failed: ") + LastError;
		}
		return;
	}
	if (CaptureStage == 2)
	{
		if (Done(LastSupersampledPath))
		{
			CaptureStage = 0;
			GetHighResScreenshotConfig().SetFilename(FString());
			if (Widget.IsValid()) Widget->Status = FString::Printf(TEXT("Saved %s\nand %s"), *LastPath, *FPaths::GetCleanFilename(LastSupersampledPath));
			UE_LOG(LogAshfallPhoto, Log, TEXT("Photo mode saved %s and %s"), *LastPath, *LastSupersampledPath);
		}
		else if (Age > 20.0)
		{
			LastError = TEXT("the supersampled copy was not written");
			CaptureStage = 0;
			GetHighResScreenshotConfig().SetFilename(FString());
			if (Widget.IsValid()) Widget->Status = TEXT("Saved ") + LastPath + TEXT("\nCapture failed: ") + LastError;
		}
	}
}
