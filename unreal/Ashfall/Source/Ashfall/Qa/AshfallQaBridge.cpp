#include "Qa/AshfallQaBridge.h"

#if !UE_BUILD_SHIPPING

#include "Ashfall.h"
#include "Audio/AshfallAtmosphereQa.h"
#include "Camera/CameraActor.h"
#include "Camera/PlayerCameraManager.h"
#include "Animation/AnimSingleNodeInstance.h"
#include "Components/CapsuleComponent.h"
#include "Components/DecalComponent.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Components/LightComponent.h"
#include "Components/LocalLightComponent.h"
#include "LegacyScreenPercentageDriver.h"
#include "Components/SkeletalMeshComponent.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "ShaderCompiler.h"
#include "Core/AshfallLandmark.h"
#include "Core/AshfallUnitySpace.h"
#include "DynamicRHI.h"
#include "Engine/Engine.h"
#include "Engine/GameInstance.h"
#include "Engine/GameViewportClient.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Game/AshfallSessionSubsystem.h"
#include "GameFramework/Controller.h"
#include "GameFramework/GameUserSettings.h"
#include "GameFramework/Info.h"
#include "HAL/FileManager.h"
#include "HAL/IConsoleManager.h"
#include "HAL/PlatformMemory.h"
#include "HAL/PlatformTime.h"
#include "Misc/App.h"
#include "Misc/DateTime.h"
#include "Misc/EngineVersion.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Player/AshfallCharacter.h"
#include "Player/AshfallPlayerController.h"
#include "Policies/PrettyJsonPrintPolicy.h"
#include "RenderTimer.h"
#include "RHIGlobals.h"
#include "RHIStats.h"
#include "Scalability.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"
#include "Serialization/JsonWriter.h"
#include "Slate/SceneViewport.h"
#include "UnrealClient.h"
#include "UI/AshfallUiSubsystem.h"
#include "UnrealEngine.h"
#include "World/AshfallTimeSubsystem.h"
#include "Camera/AshfallConversationCamera.h"
#include "Characters/AshfallMetaHumanFaceAnimInstance.h"
#include "Characters/AshfallWardrobeComponent.h"
#include "Npc/AshfallBarkDirector.h"
#include "Npc/AshfallPeopleAnimInstance.h"
#include "Npc/AshfallPeopleSubsystem.h"
#include "Npc/AshfallPerson.h"

namespace AshfallQa
{
	TSharedPtr<FJsonValue> JsonNumber(double Value)
	{
		return MakeShared<FJsonValueNumber>(Value);
	}

	TSharedPtr<FJsonValue> JsonString(const FString& Value)
	{
		return MakeShared<FJsonValueString>(Value);
	}

	TSharedPtr<FJsonValue> JsonNull()
	{
		return MakeShared<FJsonValueNull>();
	}

	/** Unity-space position as [x, y, z] metres. */
	TSharedPtr<FJsonValue> UnityPosition(const FVector& UnrealCm)
	{
		const FVector U = FAshfallUnitySpace::PositionToUnity(UnrealCm);
		TArray<TSharedPtr<FJsonValue>> Values = { JsonNumber(U.X), JsonNumber(U.Y), JsonNumber(U.Z) };
		return MakeShared<FJsonValueArray>(Values);
	}

	/** Unity NativeQa.ReadCommandId: 1-64 ASCII letters, digits, '_' or '-'. */
	bool IsValidId(const FString& Id)
	{
		if (Id.IsEmpty() || Id.Len() > 64)
		{
			return false;
		}
		for (const TCHAR C : Id)
		{
			const bool bOk = (C >= 'a' && C <= 'z') || (C >= 'A' && C <= 'Z') || (C >= '0' && C <= '9') || C == '_' || C == '-';
			if (!bOk)
			{
				return false;
			}
		}
		return true;
	}

	bool ReadNumber(const TSharedPtr<FJsonObject>& Object, const TCHAR* Field, double& Out, FString& OutError)
	{
		if (Object.IsValid() && Object->TryGetNumberField(Field, Out))
		{
			return true;
		}
		OutError = FString::Printf(TEXT("Missing number \"%s\"."), Field);
		return false;
	}

	bool ReadBool(const TSharedPtr<FJsonObject>& Object, const TCHAR* Field, bool& Out, FString& OutError)
	{
		if (Object.IsValid() && Object->TryGetBoolField(Field, Out))
		{
			return true;
		}
		OutError = FString::Printf(TEXT("Missing boolean \"%s\"."), Field);
		return false;
	}

	bool ReadString(const TSharedPtr<FJsonObject>& Object, const TCHAR* Field, FString& Out, FString& OutError)
	{
		if (Object.IsValid() && Object->TryGetStringField(Field, Out) && !Out.IsEmpty())
		{
			return true;
		}
		OutError = FString::Printf(TEXT("Missing string \"%s\"."), Field);
		return false;
	}

	double Percentile(const TArray<double>& Sorted, double P)
	{
		if (Sorted.Num() == 0)
		{
			return 0.0;
		}
		const int32 Index = FMath::Clamp(FMath::CeilToInt(P * Sorted.Num()) - 1, 0, Sorted.Num() - 1);
		return Sorted[Index];
	}

	double CyclesToMs(uint32 Cycles)
	{
		return Cycles > 0 ? FPlatformTime::ToMilliseconds(Cycles) : -1.0;
	}
}

using namespace AshfallQa;

FAshfallQaBridge::FAshfallQaBridge(UGameInstance* InGameInstance, const FString& InFolder, const FString& InSaveDir, bool bInBackground)
	: GameInstance(InGameInstance)
	, Folder(InFolder)
	, SaveDir(InSaveDir)
	, bBackground(bInBackground)
{
}

UWorld* FAshfallQaBridge::GetWorld() const
{
	return GameInstance.IsValid() ? GameInstance->GetWorld() : nullptr;
}

AAshfallPlayerController* FAshfallQaBridge::GetController() const
{
	return GameInstance.IsValid() ? Cast<AAshfallPlayerController>(GameInstance->GetFirstLocalPlayerController(GetWorld())) : nullptr;
}

AAshfallCharacter* FAshfallQaBridge::GetCharacter() const
{
	const AAshfallPlayerController* Controller = GetController();
	return Controller ? Controller->GetAshfallCharacter() : nullptr;
}

namespace
{
	FIntPoint ViewportSize(const UWorld* World)
	{
		if (World)
		{
			if (UGameViewportClient* Client = World->GetGameViewport())
			{
				if (const FSceneViewport* Viewport = Client->GetGameViewport())
				{
					return Viewport->GetSizeXY();
				}
			}
		}
		return FIntPoint::ZeroValue;
	}
}

// ---- Frame ----

void FAshfallQaBridge::Tick(float DeltaTime)
{
	UWorld* World = GetWorld();
	if (!World)
	{
		return;
	}
	if (!bEnvironmentWritten)
	{
		WriteEnvironment();
	}
	RecordFrame(DeltaTime);

	if (!PendingCapturePath.IsEmpty())
	{
		FinishPendingCapture();
	}
	else
	{
		PollCommand();
	}

	const double Now = FPlatformTime::Seconds();
	if (Now >= NextSnapshotTime)
	{
		NextSnapshotTime = Now + 0.1;
		WriteSnapshot();
	}
}

void FAshfallQaBridge::RecordFrame(float DeltaTime)
{
	LastFrameMs = DeltaTime * 1000.0;
	FpsWindowSeconds += DeltaTime;
	++FpsWindowFrames;
	// Unity AthenDebugBridge.fps: frames over a 0.5 s window.
	if (FpsWindowSeconds >= 0.5)
	{
		Fps = static_cast<float>(FpsWindowFrames / FpsWindowSeconds);
		FpsWindowSeconds = 0.0;
		FpsWindowFrames = 0;
	}

	if (!bProfiling)
	{
		return;
	}
	FProfileSample Sample;
	Sample.Dt = DeltaTime;
	Sample.GameMs = CyclesToMs(GGameThreadTime);
	Sample.RenderMs = CyclesToMs(GRenderThreadTime);
	Sample.RhiMs = CyclesToMs(GRHIThreadTime);
	Sample.GpuMs = CyclesToMs(RHIGetGPUFrameCycles(0));
	Sample.Draws = GNumDrawCallsRHI[0];
	Sample.Primitives = GNumPrimitivesDrawnRHI[0];
	const AAshfallCharacter* Character = GetCharacter();
	Sample.Speed = Character ? Character->GetGroundSpeed() : 0.f;
	Samples.Add(Sample);
}

// ---- Commands ----

void FAshfallQaBridge::PollCommand()
{
	const FString Path = Folder / TEXT("command.json");
	IFileManager& Files = IFileManager::Get();
	if (!Files.FileExists(*Path))
	{
		return;
	}
	FString Text;
	const bool bRead = FFileHelper::LoadFileToString(Text, *Path);
	Files.Delete(*Path, false, true, true);

	TSharedPtr<FJsonObject> Command;
	const TSharedRef<TJsonReader<TCHAR>> Reader = TJsonReaderFactory<TCHAR>::Create(Text);
	if (!bRead || !FJsonSerializer::Deserialize(Reader, Command) || !Command.IsValid())
	{
		Ack(FString(), false, TEXT("command_error"), TEXT("command.json is not a JSON object."));
		return;
	}

	FString Id;
	Command->TryGetStringField(TEXT("id"), Id);
	if (!IsValidId(Id))
	{
		Ack(FString(), false, TEXT("bad_id"), TEXT("Command id must be 1-64 ASCII letters, digits, _ or -."));
		return;
	}

	FString Action;
	Command->TryGetStringField(TEXT("action"), Action);
	PendingId = Id;
	FString Error;
	bQuitAfterAck = false;
	const bool bOk = RunCommand(Action, Command, Error);
	if (!PendingCapturePath.IsEmpty())
	{
		return; // acknowledged once the file exists
	}
	if (bOk)
	{
		Ack(Id, true);
	}
	else
	{
		Ack(Id, false, TEXT("command_error"), Error);
		TSharedRef<FJsonObject> Report = MakeShared<FJsonObject>();
		Report->SetStringField(TEXT("id"), Id);
		Report->SetStringField(TEXT("action"), Action);
		Report->SetStringField(TEXT("error"), Error);
		WriteJson(TEXT("qa-error.json"), Report);
		UE_LOG(LogAshfall, Warning, TEXT("QA command %s failed: %s"), *Action, *Error);
	}
	if (bQuitAfterAck)
	{
		FPlatformMisc::RequestExit(false, TEXT("AshfallQa.quit"));
	}
}

bool FAshfallQaBridge::RunCommand(const FString& Action, const TSharedPtr<FJsonObject>& Command, FString& OutError)
{
	UWorld* World = GetWorld();
	AAshfallCharacter* Character = GetCharacter();
	double Number = 0.0;
	bool bFlag = false;
	FString Text;

	if (Action == TEXT("goto"))
	{
		return ReadString(Command, TEXT("landmark"), Text, OutError) && Goto(Text, OutError);
	}
	if (Action == TEXT("view"))
	{
		return ReadString(Command, TEXT("camera"), Text, OutError) && View(Text, OutError);
	}
	if (Action == TEXT("reset"))
	{
		return ResetPlayer(OutError);
	}
	if (Action == TEXT("teleport"))
	{
		// Positioning only (no Unity equivalent): {position: [x, y, z] Unity metres at the feet, yaw?: Unity camera yaw}.
		const TArray<TSharedPtr<FJsonValue>>* Values = nullptr;
		if (!Character)
		{
			OutError = TEXT("No player character.");
			return false;
		}
		if (!Command->TryGetArrayField(TEXT("position"), Values) || !Values || Values->Num() != 3)
		{
			OutError = TEXT("teleport needs \"position\": [x, y, z] (Unity metres).");
			return false;
		}
		const FVector Unity((*Values)[0]->AsNumber(), (*Values)[1]->AsNumber(), (*Values)[2]->AsNumber());
		Character->TeleportFeetTo(FAshfallUnitySpace::PositionToUnreal(Unity));
		if (Command->TryGetNumberField(TEXT("yaw"), Number))
		{
			Character->SetViewAngles(static_cast<float>(Number), Character->GetViewPitch());
			Character->SetActorRotation(FRotator(0.0, FAshfallUnitySpace::YawToUnreal(static_cast<float>(Number)), 0.0));
		}
		return true;
	}
	if (Action == TEXT("cameraYaw") || Action == TEXT("cameraPitch") || Action == TEXT("cameraBoom"))
	{
		if (!Character)
		{
			OutError = TEXT("No player character.");
			return false;
		}
		const TCHAR* Field = Action == TEXT("cameraYaw") ? TEXT("yaw") : Action == TEXT("cameraPitch") ? TEXT("pitch") : TEXT("boom");
		if (!ReadNumber(Command, Field, Number, OutError))
		{
			return false;
		}
		if (Action == TEXT("cameraYaw"))
		{
			Character->SetViewAngles(static_cast<float>(Number), Character->GetViewPitch());
		}
		else if (Action == TEXT("cameraPitch"))
		{
			Character->SetViewAngles(Character->GetViewYaw(), static_cast<float>(Number));
		}
		else
		{
			Character->SetBoom(static_cast<float>(Number * FAshfallUnitySpace::MetresToCm));
		}
		return true;
	}
	if (Action == TEXT("capture"))
	{
		return Capture(Command, OutError);
	}
	if (Action == TEXT("resize"))
	{
		double Width = 0.0, Height = 0.0;
		if (!ReadNumber(Command, TEXT("width"), Width, OutError) || !ReadNumber(Command, TEXT("height"), Height, OutError))
		{
			return false;
		}
		FSystemResolution::RequestResolutionChange(FMath::RoundToInt(Width), FMath::RoundToInt(Height), EWindowMode::Windowed);
		return true;
	}
	if (Action == TEXT("quit"))
	{
		bQuitAfterAck = true;
		return true;
	}
	if (Action.StartsWith(TEXT("time")) && (Action == TEXT("timeSet") || Action == TEXT("timePause") || Action == TEXT("timeSpeed") || Action == TEXT("timeState")))
	{
		UAshfallTimeSubsystem* Time = World ? World->GetSubsystem<UAshfallTimeSubsystem>() : nullptr;
		if (!Time)
		{
			OutError = TEXT("No day/night controller (UAshfallTimeSubsystem).");
			return false;
		}
		if (Action == TEXT("timeSet"))
		{
			if (!ReadNumber(Command, TEXT("hour"), Number, OutError))
			{
				return false;
			}
			Time->SetHour(static_cast<float>(Number));
		}
		else if (Action == TEXT("timePause"))
		{
			if (!ReadBool(Command, TEXT("paused"), bFlag, OutError))
			{
				return false;
			}
			Time->SetPaused(bFlag);
		}
		else if (Action == TEXT("timeSpeed"))
		{
			if (!ReadNumber(Command, TEXT("speed"), Number, OutError))
			{
				return false;
			}
			Time->SetTimeScale(static_cast<float>(Number));
		}
		else
		{
			WriteTimeState(Time);
		}
		return true;
	}
	if (Action == TEXT("profileStart"))
	{
		Samples.Reset();
		bProfiling = true;
		return true;
	}
	if (Action == TEXT("profileStop"))
	{
		StopProfile();
		return true;
	}
	if (Action == TEXT("setActive"))
	{
		return SetActive(Command, OutError);
	}
	if (Action == TEXT("memorySnapshot"))
	{
		WriteMemory();
		return true;
	}
	if (Action == TEXT("cvar"))
	{
		// Measurement setup only (no Unity equivalent): {name, value}; writes cvar.json with the value read back.
		FString Name, Value;
		if (!ReadString(Command, TEXT("name"), Name, OutError) || !ReadString(Command, TEXT("value"), Value, OutError))
		{
			return false;
		}
		IConsoleVariable* Variable = IConsoleManager::Get().FindConsoleVariable(*Name);
		if (!Variable)
		{
			OutError = TEXT("Unknown console variable: ") + Name;
			return false;
		}
		Variable->Set(*Value, ECVF_SetByConsole);
		TSharedRef<FJsonObject> Result = MakeShared<FJsonObject>();
		Result->SetStringField(TEXT("name"), Name);
		Result->SetStringField(TEXT("requested"), Value);
		Result->SetStringField(TEXT("value"), Variable->GetString());
		WriteJson(TEXT("cvar.json"), Result);
		return true;
	}
	if (Action == TEXT("renderSettings"))
	{
		WriteRenderSettings();
		return true;
	}
	if (Action == TEXT("sceneStats"))
	{
		WriteSceneStats();
		return true;
	}

	// People (characters and life): peopleState, barkReset.
	if (UAshfallPeopleSubsystem* People = World ? World->GetSubsystem<UAshfallPeopleSubsystem>() : nullptr)
	{
		if (People->HandleQaCommand(Action, Command, Folder, OutError)) { return OutError.IsEmpty(); }
	}
	if (Action == TEXT("barkReset"))
	{
		UAshfallBarkDirector* Barks = World ? World->GetSubsystem<UAshfallBarkDirector>() : nullptr;
		if (!Barks) { OutError = TEXT("invalid_state: no bark director"); return false; }
		Barks->QaReset();
		return true;
	}
	if (FAshfallAtmosphereQa::HandleQaCommand(World, Action, Command, Folder, OutError)) { return OutError.IsEmpty(); }

	// Everything else (dev.*, uiSnapshot, dialogue/shop checks) belongs to the game logic.
	FString SessionError;
	if (UAshfallSessionSubsystem* Session = UAshfallSessionSubsystem::Get(World))
	{
		if (Session->HandleQaCommand(Action, Command, SessionError))
		{
			OutError = SessionError;
			return SessionError.IsEmpty();
		}
	}
	if (Action == TEXT("uiSnapshot"))
	{
		// native_client.py snapshot() sends this before reading snapshot.json. The UI subsystem lists its named widgets
		// (viewport pixels); without one a placeholder keeps the harness working.
		if (const UAshfallUiSubsystem* Ui = World ? World->GetSubsystem<UAshfallUiSubsystem>() : nullptr)
		{
			const FIntPoint Size = ViewportSize(World);
			TSharedRef<FJsonObject> Layout = MakeShared<FJsonObject>();
			Layout->SetNumberField(TEXT("frame"), static_cast<double>(GFrameCounter));
			Layout->SetNumberField(TEXT("width"), Size.X);
			Layout->SetNumberField(TEXT("height"), Size.Y);
			Ui->AppendQaLayout(Layout);
			WriteJson(TEXT("ui-layout.json"), Layout);
			return true;
		}
		WriteFallbackUiLayout();
		return true;
	}
	OutError = Action.IsEmpty() ? FString(TEXT("Missing \"action\".")) : FString::Printf(TEXT("Unknown QA operation: %s"), *Action);
	return false;
}

bool FAshfallQaBridge::Goto(const FString& Landmark, FString& OutError)
{
	AAshfallCharacter* Character = GetCharacter();
	if (!Character)
	{
		OutError = TEXT("No player character.");
		return false;
	}
	const AAshfallLandmark* Target = AAshfallLandmark::Find(GetWorld(), FName(*Landmark));
	if (!Target)
	{
		OutError = TEXT("Unknown landmark: ") + Landmark;
		return false;
	}
	Character->TeleportFeetTo(Target->GetActorLocation());
	return true;
}

bool FAshfallQaBridge::View(const FString& CameraName, FString& OutError)
{
	AAshfallPlayerController* Controller = GetController();
	AAshfallCharacter* Character = GetCharacter();
	if (!Controller)
	{
		OutError = TEXT("No player controller.");
		return false;
	}
	if (CameraName == TEXT("follow"))
	{
		if (Character)
		{
			Controller->SetViewTargetWithBlend(Character, 0.f);
		}
		SelectedCamera = CameraName;
		return true;
	}
	const FName Tag(*CameraName);
	for (TActorIterator<ACameraActor> It(GetWorld()); It; ++It)
	{
		if (It->ActorHasTag(Tag) || It->GetActorNameOrLabel() == CameraName)
		{
			Controller->SetViewTargetWithBlend(*It, 0.f);
			SelectedCamera = CameraName;
			return true;
		}
	}
	OutError = TEXT("Unknown camera: ") + CameraName;
	return false;
}

bool FAshfallQaBridge::ResetPlayer(FString& OutError)
{
	AAshfallCharacter* Character = GetCharacter();
	if (!Character)
	{
		OutError = TEXT("No player character.");
		return false;
	}
	// Unity AthenDebugBridge.ResetPlayer: back to the gate, yaw -90, pitch 17, follow view.
	Character->ReturnToSpawn();
	Character->SetViewAngles(Character->DefaultViewYaw, Character->DefaultViewPitch);
	return View(TEXT("follow"), OutError);
}

bool FAshfallQaBridge::Capture(const TSharedPtr<FJsonObject>& Command, FString& OutError)
{
	FString Path;
	FString Name;
	if (Command->TryGetStringField(TEXT("path"), Path) && !Path.IsEmpty())
	{
		Path = FPaths::ConvertRelativePathToFull(Path);
		if (FPaths::GetExtension(Path).IsEmpty())
		{
			Path += TEXT(".png");
		}
	}
	else if (Command->TryGetStringField(TEXT("name"), Name) && !Name.IsEmpty())
	{
		// Unity: Path.Combine(folder, Path.GetFileName(name) + ".png")
		Path = Folder / (FPaths::GetCleanFilename(Name) + TEXT(".png"));
	}
	else
	{
		OutError = TEXT("capture needs \"name\" or \"path\".");
		return false;
	}
	IFileManager::Get().MakeDirectory(*FPaths::GetPath(Path), true);
	IFileManager::Get().Delete(*Path, false, true, true);
	FScreenshotRequest::RequestScreenshot(Path, true, false);
	PendingCapturePath = Path;
	PendingCaptureId = PendingId;
	PendingCaptureSize = -1;
	PendingCaptureDeadline = FPlatformTime::Seconds() + 10.0;
	return true;
}

void FAshfallQaBridge::FinishPendingCapture()
{
	const int64 Size = IFileManager::Get().FileSize(*PendingCapturePath);
	// The image is written asynchronously; acknowledge once it exists and its size held for a frame.
	if (Size > 0 && Size == PendingCaptureSize)
	{
		Ack(PendingCaptureId, true);
		PendingCapturePath.Reset();
		PendingCaptureId.Reset();
		return;
	}
	PendingCaptureSize = Size;
	if (FPlatformTime::Seconds() > PendingCaptureDeadline)
	{
		Ack(PendingCaptureId, false, TEXT("command_error"), TEXT("Screenshot was not written: ") + PendingCapturePath);
		PendingCapturePath.Reset();
		PendingCaptureId.Reset();
	}
}

bool FAshfallQaBridge::SetActive(const TSharedPtr<FJsonObject>& Command, FString& OutError)
{
	bool bActive = false;
	if (!ReadBool(Command, TEXT("active"), bActive, OutError))
	{
		return false;
	}
	FString Prefix, Tag, Label;
	Command->TryGetStringField(TEXT("prefix"), Prefix);
	Command->TryGetStringField(TEXT("tag"), Tag);
	Command->TryGetStringField(TEXT("label"), Label);
	if (Prefix.IsEmpty() && Tag.IsEmpty() && Label.IsEmpty())
	{
		OutError = TEXT("setActive needs \"prefix\", \"tag\" or \"label\".");
		return false;
	}
	const FName TagName = Tag.IsEmpty() ? NAME_None : FName(*Tag);
	const APawn* PlayerPawn = GetCharacter();
	int32 Changed = 0;
	for (TActorIterator<AActor> It(GetWorld()); It; ++It)
	{
		AActor* Actor = *It;
		if (Actor == PlayerPawn || Actor->IsA<AController>() || Actor->IsA<AInfo>())
		{
			continue;
		}
		const FString Name = Actor->GetActorNameOrLabel();
		bool bMatch = (!Label.IsEmpty() && Name == Label) || (!TagName.IsNone() && Actor->ActorHasTag(TagName));
		if (!bMatch && !Prefix.IsEmpty())
		{
			bMatch = Name.StartsWith(Prefix, ESearchCase::CaseSensitive);
			for (const FName& ActorTag : Actor->Tags)
			{
				bMatch = bMatch || ActorTag.ToString().StartsWith(Prefix, ESearchCase::CaseSensitive);
			}
		}
		if (!bMatch)
		{
			continue;
		}
		const TWeakObjectPtr<AActor> Key(Actor);
		if (!bActive && !Deactivated.Contains(Key))
		{
			// Unity SetActive(false) also removes collision and behaviour; the previous state is kept for re-activation.
			Deactivated.Add(Key, FActorState{ Actor->IsHidden(), Actor->GetActorEnableCollision(), Actor->IsActorTickEnabled() });
			Actor->SetActorHiddenInGame(true);
			Actor->SetActorEnableCollision(false);
			Actor->SetActorTickEnabled(false);
			++Changed;
		}
		else if (bActive && Deactivated.Contains(Key))
		{
			const FActorState State = Deactivated.FindAndRemoveChecked(Key);
			Actor->SetActorHiddenInGame(State.bHidden);
			Actor->SetActorEnableCollision(State.bCollision);
			Actor->SetActorTickEnabled(State.bTick);
			++Changed;
		}
	}
	TSharedRef<FJsonObject> Result = MakeShared<FJsonObject>();
	Result->SetStringField(TEXT("prefix"), Prefix);
	Result->SetStringField(TEXT("tag"), Tag);
	Result->SetStringField(TEXT("label"), Label);
	Result->SetBoolField(TEXT("active"), bActive);
	Result->SetNumberField(TEXT("changed"), Changed);
	WriteJson(TEXT("set-active.json"), Result);
	return true;
}

void FAshfallQaBridge::WriteTimeState(const UAshfallTimeSubsystem* Time)
{
	TSharedRef<FJsonObject> State = MakeShared<FJsonObject>();
	State->SetNumberField(TEXT("hour"), Time->GetHour());
	State->SetBoolField(TEXT("paused"), Time->IsPaused());
	State->SetNumberField(TEXT("speed"), Time->GetTimeScale());
	WriteJson(TEXT("time-state.json"), State);
}

void FAshfallQaBridge::StopProfile()
{
	bProfiling = false;

	// profile.json keeps Unity's per-frame shape (unity/tools harnesses summarise "dt" themselves); -1 is unavailable.
	TArray<TSharedPtr<FJsonValue>> Frames;
	Frames.Reserve(Samples.Num());
	TArray<double> FrameMs, GpuMs;
	for (const FProfileSample& Sample : Samples)
	{
		TSharedRef<FJsonObject> Frame = MakeShared<FJsonObject>();
		Frame->SetNumberField(TEXT("dt"), Sample.Dt);
		Frame->SetNumberField(TEXT("allocatedBytes"), -1);
		Frame->SetNumberField(TEXT("layoutPasses"), -1);
		Frame->SetNumberField(TEXT("draws"), Sample.Draws);
		Frame->SetNumberField(TEXT("tris"), Sample.Primitives);
		Frame->SetNumberField(TEXT("batches"), -1);
		Frame->SetNumberField(TEXT("setPass"), -1);
		Frame->SetNumberField(TEXT("mainMs"), Sample.GameMs);
		Frame->SetNumberField(TEXT("renderMs"), Sample.RenderMs);
		Frame->SetNumberField(TEXT("rhiMs"), Sample.RhiMs);
		Frame->SetNumberField(TEXT("cpuMs"), Sample.GameMs);
		Frame->SetNumberField(TEXT("gpuMs"), Sample.GpuMs);
		Frame->SetField(TEXT("state"), JsonNull());
		Frame->SetNumberField(TEXT("speed"), Sample.Speed);
		Frames.Add(MakeShared<FJsonValueObject>(Frame));
		if (Sample.Dt > 0.0)
		{
			FrameMs.Add(Sample.Dt * 1000.0);
		}
		if (Sample.GpuMs > 0.0)
		{
			GpuMs.Add(Sample.GpuMs);
		}
	}
	WriteJsonArray(TEXT("profile.json"), Frames);

	FrameMs.Sort();
	GpuMs.Sort();
	double Total = 0.0;
	int32 Over50 = 0, Over100 = 0;
	for (const double Ms : FrameMs)
	{
		Total += Ms;
		Over50 += Ms > 50.0 ? 1 : 0;
		Over100 += Ms > 100.0 ? 1 : 0;
	}
	TSharedRef<FJsonObject> Summary = MakeShared<FJsonObject>();
	Summary->SetNumberField(TEXT("frames"), FrameMs.Num());
	Summary->SetNumberField(TEXT("seconds"), Total / 1000.0);
	Summary->SetNumberField(TEXT("fps"), Total > 0.0 ? FrameMs.Num() * 1000.0 / Total : 0.0);
	Summary->SetNumberField(TEXT("p50"), Percentile(FrameMs, 0.50));
	Summary->SetNumberField(TEXT("p95"), Percentile(FrameMs, 0.95));
	Summary->SetNumberField(TEXT("p99"), Percentile(FrameMs, 0.99));
	Summary->SetNumberField(TEXT("max"), FrameMs.Num() ? FrameMs.Last() : 0.0);
	Summary->SetNumberField(TEXT("over50"), Over50);
	Summary->SetNumberField(TEXT("over100"), Over100);
	if (GpuMs.Num())
	{
		TSharedRef<FJsonObject> Gpu = MakeShared<FJsonObject>();
		Gpu->SetNumberField(TEXT("p50"), Percentile(GpuMs, 0.50));
		Gpu->SetNumberField(TEXT("p95"), Percentile(GpuMs, 0.95));
		Gpu->SetNumberField(TEXT("p99"), Percentile(GpuMs, 0.99));
		Gpu->SetNumberField(TEXT("max"), GpuMs.Last());
		Summary->SetObjectField(TEXT("gpuMs"), Gpu);
	}
	else
	{
		Summary->SetField(TEXT("gpuMs"), JsonNull());
	}
	const FPlatformMemoryStats Memory = FPlatformMemory::GetStats();
	Summary->SetNumberField(TEXT("usedPhysicalMB"), Memory.UsedPhysical / (1024.0 * 1024.0));
	Summary->SetNumberField(TEXT("peakUsedPhysicalMB"), Memory.PeakUsedPhysical / (1024.0 * 1024.0));
	Summary->SetStringField(TEXT("units"), TEXT("Frame times in ms from the real frame delta. gpuMs from RHIGetGPUFrameCycles; null when the RHI reported none."));
	WriteJson(TEXT("profile-summary.json"), Summary);
	Samples.Reset();
}

void FAshfallQaBridge::WriteFallbackUiLayout()
{
	const FIntPoint Size = ViewportSize(GetWorld());
	TSharedRef<FJsonObject> Layout = MakeShared<FJsonObject>();
	Layout->SetNumberField(TEXT("width"), Size.X);
	Layout->SetNumberField(TEXT("height"), Size.Y);
	Layout->SetStringField(TEXT("units"), TEXT("Placeholder written by the core QA bridge: no UI owner handled uiSnapshot."));
	Layout->SetArrayField(TEXT("elements"), TArray<TSharedPtr<FJsonValue>>());
	WriteJson(TEXT("ui-layout.json"), Layout);
}

void FAshfallQaBridge::WriteRenderSettings()
{
	TSharedRef<FJsonObject> Result = MakeShared<FJsonObject>();
	TSharedRef<FJsonObject> CVars = MakeShared<FJsonObject>();
	for (const TCHAR* Name : { TEXT("r.ScreenPercentage"), TEXT("r.ScreenPercentage.Default"), TEXT("r.ScreenPercentage.Default.Desktop.Mode"),
		TEXT("r.ScreenPercentage.Auto.PixelCountMultiplier"), TEXT("r.ScreenPercentage.MinResolution"), TEXT("r.ScreenPercentage.MaxResolution"),
		TEXT("r.AntiAliasingMethod"), TEXT("r.TSR.History.ScreenPercentage"), TEXT("r.VSync"), TEXT("t.MaxFPS"), TEXT("r.DynamicRes.OperationMode"),
		TEXT("sg.ResolutionQuality"), TEXT("sg.ViewDistanceQuality"), TEXT("sg.AntiAliasingQuality"), TEXT("sg.ShadowQuality"),
		TEXT("sg.GlobalIlluminationQuality"), TEXT("sg.ReflectionQuality"), TEXT("sg.PostProcessQuality"), TEXT("sg.TextureQuality"),
		TEXT("sg.EffectsQuality"), TEXT("sg.FoliageQuality"), TEXT("sg.ShadingQuality"),
		TEXT("r.DynamicGlobalIlluminationMethod"), TEXT("r.ReflectionMethod"), TEXT("r.Lumen.HardwareRayTracing"), TEXT("r.Lumen.TraceMeshSDFs"),
		TEXT("r.Shadow.Virtual.Enable"), TEXT("r.Shadow.Virtual.MaxPhysicalPages"), TEXT("r.Nanite"), TEXT("r.Nanite.ProjectEnabled"),
		TEXT("r.Streaming.PoolSize"), TEXT("r.Nanite.Streaming.StreamingPoolSize"), TEXT("r.LumenScene.SurfaceCache.AtlasSize"),
		TEXT("r.MotionBlurQuality"), TEXT("r.DefaultFeature.MotionBlur") })
	{
		if (const IConsoleVariable* Variable = IConsoleManager::Get().FindConsoleVariable(Name))
		{
			CVars->SetStringField(Name, Variable->GetString());
		}
	}
	Result->SetObjectField(TEXT("cvars"), CVars);
	// What the default screen-percentage driver resolves to for this window (Desktop renderer heuristic).
	const FIntPoint Size = ViewportSize(GetWorld());
	FStaticResolutionFractionHeuristic Heuristic;
	Heuristic.Settings.PullRunTimeRenderingSettings(EViewStatusForScreenPercentage::Desktop);
	Heuristic.TotalDisplayedPixelCount = FMath::Max(1, Size.X * Size.Y);
	const float Fraction = Heuristic.ResolveResolutionFraction();
	Result->SetNumberField(TEXT("resolvedScreenPercentage"), Fraction * 100.0);
	Result->SetNumberField(TEXT("renderWidth"), FMath::RoundToInt(Size.X * Fraction));
	Result->SetNumberField(TEXT("renderHeight"), FMath::RoundToInt(Size.Y * Fraction));
	Result->SetNumberField(TEXT("displayWidth"), Size.X);
	Result->SetNumberField(TEXT("displayHeight"), Size.Y);
	Result->SetNumberField(TEXT("scalabilitySingleLevel"), Scalability::GetQualityLevels().GetSingleQualityLevel());
	Result->SetStringField(TEXT("rhi"), GDynamicRHI ? FString(GDynamicRHI->GetName()) : FString());
	WriteJson(TEXT("render-settings.json"), Result);
}

void FAshfallQaBridge::WriteSceneStats()
{
	int64 Actors = 0, Primitives = 0, VisiblePrimitives = 0, RenderedPrimitives = 0, StaticMeshComponents = 0, Instances = 0,
		RenderedInstances = 0, Skeletal = 0, RenderedSkeletal = 0, Decals = 0, Lights = 0, LightsOn = 0, ShadowLightsOn = 0, LocalLightsOn = 0;
	UWorld* World = GetWorld();
	for (TActorIterator<AActor> It(World); It; ++It)
	{
		++Actors;
		const bool bActorHidden = It->IsHidden();
		TInlineComponentArray<UActorComponent*> Components(*It);
		for (UActorComponent* Component : Components)
		{
			if (const UPrimitiveComponent* Primitive = Cast<UPrimitiveComponent>(Component))
			{
				if (!Primitive->IsRegistered())
				{
					continue;
				}
				++Primitives;
				const bool bVisible = !bActorHidden && Primitive->IsVisible() && !Primitive->bHiddenInGame;
				const bool bRendered = bVisible && Primitive->WasRecentlyRendered(0.25f);
				VisiblePrimitives += bVisible ? 1 : 0;
				RenderedPrimitives += bRendered ? 1 : 0;
				if (const UInstancedStaticMeshComponent* Ism = Cast<UInstancedStaticMeshComponent>(Primitive))
				{
					Instances += bVisible ? Ism->GetInstanceCount() : 0;
					RenderedInstances += bRendered ? Ism->GetInstanceCount() : 0;
				}
				else if (Cast<UStaticMeshComponent>(Primitive))
				{
					++StaticMeshComponents;
					Instances += bVisible ? 1 : 0;
					RenderedInstances += bRendered ? 1 : 0;
				}
				else if (Cast<USkinnedMeshComponent>(Primitive))
				{
					Skeletal += bVisible ? 1 : 0;
					RenderedSkeletal += bRendered ? 1 : 0;
				}
			}
			else if (const UDecalComponent* Decal = Cast<UDecalComponent>(Component))
			{
				Decals += (!bActorHidden && Decal->IsVisible()) ? 1 : 0;
			}
			else if (const ULightComponent* Light = Cast<ULightComponent>(Component))
			{
				++Lights;
				const bool bOn = !bActorHidden && Light->IsVisible() && Light->Intensity > 0.f;
				LightsOn += bOn ? 1 : 0;
				ShadowLightsOn += (bOn && Light->CastShadows) ? 1 : 0;
				LocalLightsOn += (bOn && Light->IsA<ULocalLightComponent>()) ? 1 : 0;
			}
		}
	}
	TSharedRef<FJsonObject> Result = MakeShared<FJsonObject>();
	Result->SetNumberField(TEXT("actors"), Actors);
	Result->SetNumberField(TEXT("primitiveComponents"), Primitives);
	Result->SetNumberField(TEXT("visiblePrimitiveComponents"), VisiblePrimitives);
	Result->SetNumberField(TEXT("renderedPrimitiveComponents"), RenderedPrimitives);
	Result->SetNumberField(TEXT("staticMeshComponents"), StaticMeshComponents);
	Result->SetNumberField(TEXT("visibleMeshInstances"), Instances);
	Result->SetNumberField(TEXT("renderedMeshInstances"), RenderedInstances);
	Result->SetNumberField(TEXT("visibleSkinnedMeshes"), Skeletal);
	Result->SetNumberField(TEXT("renderedSkinnedMeshes"), RenderedSkeletal);
	Result->SetNumberField(TEXT("visibleDecals"), Decals);
	Result->SetNumberField(TEXT("lights"), Lights);
	Result->SetNumberField(TEXT("lightsOn"), LightsOn);
	Result->SetNumberField(TEXT("localLightsOn"), LocalLightsOn);
	Result->SetNumberField(TEXT("shadowCastingLightsOn"), ShadowLightsOn);
	Result->SetNumberField(TEXT("drawsLastFrame"), GNumDrawCallsRHI[0]);
	Result->SetNumberField(TEXT("primitivesLastFrame"), GNumPrimitivesDrawnRHI[0]);
	Result->SetStringField(TEXT("units"), TEXT("rendered* = visible and drawn in the last 0.25 s (any view, shadow passes included); instances count ISM instances plus plain static mesh components."));
	WriteJson(TEXT("scene-stats.json"), Result);
}

void FAshfallQaBridge::WriteMemory()
{
	const FPlatformMemoryStats Memory = FPlatformMemory::GetStats();
	TSharedRef<FJsonObject> Result = MakeShared<FJsonObject>();
	Result->SetStringField(TEXT("utc"), FDateTime::UtcNow().ToIso8601());
	Result->SetNumberField(TEXT("frame"), static_cast<double>(GFrameCounter));
	Result->SetNumberField(TEXT("usedPhysicalBytes"), static_cast<double>(Memory.UsedPhysical));
	Result->SetNumberField(TEXT("peakUsedPhysicalBytes"), static_cast<double>(Memory.PeakUsedPhysical));
	Result->SetNumberField(TEXT("totalPhysicalBytes"), static_cast<double>(Memory.TotalPhysical));
	FTextureMemoryStats Texture;
	RHIGetTextureMemoryStats(Texture);
	Result->SetNumberField(TEXT("streamingTextureBytes"), static_cast<double>(Texture.StreamingMemorySize));
	Result->SetNumberField(TEXT("dedicatedVideoMemoryBytes"), static_cast<double>(Texture.DedicatedVideoMemory));
	Result->SetStringField(TEXT("scope"), TEXT("Process physical memory from the platform; texture figures from the RHI (-1 unknown). Driver VRAM residency is not reported."));
	WriteJson(TEXT("memory.json"), Result);
}

// ---- Output ----

void FAshfallQaBridge::Ack(const FString& Id, bool bSuccess, const FString& Code, const FString& Message)
{
	TSharedRef<FJsonObject> Result = MakeShared<FJsonObject>();
	Result->SetField(TEXT("id"), Id.IsEmpty() ? JsonNull() : JsonString(Id));
	Result->SetBoolField(TEXT("success"), bSuccess);
	if (bSuccess)
	{
		Result->SetField(TEXT("error"), JsonNull());
	}
	else
	{
		TSharedRef<FJsonObject> Error = MakeShared<FJsonObject>();
		Error->SetStringField(TEXT("code"), Code);
		Error->SetStringField(TEXT("message"), Message);
		Result->SetObjectField(TEXT("error"), Error);
	}
	WriteJson(TEXT("ack.json"), Result);
}

void FAshfallQaBridge::WriteEnvironment()
{
	bEnvironmentWritten = true;
	const FIntPoint Size = ViewportSize(GetWorld());
	const FPlatformMemoryConstants& Memory = FPlatformMemory::GetConstants();
	FTextureMemoryStats Texture;
	RHIGetTextureMemoryStats(Texture);
	const UGameUserSettings* Settings = GEngine ? GEngine->GetGameUserSettings() : nullptr;

	TSharedRef<FJsonObject> Env = MakeShared<FJsonObject>();
	Env->SetStringField(TEXT("engine"), FEngineVersion::Current().ToString());
	Env->SetStringField(TEXT("buildConfiguration"), LexToString(FApp::GetBuildConfiguration()));
	Env->SetStringField(TEXT("os"), FPlatformMisc::GetOSVersion());
	Env->SetStringField(TEXT("gpu"), GRHIAdapterName);
	Env->SetStringField(TEXT("api"), GDynamicRHI ? FString(GDynamicRHI->GetName()) : FString());
	Env->SetStringField(TEXT("driver"), GRHIAdapterUserDriverVersion);
	Env->SetStringField(TEXT("cpu"), FPlatformMisc::GetCPUBrand().TrimStartAndEnd());
	Env->SetField(TEXT("graphicsMemoryMB"), Texture.DedicatedVideoMemory > 0 ? JsonNumber(Texture.DedicatedVideoMemory / (1024.0 * 1024.0)) : JsonNull());
	Env->SetField(TEXT("systemMemoryMB"), Memory.TotalPhysical > 0 ? JsonNumber(Memory.TotalPhysical / (1024.0 * 1024.0)) : JsonNull());
	Env->SetNumberField(TEXT("quality"), Scalability::GetQualityLevels().GetSingleQualityLevel());
	Env->SetNumberField(TEXT("width"), Size.X);
	Env->SetNumberField(TEXT("height"), Size.Y);
	Env->SetBoolField(TEXT("vsync"), Settings ? Settings->IsVSyncEnabled() : false);
	Env->SetNumberField(TEXT("targetFrameRate"), Settings ? Settings->GetFrameRateLimit() : 0.0);
	Env->SetBoolField(TEXT("runInBackground"), bBackground);
	Env->SetBoolField(TEXT("isBatchMode"), FApp::IsUnattended());
	Env->SetStringField(TEXT("qaFolder"), Folder);
	Env->SetField(TEXT("saveDir"), SaveDir.IsEmpty() ? JsonNull() : JsonString(SaveDir));
	Env->SetStringField(TEXT("space"), TEXT("Positions in Unity space (metres, Unity axes); yaw/pitch in the Unity FollowCamera convention."));
	// The VRAM budget in Config/DefaultEngine.ini, as the engine actually applied it.
	TSharedRef<FJsonObject> CVars = MakeShared<FJsonObject>();
	for (const TCHAR* Name : { TEXT("r.Streaming.PoolSize"), TEXT("r.Streaming.LimitPoolSizeToVRAM"), TEXT("r.Nanite.Streaming.StreamingPoolSize"),
		TEXT("r.LumenScene.SurfaceCache.AtlasSize"), TEXT("r.Shadow.Virtual.MaxPhysicalPages"), TEXT("r.DynamicGlobalIlluminationMethod"),
		TEXT("r.ReflectionMethod"), TEXT("r.AntiAliasingMethod"), TEXT("r.ScreenPercentage"), TEXT("sg.ResolutionQuality") })
	{
		if (const IConsoleVariable* Variable = IConsoleManager::Get().FindConsoleVariable(Name))
		{
			CVars->SetStringField(Name, Variable->GetString());
		}
	}
	Env->SetObjectField(TEXT("cvars"), CVars);
	Env->SetNumberField(TEXT("texturePoolMB"), Texture.TexturePoolSize > 0 ? Texture.TexturePoolSize / (1024.0 * 1024.0) : -1.0);
	WriteJson(TEXT("environment.json"), Env);
}

void FAshfallQaBridge::WriteSnapshot()
{
	UWorld* World = GetWorld();
	const FIntPoint Size = ViewportSize(World);
	AAshfallPlayerController* Controller = GetController();
	AAshfallCharacter* Character = GetCharacter();

	TSharedRef<FJsonObject> Root = MakeShared<FJsonObject>();
	Root->SetNumberField(TEXT("frame"), static_cast<double>(GFrameCounter));
	Root->SetNumberField(TEXT("width"), Size.X);
	Root->SetNumberField(TEXT("height"), Size.Y);
	Root->SetNumberField(TEXT("fps"), Fps);
	Root->SetNumberField(TEXT("frameMs"), LastFrameMs);
	Root->SetNumberField(TEXT("draws"), GNumDrawCallsRHI[0]);
	Root->SetNumberField(TEXT("triangles"), GNumPrimitivesDrawnRHI[0]);

	if (Character)
	{
		TSharedRef<FJsonObject> Player = MakeShared<FJsonObject>();
		Player->SetField(TEXT("position"), UnityPosition(Character->GetFeetLocation()));
		Player->SetBoolField(TEXT("grounded"), Character->IsGrounded());
		Player->SetNumberField(TEXT("speed"), Character->GetGroundSpeed());
		Player->SetNumberField(TEXT("yaw"), FAshfallUnitySpace::YawToUnity(static_cast<float>(Character->GetActorRotation().Yaw)));
		Player->SetBoolField(TEXT("sprinting"), Character->IsSprinting());
		Player->SetBoolField(TEXT("blocked"), Character->IsInputBlocked());
		Player->SetNumberField(TEXT("height"), Character->GetCapsuleComponent()->GetScaledCapsuleHalfHeight() * 2.0 / FAshfallUnitySpace::MetresToCm);
		Player->SetNumberField(TEXT("verticalSpeed"), Character->GetVelocity().Z / FAshfallUnitySpace::MetresToCm);
		Player->SetStringField(TEXT("movementMode"), Character->GetCharacterMovement() ? Character->GetCharacterMovement()->GetMovementName() : FString());
		if (const USkeletalMeshComponent* Body = Character->GetMesh())
		{
			if (const UAshfallPeopleAnimInstance* People = Character->GetPeopleAnim())
			{
				Player->SetStringField(TEXT("animation"), People->GetCurrentClipName());
				Player->SetNumberField(TEXT("animationRate"), People->GetCurrentRate());
				Player->SetNumberField(TEXT("animationLayers"), People->GetLayers().Num());
				Player->SetBoolField(TEXT("armRig"), People->IsRigBound());
			}
			else
			{
				const UAnimationAsset* Playing = Body->GetSingleNodeInstance() ? Body->GetSingleNodeInstance()->GetAnimationAsset() : nullptr;
				Player->SetStringField(TEXT("animation"), Playing ? Playing->GetName() : FString());
				Player->SetNumberField(TEXT("animationRate"), Body->GetPlayRate());
			}
			Player->SetBoolField(TEXT("meshVisible"), Body->GetSkeletalMeshAsset() != nullptr && Body->IsVisible() && !Body->bHiddenInGame);
		}
		Root->SetObjectField(TEXT("player"), Player);
		if (const UAshfallConversationCamera* Conv = Character->GetConversationCamera())
		{
			TSharedRef<FJsonObject> C = MakeShared<FJsonObject>();
			C->SetNumberField(TEXT("weight"), Conv->GetWeight());
			C->SetBoolField(TEXT("framing"), Conv->IsFraming());
			C->SetBoolField(TEXT("eyeLine"), Conv->IsEyeLine());
			C->SetBoolField(TEXT("hidesPlayer"), Conv->HidesPlayer());
			C->SetNumberField(TEXT("side"), Conv->GetSide());
			C->SetNumberField(TEXT("shotFraction"), Conv->GetShotFraction());
			C->SetNumberField(TEXT("focusDistance"), Conv->GetFocusDistance());
			C->SetNumberField(TEXT("focalLengthMm"), Conv->GetCurrentFocalLengthMm());
			C->SetNumberField(TEXT("aperture"), Conv->GetCurrentAperture());
			C->SetBoolField(TEXT("cineOpticsActive"), Conv->IsCineOpticsActive());
			const FVector Head = Conv->GetSubjectHeadUnity();
			C->SetArrayField(TEXT("subjectHead"), { MakeShared<FJsonValueNumber>(Head.X), MakeShared<FJsonValueNumber>(Head.Y), MakeShared<FJsonValueNumber>(Head.Z) });
			const AAshfallPerson* SubjectPerson = Cast<AAshfallPerson>(Conv->GetSubject());
			bool bRigLogicActive = false;
			if (SubjectPerson && SubjectPerson->GetWardrobe())
			{
				if (const USkeletalMeshComponent* FaceComp = SubjectPerson->GetWardrobe()->GetFaceMeshComponent())
				{
					if (const UAshfallMetaHumanFaceAnimInstance* FaceAnim = Cast<UAshfallMetaHumanFaceAnimInstance>(FaceComp->GetAnimInstance()))
					{
						bRigLogicActive = FaceAnim->IsRigLogicActive();
					}
				}
			}
			C->SetBoolField(TEXT("rigLogicActive"), bRigLogicActive);
			C->SetStringField(TEXT("subject"), SubjectPerson ? SubjectPerson->PersonId : (Conv->GetSubject() ? Conv->GetSubject()->GetName() : FString()));
			Root->SetObjectField(TEXT("conversationCamera"), C);
		}

		TSharedRef<FJsonObject> Interaction = MakeShared<FJsonObject>();
		const FText Prompt = Character->GetInteractionPromptText();
		const AActor* Target = Character->GetInteractionTarget();
		Interaction->SetField(TEXT("prompt"), Prompt.IsEmpty() ? JsonNull() : JsonString(Prompt.ToString()));
		Interaction->SetField(TEXT("target"), Target ? JsonString(Target->GetActorNameOrLabel()) : JsonNull());
		Root->SetObjectField(TEXT("interaction"), Interaction);
	}

	TSharedRef<FJsonObject> Camera = MakeShared<FJsonObject>();
	if (Character)
	{
		Camera->SetNumberField(TEXT("yaw"), Character->GetViewYaw());
		Camera->SetNumberField(TEXT("pitch"), Character->GetViewPitch());
		Camera->SetNumberField(TEXT("boom"), Character->Boom / FAshfallUnitySpace::MetresToCm);
		Camera->SetNumberField(TEXT("distance"), Character->GetCameraDistance() / FAshfallUnitySpace::MetresToCm);
		Camera->SetBoolField(TEXT("firstPerson"), Character->IsFirstPerson());
		Camera->SetBoolField(TEXT("playerHidden"), Character->IsBodyHidden());
	}
	if (Controller && Controller->PlayerCameraManager)
	{
		const APlayerCameraManager* Manager = Controller->PlayerCameraManager;
		Camera->SetField(TEXT("position"), UnityPosition(Manager->GetCameraLocation()));
		const float Aspect = Size.Y > 0 ? static_cast<float>(Size.X) / Size.Y : 16.f / 9.f;
		Camera->SetNumberField(TEXT("fieldOfView"), FAshfallUnitySpace::HorizontalToVerticalFov(Manager->GetFOVAngle(), Aspect));
	}
	Camera->SetStringField(TEXT("view"), SelectedCamera);
	Root->SetObjectField(TEXT("camera"), Camera);

	TSharedRef<FJsonObject> Cursor = MakeShared<FJsonObject>();
	const bool bLooking = Controller && Controller->IsLooking();
	Cursor->SetStringField(TEXT("lockState"), bLooking ? TEXT("Locked") : TEXT("None"));
	Cursor->SetBoolField(TEXT("visible"), Controller ? Controller->ShouldShowMouseCursor() : true);
	Cursor->SetBoolField(TEXT("looking"), bLooking);
	Cursor->SetBoolField(TEXT("freed"), Controller && Controller->IsCursorFreed());
	Cursor->SetBoolField(TEXT("modal"), Controller && Controller->IsModalOpen());
	Root->SetObjectField(TEXT("cursor"), Cursor);

	if (const UAshfallTimeSubsystem* Time = World ? World->GetSubsystem<UAshfallTimeSubsystem>() : nullptr)
	{
		TSharedRef<FJsonObject> TimeState = MakeShared<FJsonObject>();
		TimeState->SetNumberField(TEXT("hour"), Time->GetHour());
		TimeState->SetBoolField(TEXT("paused"), Time->IsPaused());
		Root->SetObjectField(TEXT("time"), TimeState);
	}

	TSharedRef<FJsonObject> Qa = MakeShared<FJsonObject>();
	Qa->SetBoolField(TEXT("profiling"), bProfiling);
#if WITH_EDITOR
	// Uncooked runs compile missing shaders while playing; checks wait for this to reach 0 before judging pixels.
	Qa->SetNumberField(TEXT("shaderJobs"), GShaderCompilingManager ? GShaderCompilingManager->GetNumRemainingJobs() : 0);
#else
	Qa->SetNumberField(TEXT("shaderJobs"), 0);
#endif
	Qa->SetField(TEXT("saveDir"), SaveDir.IsEmpty() ? JsonNull() : JsonString(SaveDir));
	Root->SetObjectField(TEXT("qa"), Qa);

	// Session fields come from the game logic, which merges into "interaction" (npc, node, choices, shop, flags, its prompt).
	if (const UAshfallSessionSubsystem* Session = UAshfallSessionSubsystem::Get(World))
	{
		Session->AppendQaSnapshot(Root);
	}
	if (const UAshfallPeopleSubsystem* People = World ? World->GetSubsystem<UAshfallPeopleSubsystem>() : nullptr) { People->AppendQaSnapshot(Root); }
	if (const UAshfallBarkDirector* Barks = World ? World->GetSubsystem<UAshfallBarkDirector>() : nullptr) { Barks->AppendQaSnapshot(Root); }
	FAshfallAtmosphereQa::AppendQaSnapshot(World, Root);

	WriteJson(TEXT("snapshot.json"), Root);
}

void FAshfallQaBridge::WriteText(const FString& Name, const FString& Text) const
{
	// Written beside the target and renamed over it, so readers never see a partial file (Unity NativeQa.Write).
	const FString Path = Folder / Name;
	const FString Temporary = Path + TEXT(".tmp");
	if (FFileHelper::SaveStringToFile(Text, *Temporary, FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM))
	{
		IFileManager::Get().Move(*Path, *Temporary, true, true, false, true);
	}
}

void FAshfallQaBridge::WriteJson(const FString& Name, const TSharedRef<FJsonObject>& Object) const
{
	FString Text;
	const TSharedRef<TJsonWriter<TCHAR, TPrettyJsonPrintPolicy<TCHAR>>> Writer = TJsonWriterFactory<TCHAR, TPrettyJsonPrintPolicy<TCHAR>>::Create(&Text);
	const TSharedPtr<FJsonObject> Pointer = Object;
	FJsonSerializer::Serialize(Pointer, Writer);
	WriteText(Name, Text);
}

void FAshfallQaBridge::WriteJsonArray(const FString& Name, const TArray<TSharedPtr<FJsonValue>>& Array) const
{
	FString Text;
	const TSharedRef<TJsonWriter<TCHAR, TPrettyJsonPrintPolicy<TCHAR>>> Writer = TJsonWriterFactory<TCHAR, TPrettyJsonPrintPolicy<TCHAR>>::Create(&Text);
	FJsonSerializer::Serialize(Array, Writer);
	WriteText(Name, Text);
}

#endif // !UE_BUILD_SHIPPING
