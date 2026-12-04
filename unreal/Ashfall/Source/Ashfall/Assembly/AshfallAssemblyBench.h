// A bench in the world (Brann's Steady Hands bench at Salvage, his short-job benches, the fabrication bench, Torr's vest and
// plate-repair benches at Repairs). Placed by the importer step `benches` (Content/Python/ashfall/bench_place.py) at the
// Unity bench root, with one scene component per part (tag "bench.part:<id>") holding that part's meshes, so the parts
// can move. At run time it owns the bench state, the sitting and the verb in hand: it draws the state onto the part
// components, moves the view to the cam_bench_* shots, reads the Bench input map, picks parts and marks on the screen,
// runs the verbs and reports their results to the sitting. Unity counterparts: AssemblyBench (scene side),
// AssemblySession (input side), AssemblyCameraRig (shots only), AssemblyInput.
#pragma once

#include "CoreMinimal.h"
#include "Assembly/AshfallAssemblySession.h"
#include "Assembly/AshfallAssemblyVerbs.h"
#include "Assembly/AshfallBenchInput.h"
#include "Core/AshfallInteractable.h"
#include "GameFramework/Actor.h"
#include "AshfallAssemblyBench.generated.h"

class UCameraComponent;
class USceneComponent;

UCLASS()
class ASHFALL_API AAshfallAssemblyBench : public AActor, public IAshfallInteractable
{
	GENERATED_BODY()
public:
	AAshfallAssemblyBench();

	/** The bench's record in benches.json (Unity object path of the prefab instance, e.g. "Steady Hands bench"). */
	UPROPERTY(EditAnywhere, Category = "Bench") FString InstancePath;
	/** The NPC whose "Use the bench." dialogue action opens it (npc_brann, npc_torr). */
	UPROPERTY(EditAnywhere, Category = "Bench") FName OwnerNpc;
	/** Pressing E at the bench itself opens it too (Unity: the station marker). */
	UPROPERTY(EditAnywhere, Category = "Bench") bool bInteractable = true;

	UPROPERTY(VisibleAnywhere) TObjectPtr<USceneComponent> Root;
	UPROPERTY(VisibleAnywhere) TObjectPtr<UCameraComponent> Lens;

	// IAshfallInteractable
	virtual FText GetInteractionPrompt() const override;
	virtual FVector GetInteractionLocation() const override;
	virtual float GetInteractionRadius() const override { return 220.f; }
	virtual void Interact(class AAshfallCharacter* Instigator) override;

	/** Opens the sitting (the game's modal becomes Assembly). False with the reason as a notice. */
	bool OpenBench(bool bAllowDetached = false);
	/** Loads the bench data now (QA sets the session's first-build override before opening). */
	bool EnsureLoaded() { return LoadData(); }
	void CloseBench(bool bKeep = true);
	bool IsOpen() const { return Session.IsValid() && Session->State() == FAshfallAssemblySession::EPhase::Working; }
	const FString& RecipeCraftId() const { return CraftRecipeId; }
	FString StationId() const { return Layout.IsValid() ? Layout->StationId : FString(); }

	FAshfallAssemblySession* GetSession() { return Session.Get(); }
	FAshfallBenchState* GetState() { return State.Get(); }
	/** For the interface agent's bench HUD: the action line, the cue and its gauge, what is held. */
	FString ActionLine() const;
	FString CueText() const { return Cue; }
	float Gauge() const { return GaugeValue; }
	const FString& HeldPart() const { return HeldPartId; }
	const FString& HeldTool() const { return HeldToolId; }
	const FString& ShotNow() const { return Shot; }
	bool DevShot(const FString& Name);
	TSharedRef<FJsonObject> QaSnapshot() const;

	/** Screen position (pixels, y down) of a Unity bench-space point through the current view; false when behind. */
	bool ToScreen(const FVector& BenchUnity, FVector2D& Out) const;

protected:
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type Reason) override;
	virtual void Tick(float DeltaSeconds) override;

private:
	bool LoadData();
	void DrawState();
	/** Benches laid over the same table (Brann's short jobs over Steady Hands, Torr's plate repair and helmet over the vest):
	 *  only the open one shows its parts; with none open, the main bench does (Unity partsOnlyWhenOpen / covers). */
	bool ShowsParts() const;
	bool IsMainBench() const { return InstancePath == TEXT("Steady Hands bench") || InstancePath.EndsWith(TEXT("Armour bench (vest)")); }
	void RedrawSharedTables();
	FMatrix PartPose(const FString& PartId, int32 Depth = 0) const;
	FMatrix MarkerPose(const FString& MarkerId) const;
	FTransform ToWorld(const FMatrix& BenchUnity) const;
	FVector PointOf(const FMatrix& M) const { return FVector(M.M[0][3], M.M[1][3], M.M[2][3]); }
	void WorkInput(float Dt);
	void Press(const FVector2D& At);
	void StartVerb(const FAshfallAssemblyActionRef& Ref, const FString& MarkerId);
	void TickVerb(float Dt, const struct FAshfallBenchInputFrame& In);
	void UpdateShot(float Dt, bool bSnap = false);
	FString WantedShot() const;
	/** Is a bench point (Unity metres) inside a shot's picture, with a margin (Unity AssemblySession.Sees, 16:9)? */
	bool ShotSees(const FString& Name, const FVector& BenchPoint) const;
	void PlayEvent(const FString& Id) const;
	void PlayLine(const FAshfallBenchLine& Line) const;
	FVector WorkPoint(const FAshfallAssemblyActionRef& Ref, const FString& MarkerId) const;

	TSharedPtr<FAshfallBenchLayout> Layout;
	TSharedPtr<FAshfallAssemblyRecipeData> Recipe;
	TUniquePtr<FAshfallBenchState> State;
	TUniquePtr<FAshfallAssemblySession> Session;
	FAshfallVerbSettings VerbSettings;
	FString CraftRecipeId;
	TMap<FString, TWeakObjectPtr<USceneComponent>> PartComponents;
	/** Poses of parts lying free or in the hand (bench space, Unity metres), by id. */
	TMap<FString, FMatrix> LoosePoses;
	UPROPERTY() TObjectPtr<UAshfallBenchInput> Input;

	// the hand
	FString HeldPartId, HeldToolId, CarryStep, CarryKey;
	TMap<FString, int32> ToolModes;
	/** Bits that changed places (R): bit id -> the part whose as-found seat it now occupies (Unity AssemblyBench.Swap). */
	TMap<FString, FString> SeatAs;
	/** The tool's setting: one of its own modes, or the kind of the bit seated in it (Unity AssemblyPart.Mode). */
	FString ToolMode(const FString& ToolId) const;
	/** R with a tool in the hand: the bit in it changes places with the other bit, or the tool's modes cycle. */
	void SwapBit();
	TUniquePtr<FAshfallAssemblyVerb> Verb;
	FAshfallAssemblyActionRef VerbRef;
	FString VerbMarker;
	TMap<FString, TSet<FString>> MarksHit;
	TMap<FString, TArray<float>> MarkPrecisions;
	FString Focus;
	float AbandonHeld = 0.f;

	// view
	FString Shot, PinnedShot;
	FTransform ShotFrom, ShotTo;
	float ShotBlend = 1.f;
	TWeakObjectPtr<AActor> ViewBefore;
	FString Cue;
	float GaugeValue = -1.f;

	// ---- the hand (Unity SeatVerb): a carried part on a critically damped spring above the bench, turned by the wheel
	// and Q/E, flipped by R, drawn into its place when close and square, pulled in over approach + pull-in seconds
	enum class ECarry : uint8 { None, Free, PullIn };
	ECarry Carry = ECarry::None;
	FAshfallAssemblyActionRef CarryRef;
	FVector CarryPos = FVector::ZeroVector, CarryVel = FVector::ZeroVector;
	FMatrix CarryBase = FMatrix::Identity;
	float CarryYaw = 0.f, PullT = 0.f, ApproachFor = .09f, CarryPrecision = 1.f;
	bool bCarryFlipped = false, bCarryMoved = false;
	FVector CarryFrom = FVector::ZeroVector;
	FMatrix PullFrom = FMatrix::Identity, PullTo = FMatrix::Identity;
	TMap<FString, float> Springs;
	float CarryLift = .085f, YawPerNotch = 15.f, YawPerSecond = 150.f, PullInSeconds = .075f, ApproachSeconds = .09f, SnapMargin = .07f;
	void StartCarry(const FAshfallAssemblyActionRef& Ref);
	void TickCarry(float Dt, const FAshfallBenchInputFrame& In);
	bool TargetPose(const FString& PartId, const FString& Target, FMatrix& OutPose) const;
	bool PointerOnSurface(const FVector2D& Screen, float Lift, FVector& OutBench) const;
	FMatrix SurfaceFrame() const;

	// ---- the view (Unity AssemblyCameraRig): look round (right mouse / Shift + arrows), zoom (Z/C, the wheel with an
	// empty hand), side-step (A/E), G back to the shot; the vise on its swivel (V)
	float OrbitYawNow = 0.f, OrbitPitchNow = 0.f, ZoomNow = 0.f, ShimmyNow = 0.f, ViseYaw = 0.f;
	float OrbitYawMax = 25.f, OrbitPitchMax = 12.f, OrbitPerPixel = .14f, OrbitPerSecond = 45.f, ZoomPerNotch = .14f, ZoomPerSecond = .9f,
		CloseDistance = .34f, ShimmyReach = .5f, ShimmySpeed = .65f;
	FVector2D LastNavigate = FVector2D::ZeroVector;
	void MoveFocus(const FVector2D& Direction);

	// ---- mechanisms driven by their clips (vise jaw, latches, the press lever); renderer components by object path
	TMap<FString, TWeakObjectPtr<USceneComponent>> PathComponents;
	TMap<FString, const FAshfallBenchRendererDef*> RendererDefs;
	TMap<FString, FString> RendererOwner;
	void DrawMechanisms();
	FMatrix Delta(const FAshfallBenchClipTrack& T, float Value, float Length) const;
	bool bDataLoaded = false;
};
