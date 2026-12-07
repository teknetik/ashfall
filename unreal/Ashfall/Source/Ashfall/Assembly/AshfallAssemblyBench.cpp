#include "Assembly/AshfallAssemblyBench.h"

#include "Camera/CameraComponent.h"
#include "Components/SceneComponent.h"
#include "Core/AshfallUnitySpace.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Game/AshfallJson.h"
#include "Game/AshfallSessionSubsystem.h"
#include "Interact/AshfallInteractHooks.h"
#include "GameFramework/PlayerController.h"
#include "Kismet/GameplayStatics.h"
#include "Misc/Paths.h"
#include "Player/AshfallPlayerController.h"
#include "Sound/SoundBase.h"

DEFINE_LOG_CATEGORY_STATIC(LogAshfallBench, Log, All);

namespace
{
	FMatrix Mul(const FMatrix& A, const FMatrix& B)
	{
		FMatrix R;
		for (int32 r = 0; r < 4; ++r) for (int32 c = 0; c < 4; ++c) { double S = 0; for (int32 k = 0; k < 4; ++k) S += A.M[r][k] * B.M[k][c]; R.M[r][c] = S; }
		return R;
	}
	FMatrix Translate(const FVector& T) { FMatrix M = FMatrix::Identity; M.M[0][3] = T.X; M.M[1][3] = T.Y; M.M[2][3] = T.Z; return M; }
	FVector Apply(const FMatrix& M, const FVector& P) { return FVector(M.M[0][0] * P.X + M.M[0][1] * P.Y + M.M[0][2] * P.Z + M.M[0][3], M.M[1][0] * P.X + M.M[1][1] * P.Y + M.M[1][2] * P.Z + M.M[1][3], M.M[2][0] * P.X + M.M[2][1] * P.Y + M.M[2][2] * P.Z + M.M[2][3]); }

	FMatrix RotY(float Degrees)
	{
		// rotation about Unity +Y (the bench up in bench space), column-vector convention
		const double R = FMath::DegreesToRadians(Degrees), C = FMath::Cos(R), S = FMath::Sin(R);
		FMatrix M = FMatrix::Identity;
		M.M[0][0] = C; M.M[0][2] = S; M.M[2][0] = -S; M.M[2][2] = C;
		return M;
	}
	FMatrix RotX180()
	{
		FMatrix M = FMatrix::Identity;
		M.M[1][1] = -1.0; M.M[2][2] = -1.0;
		return M;
	}
	FMatrix TRS(const FVector& T, const FQuat& Q, const FVector& S)
	{
		const double x = Q.X, y = Q.Y, z = Q.Z, w = Q.W;
		const double R[3][3] = { { 1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w) },
			{ 2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w) },
			{ 2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y) } };
		FMatrix M = FMatrix::Identity;
		for (int32 r = 0; r < 3; ++r) { for (int32 c2 = 0; c2 < 3; ++c2) M.M[r][c2] = R[r][c2] * S[c2]; }
		M.M[0][3] = T.X; M.M[1][3] = T.Y; M.M[2][3] = T.Z;
		return M;
	}
	FMatrix About(const FMatrix& Rot, const FVector& Pivot) { return Mul(Mul(Translate(Pivot), Rot), Translate(-Pivot)); }

	/** Unity asset path of a clip -> SoundWave object path (port/README.md section 5). */
	FString SoundPath(const FString& Unity)
	{
		FString P = Unity;
		FString Prefix = TEXT("/Game/Ashfall/Ported/Audio/");
		if (P.StartsWith(TEXT("Assets/AthenHill/Audio/"))) P = P.Mid(23);
		else if (P.StartsWith(TEXT("Assets/AthenHill/"))) { P = P.Mid(17); Prefix += TEXT("_Other/"); }
		P = FPaths::SetExtension(P, FString());
		if (P.EndsWith(TEXT("."))) P.LeftChopInline(1);
		for (TCHAR& C : P) if (!(FChar::IsAlnum(C) || C == TEXT('_') || C == TEXT('/'))) C = TEXT('_');
		const FString Name = FPaths::GetCleanFilename(P);
		return Prefix + P + TEXT(".") + Name;
	}
}

AAshfallAssemblyBench::AAshfallAssemblyBench()
{
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.bStartWithTickEnabled = true;
	Root = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	SetRootComponent(Root);
	Lens = CreateDefaultSubobject<UCameraComponent>(TEXT("Lens"));
	Lens->SetupAttachment(Root);
	Lens->SetAutoActivate(false);
}

// ------------------------------------------------------------------------------------------------------------- data
bool AAshfallAssemblyBench::LoadData()
{
	if (bDataLoaded) return true;
	FString Error;
	TArray<FAshfallBenchLayout> All;
	if (!FAshfallBenchLayout::LoadAll(FAshfallBenchLayout::DataPath(), All, Error)) { UE_LOG(LogAshfallBench, Error, TEXT("%s: benches.json: %s"), *GetName(), *Error); return false; }
	const FAshfallBenchLayout* Mine = All.FindByPredicate([&](const FAshfallBenchLayout& L) { return L.InstancePath == InstancePath; });
	if (!Mine) { UE_LOG(LogAshfallBench, Error, TEXT("%s: no bench '%s' in benches.json"), *GetName(), *InstancePath); return false; }
	Layout = MakeShared<FAshfallBenchLayout>(*Mine);
	const FString RecipeId = FPaths::GetBaseFilename(Layout->RecipeAssetPath);
	Recipe = MakeShared<FAshfallAssemblyRecipeData>();
	if (!FAshfallAssemblyRecipeData::LoadFile(FAshfallAssemblyRecipeData::DataPath(RecipeId), *Recipe, Error)) { UE_LOG(LogAshfallBench, Error, TEXT("%s: recipe %s: %s"), *GetName(), *RecipeId, *Error); return false; }
	CraftRecipeId = Recipe->CraftRecipeId;
	State = MakeUnique<FAshfallBenchState>(Layout.ToSharedRef());
	UAshfallSessionSubsystem* Sub = UAshfallSessionSubsystem::Get(this);
	FAshfallCraftingModel* Crafting = Sub ? Sub->GetCore().Crafting() : nullptr;
	Session = MakeUnique<FAshfallAssemblySession>(Recipe.ToSharedRef(), Crafting, State.Get());
	Session->StationId = Layout->StationId;
	const FString Json = FPaths::Combine(FPaths::ProjectContentDir(), TEXT("Ashfall/Data/Json/assembly"));
	Session->Settings.LoadFile(Json / TEXT("AssemblySettings.json"), Error);
	VerbSettings.LoadFile(Json / TEXT("AssemblySettings.json"), Error);
	// the voice lines: the bench's own table (Torr's benches have theirs) and each job's audio asset
	// the bench's own table first (Torr's benches speak with Torr's lines), then the job's audio asset
	for (const FString& Table : { FPaths::GetBaseFilename(Layout->AudioTableAssetPath), RecipeId + TEXT("_audio") })
		if (!Table.IsEmpty() && FPaths::FileExists(Json / (Table + TEXT(".json")))) Session->Lines.LoadFile(Json / (Table + TEXT(".json")), Error);
	if (!Recipe->OpeningJob.IsEmpty())
	{
		const TSharedRef<FAshfallAssemblyRecipeData> Opening = MakeShared<FAshfallAssemblyRecipeData>();
		if (FAshfallAssemblyRecipeData::LoadFile(FAshfallAssemblyRecipeData::DataPath(Recipe->OpeningJob), *Opening, Error)) Session->OpeningRecipe = Opening;
	}
	Session->OnLine.AddLambda([this](const FAshfallBenchLine& Line) { PlayLine(Line); });
	Session->OnNotice.AddLambda([this](const FString& Text)
	{
		UE_LOG(LogAshfallBench, Log, TEXT("%s: %s"), *InstancePath, *Text);
		if (!Session->Detached())
		{
			if (UAshfallSessionSubsystem* SessionSub = UAshfallSessionSubsystem::Get(this)) SessionSub->GetCore().Notify(Text, TEXT("Workbench"));
		}
	});
	Session->OnHint.AddLambda([this](int32 Level, const FAshfallAssemblyActionRef&)
	{
		const double Now = GetWorld() ? GetWorld()->GetTimeSeconds() : 0.0;
		HintPulseUntil = Now + FMath::Max(2.5, double(Session->Settings.GhostSeconds));
	});
	// the part components the importer made
	TArray<USceneComponent*> Comps;
	GetComponents<USceneComponent>(Comps);
	for (USceneComponent* C : Comps)
		for (const FName& Tag : C->ComponentTags)
		{
			const FString T = Tag.ToString();
			if (T.StartsWith(TEXT("bench.part:"))) PartComponents.Add(T.Mid(11), C);
		}
	for (USceneComponent* C : Comps)
		for (const FName& Tag : C->ComponentTags)
		{
			const FString T = Tag.ToString();
			if (T.StartsWith(TEXT("bench.path:"))) PathComponents.Add(T.Mid(11), C);
		}
	for (const FAshfallBenchRendererDef& R : Layout->Renderers)
	{
		RendererDefs.Add(R.Path, &R);
		FString Best; int32 BestLen = -1;
		for (const FAshfallBenchPartDef& P : Layout->Parts)
			if ((R.Path == P.Path || R.Path.StartsWith(P.Path + TEXT("/"))) && P.Path.Len() > BestLen) { Best = P.Id; BestLen = P.Path.Len(); }
		RendererOwner.Add(R.Path, Best);
	}
	{
		TSharedPtr<FJsonObject> S;
		if (AshfallJson::LoadObjectFile(Json / TEXT("AssemblySettings.json"), S, Error))
		{
			auto N = [&](const TCHAR* F, float& V) { V = (float)AshfallJson::GetNumber(S, F, V); };
			for (const TCHAR* Mass : { TEXT("Tiny"), TEXT("Light"), TEXT("Medium"), TEXT("Heavy") }) Springs.Add(FString(Mass).ToLower(), (float)AshfallJson::GetNumber(S, *(FString(TEXT("spring")) + Mass), 20));
			N(TEXT("carryLift"), CarryLift); N(TEXT("yawPerNotch"), YawPerNotch); N(TEXT("yawPerSecond"), YawPerSecond); N(TEXT("pullInSeconds"), PullInSeconds);
			N(TEXT("approachSeconds"), ApproachSeconds); N(TEXT("snapMargin"), SnapMargin); N(TEXT("orbitYaw"), OrbitYawMax); N(TEXT("orbitPitch"), OrbitPitchMax);
			N(TEXT("orbitPerPixel"), OrbitPerPixel); N(TEXT("orbitPerSecond"), OrbitPerSecond); N(TEXT("zoomPerNotch"), ZoomPerNotch); N(TEXT("zoomPerSecond"), ZoomPerSecond);
			N(TEXT("closeDistance"), CloseDistance); N(TEXT("shimmyReach"), ShimmyReach); N(TEXT("shimmySpeed"), ShimmySpeed);
		}
	}
	// Brann's tutor guides the Steady Hands grip (and its first-build fitting)
	if (Recipe->Id == TEXT("assembly_grip_stabilised_pistol"))
	{
		const FString Tutor = FPaths::Combine(FPaths::ProjectContentDir(), TEXT("Ashfall/Data/Json/benches/bench_tutor_lines.json"));
		TSharedPtr<FJsonObject> T;
		if (Session->Lines.LoadFile(Tutor, Error) && AshfallJson::LoadObjectFile(Tutor, T, Error))
		{
			Session->bTutorGuided = true;
			if (const TSharedPtr<FJsonObject> Tables = AshfallJson::GetObject(T, TEXT("tables")))
				if (const TSharedPtr<FJsonObject> Actions = AshfallJson::GetObject(Tables, TEXT("actions")))
					for (const auto& KV : Actions->Values) Session->TutorActions.Add(FString(KV.Key), KV.Value->AsString());
		}
	}
	State->Changed.AddLambda([this](const FString&, const FString&) { DrawState(); });
	bDataLoaded = true;
	return true;
}

void AAshfallAssemblyBench::BeginPlay()
{
	Super::BeginPlay();
	Input = NewObject<UAshfallBenchInput>(this);
	if (LoadData())
	{
		State->ResetAsFound();
		DrawState();
	}
}

void AAshfallAssemblyBench::EndPlay(const EEndPlayReason::Type Reason)
{
	if (IsOpen()) Session->Close(true);
	Super::EndPlay(Reason);
}

// ------------------------------------------------------------------------------------------------------------- poses
FTransform AAshfallAssemblyBench::ToWorld(const FMatrix& Local) const
{
	const FMatrix W = Layout.IsValid() && Layout->bHasRootWorld ? Mul(Layout->RootWorld, Local) : Local;
	// L_ue = P L P^T with P: (X, Y, Z) = (-x, z, y)
	static const int32 Src[3] = { 0, 2, 1 };
	static const double Sign[3] = { -1, 1, 1 };
	FMatrix U = FMatrix::Identity;
	for (int32 i = 0; i < 3; ++i)
		for (int32 j = 0; j < 3; ++j)
			U.M[j][i] = Sign[i] * Sign[j] * W.M[Src[i]][Src[j]];  // row-vector storage: row j is basis axis j
	const FVector P = FAshfallUnitySpace::PositionToUnreal(FVector(W.M[0][3], W.M[1][3], W.M[2][3]));
	U.M[3][0] = P.X; U.M[3][1] = P.Y; U.M[3][2] = P.Z;
	return FTransform(U);
}

FMatrix AAshfallAssemblyBench::SeatPose(const FString& PartId, int32 Depth) const
{
	const FAshfallBenchPartDef* P = Layout->Part(PartId);
	if (!P || Depth > 8) return FMatrix::Identity;
	const FString* As = SeatAs.Find(PartId);
	const FAshfallBenchPartDef* Seat = As ? Layout->Part(*As) : P;
	if (!Seat) Seat = P;
	FMatrix M = Seat->LocalMatrix;
	const FAshfallBenchPartDef* Parent = Layout->Part(Seat->ParentId);
	if (Parent) M = Mul(Mul(PartPose(Parent->Id, Depth + 1), Parent->LocalMatrix.Inverse()), Seat->LocalMatrix);
	if (PartId == Layout->HolderSwivel && FMath::Abs(ViseYaw) > .01f) M = Mul(About(RotY(ViseYaw), PointOf(M)), M);
	return M;
}

FVector AAshfallAssemblyBench::SeatTargetPoint(const FString& PartId, const FString& Target) const
{
	if (Target == TEXT("seat") || Target == TEXT("start")) return PointOf(SeatPose(PartId));
	if (Target == TEXT("clear")) return PointOf(Mul(Translate(FVector(0, .02, 0)), SeatPose(PartId)));
	return Layout->Marker(Target) ? PointOf(MarkerPose(Target)) : PointOf(SeatPose(PartId));
}

FMatrix AAshfallAssemblyBench::PartPose(const FString& PartId, int32 Depth) const
{
	const FAshfallBenchPartDef* P = Layout->Part(PartId);
	if (!P || Depth > 8) return FMatrix::Identity;
	if (const FMatrix* Loose = LoosePoses.Find(PartId)) { const FString Pl = State->Place(PartId); if (Pl == TEXT("loose") || Pl == TEXT("held")) return *Loose; }
	const FString Place = State->Place(PartId);
	if (Place == TEXT("seat") || Place == TEXT("clear"))
	{
		FMatrix M = SeatPose(PartId, Depth);
		if (Place == TEXT("clear")) M = Mul(Translate(FVector(0, .02, 0)), M);   // just off its seat (clear pose not exported yet)
		return M;
	}
	if (Layout->Marker(Place))
	{
		// laid in a place: the place's pose with the part's own scale
		FMatrix M = MarkerPose(Place);
		const FVector S = P->LocalMatrix.GetScaleVector();
		const FVector Ms = M.GetScaleVector();
		for (int32 r = 0; r < 3; ++r) for (int32 c = 0; c < 3; ++c) M.M[r][c] *= (Ms[c] > 0 ? S[c] / Ms[c] : 1);
		return M;
	}
	return P->LocalMatrix;
}

FMatrix AAshfallAssemblyBench::MarkerPose(const FString& MarkerId) const
{
	const FAshfallBenchMarkerDef* M = Layout->Marker(MarkerId);
	if (!M) return FMatrix::Identity;
	const FAshfallBenchPartDef* Owner = Layout->Part(M->OwnerPart);
	if (!Owner) return M->LocalMatrix;
	return Mul(Mul(PartPose(Owner->Id), Owner->LocalMatrix.Inverse()), M->LocalMatrix);
}

bool AAshfallAssemblyBench::ShowsParts() const
{
	if (IsOpen()) return true;
	if (!IsMainBench()) return false;
	const FVector Here = GetActorLocation();
	for (TActorIterator<AAshfallAssemblyBench> It(GetWorld()); It; ++It)
		if (*It != this && It->IsOpen() && FVector::Dist(It->GetActorLocation(), Here) < 80.f) return false;
	return true;
}

void AAshfallAssemblyBench::RedrawSharedTables()
{
	for (TActorIterator<AAshfallAssemblyBench> It(GetWorld()); It; ++It)
		if (FVector::Dist(It->GetActorLocation(), GetActorLocation()) < 80.f) It->DrawState();
}

void AAshfallAssemblyBench::DrawState()
{
	if (!State) return;
	const bool bParts = ShowsParts();
	// the bench's own non-part meshes (fixtures that are not parts) follow the same rule
	TArray<USceneComponent*> Children;
	Root->GetChildrenComponents(false, Children);
	for (USceneComponent* C : Children) if (C != Lens && !C->ComponentTags.ContainsByPredicate([](const FName& T) { return T.ToString().StartsWith(TEXT("bench.part:")); })) C->SetVisibility(bParts, true);
	for (const auto& Pair : PartComponents)
	{
		USceneComponent* C = Pair.Value.Get();
		if (!C) continue;
		const bool bShown = bParts && State->Active(Pair.Key);
		C->SetVisibility(bShown, true);
		if (bShown) C->SetWorldTransform(ToWorld(PartPose(Pair.Key)));
	}
	if (bParts) DrawMechanisms();
	if (Layout.IsValid())
	{
		for (const FAshfallBenchParamDef& P : Layout->Params)
		{
			if (!P.Id.Contains(TEXT("vise")) && !P.Id.Contains(TEXT("clamp"))) continue;
			const float Threshold = P.SwitchAt > 0.f ? P.SwitchAt : 0.5f;
			const bool bClamped = State->ParamValue(P.Id) >= Threshold;
			if (const bool* Prev = PrevClampStates.Find(P.Id))
			{
				if (*Prev != bClamped && IsOpen()) PlayEvent(bClamped ? TEXT("asm.vise.bite") : TEXT("asm.vise.release"));
			}
			PrevClampStates.Add(P.Id, bClamped);
		}
	}
}

FMatrix AAshfallAssemblyBench::Delta(const FAshfallBenchClipTrack& T, float Value, float Length) const
{
	const FVector4 V = T.Sample(Value * Length);
	FVector P = T.FoundPosition, S = T.FoundScale; FQuat Q = T.FoundRotation;
	if (T.Kind == 0) Q = FQuat(V.X, V.Y, V.Z, V.W); else if (T.Kind == 1) P = FVector(V.X, V.Y, V.Z); else S = FVector(V.X, V.Y, V.Z);
	const FMatrix Now = TRS(P, Q, S), Found = TRS(T.FoundPosition, T.FoundRotation, T.FoundScale);
	return Mul(Mul(T.ParentBench, Mul(Now, Found.Inverse())), T.ParentBench.Inverse());
}

void AAshfallAssemblyBench::DrawMechanisms()
{
	// each renderer under an animated object takes the clip's delta (outermost first), then rides its part
	TMap<FString, FMatrix> Deltas;
	for (const FAshfallBenchParamDef& P : Layout->Params)
	{
		if (P.ClipTracks.Num() > 0 && P.ClipLength > 0)
		{
			const float* DrawnPtr = DrawnParamValues.Find(P.Id);
			const float Value = DrawnPtr ? *DrawnPtr : State->ParamValue(P.Id);
			for (const FAshfallBenchClipTrack& T : P.ClipTracks)
			{
				FMatrix& D = Deltas.FindOrAdd(T.ObjectPath, FMatrix::Identity);
				D = Mul(Delta(T, Value, P.ClipLength), D);
			}
		}
		else if (!P.TargetPath.IsEmpty() && (!P.Move.IsNearlyZero() || !P.Turn.IsNearlyZero()))
		{
			const float* DrawnPtr = DrawnParamValues.Find(P.Id);
			const float Value = DrawnPtr ? *DrawnPtr : State->ParamValue(P.Id);
			const FAshfallBenchRendererDef* const* TargetDef = RendererDefs.Find(P.TargetPath);
			const FMatrix Anchor = TargetDef ? (*TargetDef)->LocalMatrix : FMatrix::Identity;
			const FMatrix FoundLocal = TRS(P.BasePosition + P.Move * P.AsFound, FQuat::MakeFromEuler(P.BaseEuler + P.Turn * P.AsFound), FVector::OneVector);
			const FMatrix NowLocal = TRS(P.BasePosition + P.Move * Value, FQuat::MakeFromEuler(P.BaseEuler + P.Turn * Value), FVector::OneVector);
			const FMatrix TargetDelta = Mul(Mul(Anchor, Mul(NowLocal, FoundLocal.Inverse())), Anchor.Inverse());
			FMatrix& D = Deltas.FindOrAdd(P.TargetPath, FMatrix::Identity);
			D = Mul(TargetDelta, D);
		}
	}
	for (const auto& Pair : PathComponents)
	{
		USceneComponent* C = Pair.Value.Get();
		const FAshfallBenchRendererDef* const* R = RendererDefs.Find(Pair.Key);
		if (!C || !R) continue;
		TArray<TPair<int32, const FMatrix*>> Chain;
		for (const auto& D : Deltas) if (Pair.Key == D.Key || Pair.Key.StartsWith(D.Key + TEXT("/"))) Chain.Emplace(D.Key.Len(), &D.Value);
		// shown/hidden with the mechanism (the rolled tool roll gives way to the open one)
		bool bVisible = (*R)->bActive;
		for (const FAshfallBenchParamDef& P : Layout->Params)
		{
			const bool bHigh = State->ParamValue(P.Id) >= P.SwitchAt;
			for (const FString& Hi : P.ShownHigh) if (Pair.Key == Hi || Pair.Key.StartsWith(Hi + TEXT("/"))) bVisible = bHigh;
			for (const FString& Lo : P.ShownLow) if (Pair.Key == Lo || Pair.Key.StartsWith(Lo + TEXT("/"))) bVisible = !bHigh;
		}
		const FString Owner = RendererOwner.FindRef(Pair.Key);
		if (!Owner.IsEmpty() && !State->Active(Owner)) bVisible = false;
		C->SetVisibility(bVisible, false);
		if (Chain.Num() == 0 || !bVisible) continue;
		Chain.Sort([](const TPair<int32, const FMatrix*>& A, const TPair<int32, const FMatrix*>& B) { return A.Key < B.Key; });
		FMatrix Total = FMatrix::Identity;
		for (const auto& Link : Chain) Total = Mul(Total, *Link.Value);
		const FAshfallBenchPartDef* Part = Layout->Part(Owner);
		const FMatrix Follow = Part ? Mul(PartPose(Part->Id), Part->LocalMatrix.Inverse()) : FMatrix::Identity;
		C->SetWorldTransform(ToWorld(Mul(Mul(Follow, Total), (*R)->LocalMatrix)));
	}
}

bool AAshfallAssemblyBench::ToScreen(const FVector& BenchUnity, FVector2D& Out) const
{
	APlayerController* PC = UGameplayStatics::GetPlayerController(this, 0);
	if (!PC) return false;
	const FVector World = ToWorld(Translate(BenchUnity)).GetLocation();
	return PC->ProjectWorldLocationToScreen(World, Out);
}

// ------------------------------------------------------------------------------------------------------------- open/close
FText AAshfallAssemblyBench::GetInteractionPrompt() const
{
	return FText::FromString(IsOpen() ? TEXT("") : TEXT("E · Use the bench"));
}

FVector AAshfallAssemblyBench::GetInteractionLocation() const { return GetActorLocation(); }

void AAshfallAssemblyBench::Interact(AAshfallCharacter* Instigator)
{
	if (!bInteractable || IsOpen()) return;
	if (OpenBench(false)) return;
	// Unity CraftingStationMarker: when no hands-on bench job is due, E opens the Fabricator window at this station.
	if (UAshfallSessionSubsystem* Sub = UAshfallSessionSubsystem::Get(this))
	{
		if (FAshfallInteractHooks::OpenFabricatorForNpc && !OwnerNpc.IsNone())
			FAshfallInteractHooks::OpenFabricatorForNpc(Sub, OwnerNpc);
		else
			Sub->OpenStationModal(EAshfallModal::Fabricator);
	}
}

bool AAshfallAssemblyBench::OpenBench(bool bAllowDetached)
{
	if (!LoadData() || IsOpen()) return false;
	if (!Session->Open(bAllowDetached)) return false;
	HeldPartId.Reset(); HeldToolId.Reset(); Verb.Reset(); SeatAs.Reset(); ToolModes.Reset(); MarksHit.Reset(); MarkPrecisions.Reset(); LoosePoses.Reset(); PrevClampStates.Reset(); DrawnParamValues.Reset(); AbandonHeld = 0; PinnedShot.Reset();
	for (const FAshfallBenchParamDef& P : Layout->Params) DrawnParamValues.Add(P.Id, State->ParamValue(P.Id));
	OrbitYawNow = OrbitPitchNow = ZoomNow = ShimmyNow = ViseYaw = 0.f;
	CarryPlaneZ = 0.f; HintPulseUntil = 0.0;
	Carry = ECarry::None; CarryPos = FVector::ZeroVector; CarryVel = FVector::ZeroVector; CarryYaw = 0.f; bCarryFlipped = false;
	APlayerController* PC = UGameplayStatics::GetPlayerController(this, 0);
	if (UAshfallSessionSubsystem* Sub = UAshfallSessionSubsystem::Get(this)) Sub->OpenBenchModal();
	if (AAshfallPlayerController* APC = Cast<AAshfallPlayerController>(PC)) APC->SetModalOpen(true);
	if (PC)
	{
		ViewBefore = PC->GetViewTarget();
		Lens->Activate();
		Shot.Reset();
		UpdateShot(0, true);
		PC->SetViewTargetWithBlend(this, .8f, VTBlend_Cubic);
		Input->Enable(PC, true);
	}
	PlayEvent(TEXT("asm.amb.bed"));
	RedrawSharedTables();
	return true;
}

void AAshfallAssemblyBench::CloseBench(bool bKeep)
{
	if (Session.IsValid() && Session->State() != FAshfallAssemblySession::EPhase::Closed) Session->Close(bKeep);
	Verb.Reset();
	if (!HeldPartId.IsEmpty() && State) State->Rebuild(Session->Job());
	HeldPartId.Reset(); HeldToolId.Reset(); LoosePoses.Reset();
	OrbitYawNow = OrbitPitchNow = ZoomNow = ShimmyNow = ViseYaw = 0.f;
	CarryPlaneZ = 0.f; HintPulseUntil = 0.0;
	Carry = ECarry::None; CarryPos = FVector::ZeroVector; CarryVel = FVector::ZeroVector; CarryYaw = 0.f; bCarryFlipped = false;
	APlayerController* PC = UGameplayStatics::GetPlayerController(this, 0);
	if (PC)
	{
		Input->Enable(PC, false);
		if (PC->GetViewTarget() == this) PC->SetViewTargetWithBlend(ViewBefore.IsValid() ? ViewBefore.Get() : PC->GetPawn(), .6f, VTBlend_Cubic);
	}
	if (AAshfallPlayerController* APC = Cast<AAshfallPlayerController>(PC)) APC->SetModalOpen(false);
	if (UAshfallSessionSubsystem* Sub = UAshfallSessionSubsystem::Get(this)) if (Sub->GetModal() == EAshfallModal::Assembly) Sub->CloseModal();
	RedrawSharedTables();
}

// ------------------------------------------------------------------------------------------------------------- frame
void AAshfallAssemblyBench::Tick(float Dt)
{
	Super::Tick(Dt);
	if (!bDataLoaded || !Session.IsValid()) return;
	const bool bWasOpen = PartComponents.Num() >= 0 && Session->State() == FAshfallAssemblySession::EPhase::Working;
	UAshfallSessionSubsystem* Sub = UAshfallSessionSubsystem::Get(this);
	// Esc (the game closed the modal) steps back from the bench; the sitting ending by itself closes the modal
	if (bWasOpen && Sub && Sub->GetModal() != EAshfallModal::Assembly) { CloseBench(true); return; }
	if (!bWasOpen)
	{
		APlayerController* PC = UGameplayStatics::GetPlayerController(this, 0);
		if (PC && PC->GetViewTarget() == this) CloseBench(false);
		return;
	}
	WorkInput(Dt);
	if (Session->State() != FAshfallAssemblySession::EPhase::Working) { CloseBench(false); return; }
	UpdateShot(Dt);
	if (Layout.IsValid())
	{
		bool bMoved = false;
		for (const FAshfallBenchParamDef& P : Layout->Params)
		{
			const float Target = State->ParamValue(P.Id);
			float& Cur = DrawnParamValues.FindOrAdd(P.Id, Target);
			if (!FMath::IsNearlyEqual(Cur, Target, 1e-4f))
			{
				Cur = FMath::FInterpConstantTo(Cur, Target, Dt, 4.5f);
				bMoved = true;
			}
		}
		if (bMoved && ShowsParts()) DrawMechanisms();
	}
}

void AAshfallAssemblyBench::WorkInput(float Dt)
{
	APlayerController* PC = UGameplayStatics::GetPlayerController(this, 0);
	const FAshfallBenchInputFrame In = Input->Read(PC);
	// hold Backspace: pack the job in
	AbandonHeld = In.bAbandonHeld ? AbandonHeld + Dt : 0.f;
	if (AbandonHeld >= Session->Settings.AbandonHoldSeconds) { AbandonHeld = 0; Session->Abandon(); return; }
	if (In.bHint) Session->AskHint();
	if (In.bPin && !Session->Detached())
		if (UAshfallSessionSubsystem* Sub = UAshfallSessionSubsystem::Get(this))
			if (FAshfallCraftingModel* M = Sub->GetCore().Crafting())
			{
				const FAshfallCraftRecipe* Pinned = M->PinnedRecipe();
				M->SetPinnedRecipe(Pinned && Pinned->Id == CraftRecipeId ? FString() : CraftRecipeId);
			}
	if (In.bPutBack)
	{
		if (!HeldPartId.IsEmpty())
		{
			LoosePoses.Remove(HeldPartId); HeldPartId.Reset(); State->Rebuild(Session->Job());
			Carry = ECarry::None; CarryPos = FVector::ZeroVector; CarryVel = FVector::ZeroVector; CarryYaw = 0.f; bCarryFlipped = false;
		}
		else if (!HeldToolId.IsEmpty()) { State->Put(HeldToolId, TEXT("seat")); HeldToolId.Reset(); }
	}
	if (In.bFlip && !HeldToolId.IsEmpty()) SwapBit();
	if (In.bResetView) { OrbitYawNow = OrbitPitchNow = ZoomNow = ShimmyNow = 0.f; }
	if (In.bLookHeld)
	{
		OrbitYawNow = FMath::Clamp(OrbitYawNow + float(In.Delta.X) * OrbitPerPixel + float(In.Navigate.X) * OrbitPerSecond * Dt, -OrbitYawMax, OrbitYawMax);
		OrbitPitchNow = FMath::Clamp(OrbitPitchNow + float(In.Delta.Y) * OrbitPerPixel - float(In.Navigate.Y) * OrbitPerSecond * Dt, -OrbitPitchMax, OrbitPitchMax);
	}
	{
		const float ZoomDelta = In.Zoom * ZoomPerSecond * Dt + (HeldPartId.IsEmpty() && !Verb.IsValid() ? In.Scroll * ZoomPerNotch : 0.f);
		if (FMath::Abs(ZoomDelta) > 1e-5f) ZoomNow = FMath::Clamp(ZoomNow + ZoomDelta, 0.f, 1.f);
	}
	if (FMath::Abs(In.Shimmy) > 1e-4f && !Verb.IsValid()) ShimmyNow = FMath::Clamp(ShimmyNow + In.Shimmy * ShimmySpeed * Dt, -ShimmyReach, ShimmyReach);
	if (In.bSwivelHeld && Layout.IsValid() && !Layout->HolderSwivel.IsEmpty())
	{
		const float Dv = float(In.Delta.X) * OrbitPerPixel * 2.f + In.Rotate * YawPerSecond * Dt;
		if (FMath::Abs(Dv) > 1e-4f) { ViseYaw = FRotator::NormalizeAxis(ViseYaw + Dv); DrawState(); }
	}
	// Tab / arrows: focus ring over what can be used (keyboard players), Space presses there
	if (In.bNext)
	{
		TArray<FString> Ids;
		for (const FAshfallAssemblyActionRef& R : Session->Job()->OpenActions()) { if (!R.Action->Part.IsEmpty()) Ids.AddUnique(R.Action->Part); if (!R.Action->Target.IsEmpty()) Ids.AddUnique(R.Action->Target); }
		const int32 I = Ids.IndexOfByKey(Focus);
		Focus = Ids.Num() ? Ids[(I + 1) % Ids.Num()] : FString();
	}
	FVector FocusPoint = FVector::ZeroVector;
	bool bHasFocusPoint = false;
	if (!Focus.IsEmpty())
	{
		if (!HeldPartId.IsEmpty() && (Focus == TEXT("seat") || Focus == TEXT("start") || Focus == TEXT("clear")))
		{
			FocusPoint = SeatTargetPoint(HeldPartId, Focus);
			bHasFocusPoint = true;
		}
		else if (Layout->Part(Focus))
		{
			FocusPoint = PointOf(PartPose(Focus));
			bHasFocusPoint = true;
		}
		else if (Layout->Marker(Focus))
		{
			FocusPoint = PointOf(MarkerPose(Focus));
			bHasFocusPoint = true;
		}
	}
	FVector2D FocusAt;
	const bool bFocus = bHasFocusPoint && ToScreen(FocusPoint, FocusAt);
	if (Verb.IsValid()) { TickVerb(Dt, In); Session->Tick(Dt, true); return; }
	// the carried part follows the pointer over the bench top on a critically-damped spring, turned by wheel/Q and flipped by R
	if (!HeldPartId.IsEmpty() && PC)
	{
		CarryYaw = FRotator::NormalizeAxis(CarryYaw + In.Scroll * YawPerNotch + In.Rotate * YawPerSecond * Dt);
		if (In.bFlip && HeldToolId.IsEmpty()) bCarryFlipped = !bCarryFlipped;
		FVector Origin, Dir;
		if (PC->DeprojectScreenPositionToWorld(In.Pointer.X, In.Pointer.Y, Origin, Dir))
		{
			const FTransform RootT = ToWorld(FMatrix::Identity);
			const float Height = CarryPlaneZ;
			const float T = FMath::Abs(Dir.Z) > 1e-3 ? (Height - Origin.Z) / Dir.Z : 0;
			const FVector Hit = Origin + Dir * FMath::Max(0.f, T);
			const FVector Local = FAshfallUnitySpace::PositionToUnity(RootT.InverseTransformPosition(Hit));
			const FAshfallBenchPartDef* PartDef = Layout->Part(HeldPartId);
			const float RawSpring = PartDef ? Springs.FindRef(PartDef->Mass.ToLower()) : 0.f;
			const float W = FMath::Clamp(RawSpring > 0.f ? RawSpring : 20.f, 8.f, 40.f);
			const float Exp = FMath::Exp(-W * Dt);
			const FVector DeltaP = CarryPos - Local;
			const FVector NewVel = (CarryVel - DeltaP * (W * W * Dt)) * Exp;
			CarryPos = Local + (DeltaP + (CarryVel + DeltaP * W) * Dt) * Exp;
			CarryVel = NewVel;
			FMatrix M = PartDef ? PartDef->LocalMatrix : FMatrix::Identity;
			const FVector Pivot = PointOf(M);
			if (FMath::Abs(CarryYaw) > 0.01f) M = Mul(About(RotY(CarryYaw), Pivot), M);
			if (bCarryFlipped) M = Mul(About(RotX180(), Pivot), M);
			M.M[0][3] = CarryPos.X; M.M[1][3] = CarryPos.Y; M.M[2][3] = CarryPos.Z;
			LoosePoses.Add(HeldPartId, M);
			State->Put(HeldPartId, TEXT("held"));
		}
	}
	if (In.bPrimaryDown) Press(In.Pointer);
	else if (In.bKeyPrimaryDown && bFocus) Press(FocusAt);
	Session->Tick(Dt, false);
}

void AAshfallAssemblyBench::Press(const FVector2D& At)
{
	FAshfallAssemblyJob* Job = Session->Job();
	if (!Job) return;
	const FAshfallBenchPartDef* Tool = HeldToolId.IsEmpty() ? nullptr : Layout->Part(HeldToolId);
	// a part in the hand goes where its seat action wants it, when the press is near that place
	if (!HeldPartId.IsEmpty())
	{
		for (const FAshfallAssemblyActionRef& R : Job->OpenActions())
		{
			if (R.Action->Verb != EAshfallAssemblyVerb::Seat || R.Action->Part != HeldPartId) continue;
			FVector2D Place;
			const FString Target = R.Action->Target;
			const FVector TargetAt = SeatTargetPoint(HeldPartId, Target);
			if (!ToScreen(TargetAt, Place)) continue;
			FVector2D Unit;
			ToScreen(TargetAt + FVector(.01, 0, 0), Unit);
			const float PxPerMm = FMath::Max(.05f, (float)FVector2D::Distance(Place, Unit) / 10.f);
			const float ErrMm = FVector2D::Distance(At, Place) / PxPerMm;
			const float Tol = R.Action->TolMm > 0 ? R.Action->TolMm : 5.f;
			if (ErrMm > FMath::Max(Tol * 12.f, 70.f) && FVector2D::Distance(At, Place) > 96.f) continue;   // not near it: the press is not for this seat
			LoosePoses.Remove(HeldPartId);
			const FString Part = HeldPartId;
			HeldPartId.Reset();
			Carry = ECarry::None; CarryPlaneZ = 0.f; CarryPos = FVector::ZeroVector; CarryVel = FVector::ZeroVector;
			if (Session->Complete(R, FAshfallAssemblyVerb::SeatPrecision(FMath::Max(0.f, ErrMm - Tol * 4), Tol * 8)))
			{
				const FAshfallBenchMarkerDef* M = Layout->Marker(Target);
				const FAshfallBenchPartDef* P = Layout->Part(Part);
				PlayEvent(FString::Printf(TEXT("asm.seat.%s_%s"), P ? *P->Material : TEXT("steel"), M ? *M->Material : TEXT("rubber")));
			}
			State->Rebuild(Job);
			return;
		}
		return;
	}
	// what is under the press: the nearest part or mark of the open work, on the screen
	FString BestId; bool bMarker = false; float Best = 96.f;
	auto Consider = [&](const FString& Id, bool bIsMarker)
	{
		if (Id.IsEmpty() || (bIsMarker ? !Layout->Marker(Id) : !Layout->Part(Id))) return;
		if (!bIsMarker && !State->Active(Id)) return;
		FVector2D S;
		if (!ToScreen(PointOf(bIsMarker ? MarkerPose(Id) : PartPose(Id)), S)) return;
		const float D = FVector2D::Distance(S, At);
		if (D < Best) { Best = D; BestId = Id; bMarker = bIsMarker; }
	};
	for (const FAshfallAssemblyActionRef& R : Job->OpenActions())
	{
		Consider(R.Action->Part, false);
		Consider(R.Action->Target, true);
		for (const FString& T : R.Action->Targets) Consider(T, true);
		if (!R.Action->Tool.IsEmpty() && R.Action->Tool != TEXT("*")) Consider(State->Tool(R.Action->Tool), false);
	}
	if (BestId.IsEmpty()) return;
	const FAshfallBenchPartDef* Hit = bMarker ? nullptr : Layout->Part(BestId);
	// a tool not in the hand is taken (in exchange for the one held)
	if (Hit && Hit->IsTool() && BestId != HeldToolId)
	{
		bool bWork = false;
		for (const FAshfallAssemblyActionRef& R : Job->OpenActions()) bWork |= R.Action->Part == BestId && R.Action->Verb != EAshfallAssemblyVerb::Seat;
		if (!bWork)
		{
			if (!HeldToolId.IsEmpty()) State->Put(HeldToolId, TEXT("seat"));
			HeldToolId = BestId;
			State->Put(BestId, TEXT("held"));
			LoosePoses.Add(BestId, PartPose(BestId));
			PlayEvent(TEXT("asm.tool.take"));
			return;
		}
	}
	for (const FAshfallAssemblyActionRef& R : Job->OpenActions())
	{
		const FAshfallAssemblyActionDef& A = *R.Action;
		const bool bMatches = bMarker ? (A.Target == BestId || A.Targets.Contains(BestId)) : (A.Part == BestId || A.Target == BestId);
		if (!bMatches || !FAshfallAssemblySession::ToolFits(A.Tool, Tool)) continue;
		if (A.Verb == EAshfallAssemblyVerb::Seat && A.Mode != TEXT("inspect"))
		{
			FString Blocker, Latch;
			if (State->HeldInPlace(A.Part, Blocker, Latch) || !State->ClampOn(A.Part).IsEmpty()) { PlayEvent(Latch.IsEmpty() ? TEXT("asm.seat.blocked") : TEXT("asm.latch.stuck")); return; }
			HeldPartId = A.Part;
			const FMatrix InitialPose = PartPose(A.Part);
			CarryPlaneZ = float(ToWorld(InitialPose).GetLocation().Z) + CarryLift * 100.f;
			if (Lens) CarryPlaneZ = FMath::Min(CarryPlaneZ, float(Lens->GetComponentLocation().Z) - 18.f);
			CarryPos = PointOf(InitialPose);
			CarryVel = FVector::ZeroVector;
			CarryYaw = 0.f;
			bCarryFlipped = false;
			Carry = ECarry::Free;
			LoosePoses.Add(A.Part, InitialPose);
			State->Put(A.Part, TEXT("held"));
			PlayEvent(TEXT("asm.part.lift"));
			return;
		}
		if (A.Verb == EAshfallAssemblyVerb::Seat) { Session->Complete(R, 1); return; }   // inspect: looked at
		if (!A.ToolMode.IsEmpty() && Tool && ToolMode(HeldToolId) != A.ToolMode)
		{
			FString Kind = TEXT("camout");
			for (const FAshfallAssemblyFaultDef& F : A.Faults) if (F.When == TEXT("mode")) Kind = F.Kind;
			Session->RaiseFault(R, Kind);
			PlayEvent(TEXT("asm.screw.camout"));
			return;
		}
		StartVerb(R, bMarker ? BestId : FString());
		return;
	}
	// forcing work that is not ready yet (the seized screw before oil and taps) is that action's "blocked" fault
	for (const FAshfallAssemblyStepDef* Step : Job->OpenSteps())
		for (const FAshfallAssemblyActionDef& A : Step->Actions)
			if ((A.Part == BestId || A.Target == BestId) && Job->Blocked(Step->Id, A.Key).StartsWith(TEXT("after:")))
				for (const FAshfallAssemblyFaultDef& F : A.Faults)
					if (F.When == TEXT("blocked") && FAshfallAssemblySession::ToolFits(A.Tool, Tool)) { Session->RaiseFault({ Step, &A }, F.Kind); return; }
	PlayEvent(TEXT("asm.seat.blocked"));
}

FVector AAshfallAssemblyBench::WorkPoint(const FAshfallAssemblyActionRef& Ref, const FString& MarkerId) const
{
	const FAshfallAssemblyActionDef& A = *Ref.Action;
	if (!MarkerId.IsEmpty()) return PointOf(MarkerPose(MarkerId));
	if (A.Verb == EAshfallAssemblyVerb::Seat && A.Mode != TEXT("inspect")) return SeatTargetPoint(A.Part, A.Target);
	if (Layout->Marker(A.Target) && A.Verb != EAshfallAssemblyVerb::Turn) return PointOf(MarkerPose(A.Target));
	if (Layout->Part(A.Part)) return PointOf(PartPose(A.Part));
	return Layout->Marker(A.Target) ? PointOf(MarkerPose(A.Target)) : FVector::ZeroVector;
}

void AAshfallAssemblyBench::StartVerb(const FAshfallAssemblyActionRef& Ref, const FString& MarkerId)
{
	Verb = FAshfallAssemblyVerb::Create(*Ref.Action, VerbSettings);
	VerbRef = Ref;
	VerbMarker = MarkerId;
	if (!Verb.IsValid()) return;
	if (!Ref.Action->Loop.IsEmpty()) PlayEvent(Ref.Action->Loop);
	else if (!Ref.Action->Audio.IsEmpty()) PlayEvent(Ref.Action->Audio);
}

void AAshfallAssemblyBench::TickVerb(float Dt, const FAshfallBenchInputFrame& In)
{
	FAshfallVerbFrame F;
	F.Pointer = In.Pointer;
	F.bPrimaryDown = In.bPrimaryDown; F.bPrimaryHeld = In.bPrimaryHeld; F.bPrimaryUp = In.bPrimaryUp;
	F.bKeyHold = In.bKeyPrimaryHeld;
	F.KeyTurn = FMath::RoundToInt(In.Rotate);
	F.KeyNudge = FMath::RoundToInt(In.Shimmy);
	const FVector At = WorkPoint(VerbRef, VerbMarker);
	FVector2D Work, Unit;
	if (ToScreen(At, Work)) F.Work = Work;
	if (ToScreen(At + FVector(.01, 0, 0), Unit)) F.PixelsPerMetre = FMath::Max(100.f, (float)FVector2D::Distance(Work, Unit) * 100.f);
	if (const FAshfallBenchMarkerDef* M = Layout->Marker(VerbRef.Action->Target))
		for (const FVector& P : M->PointPositions) { FVector2D S; if (ToScreen(Apply(MarkerPose(M->Id), Apply(M->LocalMatrix.Inverse(), P)), S)) F.PathPoints.Add(S); }
	const FAshfallVerbStatus St = Verb->Tick(Dt, F);
	Cue = St.Progress > 0 ? FString::Printf(TEXT("%d %%"), FMath::RoundToInt(St.Progress * 100)) : FString();
	GaugeValue = VerbRef.Action->Verb == EAshfallAssemblyVerb::Window ? St.Value : St.Progress;
	if (VerbRef.Action->Verb == EAshfallAssemblyVerb::Wipe) if (FAshfallWipeMask* W = State->Wipe(VerbRef.Action->Target)) { W->Set(St.Progress); State->Changed.Broadcast(TEXT("wipe"), W->Zone); }
	if (!St.Fault.IsEmpty()) { Session->RaiseFault(VerbRef, St.Fault); Verb.Reset(); return; }
	if (St.bDone)
	{
		const FAshfallAssemblyActionRef R = VerbRef;
		Verb.Reset();
		// one mark of several: done when every mark has been hit
		if (R.Action->Verb == EAshfallAssemblyVerb::Point && R.Action->Targets.Num() > 1 && !VerbMarker.IsEmpty())
		{
			TSet<FString>& Set = MarksHit.FindOrAdd(R.Id());
			if (!Set.Contains(VerbMarker)) { Set.Add(VerbMarker); MarkPrecisions.FindOrAdd(R.Id()).Add(St.Precision); }
			for (const FString& E : R.Action->Effects) if (E.StartsWith(TEXT("@") + VerbMarker + TEXT(":"))) State->ApplyEffect(E);
			if (Set.Num() < R.Action->Targets.Num()) return;
			float Sum = 0; for (float P : MarkPrecisions[R.Id()]) Sum += P;
			const float Mean = Sum / MarkPrecisions[R.Id()].Num();
			MarksHit.Remove(R.Id()); MarkPrecisions.Remove(R.Id());
			Session->Complete(R, Mean);
			return;
		}
		if (!R.Action->Done.IsEmpty()) PlayEvent(R.Action->Done);
		Session->Complete(R, St.Precision);
		return;
	}
	if (St.bEnded || (In.bPutBack)) Verb.Reset();
}

FString AAshfallAssemblyBench::ToolMode(const FString& ToolId) const
{
	const FAshfallBenchPartDef* T = Layout.IsValid() ? Layout->Part(ToolId) : nullptr;
	if (!T) return FString();
	if (T->Modes.Num() > 0) return T->Modes[ToolModes.FindRef(ToolId) % T->Modes.Num()];
	for (const FAshfallBenchPartDef& B : Layout->Parts)
	{
		if (!B.IsBit() || !State->Active(B.Id) || State->Place(B.Id) != TEXT("seat")) continue;
		const FString* As = SeatAs.Find(B.Id);
		const FAshfallBenchPartDef* Seat = As ? Layout->Part(*As) : &B;
		if (Seat && Seat->ParentId == ToolId) for (const FString& Tag : B.Tags) if (Tag.StartsWith(TEXT("bit:"))) return Tag.Mid(4);
	}
	return FString();
}

void AAshfallAssemblyBench::SwapBit()
{
	const FAshfallBenchPartDef* T = Layout->Part(HeldToolId);
	if (!T) return;
	FString In, Other;
	const FString Mode = ToolMode(HeldToolId);
	for (const FAshfallBenchPartDef& B : Layout->Parts)
	{
		if (!B.IsBit() || !State->Active(B.Id)) continue;
		const FString* As = SeatAs.Find(B.Id);
		const FAshfallBenchPartDef* Seat = As ? Layout->Part(*As) : &B;
		const bool bInTool = Seat && Seat->ParentId == HeldToolId;
		if (bInTool) In = B.Id; else if (Other.IsEmpty() && !B.Tags.Contains(TEXT("bit:") + Mode)) Other = B.Id;
	}
	if (!In.IsEmpty() && !Other.IsEmpty())
	{
		const FString SeatIn = SeatAs.Contains(In) ? SeatAs[In] : In;
		const FString SeatOther = SeatAs.Contains(Other) ? SeatAs[Other] : Other;
		SeatAs.Add(In, SeatOther);
		SeatAs.Add(Other, SeatIn);
		DrawState();
	}
	else if (T->Modes.Num() > 1) { int32& M = ToolModes.FindOrAdd(HeldToolId); M = (M + 1) % T->Modes.Num(); }
	else return;
	PlayEvent(TEXT("asm.kit.tool"));
}

// ------------------------------------------------------------------------------------------------------------- view
FString AAshfallAssemblyBench::WantedShot() const
{
	if (!PinnedShot.IsEmpty()) return PinnedShot;
	if (Verb.IsValid() && !Shot.IsEmpty()) return Shot;
	const TOptional<FAshfallAssemblyActionRef> Next = Session->NextAction(HeldPartId, HeldToolId);
	FString Want = TEXT("work");
	if (Next.IsSet())
	{
		const FAshfallAssemblyStageDef* Stage = Session->Job()->Stage();
		Want = !Next->Action->Shot.IsEmpty() ? Next->Action->Shot : !Next->Step->Shot.IsEmpty() ? Next->Step->Shot : Stage && !Stage->Shot.IsEmpty() ? Stage->Shot : FString(TEXT("work"));
		// a tool still to be taken from the roll: the hand goes to it in the roll shot
		if (!Next->Action->Tool.IsEmpty() && Next->Action->Tool != TEXT("*") && HeldToolId != State->Tool(Next->Action->Tool) && Layout->Cameras.Contains(TEXT("roll"))) Want = TEXT("roll");
	}
	if (!Layout->Cameras.Contains(Want)) Want = TEXT("work");
	// the shot must show what the hand needs next (the part to pick up, the tool to take, where the work is): else the
	// work surface, else the whole bench (Unity ShotFor; 21 Nov: the pistol lies at the end of the bench, outside `work`)
	if (Next.IsSet())
	{
		TArray<FVector> See;
		const FAshfallAssemblyActionDef& A = *Next->Action;
		if (!A.Tool.IsEmpty() && A.Tool != TEXT("*") && HeldToolId != State->Tool(A.Tool) && !State->Tool(A.Tool).IsEmpty()) See.Add(PointOf(PartPose(State->Tool(A.Tool))));
		if (Layout->Part(A.Part) && State->Active(A.Part) && A.Part != HeldPartId) See.Add(PointOf(PartPose(A.Part)));
		See.Add(WorkPoint(Next.GetValue(), FString()));
		for (const FString& Name : { Want, FString(TEXT("work")), FString(TEXT("wide")) })
		{
			if (!Layout->Cameras.Contains(Name)) continue;
			bool bAll = true;
			for (const FVector& P : See) bAll &= ShotSees(Name, P);
			if (bAll) return Name;
		}
		if (Layout->Cameras.Contains(TEXT("wide"))) return TEXT("wide");
	}
	return Layout->Cameras.Contains(Want) ? Want : FString(TEXT("wide"));
}

bool AAshfallAssemblyBench::ShotSees(const FString& Name, const FVector& P) const
{
	const TPair<FMatrix, float>* Cam = Layout->Cameras.Find(Name);
	if (!Cam) return false;
	const FVector L = Apply(Cam->Key.Inverse(), P);   // Unity camera space: +Z forward, +Y up
	if (L.Z < .05) return false;
	const double Tv = FMath::Tan(FMath::DegreesToRadians(Cam->Value * .5));
	return FMath::Abs(L.X) <= L.Z * Tv * 16.0 / 9.0 * .93 && FMath::Abs(L.Y) <= L.Z * Tv * .9;
}

void AAshfallAssemblyBench::UpdateShot(float Dt, bool bSnap)
{
	const FString Want = WantedShot();
	const TPair<FMatrix, float>* Cam = Layout->Cameras.Find(Want);
	if (!Cam) return;
	if (Want != Shot)
	{
		ShotFrom = Lens->GetComponentTransform();
		FTransform To = ToWorld(Cam->Key);
		To.SetRotation(To.GetRotation() * FQuat(FVector::UpVector, FMath::DegreesToRadians(90.0)));
		To.SetScale3D(FVector::OneVector);
		ShotTo = To;
		ShotBlend = bSnap ? 1.f : 0.f;
		Shot = Want;
		OrbitYawNow = OrbitPitchNow = ZoomNow = ShimmyNow = 0.f;
		Lens->SetFieldOfView(FAshfallUnitySpace::VerticalToHorizontalFov(Cam->Value));
	}
	ShotBlend = FMath::Min(1.f, ShotBlend + Dt / .6f);
	const float A = FMath::SmoothStep(0.f, 1.f, ShotBlend);
	FTransform T;
	T.Blend(ShotFrom, ShotTo, A);
	FTransform Base = ShotBlend >= 1.f ? ShotTo : T;
	FVector Loc = Base.GetLocation();
	const FVector CamRight = Base.GetUnitAxis(EAxis::Y), CamFwd = Base.GetUnitAxis(EAxis::X);
	Loc += CamRight * (ShimmyNow * 100.f);
	if (ZoomNow > 1e-4f)
	{
		const float DistCm = float(FVector::Dist(Loc, ToWorld(FMatrix::Identity).GetLocation()));
		const float PullCm = FMath::Max(0.f, DistCm - CloseDistance * 100.f) * ZoomNow * 0.65f;
		Loc += CamFwd * PullCm;
	}
	if (FMath::Abs(OrbitYawNow) > 1e-3f || FMath::Abs(OrbitPitchNow) > 1e-3f)
	{
		const FQuat OrbitQ = FQuat(FVector::UpVector, FMath::DegreesToRadians(OrbitYawNow)) * FQuat(CamRight, FMath::DegreesToRadians(-OrbitPitchNow));
		Base.SetRotation((OrbitQ * Base.GetRotation()).GetNormalized());
	}
	Base.SetLocation(Loc);
	Lens->SetWorldTransform(Base);
}

bool AAshfallAssemblyBench::DevShot(const FString& Name)
{
	if (Name.IsEmpty() || Name == TEXT("auto")) { PinnedShot.Reset(); return true; }
	if (!Layout.IsValid() || !Layout->Cameras.Contains(Name)) return false;
	PinnedShot = Name;
	UpdateShot(0, true);
	return true;
}

FString AAshfallAssemblyBench::ActionLine() const
{
	if (!IsOpen()) return FString();
	const TOptional<FAshfallAssemblyActionRef> Next = Session->NextAction(HeldPartId, HeldToolId);
	if (!Next.IsSet()) return FString();
	return !Next->Action->Line.IsEmpty() ? Next->Action->Line : Next->Step->Label;
}

FAshfallBenchHudOverlay AAshfallAssemblyBench::GetHudOverlay() const
{
	FAshfallBenchHudOverlay Out;
	if (!IsOpen() || !Session.IsValid() || !Session->Job() || !Layout.IsValid() || !State.IsValid()) return Out;
	const bool bPulse = GetWorld() && GetWorld()->GetTimeSeconds() < HintPulseUntil;
	Out.bHintPulse = bPulse;
	const TOptional<FAshfallAssemblyActionRef> Next = Session->NextAction(HeldPartId, HeldToolId);
	if (!HeldPartId.IsEmpty())
	{
		Out.bCarrying = true;
		FVector2D Src;
		if (ToScreen(PointOf(PartPose(HeldPartId)), Src))
		{
			Out.Source.bValid = true;
			Out.Source.Screen = Src;
		}
		if (Next.IsSet() && Next->Action->Verb == EAshfallAssemblyVerb::Seat && Next->Action->Part == HeldPartId)
		{
			FVector2D Dst;
			if (ToScreen(SeatTargetPoint(HeldPartId, Next->Action->Target), Dst))
			{
				Out.Target.bValid = true;
				Out.Target.Screen = Dst;
				Out.Target.Label = TEXT("CLICK TO PLACE");
				Out.Target.bPulse = true;
			}
		}
	}
	else if (Next.IsSet())
	{
		const FAshfallAssemblyActionDef& A = *Next->Action;
		const FString ToolId = (!A.Tool.IsEmpty() && A.Tool != TEXT("*")) ? State->Tool(A.Tool) : FString();
		if (!ToolId.IsEmpty() && HeldToolId != ToolId)
		{
			FVector2D Src;
			if (ToScreen(PointOf(PartPose(ToolId)), Src))
			{
				Out.Source.bValid = true;
				Out.Source.Screen = Src;
				Out.Source.Label = TEXT("TAKE TOOL");
				Out.Source.bPulse = bPulse;
			}
			FVector2D Dst;
			if (ToScreen(WorkPoint(Next.GetValue(), FString()), Dst))
			{
				Out.Target.bValid = true;
				Out.Target.Screen = Dst;
			}
		}
		else if (A.Verb == EAshfallAssemblyVerb::Seat && A.Mode != TEXT("inspect"))
		{
			FVector2D Src;
			if (State->Active(A.Part) && ToScreen(PointOf(PartPose(A.Part)), Src))
			{
				Out.Source.bValid = true;
				Out.Source.Screen = Src;
				Out.Source.Label = TEXT("CLICK TO LIFT");
				Out.Source.bPulse = bPulse;
			}
			FVector2D Dst;
			if (ToScreen(SeatTargetPoint(A.Part, A.Target), Dst))
			{
				Out.Target.bValid = true;
				Out.Target.Screen = Dst;
				Out.Target.Label = TEXT("PLACE HERE");
				Out.Target.bPulse = bPulse;
			}
		}
		else
		{
			FVector2D Src;
			if (ToScreen(WorkPoint(Next.GetValue(), FString()), Src))
			{
				Out.Source.bValid = true;
				Out.Source.Screen = Src;
				Out.Source.Label = TEXT("WORK HERE");
				Out.Source.bPulse = bPulse;
			}
		}
	}
	if (!Focus.IsEmpty())
	{
		FVector FocusPoint = FVector::ZeroVector;
		bool bHasFocusPoint = false;
		if (!HeldPartId.IsEmpty() && (Focus == TEXT("seat") || Focus == TEXT("start") || Focus == TEXT("clear")))
		{
			FocusPoint = SeatTargetPoint(HeldPartId, Focus);
			bHasFocusPoint = true;
		}
		else if (Layout->Part(Focus))
		{
			FocusPoint = PointOf(PartPose(Focus));
			bHasFocusPoint = true;
		}
		else if (Layout->Marker(Focus))
		{
			FocusPoint = PointOf(MarkerPose(Focus));
			bHasFocusPoint = true;
		}
		FVector2D FocusScreen;
		if (bHasFocusPoint && ToScreen(FocusPoint, FocusScreen))
		{
			Out.Focus.bValid = true;
			Out.Focus.Screen = FocusScreen;
		}
	}
	return Out;
}

// ------------------------------------------------------------------------------------------------------------- sound
void AAshfallAssemblyBench::PlayEvent(const FString& Id) const
{
	struct FBenchAudioEntry
	{
		TArray<FString> Clips;
		float Volume = 1.f;
		float PitchMin = 0.94f;
		float PitchMax = 1.06f;
		int32 LastIndex = INDEX_NONE;
	};
	static TMap<FString, FBenchAudioEntry> Events;
	static TSet<FString> LoadedTables;
	auto LoadAudioTable = [&](const FString& FileName)
	{
		if (FileName.IsEmpty() || LoadedTables.Contains(FileName)) return;
		LoadedTables.Add(FileName);
		TSharedPtr<FJsonObject> Table;
		FString Error;
		const FString FullPath = FPaths::Combine(FPaths::ProjectContentDir(), TEXT("Ashfall/Data/Json/assembly"), FileName);
		if (!AshfallJson::LoadObjectFile(FullPath, Table, Error)) return;
		const TSharedPtr<FJsonObject> Data = AshfallJson::GetObject(Table, TEXT("data"));
		for (const TSharedPtr<FJsonObject>& E : AshfallJson::GetObjectArray(Data.IsValid() ? Data : Table, TEXT("events")))
		{
			const FString EventId = AshfallJson::GetString(E, TEXT("id"));
			const TArray<FString> List = AshfallJson::GetStringArray(E, TEXT("clips"));
			if (EventId.IsEmpty() || List.Num() == 0) continue;
			FBenchAudioEntry& Entry = Events.FindOrAdd(EventId);
			for (const FString& C : List) Entry.Clips.AddUnique(C);
			double Vol = 1.0;
			if (E->TryGetNumberField(TEXT("volume"), Vol)) Entry.Volume = FMath::Clamp(float(Vol), 0.05f, 2.0f);
			const TArray<TSharedPtr<FJsonValue>>* PitchArr = nullptr;
			if (E->TryGetArrayField(TEXT("pitchRange"), PitchArr) && PitchArr && PitchArr->Num() >= 2)
			{
				const float Lo = float((*PitchArr)[0]->AsNumber()), Hi = float((*PitchArr)[1]->AsNumber());
				if (Lo > 0.2f && Hi >= Lo) { Entry.PitchMin = Lo; Entry.PitchMax = Hi; }
			}
		}
	};
	LoadAudioTable(TEXT("AssemblyAudioTable.json"));
	LoadAudioTable(TEXT("ArmourBenchAudioTable.json"));
	if (Layout.IsValid() && !Layout->AudioTableAssetPath.IsEmpty())
	{
		LoadAudioTable(FPaths::GetBaseFilename(Layout->AudioTableAssetPath) + TEXT(".json"));
	}
	FBenchAudioEntry* Entry = Events.Find(Id);
	auto ResolveFallbackBenchSound = [](const FString& EventId) -> FString
	{
		static int32 FallbackPick = 0;
		const int32 Step = ++FallbackPick;
		if (EventId.StartsWith(TEXT("asm.vise")) || EventId.StartsWith(TEXT("asm.clamp")))
		{
			if (EventId.Contains(TEXT("bite")) || EventId.Contains(TEXT("close")))
				return TEXT("/Game/Ashfall/Ported/Audio/BurnZones/work_unbolt.work_unbolt");
			if (EventId.Contains(TEXT("release")) || EventId.Contains(TEXT("open")))
				return TEXT("/Game/Ashfall/Ported/Audio/BurnZones/creak.creak");
			return FString::Printf(TEXT("/Game/Ashfall/Ported/Audio/ElevenLabs/Bench/damper/damper_tick_0%d.damper_tick_0%d"), (Step % 4) + 1, (Step % 4) + 1);
		}
		if (EventId.StartsWith(TEXT("asm.latch")) || EventId.StartsWith(TEXT("asm.screw")))
		{
			return (Step % 2 == 0)
				? FString(TEXT("/Game/Ashfall/Ported/Audio/ElevenLabs/terminal_click.terminal_click"))
				: FString::Printf(TEXT("/Game/Ashfall/Ported/Audio/ElevenLabs/Bench/damper/damper_tick_0%d.damper_tick_0%d"), (Step % 4) + 1, (Step % 4) + 1);
		}
		if (EventId.StartsWith(TEXT("asm.tap")))
			return TEXT("/Game/Ashfall/Ported/Audio/ElevenLabs/Combat/target_clang.target_clang");
		if (EventId.StartsWith(TEXT("asm.seat")) || EventId.StartsWith(TEXT("asm.part")))
			return TEXT("/Game/Ashfall/Ported/Audio/BurnZones/piece_drop.piece_drop");
		return TEXT("/Game/Ashfall/Ported/Audio/BurnZones/creak.creak");
	};
	USoundBase* Sound = nullptr;
	float Vol = 0.74f;
	float Pitch = FMath::FRandRange(0.95f, 1.06f);
	if (Entry && Entry->Clips.Num() > 0)
	{
		int32 Pick = FMath::RandHelper(Entry->Clips.Num());
		if (Entry->Clips.Num() > 1 && Pick == Entry->LastIndex)
		{
			Pick = (Pick + 1 + FMath::RandHelper(Entry->Clips.Num() - 1)) % Entry->Clips.Num();
		}
		Entry->LastIndex = Pick;
		Vol = Entry->Volume * 0.74f;
		Pitch = FMath::FRandRange(Entry->PitchMin, Entry->PitchMax);
		Sound = LoadObject<USoundBase>(nullptr, *SoundPath(Entry->Clips[Pick]), nullptr, LOAD_NoWarn | LOAD_Quiet);
	}
	else if (!Id.StartsWith(TEXT("asm.vise")) && !Id.StartsWith(TEXT("asm.clamp")) && !Id.StartsWith(TEXT("asm.latch"))
		&& !Id.StartsWith(TEXT("asm.screw")) && !Id.StartsWith(TEXT("asm.seat")) && !Id.StartsWith(TEXT("asm.tap")))
	{
		return;
	}
	if (!Sound)
	{
		Sound = LoadObject<USoundBase>(nullptr, *ResolveFallbackBenchSound(Id), nullptr, LOAD_NoWarn | LOAD_Quiet);
	}
	if (Sound)
		UGameplayStatics::PlaySoundAtLocation(this, Sound, GetActorLocation(), Vol, Pitch);
}

void AAshfallAssemblyBench::PlayLine(const FAshfallBenchLine& Line) const
{
	if (Line.Clip.IsEmpty()) return;
	if (USoundBase* Sound = LoadObject<USoundBase>(nullptr, *SoundPath(Line.Clip), nullptr, LOAD_NoWarn | LOAD_Quiet))
		UGameplayStatics::PlaySound2D(this, Sound);
}

// ------------------------------------------------------------------------------------------------------------- QA
TSharedRef<FJsonObject> AAshfallAssemblyBench::QaSnapshot() const
{
	const TSharedRef<FJsonObject> O = MakeShared<FJsonObject>();
	O->SetBoolField(TEXT("available"), bDataLoaded);
	O->SetStringField(TEXT("bench"), InstancePath);
	O->SetStringField(TEXT("station"), StationId());
	O->SetStringField(TEXT("recipe"), Recipe.IsValid() ? Recipe->Id : FString());
	O->SetBoolField(TEXT("open"), IsOpen());
	if (!Session.IsValid()) return O;
	O->SetStringField(TEXT("lastNotice"), Session->LastNotice());
	O->SetBoolField(TEXT("pausedForParts"), Session->PausedForParts());
	O->SetStringField(TEXT("waitingNotice"), Session->WaitingNotice());
	if (Session->LastResult().IsSet())
	{
		const TSharedRef<FJsonObject> R = MakeShared<FJsonObject>();
		R->SetStringField(TEXT("quality"), Session->LastResult()->Quality == EAshfallCraftQuality::Rough ? TEXT("Rough") : Session->LastResult()->Quality == EAshfallCraftQuality::Fine ? TEXT("Fine") : TEXT("Standard"));
		R->SetNumberField(TEXT("score"), Session->LastResult()->Score);
		R->SetNumberField(TEXT("faults"), Session->LastResult()->Faults);
		R->SetNumberField(TEXT("seconds"), Session->LastResult()->Seconds);
		O->SetObjectField(TEXT("lastResult"), R);
	}
	const FAshfallAssemblyJob* Job = Session->Job();
	if (!IsOpen() || !Job) return O;
	O->SetStringField(TEXT("phase"), TEXT("Working"));
	O->SetBoolField(TEXT("detached"), Session->Detached());
	O->SetBoolField(TEXT("firstBuild"), Session->FirstBuild());
	if (const FAshfallAssemblyStageDef* Stage = Job->Stage())
	{
		const TSharedRef<FJsonObject> S = MakeShared<FJsonObject>();
		S->SetStringField(TEXT("id"), Stage->Id); S->SetStringField(TEXT("label"), Stage->Label);
		S->SetNumberField(TEXT("index"), Job->StageIndex()); S->SetNumberField(TEXT("of"), Job->Recipe().Stages.Num());
		O->SetObjectField(TEXT("stage"), S);
	}
	O->SetNumberField(TEXT("seconds"), Job->Seconds);
	O->SetNumberField(TEXT("score"), Job->Score());
	O->SetNumberField(TEXT("faults"), Job->Faults());
	TArray<TSharedPtr<FJsonValue>> Actions;
	for (const FAshfallAssemblyActionRef& R : Job->OpenActions())
	{
		const TSharedRef<FJsonObject> A = MakeShared<FJsonObject>();
		A->SetStringField(TEXT("id"), R.Id()); A->SetStringField(TEXT("step"), R.Step->Id); A->SetStringField(TEXT("key"), R.Action->Key);
		A->SetStringField(TEXT("verb"), LexToString(R.Action->Verb)); A->SetStringField(TEXT("mode"), R.Action->Mode);
		A->SetStringField(TEXT("part"), R.Action->Part); A->SetStringField(TEXT("tool"), R.Action->Tool); A->SetStringField(TEXT("toolMode"), R.Action->ToolMode);
		A->SetStringField(TEXT("target"), R.Action->Target); A->SetNumberField(TEXT("turns"), R.Action->Turns);
		A->SetNumberField(TEXT("lo"), R.Action->Lo); A->SetNumberField(TEXT("hi"), R.Action->Hi); A->SetNumberField(TEXT("count"), R.Action->Count);
		A->SetBoolField(TEXT("optional"), R.Step->bOptional); A->SetBoolField(TEXT("recovery"), R.Step->bRecovery);
		// screen points are pixels from the top-left (Unreal), not Unity's bottom-left
		auto Screen = [&](const TCHAR* Field, const FVector& P) { FVector2D S; if (ToScreen(P, S)) { TArray<TSharedPtr<FJsonValue>> V = { MakeShared<FJsonValueNumber>(S.X), MakeShared<FJsonValueNumber>(S.Y) }; A->SetArrayField(Field, V); } };
		Screen(TEXT("at"), WorkPoint(R, FString()));
		if (Layout->Part(R.Action->Part) && State->Active(R.Action->Part)) Screen(TEXT("partAt"), PointOf(PartPose(R.Action->Part)));
		if (R.Action->Verb == EAshfallAssemblyVerb::Seat && R.Action->Mode != TEXT("inspect")) Screen(TEXT("targetAt"), SeatTargetPoint(R.Action->Part, R.Action->Target));
		else if (Layout->Marker(R.Action->Target)) Screen(TEXT("targetAt"), PointOf(MarkerPose(R.Action->Target)));
		const FString ToolId = R.Action->Tool.IsEmpty() || R.Action->Tool == TEXT("*") ? FString() : State->Tool(R.Action->Tool);
		if (!ToolId.IsEmpty()) { Screen(TEXT("toolAt"), PointOf(PartPose(ToolId))); A->SetBoolField(TEXT("toolInHand"), ToolId == HeldToolId); }
		TArray<TSharedPtr<FJsonValue>> Marks;
		for (const FString& T : R.Action->Targets) { FVector2D S; if (Layout->Marker(T) && ToScreen(PointOf(MarkerPose(T)), S)) { const TSharedRef<FJsonObject> M = MakeShared<FJsonObject>(); M->SetStringField(TEXT("id"), T); M->SetArrayField(TEXT("at"), { MakeShared<FJsonValueNumber>(S.X), MakeShared<FJsonValueNumber>(S.Y) }); Marks.Add(MakeShared<FJsonValueObject>(M)); } }
		A->SetArrayField(TEXT("marks"), Marks);
		Actions.Add(MakeShared<FJsonValueObject>(A));
	}
	O->SetArrayField(TEXT("actions"), Actions);
	const TOptional<FAshfallAssemblyActionRef> Next = Session->NextAction(HeldPartId, HeldToolId);
	O->SetStringField(TEXT("next"), Next.IsSet() ? Next->Id() : FString());
	const TSharedRef<FJsonObject> Held = MakeShared<FJsonObject>();
	Held->SetStringField(TEXT("part"), HeldPartId); Held->SetStringField(TEXT("tool"), HeldToolId);
	if (const FAshfallBenchPartDef* T = HeldToolId.IsEmpty() ? nullptr : Layout->Part(HeldToolId))
		Held->SetStringField(TEXT("toolMode"), ToolMode(T->Id));
	O->SetObjectField(TEXT("held"), Held);
	if (Verb.IsValid()) { O->SetStringField(TEXT("verb"), VerbRef.Id()); O->SetNumberField(TEXT("verbGauge"), GaugeValue); O->SetStringField(TEXT("cue"), Cue); }
	const TSharedRef<FJsonObject> Camera = MakeShared<FJsonObject>();
	Camera->SetStringField(TEXT("shot"), Shot); Camera->SetStringField(TEXT("pinned"), PinnedShot);
	Camera->SetNumberField(TEXT("orbitYaw"), OrbitYawNow); Camera->SetNumberField(TEXT("orbitPitch"), OrbitPitchNow);
	Camera->SetNumberField(TEXT("zoom"), ZoomNow); Camera->SetNumberField(TEXT("shimmy"), ShimmyNow);
	Camera->SetNumberField(TEXT("viseYaw"), ViseYaw);
	TArray<TSharedPtr<FJsonValue>> Shots;
	for (const auto& C : Layout->Cameras) Shots.Add(MakeShared<FJsonValueString>(C.Key));
	Camera->SetArrayField(TEXT("shots"), Shots);
	O->SetObjectField(TEXT("camera"), Camera);
	TArray<TSharedPtr<FJsonValue>> Voice;
	for (const FString& T : Session->VoiceSaid) Voice.Add(MakeShared<FJsonValueString>(T));
	O->SetArrayField(TEXT("voiceSaid"), Voice);
	const TSharedRef<FJsonObject> Hint = MakeShared<FJsonObject>();
	Hint->SetNumberField(TEXT("level"), Session->HintLevel()); Hint->SetNumberField(TEXT("idle"), Session->Idle());
	O->SetObjectField(TEXT("hint"), Hint);
	O->SetNumberField(TEXT("blobLength"), Session->Blob().Len());
	return O;
}
