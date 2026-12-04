#pragma once

#include "CoreMinimal.h"

#if !UE_BUILD_SHIPPING

#include "Dom/JsonObject.h"
#include "Dom/JsonValue.h"
#include "UObject/WeakObjectPtr.h"

class AActor;
class AAshfallCharacter;
class AAshfallPlayerController;
class UAshfallTimeSubsystem;
class UGameInstance;
class UWorld;

/**
 * The QA mailbox itself (Unity NativeQa.cs). Each frame: if <dir>/command.json exists it is read, deleted and run,
 * and ack.json is written as { "id", "success", "error": { "code", "message" } }. snapshot.json every 0.1 s,
 * environment.json once. Positions, yaw and pitch are Unity space (metres, Unity axes, FollowCamera angles), so
 * unity/tools/native_client.py and the existing harness scripts work unchanged.
 */
class FAshfallQaBridge
{
public:
	FAshfallQaBridge(UGameInstance* InGameInstance, const FString& InFolder, const FString& InSaveDir, bool bInBackground);

	void Tick(float DeltaTime);

private:
	struct FProfileSample
	{
		double Dt = 0.0;
		double GameMs = -1.0;
		double RenderMs = -1.0;
		double RhiMs = -1.0;
		double GpuMs = -1.0;
		int32 Draws = -1;
		int32 Primitives = -1;
		float Speed = 0.f;
	};

	struct FActorState
	{
		bool bHidden = false;
		bool bCollision = true;
		bool bTick = true;
	};

	UWorld* GetWorld() const;
	AAshfallPlayerController* GetController() const;
	AAshfallCharacter* GetCharacter() const;

	void PollCommand();
	bool RunCommand(const FString& Action, const TSharedPtr<FJsonObject>& Command, FString& OutError);
	void FinishPendingCapture();
	void Ack(const FString& Id, bool bSuccess, const FString& Code = FString(), const FString& Message = FString());

	bool Goto(const FString& Landmark, FString& OutError);
	bool View(const FString& CameraName, FString& OutError);
	bool ResetPlayer(FString& OutError);
	bool Capture(const TSharedPtr<FJsonObject>& Command, FString& OutError);
	bool SetActive(const TSharedPtr<FJsonObject>& Command, FString& OutError);
	void WriteTimeState(const UAshfallTimeSubsystem* Time);
	void StopProfile();
	void WriteFallbackUiLayout();
	void WriteMemory();
	void WriteRenderSettings();
	void WriteSceneStats();

	void WriteEnvironment();
	void WriteSnapshot();
	void RecordFrame(float DeltaTime);

	void WriteJson(const FString& Name, const TSharedRef<FJsonObject>& Object) const;
	void WriteJsonArray(const FString& Name, const TArray<TSharedPtr<FJsonValue>>& Array) const;
	void WriteText(const FString& Name, const FString& Text) const;

	TWeakObjectPtr<UGameInstance> GameInstance;
	FString Folder;
	FString SaveDir;
	bool bBackground = false;
	bool bEnvironmentWritten = false;

	double NextSnapshotTime = 0.0;
	double FpsWindowSeconds = 0.0;
	int32 FpsWindowFrames = 0;
	float Fps = 0.f;
	double LastFrameMs = 0.0;
	FString SelectedCamera = TEXT("follow");

	bool bProfiling = false;
	TArray<FProfileSample> Samples;

	/** Id of the command being run. */
	FString PendingId;
	bool bQuitAfterAck = false;

	FString PendingCaptureId;
	FString PendingCapturePath;
	int64 PendingCaptureSize = -1;
	double PendingCaptureDeadline = 0.0;

	/** Actors switched off by setActive, with what to restore. */
	TMap<TWeakObjectPtr<AActor>, FActorState> Deactivated;
};

#endif // !UE_BUILD_SHIPPING
