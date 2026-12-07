// Automation tests for the Coordinate & Object Inspector overlay (FAshfallDebugInspectorMath, toggle defaults,
// overlay formatting, and JSON snapshot serialization) without requiring a GPU window or game world.
#include "Tests/AshfallTestHelpers.h"

#if WITH_DEV_AUTOMATION_TESTS

#include "Core/AshfallUnitySpace.h"
#include "Dom/JsonObject.h"
#include "Misc/DateTime.h"
#include "Misc/Paths.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"
#include "UI/AshfallDebugInspectorWidget.h"
#include "UI/AshfallUiSubsystem.h"
#include "UObject/Package.h"

namespace AshfallDebugInspectorTests
{
	FAshfallDebugInspectorSnapshot MakeSampleSnapshot(bool bWithHit = true)
	{
		FAshfallDebugInspectorSnapshot Snap;
		Snap.TimestampIso = TEXT("2026-12-05T22:55:01.000Z");
		Snap.TraceDistanceCm = 25000.f;

		Snap.CameraPosCm = FVector(1234.5, -567.8, 185.0);
		Snap.CameraRotDeg = FRotator(-12.3, 90.0, 0.0);
		Snap.CameraHorizontalFovDeg = 90.f;
		Snap.CameraVerticalFovDeg = 58.7f;
		Snap.bPhotoMode = true;
		Snap.DistrictOrRegion = TEXT("EAST GATE");
		Snap.ClockHour = 17.5f;
		Snap.bClockPaused = true;
		Snap.Weather = TEXT("GUSTING");
		Snap.Fps = 60.0f;
		Snap.FrameMs = 16.67f;
		Snap.GpuMs = 8.42f;

		Snap.bHasPlayer = true;
		Snap.PlayerPosCm = FVector(1100.0, -540.0, 90.0);
		Snap.PlayerUeYawDeg = 90.f;
		Snap.PlayerUnityYawDeg = FAshfallDebugInspectorMath::UnrealYawToUnity(90.f);
		Snap.PlayerUnityPosM = FAshfallDebugInspectorMath::UnrealToUnity(Snap.PlayerPosCm);

		Snap.bHasHit = bWithHit;
		if (bWithHit)
		{
			Snap.ActorLabel = TEXT("WardPerimeterWall_01");
			Snap.ActorName = TEXT("StaticMeshActor_12");
			Snap.ActorClass = TEXT("StaticMeshActor");
			Snap.ComponentName = TEXT("InstancedStaticMeshComponent0");
			Snap.ComponentClass = TEXT("InstancedStaticMeshComponent");
			Snap.Mobility = TEXT("Static");
			Snap.MeshPath = TEXT("/Game/Ashfall/Ported/Meshes/SM_WardWall.SM_WardWall");
			Snap.bIsInstancedMesh = true;
			Snap.IsmInstanceIndex = 42;
			Snap.IsmInstanceCount = 318;
			Snap.IsmInstancePosCm = FVector(1500.0, -400.0, 0.0);
			Snap.IsmInstanceRotDeg = FRotator(0.0, 90.0, 0.0);
			Snap.MaterialPaths = {
				TEXT("/Game/Ashfall/Materials/MI_WallConcrete.MI_WallConcrete"),
				TEXT("/Game/Ashfall/Materials/MI_WallTrim.MI_WallTrim")
			};
			Snap.ActorPosCm = FVector(1400.0, -400.0, 0.0);
			Snap.ActorRotDeg = FRotator(0.0, 90.0, 0.0);
			Snap.ActorScale = FVector(1.0, 1.0, 1.0);
			Snap.BoundsCm = FVector(400.0, 40.0, 350.0);
			Snap.HitPosCm = FVector(1490.0, -400.0, 145.0);
			Snap.HitNormal = FVector(-1.0, 0.0, 0.0);
			Snap.HitDistanceM = 4.82f;
			Snap.PhysMatName = TEXT("PM_Concrete");
			Snap.ActorTags = { TEXT("wall"), TEXT("perimeter") };
		}
		return Snap;
	}

	bool ContainsSubstring(const TArray<FString>& Lines, const TCHAR* Needle)
	{
		for (const FString& Line : Lines)
		{
			if (Line.Contains(Needle, ESearchCase::CaseSensitive))
			{
				return true;
			}
		}
		return false;
	}
}

using namespace AshfallDebugInspectorTests;

IMPLEMENT_SIMPLE_AUTOMATION_TEST(
	FAshfallDebugInspectorMathTest,
	"Ashfall.DebugInspector.MathFormatsCoordsClockAndPaths",
	AshfallTests::Flags)
bool FAshfallDebugInspectorMathTest::RunTest(const FString&)
{
	const FVector UeCm(1200.0, -450.0, 180.0);
	const FVector ExpectedUnity = FAshfallUnitySpace::PositionToUnity(UeCm);
	TestTrue(TEXT("UnrealToUnity matches FAshfallUnitySpace::PositionToUnity"),
		FAshfallDebugInspectorMath::UnrealToUnity(UeCm).Equals(ExpectedUnity, 1e-4));
	TestEqual(TEXT("UnrealYawToUnity 90 -> 0"), FAshfallDebugInspectorMath::UnrealYawToUnity(90.f), 0.f, 1e-4f);

	TestEqualSensitive(TEXT("FormatVectorCm"),
		FAshfallDebugInspectorMath::FormatVectorCm(FVector(10.26, -20.5, 30.0)),
		FString(TEXT("(10.3, -20.5, 30.0) cm")));
	TestEqualSensitive(TEXT("FormatVectorMetres"),
		FAshfallDebugInspectorMath::FormatVectorMetres(FVector(-12.0, 1.8, -4.5)),
		FString(TEXT("(-12.00, 1.80, -4.50) m")));
	TestEqualSensitive(TEXT("FormatRotatorDeg"),
		FAshfallDebugInspectorMath::FormatRotatorDeg(FRotator(-12.3, 90.0, 0.0)),
		FString(TEXT("P -12.3  Y 90.0  R 0.0 deg")));
	TestEqualSensitive(TEXT("FormatBoundsCm"),
		FAshfallDebugInspectorMath::FormatBoundsCm(FVector(400.0, 40.0, 350.0)),
		FString(TEXT("400.0 x 40.0 x 350.0 cm")));

	TestEqualSensitive(TEXT("FormatClock 17.5 -> 17:30"), FAshfallDebugInspectorMath::FormatClock(17.5f), FString(TEXT("17:30")));
	TestEqualSensitive(TEXT("FormatClock 24 -> 00:00"), FAshfallDebugInspectorMath::FormatClock(24.f), FString(TEXT("00:00")));
	TestEqualSensitive(TEXT("FormatClock -1 -> 23:00"), FAshfallDebugInspectorMath::FormatClock(-1.f), FString(TEXT("23:00")));

	TestEqualSensitive(TEXT("Mobility Static"), FAshfallDebugInspectorMath::MobilityToString(EComponentMobility::Static), FString(TEXT("Static")));
	TestEqualSensitive(TEXT("Mobility Stationary"), FAshfallDebugInspectorMath::MobilityToString(EComponentMobility::Stationary), FString(TEXT("Stationary")));
	TestEqualSensitive(TEXT("Mobility Movable"), FAshfallDebugInspectorMath::MobilityToString(EComponentMobility::Movable), FString(TEXT("Movable")));

	TestEqualSensitive(TEXT("Region The Ward"), FAshfallDebugInspectorMath::RegionFallbackForUnreal(FVector(0.0, 0.0, 0.0)), FString(TEXT("The Ward")));
	TestEqualSensitive(TEXT("Region Outer Berms"), FAshfallDebugInspectorMath::RegionFallbackForUnreal(FVector(6500.0, 0.0, 0.0)), FString(TEXT("Outer Berms")));

	const FString LongPath = TEXT("/Game/Ashfall/Ported/Props/VeryLongFolderName/SM_VeryDetailedAssetName.SM_VeryDetailedAssetName");
	const FString Trimmed = FAshfallDebugInspectorMath::TrimAssetPath(LongPath, 32);
	TestTrue(TEXT("Trimmed path starts with ellipsis"), Trimmed.StartsWith(TEXT("...")));
	TestEqual(TEXT("Trimmed path honors max chars"), Trimmed.Len(), 32);
	TestTrue(TEXT("Trimmed path keeps tail"), Trimmed.EndsWith(TEXT("SM_VeryDetailedAssetName")));

	const FDateTime Stamp(2026, 12, 5, 22, 55, 1, 250);
	const FString Filename = FAshfallDebugInspectorMath::BuildSnapshotFilename(Stamp);
	TestEqualSensitive(TEXT("Snapshot filename"), Filename, FString(TEXT("inspect-20261205-225501-250.json")));
	const FString FullPath = FAshfallDebugInspectorMath::BuildSnapshotFilePath(Stamp);
	TestEqualSensitive(TEXT("Snapshot full path"), FullPath, FPaths::Combine(FPaths::ProjectSavedDir(), TEXT("Inspector"), Filename));

	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(
	FAshfallDebugInspectorLinesTest,
	"Ashfall.DebugInspector.OverlayLinesRenderCameraPlayerAndIsmTarget",
	AshfallTests::Flags)
bool FAshfallDebugInspectorLinesTest::RunTest(const FString&)
{
	const FAshfallDebugInspectorSnapshot HitSnap = MakeSampleSnapshot(true);
	const TArray<FString> Lines = FAshfallDebugInspectorMath::FormatOverlayLines(HitSnap);

	TestTrue(TEXT("Has FPS/GPU line"), ContainsSubstring(Lines, TEXT("60.0 FPS (16.67 ms | GPU 8.42 ms)")));
	TestTrue(TEXT("Has District/Clock/Weather/Photo"), ContainsSubstring(Lines, TEXT("EAST GATE  |  17:30 [PAUSED]  |  GUSTING  |  PHOTO")));
	TestTrue(TEXT("Has Camera UE Pos"), ContainsSubstring(Lines, TEXT("UE Pos: (1234.5, -567.8, 185.0) cm")));
	TestTrue(TEXT("Has Camera FOV"), ContainsSubstring(Lines, TEXT("FOV 90.0°H (58.7°V)")));
	TestTrue(TEXT("Has Player Unity Coords"), ContainsSubstring(Lines, TEXT("Unity: (-11.00, 0.90, -5.40) m")));
	TestTrue(TEXT("Has Actor Label & Class"), ContainsSubstring(Lines, TEXT("WardPerimeterWall_01 (StaticMeshActor_12)  [StaticMeshActor]")));
	TestTrue(TEXT("Has Comp & Mobility"), ContainsSubstring(Lines, TEXT("InstancedStaticMeshComponent0  (InstancedStaticMeshComponent | Static)")));
	TestTrue(TEXT("Has Mesh Path"), ContainsSubstring(Lines, TEXT("SM_WardWall.SM_WardWall")));
	TestTrue(TEXT("Has ISM Index"), ContainsSubstring(Lines, TEXT("#42 / 318")));
	TestTrue(TEXT("Has Material 0"), ContainsSubstring(Lines, TEXT("Mat[0]: /Game/Ashfall/Materials/MI_WallConcrete.MI_WallConcrete")));
	TestTrue(TEXT("Has Material 1"), ContainsSubstring(Lines, TEXT("Mat[1]: /Game/Ashfall/Materials/MI_WallTrim.MI_WallTrim")));
	TestTrue(TEXT("Has Bounds"), ContainsSubstring(Lines, TEXT("Bounds: 400.0 x 40.0 x 350.0 cm")));
	TestTrue(TEXT("Has Hit Distance & PhysMat"), ContainsSubstring(Lines, TEXT("4.82 m  |  PhysMat: PM_Concrete")));
	TestTrue(TEXT("Has Tags"), ContainsSubstring(Lines, TEXT("Tags: wall, perimeter")));

	const FAshfallDebugInspectorSnapshot MissSnap = MakeSampleSnapshot(false);
	const TArray<FString> MissLines = FAshfallDebugInspectorMath::FormatOverlayLines(MissSnap);
	TestTrue(TEXT("Miss shows NO HIT"), ContainsSubstring(MissLines, TEXT("NO HIT within trace range")));
	TestFalse(TEXT("Miss omits ISM"), ContainsSubstring(MissLines, TEXT("ISM:")));

	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(
	FAshfallDebugInspectorToggleTest,
	"Ashfall.DebugInspector.ToggleStateAndSubsystemDefaults",
	AshfallTests::Flags)
bool FAshfallDebugInspectorToggleTest::RunTest(const FString&)
{
	FAshfallDebugInspectorState State;
	TestFalse(TEXT("Inspector state defaults OFF"), State.IsEnabled());
	TestEqual(TEXT("Default trace distance 25000 cm"), State.TraceDistanceCm, 25000.f);
	TestTrue(TEXT("Toggle turns ON"), State.Toggle());
	TestTrue(TEXT("IsEnabled true"), State.IsEnabled());
	TestFalse(TEXT("Toggle turns OFF"), State.Toggle());
	State.SetTraceDistanceCm(100.f);
	TestEqual(TEXT("Trace distance clamps min"), State.TraceDistanceCm, FAshfallDebugInspectorState::MinTraceDistanceCm);
	State.SetTraceDistanceCm(999999.f);
	TestEqual(TEXT("Trace distance clamps max"), State.TraceDistanceCm, FAshfallDebugInspectorState::MaxTraceDistanceCm);

	const UAshfallDebugInspectorWidget* WidgetCdo = GetDefault<UAshfallDebugInspectorWidget>();
	TestNotNull(TEXT("Widget CDO exists"), WidgetCdo);
	if (WidgetCdo)
	{
		TestFalse(TEXT("Widget CDO defaults OFF"), WidgetCdo->IsInspectorEnabled());
		TestEqual(TEXT("Widget CDO default trace distance"), WidgetCdo->GetTraceDistanceCm(), 25000.f);
	}

	UAshfallUiSubsystem* UiSub = NewObject<UAshfallUiSubsystem>(GetTransientPackage(), NAME_None, RF_Transient);
	TestNotNull(TEXT("Transient UiSubsystem created"), UiSub);
	if (UiSub)
	{
		TestFalse(TEXT("UiSubsystem defaults inspector OFF"), UiSub->IsDebugInspectorOpen());
		TestEqual(TEXT("UiSubsystem default trace distance"), UiSub->GetDebugInspectorTraceDistanceCm(), 25000.f);
		UiSub->ToggleDebugInspector();
		TestTrue(TEXT("UiSubsystem ToggleDebugInspector turns ON"), UiSub->IsDebugInspectorOpen());
		UiSub->SetDebugInspectorOpen(false);
		TestFalse(TEXT("UiSubsystem SetDebugInspectorOpen turns OFF"), UiSub->IsDebugInspectorOpen());
		UiSub->SetDebugInspectorTraceDistanceCm(50000.f);
		TestEqual(TEXT("UiSubsystem trace distance updated"), UiSub->GetDebugInspectorTraceDistanceCm(), 50000.f);
	}

	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(
	FAshfallDebugInspectorJsonTest,
	"Ashfall.DebugInspector.JsonSnapshotSerializationAndRoundTrip",
	AshfallTests::Flags)
bool FAshfallDebugInspectorJsonTest::RunTest(const FString&)
{
	const FAshfallDebugInspectorSnapshot Snap = MakeSampleSnapshot(true);
	const FString JsonStr = FAshfallDebugInspectorMath::ToJsonString(Snap);
	TestFalse(TEXT("JSON string non-empty"), JsonStr.IsEmpty());

	TSharedPtr<FJsonObject> Parsed;
	const TSharedRef<TJsonReader<>> Reader = TJsonReaderFactory<>::Create(JsonStr);
	TestTrue(TEXT("JSON parses cleanly"), FJsonSerializer::Deserialize(Reader, Parsed) && Parsed.IsValid());
	if (!Parsed.IsValid())
	{
		return false;
	}

	TestEqualSensitive(TEXT("timestamp"), Parsed->GetStringField(TEXT("timestamp")), Snap.TimestampIso);
	TestEqual(TEXT("traceDistanceCm"), Parsed->GetNumberField(TEXT("traceDistanceCm")), 25000.0, 1e-3);

	const TSharedPtr<FJsonObject>* EnvPtr = nullptr;
	TestTrue(TEXT("environment object"), Parsed->TryGetObjectField(TEXT("environment"), EnvPtr) && EnvPtr && EnvPtr->IsValid());
	if (EnvPtr && EnvPtr->IsValid())
	{
		const TSharedPtr<FJsonObject>& Env = *EnvPtr;
		TestEqualSensitive(TEXT("district"), Env->GetStringField(TEXT("district")), FString(TEXT("EAST GATE")));
		TestEqualSensitive(TEXT("clockText"), Env->GetStringField(TEXT("clockText")), FString(TEXT("17:30")));
		TestEqualSensitive(TEXT("weather"), Env->GetStringField(TEXT("weather")), FString(TEXT("GUSTING")));
		TestEqual(TEXT("gpuMs"), Env->GetNumberField(TEXT("gpuMs")), 8.42, 1e-2);
	}

	const TSharedPtr<FJsonObject>* CamPtr = nullptr;
	TestTrue(TEXT("camera object"), Parsed->TryGetObjectField(TEXT("camera"), CamPtr) && CamPtr && CamPtr->IsValid());
	if (CamPtr && CamPtr->IsValid())
	{
		TestTrue(TEXT("photoMode"), (*CamPtr)->GetBoolField(TEXT("photoMode")));
		TestEqual(TEXT("fovDeg"), (*CamPtr)->GetNumberField(TEXT("fovDeg")), 90.0, 1e-3);
	}

	const TSharedPtr<FJsonObject>* PlayerPtr = nullptr;
	TestTrue(TEXT("player object"), Parsed->TryGetObjectField(TEXT("player"), PlayerPtr) && PlayerPtr && PlayerPtr->IsValid());
	if (PlayerPtr && PlayerPtr->IsValid())
	{
		const TSharedPtr<FJsonObject>& Player = *PlayerPtr;
		TestTrue(TEXT("player.valid"), Player->GetBoolField(TEXT("valid")));
		const TArray<TSharedPtr<FJsonValue>>* UnityPos = nullptr;
		if (TestTrue(TEXT("unityPosM array"), Player->TryGetArrayField(TEXT("unityPosM"), UnityPos) && UnityPos))
		{
			TestEqual(TEXT("unityPosM len"), UnityPos->Num(), 3);
			if (UnityPos->Num() == 3)
			{
				TestEqual(TEXT("unityPosM.x"), (*UnityPos)[0]->AsNumber(), -11.0, 1e-3);
				TestEqual(TEXT("unityPosM.y"), (*UnityPos)[1]->AsNumber(), 0.9, 1e-3);
				TestEqual(TEXT("unityPosM.z"), (*UnityPos)[2]->AsNumber(), -5.4, 1e-3);
			}
		}
	}

	const TSharedPtr<FJsonObject>* TargetPtr = nullptr;
	TestTrue(TEXT("target object"), Parsed->TryGetObjectField(TEXT("target"), TargetPtr) && TargetPtr && TargetPtr->IsValid());
	if (TargetPtr && TargetPtr->IsValid())
	{
		const TSharedPtr<FJsonObject>& Target = *TargetPtr;
		TestTrue(TEXT("target.hit"), Target->GetBoolField(TEXT("hit")));
		TestEqualSensitive(TEXT("target.actorLabel"), Target->GetStringField(TEXT("actorLabel")), FString(TEXT("WardPerimeterWall_01")));
		TestEqualSensitive(TEXT("target.meshPath"), Target->GetStringField(TEXT("meshPath")), FString(TEXT("/Game/Ashfall/Ported/Meshes/SM_WardWall.SM_WardWall")));
		TestTrue(TEXT("target.isInstancedMesh"), Target->GetBoolField(TEXT("isInstancedMesh")));
		TestEqual(TEXT("target.ismInstanceIndex"), Target->GetIntegerField(TEXT("ismInstanceIndex")), 42);
		TestEqual(TEXT("target.ismInstanceCount"), Target->GetIntegerField(TEXT("ismInstanceCount")), 318);
		TestEqual(TEXT("target.materials count"), Target->GetArrayField(TEXT("materials")).Num(), 2);
		TestEqual(TEXT("target.distanceM"), Target->GetNumberField(TEXT("distanceM")), 4.82, 1e-2);
		TestEqualSensitive(TEXT("target.physMat"), Target->GetStringField(TEXT("physMat")), FString(TEXT("PM_Concrete")));
		TestEqual(TEXT("target.tags count"), Target->GetArrayField(TEXT("tags")).Num(), 2);
	}

	// Miss snapshot with unavailable GPU timing
	FAshfallDebugInspectorSnapshot MissSnap = MakeSampleSnapshot(false);
	MissSnap.GpuMs = -1.f;
	const TSharedRef<FJsonObject> MissObj = FAshfallDebugInspectorMath::ToJsonObject(MissSnap);
	TestTrue(TEXT("miss gpuMs is null"), MissObj->GetObjectField(TEXT("environment"))->HasTypedField<EJson::Null>(TEXT("gpuMs")));
	TestFalse(TEXT("miss target.hit is false"), MissObj->GetObjectField(TEXT("target"))->GetBoolField(TEXT("hit")));

	return true;
}

#endif
