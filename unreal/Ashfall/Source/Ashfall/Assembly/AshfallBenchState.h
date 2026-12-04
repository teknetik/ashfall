// The bench as symbolic state: where every part is (seat, clear, a place id, loose, gone), every mechanism's value,
// every wipe mask, the lamps and the parts hidden while their inputs are not on the bench. Engine-free translation of the
// state half of Unity AssemblyBench (Put, ResetAsFound, Rebuild, ApplyAction, ApplyEffect, SetWaiting, HeldInPlace) and of
// AssemblyWipeMask. The bench actor (AAshfallAssemblyBench) draws this state; tests drive it without a world.
// Layout data: port/export/benches/benches.json (Content/Python/ashfall/bench_unity_export.py), one record per bench.
#pragma once

#include "CoreMinimal.h"
#include "Dom/JsonObject.h"

class FAshfallAssemblyJob;
struct FAshfallAssemblyActionDef;

/** C# AssemblyWipeMask: 16 x 16 cells, 0 as found, 255 clean. */
class ASHFALL_API FAshfallWipeMask
{
public:
	static constexpr int32 N = 16;
	FString Zone;
	TArray<uint8> Cells;
	int32 Cleaned = 0;
	int32 Version = 0;

	explicit FAshfallWipeMask(const FString& InZone = FString()) : Zone(InZone) { Cells.SetNumZeroed(N * N); }
	float Coverage() const { return (float)Cleaned / (N * N); }
	bool Clean(int32 U, int32 V);
	void Fill();
	void Clear();
	/** A share clean, the rest as found, in fixed patches. */
	void Set(float Share);
};

/** One part's layout record (C# AssemblyPart fields the state needs). */
struct ASHFALL_API FAshfallBenchPartDef
{
	FString Id, Label, Kind = TEXT("part"), Material = TEXT("steel"), Mass = TEXT("light"), Item, ParentId, HomePlace, Bit;
	TArray<FString> HeldBy, Tags, Modes;
	bool bHasClear = false;
	bool bActiveInPrefab = true;
	/** Object path inside the bench and local-to-bench matrix (Unity space, row-major). */
	FString Path;
	FMatrix LocalMatrix = FMatrix::Identity;

	bool IsTool() const;
	bool IsBit() const;
	bool IsFixture() const { return Kind == TEXT("fixture"); }
	bool IsFastener() const { return Kind == TEXT("fastener"); }
	bool IsConsumable() const { return Kind == TEXT("consumable"); }
	bool HasTag(const FString& Tag) const { return !Tag.IsEmpty() && (Id == Tag || Tags.Contains(Tag)); }
};

enum class EAshfallBenchMarkerKind : uint8 { Place, Mark, Path, Zone };

struct ASHFALL_API FAshfallBenchMarkerDef
{
	EAshfallBenchMarkerKind Kind = EAshfallBenchMarkerKind::Place;
	FString Id, OwnerPart, Material = TEXT("rubber"), HeldBy, Path;
	TArray<FString> Accepts;
	float HoldAbove = .5f;
	bool bPassive = false;
	FVector Size = FVector(.012);
	FMatrix LocalMatrix = FMatrix::Identity;
	TArray<FVector> PointPositions;
};

/** One animated object of a mechanism's legacy clip (Unity space): keyed local pose against time, its as-found local pose
 *  and its parent's local-to-bench matrix, so the bench can turn the clip into a delta in bench space. */
struct ASHFALL_API FAshfallBenchClipTrack
{
	FString ObjectPath;
	/** 0 rotation (x,y,z,w), 1 position, 2 scale. */
	uint8 Kind = 0;
	TArray<float> Times;
	TArray<FVector4> Values;
	FVector FoundPosition = FVector::ZeroVector, FoundScale = FVector::OneVector;
	FQuat FoundRotation = FQuat::Identity;
	FMatrix ParentBench = FMatrix::Identity;
	FVector4 Sample(float Time) const;
};

struct ASHFALL_API FAshfallBenchRendererDef
{
	FString Path;
	FMatrix LocalMatrix = FMatrix::Identity;
	bool bActive = true;
};

struct ASHFALL_API FAshfallBenchParamDef
{
	FString Id, Path;
	float AsFound = 0.f;
	bool bContinuous = false;
	/** Unity Transform path the mechanism moves, base pose and the move/turn added at value 1 (local, Unity space). */
	FString TargetPath;
	FVector BasePosition = FVector::ZeroVector, BaseEuler = FVector::ZeroVector, Move = FVector::ZeroVector, Turn = FVector::ZeroVector;
	/** A legacy AnimationClip drives it in Unity (not exported: the mechanism stays still in Unreal). */
	bool bHasClip = false;
	TArray<FString> ShownHigh, ShownLow;
	float SwitchAt = .5f;
	/** The clip (vise jaw, latches, the roll): tracks over ClipLength seconds; value v samples time v * ClipLength. */
	TArray<FAshfallBenchClipTrack> ClipTracks;
	float ClipLength = 0.f;
};

struct ASHFALL_API FAshfallBenchLampDef
{
	FString Part;
	FLinearColor Color = FLinearColor(0, 1, 1);
	float AsFound = 1.f;
};

/** One bench prefab instance (benches.json record). */
struct ASHFALL_API FAshfallBenchLayout
{
	FString Prefab, InstancePath, RootName, StationId, RecipeAssetPath, AudioTableAssetPath;
	FString ToolStore = TEXT("tools.roll"), ToolPrefix = TEXT("tools."), Holder = TEXT("fixtures.vise"), TestBoard = TEXT("fixtures.board/"),
		Schematic = TEXT("fixtures.schematic"), WorkSurface = TEXT("fixtures.worksurface"), AxisTool = TEXT("tools.screwdriver");
	FString SurfacePath, HolderSwivel = TEXT("fixtures.vise_swivel");
	/** The work surface's local-to-bench matrix (its up is the bench normal); identity when absent. */
	FMatrix SurfaceMatrix = FMatrix::Identity;
	TArray<FAshfallBenchRendererDef> Renderers;
	FVector2D Reach = FVector2D(1.08, .6);
	TArray<FString> WipeIds;
	TArray<FAshfallBenchPartDef> Parts;
	TArray<FAshfallBenchMarkerDef> Markers;
	TArray<FAshfallBenchParamDef> Params;
	TArray<FAshfallBenchLampDef> Lamps;
	/** cam_bench_* shots: name -> local matrix and vertical fov. */
	TMap<FString, TPair<FMatrix, float>> Cameras;
	/** Bench root in the world, Unity space (row-major); identity when unknown. */
	FMatrix RootWorld = FMatrix::Identity;
	bool bHasRootWorld = false;
	/** AssemblySession fields that matter for shared tables (partsOnlyWhenOpen, secondary). */
	bool bPartsOnlyWhenOpen = false;

	const FAshfallBenchPartDef* Part(const FString& Id) const;
	const FAshfallBenchMarkerDef* Marker(const FString& Id) const;
	const FAshfallBenchParamDef* Param(const FString& Id) const;

	static bool FromJsonObject(const TSharedPtr<FJsonObject>& Object, FAshfallBenchLayout& Out, FString& OutError);
	/** Every record of benches.json; the file is Content/Ashfall/Data/Json/benches/benches.json. */
	static bool LoadAll(const FString& Path, TArray<FAshfallBenchLayout>& Out, FString& OutError);
	static FString DataPath();
};

class ASHFALL_API FAshfallBenchState
{
public:
	explicit FAshfallBenchState(TSharedRef<const FAshfallBenchLayout> InLayout);
	const FAshfallBenchLayout& Layout() const { return *LayoutRef; }

	/** "seat", "clear", a place id, "loose", "held", "gone". */
	FString Place(const FString& PartId) const { return Places.FindRef(PartId); }
	bool Active(const FString& PartId) const { return !Hidden.Contains(PartId) && Place(PartId) != TEXT("gone"); }
	bool OnParent(const FString& PartId) const { const FString P = Place(PartId); return P == TEXT("seat") || P == TEXT("clear"); }
	float ParamValue(const FString& Id) const { const float* V = Params.Find(Id); return V ? *V : 0.f; }
	bool HasParam(const FString& Id) const { return Params.Contains(Id); }
	float Lamp(const FString& PartId) const { return Lamps.FindRef(PartId); }
	FAshfallWipeMask* Wipe(const FString& ZoneId);
	const TMap<FString, FAshfallWipeMask>& Wipes() const { return WipeMasks; }
	const TMap<FString, FString>& AllPlaces() const { return Places; }
	const TArray<FString>& Waiting() const { return WaitingSpecs; }
	bool IsWaiting(const FString& PartId) const;
	/** Raised for every change: kind ("place", "param", "wipe", "lamp", "shown") and id. */
	TMulticastDelegate<void(const FString&, const FString&)> Changed;

	void Put(const FString& PartId, const FString& Target);
	void SetParam(const FString& Id, float Value);
	bool SetLamp(const FString& PartId, float Level);
	void ResetAsFound();
	void Rebuild(const FAshfallAssemblyJob* Job);
	void ApplyAction(const FAshfallAssemblyActionDef& A);
	bool ApplyEffect(const FString& Effect);
	void SetWaiting(const TArray<FString>& Specs);
	/** The first thing still holding a part in place: a seated part (OutBlocker) or a latch still home (OutLatch). */
	bool HeldInPlace(const FString& PartId, FString& OutBlocker, FString& OutLatch) const;
	/** The mechanism clamping a part where it lies (the closed vise), or empty. */
	FString ClampOn(const FString& PartId) const;
	FString Tool(const FString& IdOrTag) const;

	/** Effects that named something the bench does not have (C# logs a warning; kept for QA). */
	TArray<FString> Unknown;

private:
	TSharedRef<const FAshfallBenchLayout> LayoutRef;
	TMap<FString, FString> Places;
	TMap<FString, float> Params;
	TMap<FString, float> Lamps;
	TMap<FString, FAshfallWipeMask> WipeMasks;
	TArray<FString> WaitingSpecs;
	TSet<FString> Hidden;
	void HideWaiting();
};
