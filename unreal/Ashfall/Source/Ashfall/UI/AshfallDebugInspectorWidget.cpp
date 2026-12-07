#include "UI/AshfallDebugInspectorWidget.h"

#include "Blueprint/WidgetTree.h"
#include "Camera/PlayerCameraManager.h"
#include "Components/CanvasPanel.h"
#include "Components/CanvasPanelSlot.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Components/PrimitiveComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Core/AshfallLandmark.h"
#include "Core/AshfallUnitySpace.h"
#include "Dom/JsonObject.h"
#include "Dom/JsonValue.h"
#include "DynamicRHI.h"
#include "Engine/Engine.h"
#include "Engine/GameViewportClient.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "Framework/Application/SlateApplication.h"
#include "Game/AshfallGameLog.h"
#include "GameFramework/Actor.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "HAL/FileManager.h"
#include "HAL/PlatformTime.h"
#include "Materials/MaterialInterface.h"
#include "Misc/DateTime.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "PhysicalMaterials/PhysicalMaterial.h"
#include "Player/AshfallCharacter.h"
#include "Policies/PrettyJsonPrintPolicy.h"
#include "Serialization/JsonSerializer.h"
#include "Serialization/JsonWriter.h"
#include "Styling/CoreStyle.h"
#include "UI/Stations/AshfallStations.h"
#include "Weather/AshfallWeatherModel.h"
#include "Weather/AshfallWeatherSubsystem.h"
#include "World/AshfallDayNight.h"
#include "World/AshfallTimeSubsystem.h"

#include UE_INLINE_GENERATED_CPP_BY_NAME(AshfallDebugInspectorWidget)

using namespace AshfallStyle;

namespace AshfallDebugInspectorInternal
{
	FString SafeActorLabel(const AActor* Actor)
	{
		if (!Actor)
		{
			return FString();
		}
#if WITH_EDITOR
		const FString Label = Actor->GetActorLabel();
		return Label.IsEmpty() ? Actor->GetName() : Label;
#else
		return Actor->GetName();
#endif
	}

	TSharedPtr<FJsonValue> VectorToJsonArray(const FVector& V)
	{
		TArray<TSharedPtr<FJsonValue>> Arr;
		Arr.Reserve(3);
		Arr.Add(MakeShared<FJsonValueNumber>(V.X));
		Arr.Add(MakeShared<FJsonValueNumber>(V.Y));
		Arr.Add(MakeShared<FJsonValueNumber>(V.Z));
		return MakeShared<FJsonValueArray>(Arr);
	}

	TSharedRef<FJsonObject> RotatorToJsonObject(const FRotator& R)
	{
		TSharedRef<FJsonObject> Obj = MakeShared<FJsonObject>();
		Obj->SetNumberField(TEXT("pitch"), R.Pitch);
		Obj->SetNumberField(TEXT("yaw"), R.Yaw);
		Obj->SetNumberField(TEXT("roll"), R.Roll);
		return Obj;
	}

	FString JoinTags(const TArray<FString>& Tags)
	{
		if (Tags.Num() == 0)
		{
			return TEXT("none");
		}
		return FString::Join(Tags, TEXT(", "));
	}
}

FVector FAshfallDebugInspectorMath::UnrealToUnity(const FVector& UnrealCm)
{
	return FAshfallUnitySpace::PositionToUnity(UnrealCm);
}

float FAshfallDebugInspectorMath::UnrealYawToUnity(float UnrealYawDeg)
{
	return FAshfallUnitySpace::YawToUnity(UnrealYawDeg);
}

FString FAshfallDebugInspectorMath::FormatVectorCm(const FVector& VecCm)
{
	return FString::Printf(TEXT("(%.1f, %.1f, %.1f) cm"), VecCm.X, VecCm.Y, VecCm.Z);
}

FString FAshfallDebugInspectorMath::FormatVectorMetres(const FVector& VecM)
{
	return FString::Printf(TEXT("(%.2f, %.2f, %.2f) m"), VecM.X, VecM.Y, VecM.Z);
}

FString FAshfallDebugInspectorMath::FormatRotatorDeg(const FRotator& RotDeg)
{
	return FString::Printf(TEXT("P %.1f  Y %.1f  R %.1f deg"), RotDeg.Pitch, RotDeg.Yaw, RotDeg.Roll);
}

FString FAshfallDebugInspectorMath::FormatBoundsCm(const FVector& BoundsSizeCm)
{
	return FString::Printf(TEXT("%.1f x %.1f x %.1f cm"), BoundsSizeCm.X, BoundsSizeCm.Y, BoundsSizeCm.Z);
}

FString FAshfallDebugInspectorMath::FormatClock(float Hour)
{
	const float Wrapped = FAshfallClockMath::Wrap(Hour);
	const int32 TotalMinutes = FMath::RoundToInt(Wrapped * 60.f) % (24 * 60);
	return FString::Printf(TEXT("%02d:%02d"), TotalMinutes / 60, TotalMinutes % 60);
}

FString FAshfallDebugInspectorMath::MobilityToString(EComponentMobility::Type Mobility)
{
	switch (Mobility)
	{
	case EComponentMobility::Static: return TEXT("Static");
	case EComponentMobility::Stationary: return TEXT("Stationary");
	case EComponentMobility::Movable: return TEXT("Movable");
	default: return TEXT("Unknown");
	}
}

FString FAshfallDebugInspectorMath::RegionFallbackForUnreal(const FVector& UnrealCm)
{
	return (-UnrealCm.X / 100.0 < -58.3) ? TEXT("Outer Berms") : TEXT("The Ward");
}

FString FAshfallDebugInspectorMath::TrimAssetPath(const FString& AssetPath, int32 MaxChars)
{
	if (MaxChars < 8 || AssetPath.Len() <= MaxChars)
	{
		return AssetPath;
	}
	return TEXT("...") + AssetPath.Right(MaxChars - 3);
}

FString FAshfallDebugInspectorMath::BuildSnapshotFilename(const FDateTime& Timestamp)
{
	return FString::Printf(TEXT("inspect-%04d%02d%02d-%02d%02d%02d-%03d.json"),
		Timestamp.GetYear(), Timestamp.GetMonth(), Timestamp.GetDay(),
		Timestamp.GetHour(), Timestamp.GetMinute(), Timestamp.GetSecond(),
		Timestamp.GetMillisecond());
}

FString FAshfallDebugInspectorMath::BuildSnapshotFilePath(const FDateTime& Timestamp)
{
	return FPaths::Combine(FPaths::ProjectSavedDir(), TEXT("Inspector"), BuildSnapshotFilename(Timestamp));
}

TArray<FAshfallDebugInspectorLine> FAshfallDebugInspectorMath::FormatDisplayLines(const FAshfallDebugInspectorSnapshot& Snap)
{
	TArray<FAshfallDebugInspectorLine> Lines;
	auto AddSection = [&Lines](const FString& Title)
	{
		Lines.Add({ EAshfallInspectorLineKind::Section, Title, FString() });
	};
	auto AddRow = [&Lines](const FString& Label, const FString& Value)
	{
		Lines.Add({ EAshfallInspectorLineKind::Row, Label, Value });
	};

	const FString GpuPart = Snap.GpuMs >= 0.f
		? FString::Printf(TEXT("GPU %.2f ms"), Snap.GpuMs)
		: TEXT("GPU n/a");
	const FString ClockStr = FormatClock(Snap.ClockHour) + (Snap.bClockPaused ? TEXT(" [PAUSED]") : TEXT(""));
	const FString ModeTag = Snap.bPhotoMode ? TEXT("PHOTO") : TEXT("PLAY");

	AddSection(TEXT("PERF & ENV"));
	AddRow(TEXT("Frame"), FString::Printf(TEXT("%.1f FPS (%.2f ms | %s)"), Snap.Fps, Snap.FrameMs, *GpuPart));
	AddRow(TEXT("World"), FString::Printf(TEXT("%s  |  %s  |  %s  |  %s"),
		*Snap.DistrictOrRegion, *ClockStr, *Snap.Weather, *ModeTag));

	AddSection(TEXT("CAMERA"));
	AddRow(TEXT("UE Pos"), FormatVectorCm(Snap.CameraPosCm));
	AddRow(TEXT("UE Rot"), FString::Printf(TEXT("%s  |  FOV %.1f°H (%.1f°V)"),
		*FormatRotatorDeg(Snap.CameraRotDeg), Snap.CameraHorizontalFovDeg, Snap.CameraVerticalFovDeg));

	AddSection(TEXT("PLAYER"));
	if (Snap.bHasPlayer)
	{
		AddRow(TEXT("UE Pos"), FString::Printf(TEXT("%s  |  Yaw %.1f° (Unity %.1f°)"),
			*FormatVectorCm(Snap.PlayerPosCm), Snap.PlayerUeYawDeg, Snap.PlayerUnityYawDeg));
		AddRow(TEXT("Unity"), FormatVectorMetres(Snap.PlayerUnityPosM));
	}
	else
	{
		Lines.Add({ EAshfallInspectorLineKind::Muted, TEXT("State"), TEXT("No player pawn") });
	}

	AddSection(FString::Printf(TEXT("TARGET (ECC_Visibility @ %.0f m)"), Snap.TraceDistanceCm / 100.f));
	if (!Snap.bHasHit)
	{
		Lines.Add({ EAshfallInspectorLineKind::Muted, TEXT("Hit"), TEXT("NO HIT within trace range") });
		return Lines;
	}

	const FString ActorDisplay = (!Snap.ActorLabel.IsEmpty() && Snap.ActorLabel != Snap.ActorName)
		? FString::Printf(TEXT("%s (%s)"), *Snap.ActorLabel, *Snap.ActorName)
		: (Snap.ActorLabel.IsEmpty() ? Snap.ActorName : Snap.ActorLabel);
	AddRow(TEXT("Actor"), FString::Printf(TEXT("%s  [%s]"), *ActorDisplay, *Snap.ActorClass));
	AddRow(TEXT("Comp"), FString::Printf(TEXT("%s  (%s | %s)"), *Snap.ComponentName, *Snap.ComponentClass, *Snap.Mobility));
	AddRow(TEXT("Mesh"), Snap.MeshPath.IsEmpty() ? TEXT("None") : TrimAssetPath(Snap.MeshPath, 66));

	if (Snap.bIsInstancedMesh)
	{
		AddRow(TEXT("ISM"), FString::Printf(TEXT("#%d / %d  |  InstPos %s"),
			Snap.IsmInstanceIndex, Snap.IsmInstanceCount, *FormatVectorCm(Snap.IsmInstancePosCm)));
	}

	constexpr int32 MaxOnScreenMaterials = 5;
	const int32 MatCount = Snap.MaterialPaths.Num();
	if (MatCount == 0)
	{
		AddRow(TEXT("Mat"), TEXT("None"));
	}
	else
	{
		const int32 Shown = FMath::Min(MatCount, MaxOnScreenMaterials);
		for (int32 I = 0; I < Shown; ++I)
		{
			AddRow(FString::Printf(TEXT("Mat[%d]"), I), TrimAssetPath(Snap.MaterialPaths[I], 66));
		}
		if (MatCount > Shown)
		{
			Lines.Add({ EAshfallInspectorLineKind::Muted, TEXT("Mat..."), FString::Printf(TEXT("+%d more slot(s) (see Shift+F8 JSON)"), MatCount - Shown) });
		}
	}

	AddRow(TEXT("Xform"), FString::Printf(TEXT("%s  |  %s"), *FormatVectorCm(Snap.ActorPosCm), *FormatRotatorDeg(Snap.ActorRotDeg)));
	AddRow(TEXT("Bounds"), FormatBoundsCm(Snap.BoundsCm));
	AddRow(TEXT("Hit"), FString::Printf(TEXT("%s  |  %.2f m  |  PhysMat: %s"),
		*FormatVectorCm(Snap.HitPosCm), Snap.HitDistanceM, *Snap.PhysMatName));
	AddRow(TEXT("Tags"), AshfallDebugInspectorInternal::JoinTags(Snap.ActorTags));

	return Lines;
}

TArray<FString> FAshfallDebugInspectorMath::FormatOverlayLines(const FAshfallDebugInspectorSnapshot& Snap)
{
	const TArray<FAshfallDebugInspectorLine> Display = FormatDisplayLines(Snap);
	TArray<FString> Out;
	Out.Reserve(Display.Num());
	for (const FAshfallDebugInspectorLine& Line : Display)
	{
		if (Line.Kind == EAshfallInspectorLineKind::Section)
		{
			Out.Add(FString::Printf(TEXT("[%s]"), *Line.Label));
		}
		else
		{
			Out.Add(FString::Printf(TEXT("%s: %s"), *Line.Label, *Line.Value));
		}
	}
	return Out;
}

TSharedRef<FJsonObject> FAshfallDebugInspectorMath::ToJsonObject(const FAshfallDebugInspectorSnapshot& Snap)
{
	TSharedRef<FJsonObject> Root = MakeShared<FJsonObject>();
	Root->SetStringField(TEXT("timestamp"), Snap.TimestampIso);
	Root->SetNumberField(TEXT("traceDistanceCm"), Snap.TraceDistanceCm);

	TSharedRef<FJsonObject> Env = MakeShared<FJsonObject>();
	Env->SetStringField(TEXT("district"), Snap.DistrictOrRegion);
	Env->SetNumberField(TEXT("clockHour"), Snap.ClockHour);
	Env->SetStringField(TEXT("clockText"), FormatClock(Snap.ClockHour));
	Env->SetBoolField(TEXT("clockPaused"), Snap.bClockPaused);
	Env->SetStringField(TEXT("weather"), Snap.Weather);
	Env->SetNumberField(TEXT("fps"), Snap.Fps);
	Env->SetNumberField(TEXT("frameMs"), Snap.FrameMs);
	if (Snap.GpuMs >= 0.f)
	{
		Env->SetNumberField(TEXT("gpuMs"), Snap.GpuMs);
	}
	else
	{
		Env->SetField(TEXT("gpuMs"), MakeShared<FJsonValueNull>());
	}
	Root->SetObjectField(TEXT("environment"), Env);

	TSharedRef<FJsonObject> Cam = MakeShared<FJsonObject>();
	Cam->SetField(TEXT("uePosCm"), AshfallDebugInspectorInternal::VectorToJsonArray(Snap.CameraPosCm));
	Cam->SetObjectField(TEXT("ueRotDeg"), AshfallDebugInspectorInternal::RotatorToJsonObject(Snap.CameraRotDeg));
	Cam->SetNumberField(TEXT("fovDeg"), Snap.CameraHorizontalFovDeg);
	Cam->SetNumberField(TEXT("verticalFovDeg"), Snap.CameraVerticalFovDeg);
	Cam->SetBoolField(TEXT("photoMode"), Snap.bPhotoMode);
	Root->SetObjectField(TEXT("camera"), Cam);

	TSharedRef<FJsonObject> Player = MakeShared<FJsonObject>();
	Player->SetBoolField(TEXT("valid"), Snap.bHasPlayer);
	Player->SetField(TEXT("uePosCm"), AshfallDebugInspectorInternal::VectorToJsonArray(Snap.PlayerPosCm));
	Player->SetNumberField(TEXT("ueYawDeg"), Snap.PlayerUeYawDeg);
	Player->SetNumberField(TEXT("unityYawDeg"), Snap.PlayerUnityYawDeg);
	Player->SetField(TEXT("unityPosM"), AshfallDebugInspectorInternal::VectorToJsonArray(Snap.PlayerUnityPosM));
	Root->SetObjectField(TEXT("player"), Player);

	TSharedRef<FJsonObject> Target = MakeShared<FJsonObject>();
	Target->SetBoolField(TEXT("hit"), Snap.bHasHit);
	if (Snap.bHasHit)
	{
		Target->SetStringField(TEXT("actorLabel"), Snap.ActorLabel);
		Target->SetStringField(TEXT("actorName"), Snap.ActorName);
		Target->SetStringField(TEXT("actorClass"), Snap.ActorClass);
		Target->SetStringField(TEXT("componentName"), Snap.ComponentName);
		Target->SetStringField(TEXT("componentClass"), Snap.ComponentClass);
		Target->SetStringField(TEXT("mobility"), Snap.Mobility);
		Target->SetStringField(TEXT("meshPath"), Snap.MeshPath);
		Target->SetBoolField(TEXT("isInstancedMesh"), Snap.bIsInstancedMesh);
		if (Snap.bIsInstancedMesh)
		{
			Target->SetNumberField(TEXT("ismInstanceIndex"), Snap.IsmInstanceIndex);
			Target->SetNumberField(TEXT("ismInstanceCount"), Snap.IsmInstanceCount);
			Target->SetField(TEXT("ismInstancePosCm"), AshfallDebugInspectorInternal::VectorToJsonArray(Snap.IsmInstancePosCm));
			Target->SetObjectField(TEXT("ismInstanceRotDeg"), AshfallDebugInspectorInternal::RotatorToJsonObject(Snap.IsmInstanceRotDeg));
		}
		TArray<TSharedPtr<FJsonValue>> Mats;
		Mats.Reserve(Snap.MaterialPaths.Num());
		for (const FString& MatPath : Snap.MaterialPaths)
		{
			Mats.Add(MakeShared<FJsonValueString>(MatPath));
		}
		Target->SetArrayField(TEXT("materials"), Mats);
		Target->SetField(TEXT("actorPosCm"), AshfallDebugInspectorInternal::VectorToJsonArray(Snap.ActorPosCm));
		Target->SetObjectField(TEXT("actorRotDeg"), AshfallDebugInspectorInternal::RotatorToJsonObject(Snap.ActorRotDeg));
		Target->SetField(TEXT("actorScale"), AshfallDebugInspectorInternal::VectorToJsonArray(Snap.ActorScale));
		Target->SetField(TEXT("boundsCm"), AshfallDebugInspectorInternal::VectorToJsonArray(Snap.BoundsCm));
		Target->SetField(TEXT("hitPosCm"), AshfallDebugInspectorInternal::VectorToJsonArray(Snap.HitPosCm));
		Target->SetField(TEXT("hitNormal"), AshfallDebugInspectorInternal::VectorToJsonArray(Snap.HitNormal));
		Target->SetNumberField(TEXT("distanceM"), Snap.HitDistanceM);
		Target->SetStringField(TEXT("physMat"), Snap.PhysMatName);
		TArray<TSharedPtr<FJsonValue>> Tags;
		Tags.Reserve(Snap.ActorTags.Num());
		for (const FString& Tag : Snap.ActorTags)
		{
			Tags.Add(MakeShared<FJsonValueString>(Tag));
		}
		Target->SetArrayField(TEXT("tags"), Tags);
	}
	Root->SetObjectField(TEXT("target"), Target);

	return Root;
}

FString FAshfallDebugInspectorMath::ToJsonString(const FAshfallDebugInspectorSnapshot& Snap)
{
	const TSharedRef<FJsonObject> Root = ToJsonObject(Snap);
	FString Out;
	const TSharedRef<TJsonWriter<TCHAR, TPrettyJsonPrintPolicy<TCHAR>>> Writer =
		TJsonWriterFactory<TCHAR, TPrettyJsonPrintPolicy<TCHAR>>::Create(&Out);
	FJsonSerializer::Serialize(Root, Writer);
	return Out;
}

void UAshfallDebugInspectorWidget::NativeOnInitialized()
{
	Super::NativeOnInitialized();
	SetVisibility(State.IsEnabled() ? ESlateVisibility::HitTestInvisible : ESlateVisibility::Collapsed);

	Root = WidgetTree->ConstructWidget<UCanvasPanel>(UCanvasPanel::StaticClass(), TEXT("DebugInspectorRoot"));
	WidgetTree->RootWidget = Root;

	TWeakObjectPtr<UAshfallDebugInspectorWidget> Weak(this);
	Canvas = MakePaint(FVector2D(1920.0, 1080.0), [Weak](AshfallDraw::FCtx& C, FVector2f S)
	{
		if (const UAshfallDebugInspectorWidget* Self = Weak.Get())
		{
			Self->PaintInspector(C, S);
		}
	});
	UCanvasPanelSlot* CanvasSlot = Root->AddChildToCanvas(Canvas);
	CanvasSlot->SetAnchors(FAnchors(0.f, 0.f, 1.f, 1.f));
	CanvasSlot->SetOffsets(FMargin(0.f));
}

void UAshfallDebugInspectorWidget::SetInspectorEnabled(bool bInEnabled)
{
	State.SetEnabled(bInEnabled);
	SetVisibility(bInEnabled ? ESlateVisibility::HitTestInvisible : ESlateVisibility::Collapsed);
	if (bInEnabled)
	{
		Snapshot = CaptureSnapshot(GetWorld(), GetOwningPlayer(), State.TraceDistanceCm, SmoothedFps, SmoothedFrameMs);
	}
}

void UAshfallDebugInspectorWidget::NotifySnapshotSaved(const FString& SavedPath)
{
	SavedNotice = TEXT("Saved -> ") + SavedPath;
	const double Now = FSlateApplication::IsInitialized() ? FSlateApplication::Get().GetCurrentTime() : 0.0;
	SavedNoticeUntil = Now + 4.0;
}

void UAshfallDebugInspectorWidget::NativeTick(const FGeometry& MyGeometry, float InDeltaTime)
{
	Super::NativeTick(MyGeometry, InDeltaTime);
	if (!State.IsEnabled())
	{
		return;
	}
	const float ClampedDt = FMath::Clamp(InDeltaTime, 1e-4f, 0.5f);
	const float Alpha = FMath::Clamp(ClampedDt * 8.f, 0.05f, 1.f);
	SmoothedFrameMs = FMath::Lerp(SmoothedFrameMs, ClampedDt * 1000.f, Alpha);
	SmoothedFps = SmoothedFrameMs > 0.f ? (1000.f / SmoothedFrameMs) : 0.f;
	Snapshot = CaptureSnapshot(GetWorld(), GetOwningPlayer(), State.TraceDistanceCm, SmoothedFps, SmoothedFrameMs);
}

FString UAshfallDebugInspectorWidget::ResolveDistrictOrRegion(const UWorld* World, const FVector& CameraUnrealCm)
{
	struct FPlace { const TCHAR* Landmark; const TCHAR* Name; float Reach; };
	static const FPlace Places[] = {
		{ TEXT("west_gate"), TEXT("East Gate"), 22.f }, { TEXT("basic_general"), TEXT("Basic General"), 14.f },
		{ TEXT("hill_tree"), TEXT("Hill Tree"), 18.f }, { TEXT("vanguard_hall"), TEXT("Vanguard Hall"), 20.f },
		{ TEXT("salvage_shop"), TEXT("Salvage"), 12.f }, { TEXT("field_supply"), TEXT("Field Supply"), 12.f },
		{ TEXT("lattice_jack"), TEXT("Lattice Jack"), 14.f }, { TEXT("home_door"), TEXT("Container Homes"), 12.f },
		{ TEXT("armoury"), TEXT("Repairs"), 12.f }, { TEXT("residential_court"), TEXT("South Court"), 22.f },
		{ TEXT("repaircourt_square"), TEXT("Repair Court"), 22.f }, { TEXT("cistern_square"), TEXT("Cistern Lane"), 20.f },
		{ TEXT("seed_court"), TEXT("Seed Court"), 20.f }, { TEXT("karaveen_spine"), TEXT("Karaveen"), 40.f },
		{ TEXT("berms_waystation"), TEXT("Warden Waystation"), 30.f }, { TEXT("checkpoint_firingline"), TEXT("Warden Range"), 30.f }
	};
	if (World)
	{
		float Best = TNumericLimits<float>::Max();
		FString Name;
		for (const FPlace& P : Places)
		{
			if (const AAshfallLandmark* L = AAshfallLandmark::Find(World, FName(P.Landmark)))
			{
				const FVector D = L->GetActorLocation() - CameraUnrealCm;
				const float M = FVector2D(D.X, D.Y).Size() / 100.f;
				if (M < P.Reach && M < Best)
				{
					Best = M;
					Name = P.Name;
				}
			}
		}
		if (!Name.IsEmpty())
		{
			return Name.ToUpper();
		}
	}
	return FAshfallDebugInspectorMath::RegionFallbackForUnreal(CameraUnrealCm).ToUpper();
}

FAshfallDebugInspectorSnapshot UAshfallDebugInspectorWidget::CaptureSnapshot(
	UWorld* World, APlayerController* PC, float TraceDistanceCm, float InSmoothedFps, float InSmoothedFrameMs)
{
	FAshfallDebugInspectorSnapshot Snap;
	Snap.TimestampIso = FDateTime::UtcNow().ToIso8601();
	Snap.TraceDistanceCm = FMath::Clamp(TraceDistanceCm, FAshfallDebugInspectorState::MinTraceDistanceCm, FAshfallDebugInspectorState::MaxTraceDistanceCm);
	Snap.Fps = InSmoothedFps;
	Snap.FrameMs = InSmoothedFrameMs;

	const uint32 GpuCycles = RHIGetGPUFrameCycles(0);
	Snap.GpuMs = GpuCycles > 0 ? static_cast<float>(FPlatformTime::ToMilliseconds(GpuCycles)) : -1.f;

	if (!World)
	{
		return Snap;
	}

	if (const UAshfallTimeSubsystem* Time = World->GetSubsystem<UAshfallTimeSubsystem>())
	{
		Snap.ClockHour = Time->GetHour();
		Snap.bClockPaused = Time->IsPaused();
	}
	if (const UAshfallWeatherSubsystem* WeatherSub = World->GetSubsystem<UAshfallWeatherSubsystem>())
	{
		Snap.Weather = FAshfallWeatherRules::Name(WeatherSub->GetState()).ToUpper();
	}
	if (const UAshfallStations* Stations = UAshfallStations::Get(World))
	{
		Snap.bPhotoMode = Stations->IsPhotoOpen();
	}

	if (!PC)
	{
		PC = World->GetFirstPlayerController();
	}

	float Aspect = 16.f / 9.f;
	FVector2D ViewportSize = FVector2D::ZeroVector;
	if (UGameViewportClient* VP = World->GetGameViewport())
	{
		VP->GetViewportSize(ViewportSize);
		if (ViewportSize.X > 1.0 && ViewportSize.Y > 1.0)
		{
			Aspect = static_cast<float>(ViewportSize.X / ViewportSize.Y);
		}
	}

	if (PC)
	{
		if (const APlayerCameraManager* CamMgr = PC->PlayerCameraManager)
		{
			Snap.CameraPosCm = CamMgr->GetCameraLocation();
			Snap.CameraRotDeg = CamMgr->GetCameraRotation();
			Snap.CameraHorizontalFovDeg = CamMgr->GetFOVAngle();
		}
		else
		{
			PC->GetPlayerViewPoint(Snap.CameraPosCm, Snap.CameraRotDeg);
		}
		Snap.CameraVerticalFovDeg = FAshfallUnitySpace::HorizontalToVerticalFov(Snap.CameraHorizontalFovDeg, Aspect);

		if (const APawn* Pawn = PC->GetPawn())
		{
			Snap.bHasPlayer = true;
			const AAshfallCharacter* Char = Cast<AAshfallCharacter>(Pawn);
			Snap.PlayerPosCm = Char ? Char->GetFeetLocation() : Pawn->GetActorLocation();
			Snap.PlayerUeYawDeg = static_cast<float>(Pawn->GetActorRotation().Yaw);
			Snap.PlayerUnityYawDeg = Char ? Char->GetViewYaw() : FAshfallDebugInspectorMath::UnrealYawToUnity(Snap.PlayerUeYawDeg);
			Snap.PlayerUnityPosM = FAshfallDebugInspectorMath::UnrealToUnity(Snap.PlayerPosCm);
		}
	}

	Snap.DistrictOrRegion = ResolveDistrictOrRegion(World, Snap.CameraPosCm);

	// Center-screen visibility raycast
	FVector RayOrigin = Snap.CameraPosCm;
	FVector RayDir = Snap.CameraRotDeg.Vector();
	if (PC && ViewportSize.X > 1.0 && ViewportSize.Y > 1.0)
	{
		FVector DeprojOrigin = FVector::ZeroVector;
		FVector DeprojDir = FVector::ZeroVector;
		if (PC->DeprojectScreenPositionToWorld(ViewportSize.X * 0.5f, ViewportSize.Y * 0.5f, DeprojOrigin, DeprojDir) && !DeprojDir.IsNearlyZero())
		{
			RayOrigin = DeprojOrigin;
			RayDir = DeprojDir.GetSafeNormal();
		}
	}

	FCollisionQueryParams QueryParams(SCENE_QUERY_STAT(AshfallDebugInspector), true);
	QueryParams.bReturnPhysicalMaterial = true;
	if (PC)
	{
		if (const AActor* ViewTarget = PC->GetViewTarget())
		{
			if (ViewTarget != PC->GetPawn() || !Snap.bPhotoMode)
			{
				QueryParams.AddIgnoredActor(ViewTarget);
			}
		}
		if (!Snap.bPhotoMode && PC->GetPawn())
		{
			QueryParams.AddIgnoredActor(PC->GetPawn());
		}
	}

	FHitResult Hit;
	const FVector RayEnd = RayOrigin + RayDir * Snap.TraceDistanceCm;
	if (World->LineTraceSingleByChannel(Hit, RayOrigin, RayEnd, ECC_Visibility, QueryParams) && Hit.GetActor())
	{
		Snap.bHasHit = true;
		const AActor* HitActor = Hit.GetActor();
		const UPrimitiveComponent* HitComp = Hit.GetComponent();

		Snap.ActorLabel = AshfallDebugInspectorInternal::SafeActorLabel(HitActor);
		Snap.ActorName = HitActor->GetName();
		Snap.ActorClass = HitActor->GetClass()->GetName();
		Snap.ActorPosCm = HitActor->GetActorLocation();
		Snap.ActorRotDeg = HitActor->GetActorRotation();
		Snap.ActorScale = HitActor->GetActorScale3D();

		FVector BoundsOrigin = FVector::ZeroVector;
		FVector BoundsExtent = FVector::ZeroVector;
		HitActor->GetActorBounds(false, BoundsOrigin, BoundsExtent);
		Snap.BoundsCm = BoundsExtent * 2.0;

		Snap.ActorTags.Reserve(HitActor->Tags.Num());
		for (const FName& Tag : HitActor->Tags)
		{
			Snap.ActorTags.Add(Tag.ToString());
		}

		Snap.HitPosCm = Hit.ImpactPoint;
		Snap.HitNormal = Hit.ImpactNormal;
		Snap.HitDistanceM = Hit.Distance / 100.f;
		Snap.PhysMatName = Hit.PhysMaterial.IsValid() ? Hit.PhysMaterial->GetName() : TEXT("None");

		if (HitComp)
		{
			Snap.ComponentName = HitComp->GetName();
			Snap.ComponentClass = HitComp->GetClass()->GetName();
			Snap.Mobility = FAshfallDebugInspectorMath::MobilityToString(HitComp->Mobility);

			if (const UStaticMeshComponent* StaticMeshComp = Cast<UStaticMeshComponent>(HitComp))
			{
				const UStaticMesh* Mesh = StaticMeshComp->GetStaticMesh();
				Snap.MeshPath = Mesh ? Mesh->GetPathName() : TEXT("None");
			}
			else if (const USkeletalMeshComponent* SkelMeshComp = Cast<USkeletalMeshComponent>(HitComp))
			{
				const USkeletalMesh* Mesh = SkelMeshComp->GetSkeletalMeshAsset();
				Snap.MeshPath = Mesh ? Mesh->GetPathName() : TEXT("None");
			}

			if (const UInstancedStaticMeshComponent* IsmComp = Cast<UInstancedStaticMeshComponent>(HitComp))
			{
				Snap.bIsInstancedMesh = true;
				Snap.IsmInstanceIndex = Hit.Item;
				Snap.IsmInstanceCount = IsmComp->GetInstanceCount();
				if (Hit.Item >= 0 && Hit.Item < Snap.IsmInstanceCount)
				{
					FTransform InstanceTransform;
					if (IsmComp->GetInstanceTransform(Hit.Item, InstanceTransform, true))
					{
						Snap.IsmInstancePosCm = InstanceTransform.GetLocation();
						Snap.IsmInstanceRotDeg = InstanceTransform.Rotator();
					}
				}
			}

			const int32 NumMats = HitComp->GetNumMaterials();
			Snap.MaterialPaths.Reserve(NumMats);
			for (int32 I = 0; I < NumMats; ++I)
			{
				const UMaterialInterface* Mat = HitComp->GetMaterial(I);
				Snap.MaterialPaths.Add(Mat ? Mat->GetPathName() : TEXT("None"));
			}
		}
	}

	return Snap;
}

bool UAshfallDebugInspectorWidget::DumpSnapshotToFile(UWorld* World, APlayerController* PC, float TraceDistanceCm, FString* OutSavedPath)
{
	const FDateTime Now = FDateTime::Now();
	const FString FilePath = FAshfallDebugInspectorMath::BuildSnapshotFilePath(Now);
	const FString Dir = FPaths::GetPath(FilePath);
	IFileManager::Get().MakeDirectory(*Dir, true);

	const FAshfallDebugInspectorSnapshot Snap = CaptureSnapshot(World, PC, TraceDistanceCm);
	const FString Json = FAshfallDebugInspectorMath::ToJsonString(Snap);
	if (!FFileHelper::SaveStringToFile(Json, *FilePath, FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM))
	{
		UE_LOG(LogAshfallGame, Warning, TEXT("DebugInspector failed to write snapshot: %s"), *FilePath);
		return false;
	}
	if (OutSavedPath)
	{
		*OutSavedPath = FilePath;
	}
	UE_LOG(LogAshfallGame, Log, TEXT("DebugInspector saved snapshot: %s"), *FilePath);
	return true;
}

void UAshfallDebugInspectorWidget::PaintInspector(AshfallDraw::FCtx& C, FVector2f Size) const
{
	if (!State.IsEnabled() || Size.X < 64.f || Size.Y < 64.f)
	{
		return;
	}

	// Tiny 6 px center-screen crosshair reticle
	const FVector2f Center = Size * 0.5f;
	const FLinearColor ReticleColor = Snapshot.bHasHit ? CyanBright() : WhiteDim();
	constexpr float Gap = 2.f;
	constexpr float Reach = 6.f;
	AshfallDraw::Line(C, FVector2f(Center.X - Reach, Center.Y), FVector2f(Center.X - Gap, Center.Y), ReticleColor, 1.f, true);
	AshfallDraw::Line(C, FVector2f(Center.X + Gap, Center.Y), FVector2f(Center.X + Reach, Center.Y), ReticleColor, 1.f, true);
	AshfallDraw::Line(C, FVector2f(Center.X, Center.Y - Reach), FVector2f(Center.X, Center.Y - Gap), ReticleColor, 1.f, true);
	AshfallDraw::Line(C, FVector2f(Center.X, Center.Y + Gap), FVector2f(Center.X, Center.Y + Reach), ReticleColor, 1.f, true);
	AshfallDraw::Rect(C, Center - FVector2f(1.f, 1.f), FVector2f(2.f, 2.f), ReticleColor);

	// Compact dark translucent monospace card top-left
	const TArray<FAshfallDebugInspectorLine> Lines = FAshfallDebugInspectorMath::FormatDisplayLines(Snapshot);
	FSlateFontInfo MonoFont = FCoreStyle::GetDefaultFontStyle(TEXT("Mono"), 12.f * 0.75f);
	MonoFont.OutlineSettings.OutlineSize = 1;
	MonoFont.OutlineSettings.OutlineColor = FLinearColor(0.f, 0.f, 0.f, 0.7f);
	FSlateFontInfo HeaderFont = FCoreStyle::GetDefaultFontStyle(TEXT("Mono"), 12.5f * 0.75f);
	HeaderFont.OutlineSettings.OutlineSize = 1;
	HeaderFont.OutlineSettings.OutlineColor = FLinearColor(0.f, 0.f, 0.f, 0.75f);

	const float CardX = 16.f;
	const float CardY = 16.f;
	const float PadX = 12.f;
	const float PadY = 10.f;
	const float LabelColW = 70.f;
	const float RowH = 16.f;
	const float SectionH = 18.f;
	const float HeaderH = 22.f;
	const float CardW = FMath::Clamp(Size.X - 32.f, 320.f, 640.f);
	const float ValueMaxW = FMath::Max(120.f, CardW - PadX * 2.f - LabelColW);

	const double NowSlate = FSlateApplication::IsInitialized() ? FSlateApplication::Get().GetCurrentTime() : 0.0;
	const bool bShowSaved = !SavedNotice.IsEmpty() && NowSlate < SavedNoticeUntil;

	float ContentH = HeaderH + 4.f;
	for (const FAshfallDebugInspectorLine& Line : Lines)
	{
		ContentH += (Line.Kind == EAshfallInspectorLineKind::Section) ? SectionH : RowH;
	}
	if (bShowSaved)
	{
		ContentH += RowH + 4.f;
	}
	const float CardH = PadY * 2.f + ContentH;

	const FVector2f CardPos(CardX, CardY);
	const FVector2f CardSize(CardW, CardH);
	const FLinearColor CardFill(0.03f, 0.05f, 0.07f, 0.86f);
	AshfallDraw::CutFrame(C, CardPos, CardSize, FVector4f(8.f, 0.f, 8.f, 0.f), CardFill, WithAlpha(CyanDim(), 0.85f), LineRegular);
	C.Layer += 1;
	AshfallDraw::Rect(C, CardPos + FVector2f(8.f, -1.f), FVector2f(96.f, 2.f), Amber());

	float Y = CardY + PadY;
	AshfallDraw::Text(C, TEXT("COORDS & OBJECT INSPECTOR"), HeaderFont, FVector2f(CardX + PadX, Y), AmberText());
	const FString KeyHint = TEXT("[F8] Toggle  [Shift+F8] JSON");
	const float HintW = AshfallDraw::Measure(KeyHint, MonoFont).X;
	AshfallDraw::Text(C, KeyHint, MonoFont, FVector2f(CardX + CardW - PadX - HintW, Y + 1.f), Grey());
	Y += HeaderH - 4.f;
	AshfallDraw::Rect(C, FVector2f(CardX + PadX, Y), FVector2f(CardW - PadX * 2.f, 1.f), CyanFaint());
	Y += 6.f;

	for (const FAshfallDebugInspectorLine& Line : Lines)
	{
		if (Line.Kind == EAshfallInspectorLineKind::Section)
		{
			Y += 2.f;
			AshfallDraw::Text(C, Line.Label, MonoFont, FVector2f(CardX + PadX, Y), Cyan());
			const float TitleW = AshfallDraw::Measure(Line.Label, MonoFont).X;
			const float RuleX = CardX + PadX + TitleW + 8.f;
			const float RuleW = FMath::Max(0.f, CardX + CardW - PadX - RuleX);
			if (RuleW > 4.f)
			{
				AshfallDraw::Rect(C, FVector2f(RuleX, Y + 6.f), FVector2f(RuleW, 1.f), WithAlpha(CyanFaint(), 0.65f));
			}
			Y += SectionH - 2.f;
		}
		else
		{
			const FLinearColor ValColor = Line.Kind == EAshfallInspectorLineKind::Muted
				? Grey()
				: (Line.Label == TEXT("Actor") || Line.Label == TEXT("ISM") ? CyanBright() : White());
			AshfallDraw::Text(C, Line.Label, MonoFont, FVector2f(CardX + PadX, Y), Grey());
			const FString FitValue = AshfallDraw::Ellipsize(Line.Value, MonoFont, ValueMaxW);
			AshfallDraw::Text(C, FitValue, MonoFont, FVector2f(CardX + PadX + LabelColW, Y), ValColor);
			Y += RowH;
		}
	}

	if (bShowSaved)
	{
		Y += 4.f;
		const FString FitSaved = AshfallDraw::Ellipsize(SavedNotice, MonoFont, CardW - PadX * 2.f);
		AshfallDraw::Text(C, FitSaved, MonoFont, FVector2f(CardX + PadX, Y), Mint());
	}
}
