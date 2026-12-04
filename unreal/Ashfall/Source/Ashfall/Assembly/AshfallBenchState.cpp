#include "Assembly/AshfallBenchState.h"

#include "Assembly/AshfallAssemblyJob.h"
#include "Game/AshfallJson.h"
#include "Misc/Paths.h"

// ------------------------------------------------------------------------------------------------------------ wipe mask
bool FAshfallWipeMask::Clean(int32 U, int32 V)
{
	if (U < 0 || V < 0 || U >= N || V >= N || Cells[V * N + U] != 0) return false;
	Cells[V * N + U] = 255; Cleaned++; Version++;
	return true;
}
void FAshfallWipeMask::Fill() { for (uint8& C : Cells) C = 255; Cleaned = Cells.Num(); Version++; }
void FAshfallWipeMask::Clear() { for (uint8& C : Cells) C = 0; Cleaned = 0; Version++; }
void FAshfallWipeMask::Set(float Share)
{
	const int32 Want = FMath::RoundHalfToEven(FMath::Clamp(Share, 0.f, 1.f) * Cells.Num());
	if (Want >= Cells.Num()) { Fill(); return; }
	if (Want <= 0) { Clear(); return; }
	TArray<TPair<float, int32>> Rank;
	for (int32 i = 0; i < Cells.Num(); ++i)
	{
		const int32 U = i % N, V = i / N;
		Rank.Emplace(FMath::Sin(U * .9f + 1.3f) * FMath::Cos(V * .7f + 2.1f) + .35f * FMath::Sin((U + V) * 1.7f), i);
	}
	Rank.StableSort([](const TPair<float, int32>& A, const TPair<float, int32>& B) { return A.Key < B.Key; });
	for (int32 k = 0; k < Rank.Num(); ++k) Cells[Rank[k].Value] = k < Want ? 255 : 0;
	Cleaned = Want; Version++;
}

FVector4 FAshfallBenchClipTrack::Sample(float Time) const
{
	if (Times.Num() == 0) return FVector4(0, 0, 0, 1);
	if (Time <= Times[0]) return Values[0];
	if (Time >= Times.Last()) return Values.Last();
	int32 i = 1;
	while (i < Times.Num() && Times[i] < Time) ++i;
	const float A = (Time - Times[i - 1]) / FMath::Max(1e-6f, Times[i] - Times[i - 1]);
	if (Kind == 0)
	{
		const FQuat Q0(Values[i - 1].X, Values[i - 1].Y, Values[i - 1].Z, Values[i - 1].W), Q1(Values[i].X, Values[i].Y, Values[i].Z, Values[i].W);
		const FQuat Q = FQuat::Slerp(Q0, Q1, A);
		return FVector4(Q.X, Q.Y, Q.Z, Q.W);
	}
	return Values[i - 1] + (Values[i] - Values[i - 1]) * A;
}

// ------------------------------------------------------------------------------------------------------------ layout
bool FAshfallBenchPartDef::IsBit() const { for (const FString& T : Tags) if (T.StartsWith(TEXT("bit:"))) return true; return false; }
bool FAshfallBenchPartDef::IsTool() const { return Kind == TEXT("tool") && !IsBit(); }

const FAshfallBenchPartDef* FAshfallBenchLayout::Part(const FString& Id) const { return Parts.FindByPredicate([&](const FAshfallBenchPartDef& P) { return P.Id == Id; }); }
const FAshfallBenchMarkerDef* FAshfallBenchLayout::Marker(const FString& Id) const { return Markers.FindByPredicate([&](const FAshfallBenchMarkerDef& M) { return M.Id == Id; }); }
const FAshfallBenchParamDef* FAshfallBenchLayout::Param(const FString& Id) const { return Params.FindByPredicate([&](const FAshfallBenchParamDef& M) { return M.Id == Id; }); }

namespace
{
	using namespace AshfallJson;

	FMatrix Matrix16(const TSharedPtr<FJsonObject>& O, const TCHAR* Field, bool* bOk = nullptr)
	{
		const TArray<TSharedPtr<FJsonValue>>* Arr = nullptr;
		FMatrix M = FMatrix::Identity;
		const bool bHas = O.IsValid() && O->TryGetArrayField(Field, Arr) && Arr->Num() == 16;
		if (bOk) *bOk = bHas;
		if (!bHas) return M;
		// row-major [r][c] as written; FMatrix stores M[row][col] too: kept as given (Unity column-vector convention)
		for (int32 r = 0; r < 4; ++r) for (int32 c = 0; c < 4; ++c) M.M[r][c] = (*Arr)[r * 4 + c]->AsNumber();
		return M;
	}
	FString RefPath(const TSharedPtr<FJsonObject>& O, const TCHAR* Field)
	{
		const TSharedPtr<FJsonObject> R = GetObject(O, Field);
		return R.IsValid() ? GetString(R, TEXT("path")) : FString();
	}
	TArray<FString> RefPaths(const TSharedPtr<FJsonObject>& O, const TCHAR* Field)
	{
		TArray<FString> Out;
		for (const TSharedPtr<FJsonObject>& R : GetObjectArray(O, Field)) Out.Add(GetString(R, TEXT("path")));
		return Out;
	}
}

bool FAshfallBenchLayout::FromJsonObject(const TSharedPtr<FJsonObject>& O, FAshfallBenchLayout& Out, FString& OutError)
{
	if (!O.IsValid()) { OutError = TEXT("empty bench record"); return false; }
	Out = FAshfallBenchLayout();
	Out.Prefab = GetString(O, TEXT("prefab"));
	Out.InstancePath = GetString(O, TEXT("instancePath"));
	Out.RootName = GetString(O, TEXT("rootName"));
	if (const TSharedPtr<FJsonObject> B = GetObject(O, TEXT("bench")))
	{
		Out.StationId = GetString(B, TEXT("stationId"));
		if (const TSharedPtr<FJsonObject> Rec = GetObject(B, TEXT("recipe"))) Out.RecipeAssetPath = GetString(Rec, TEXT("asset"));
		// Unity's Armour bench (vest / plate repair) prefabs exported the default station_field_fabricator instead of station_armour_bench.
		if ((Out.InstancePath.Contains(TEXT("Armour bench")) || Out.RecipeAssetPath.Contains(TEXT("field_vest")))
			&& (Out.StationId.IsEmpty() || Out.StationId == TEXT("station_field_fabricator")))
		{
			Out.StationId = TEXT("station_armour_bench");
		}
		if (const TSharedPtr<FJsonObject> Audio = GetObject(B, TEXT("audioTable"))) Out.AudioTableAssetPath = GetString(Audio, TEXT("asset"));
		if (const TSharedPtr<FJsonObject> Roles = GetObject(B, TEXT("roles")))
		{
			Out.ToolStore = GetString(Roles, TEXT("toolStore"), Out.ToolStore);
			Out.ToolPrefix = GetString(Roles, TEXT("toolPrefix"), Out.ToolPrefix);
			Out.Holder = GetString(Roles, TEXT("holder"), Out.Holder);
			Out.TestBoard = GetString(Roles, TEXT("testBoard"), Out.TestBoard);
			Out.Schematic = GetString(Roles, TEXT("schematic"), Out.Schematic);
			Out.WorkSurface = GetString(Roles, TEXT("workSurface"), Out.WorkSurface);
			Out.AxisTool = GetString(Roles, TEXT("axisTool"), Out.AxisTool);
			Out.HolderSwivel = GetString(Roles, TEXT("holderSwivel"), Out.HolderSwivel);
		}
		Out.SurfacePath = RefPath(B, TEXT("surface"));
		const FVector R = GetVector3(B, TEXT("reach"), FVector(1.08, .6, 0));
		Out.Reach = FVector2D(R.X, R.Y);
		Out.WipeIds = GetStringArray(B, TEXT("wipeIds"));
		for (const TSharedPtr<FJsonObject>& L : GetObjectArray(B, TEXT("lamps")))
			Out.Lamps.Add({ GetString(L, TEXT("part")), GetColor(L, TEXT("color"), FLinearColor(0, 1, 1)), (float)GetNumber(L, TEXT("asFound"), 1) });
	}
	if (const TSharedPtr<FJsonObject> S = GetObject(O, TEXT("session"))) Out.bPartsOnlyWhenOpen = GetBool(S, TEXT("partsOnlyWhenOpen"));
	for (const TSharedPtr<FJsonObject>& P : GetObjectArray(O, TEXT("parts")))
	{
		FAshfallBenchPartDef D;
		D.Id = GetString(P, TEXT("id"));
		D.Label = GetString(P, TEXT("label"));
		D.Kind = GetString(P, TEXT("kind"), TEXT("part"));
		D.Material = GetString(P, TEXT("material"), TEXT("steel"));
		D.Mass = GetString(P, TEXT("mass"), TEXT("light"));
		D.Item = GetString(P, TEXT("item"));
		D.ParentId = GetString(P, TEXT("parentId"));
		D.HomePlace = GetString(P, TEXT("homePlace"));
		D.Bit = GetString(P, TEXT("bit"));
		D.HeldBy = GetStringArray(P, TEXT("heldBy"));
		D.Tags = GetStringArray(P, TEXT("tags"));
		D.Modes = GetStringArray(P, TEXT("modes"));
		D.bHasClear = GetBool(P, TEXT("hasClear"));
		D.bActiveInPrefab = GetBool(P, TEXT("activeInPrefab"), true);
		D.Path = GetString(P, TEXT("path"));
		D.LocalMatrix = Matrix16(P, TEXT("matrix"));
		if (!D.Id.IsEmpty()) Out.Parts.Add(MoveTemp(D));
	}
	for (const TSharedPtr<FJsonObject>& M : GetObjectArray(O, TEXT("markers")))
	{
		FAshfallBenchMarkerDef D;
		const FString Kind = GetString(M, TEXT("kind"), TEXT("Place"));
		D.Kind = Kind == TEXT("Mark") ? EAshfallBenchMarkerKind::Mark : Kind == TEXT("Path") ? EAshfallBenchMarkerKind::Path : Kind == TEXT("Zone") ? EAshfallBenchMarkerKind::Zone : EAshfallBenchMarkerKind::Place;
		D.Id = GetString(M, TEXT("id"));
		D.OwnerPart = GetString(M, TEXT("ownerPart"));
		D.Material = GetString(M, TEXT("material"), TEXT("rubber"));
		D.HeldBy = GetString(M, TEXT("heldBy"));
		D.Accepts = GetStringArray(M, TEXT("accepts"));
		D.HoldAbove = (float)GetNumber(M, TEXT("holdAbove"), .5);
		D.bPassive = GetBool(M, TEXT("passive"));
		D.Size = GetVector3(M, TEXT("size"), FVector(.012));
		D.Path = GetString(M, TEXT("path"));
		D.LocalMatrix = Matrix16(M, TEXT("matrix"));
		const TArray<TSharedPtr<FJsonValue>>* Pts = nullptr;
		if (M->TryGetArrayField(TEXT("pointPositions"), Pts))
			for (const TSharedPtr<FJsonValue>& V : *Pts)
			{
				const TArray<TSharedPtr<FJsonValue>>& C = V->AsArray();
				if (C.Num() == 3) D.PointPositions.Add(FVector(C[0]->AsNumber(), C[1]->AsNumber(), C[2]->AsNumber()));
			}
		if (!D.Id.IsEmpty()) Out.Markers.Add(MoveTemp(D));
	}
	for (const TSharedPtr<FJsonObject>& M : GetObjectArray(O, TEXT("params")))
	{
		FAshfallBenchParamDef D;
		D.Id = GetString(M, TEXT("id"));
		D.Path = GetString(M, TEXT("path"));
		D.AsFound = (float)GetNumber(M, TEXT("asFound"), 0);
		D.bContinuous = GetBool(M, TEXT("continuous"));
		D.TargetPath = RefPath(M, TEXT("target"));
		D.BasePosition = GetVector3(M, TEXT("basePosition"));
		D.BaseEuler = GetVector3(M, TEXT("baseEuler"));
		D.Move = GetVector3(M, TEXT("move"));
		D.Turn = GetVector3(M, TEXT("turn"));
		const TSharedPtr<FJsonObject> Clip = GetObject(M, TEXT("clip"));
		D.bHasClip = Clip.IsValid() && !GetString(Clip, TEXT("asset")).IsEmpty();
		D.ShownHigh = RefPaths(M, TEXT("shownHigh"));
		D.ShownLow = RefPaths(M, TEXT("shownLow"));
		D.SwitchAt = (float)GetNumber(M, TEXT("switchAt"), .5);
		if (const TSharedPtr<FJsonObject> ClipTracks = GetObject(M, TEXT("clipTracks")))
		{
			D.ClipLength = (float)GetNumber(ClipTracks, TEXT("length"), 0);
			for (const TSharedPtr<FJsonObject>& T : GetObjectArray(ClipTracks, TEXT("tracks")))
			{
				if (GetBool(T, TEXT("missing"))) continue;
				FAshfallBenchClipTrack Tr;
				Tr.ObjectPath = GetString(T, TEXT("objectPath"));
				const FString Kind = GetString(T, TEXT("kind"));
				Tr.Kind = Kind == TEXT("position") ? 1 : Kind == TEXT("scale") ? 2 : 0;
				const TArray<TSharedPtr<FJsonValue>>* Times = nullptr; const TArray<TSharedPtr<FJsonValue>>* Values = nullptr;
				if (T->TryGetArrayField(TEXT("times"), Times)) for (const TSharedPtr<FJsonValue>& V : *Times) Tr.Times.Add((float)V->AsNumber());
				if (T->TryGetArrayField(TEXT("values"), Values))
					for (const TSharedPtr<FJsonValue>& V : *Values)
					{
						const TArray<TSharedPtr<FJsonValue>>& C = V->AsArray();
						Tr.Values.Add(FVector4(C.Num() > 0 ? C[0]->AsNumber() : 0, C.Num() > 1 ? C[1]->AsNumber() : 0, C.Num() > 2 ? C[2]->AsNumber() : 0, C.Num() > 3 ? C[3]->AsNumber() : 1));
					}
				const TArray<TSharedPtr<FJsonValue>>* Found = nullptr;
				if (T->TryGetArrayField(TEXT("foundLocal"), Found) && Found->Num() == 10)
				{
					auto N = [&](int32 k) { return (*Found)[k]->AsNumber(); };
					Tr.FoundPosition = FVector(N(0), N(1), N(2)); Tr.FoundRotation = FQuat(N(3), N(4), N(5), N(6)); Tr.FoundScale = FVector(N(7), N(8), N(9));
				}
				Tr.ParentBench = Matrix16(T, TEXT("parentBench"));
				if (Tr.Times.Num() == Tr.Values.Num() && Tr.Times.Num() > 0) D.ClipTracks.Add(MoveTemp(Tr));
			}
		}
		if (!D.Id.IsEmpty()) Out.Params.Add(MoveTemp(D));
	}
	for (const TSharedPtr<FJsonObject>& R : GetObjectArray(O, TEXT("renderers")))
		Out.Renderers.Add({ GetString(R, TEXT("path")), Matrix16(R, TEXT("matrix")), GetBool(R, TEXT("activeInPrefab"), true) && GetBool(R, TEXT("enabled"), true) });
	bool bSurface = false;
	Out.SurfaceMatrix = Matrix16(O, TEXT("surfaceMatrix"), &bSurface);
	for (const TSharedPtr<FJsonObject>& C : GetObjectArray(O, TEXT("cameras")))
	{
		const FString Name = GetString(C, TEXT("name"));
		if (Name.StartsWith(TEXT("cam_bench_"))) Out.Cameras.Add(Name.Mid(10), TPair<FMatrix, float>(Matrix16(C, TEXT("matrix")), (float)GetNumber(C, TEXT("fovVertical"), 60)));
	}
	bool bRoot = false;
	Out.RootWorld = Matrix16(O, TEXT("rootWorldMatrix"), &bRoot);
	Out.bHasRootWorld = bRoot;
	return true;
}

FString FAshfallBenchLayout::DataPath()
{
	return FPaths::Combine(FPaths::ProjectContentDir(), TEXT("Ashfall/Data/Json/benches/benches.json"));
}

bool FAshfallBenchLayout::LoadAll(const FString& Path, TArray<FAshfallBenchLayout>& Out, FString& OutError)
{
	TSharedPtr<FJsonObject> Root;
	if (!AshfallJson::LoadObjectFile(Path, Root, OutError)) return false;
	for (const TSharedPtr<FJsonObject>& B : AshfallJson::GetObjectArray(Root, TEXT("benches")))
	{
		FAshfallBenchLayout L;
		if (!FromJsonObject(B, L, OutError)) return false;
		Out.Add(MoveTemp(L));
	}
	return true;
}

// ------------------------------------------------------------------------------------------------------------ state
FAshfallBenchState::FAshfallBenchState(TSharedRef<const FAshfallBenchLayout> InLayout)
	: LayoutRef(InLayout)
{
	ResetAsFound();
}

FAshfallWipeMask* FAshfallBenchState::Wipe(const FString& ZoneId)
{
	if (ZoneId.IsEmpty()) return nullptr;
	if (FAshfallWipeMask* M = WipeMasks.Find(ZoneId)) return M;
	return &WipeMasks.Add(ZoneId, FAshfallWipeMask(ZoneId));
}

void FAshfallBenchState::Put(const FString& PartId, const FString& Target)
{
	const FAshfallBenchPartDef* P = Layout().Part(PartId);
	if (!P) return;
	if (Target == TEXT("gone")) { Places.Add(PartId, TEXT("gone")); Changed.Broadcast(TEXT("place"), PartId); return; }
	if (Target != TEXT("seat") && Target != TEXT("start") && Target != TEXT("clear") && Target != TEXT("loose") && Target != TEXT("held"))
	{
		const FAshfallBenchMarkerDef* M = Layout().Marker(Target);
		if (!M || M->Kind != EAshfallBenchMarkerKind::Place) { Unknown.Add(PartId + TEXT(">") + Target); return; }
	}
	Places.Add(PartId, Target == TEXT("start") ? FString(TEXT("clear")) : Target);
	Changed.Broadcast(TEXT("place"), PartId);
}

void FAshfallBenchState::SetParam(const FString& Id, float Value)
{
	const FAshfallBenchParamDef* D = Layout().Param(Id);
	if (!D) return;
	Params.Add(Id, D->bContinuous ? Value : FMath::Clamp(Value, 0.f, 1.f));
	Changed.Broadcast(TEXT("param"), Id);
}

bool FAshfallBenchState::SetLamp(const FString& PartId, float Level)
{
	if (!Layout().Lamps.ContainsByPredicate([&](const FAshfallBenchLampDef& L) { return L.Part == PartId; }) || !Layout().Part(PartId)) return false;
	Lamps.Add(PartId, FMath::Clamp(Level, 0.f, 1.f));
	Changed.Broadcast(TEXT("lamp"), PartId);
	return true;
}

void FAshfallBenchState::ResetAsFound()
{
	Places.Reset();
	Hidden.Reset();
	for (const FAshfallBenchPartDef& P : Layout().Parts) Places.Add(P.Id, TEXT("seat"));
	for (const FAshfallBenchPartDef& P : Layout().Parts) if (!P.HomePlace.IsEmpty()) Put(P.Id, P.HomePlace);
	for (const FAshfallBenchParamDef& M : Layout().Params) Params.Add(M.Id, M.AsFound);
	for (const FAshfallBenchLampDef& L : Layout().Lamps) SetLamp(L.Part, L.AsFound);
	for (const FString& W : Layout().WipeIds) Wipe(W);
	for (auto& W : WipeMasks) { W.Value.Clear(); Changed.Broadcast(TEXT("wipe"), W.Key); }
	HideWaiting();
	Changed.Broadcast(TEXT("reset"), FString());
}

void FAshfallBenchState::Rebuild(const FAshfallAssemblyJob* Job)
{
	ResetAsFound();
	if (!Job) return;
	for (const FString& E : Job->Recipe().StartingEffects) ApplyEffect(E);
	for (const FAshfallAssemblyStepDef* Step : Job->Recipe().Steps())
	{
		for (const FAshfallAssemblyActionDef& A : Step->Actions) if (Job->ActionDone(Step->Id, A.Key) && !Job->ActionReplaced(Step->Id, A.Key)) ApplyAction(A);
		if (Job->IsDone(Step->Id)) for (const FString& E : Step->Effects) ApplyEffect(E);
	}
	for (const auto& Pending : Job->PendingRecoveries()) if (Pending.Value) for (const FString& E : Pending.Value->Effects) ApplyEffect(E);
	HideWaiting();
}

void FAshfallBenchState::ApplyAction(const FAshfallAssemblyActionDef& A)
{
	const FAshfallBenchPartDef* P = Layout().Part(A.Part);
	if (A.Verb == EAshfallAssemblyVerb::Seat && P && A.Mode != TEXT("inspect") && !A.Target.IsEmpty()) Put(P->Id, A.Target);
	else if (A.Verb == EAshfallAssemblyVerb::Turn && P && P->IsFastener() && A.Drive.IsEmpty() && A.Mode != TEXT("reveal") && OnParent(P->Id)) Put(P->Id, A.Turns < 0 ? TEXT("clear") : TEXT("seat"));
	else if (A.Verb == EAshfallAssemblyVerb::Window && A.Mode == TEXT("strike") && P && P->bHasClear && A.Drive.IsEmpty() && OnParent(P->Id)) Put(P->Id, A.To < .5f ? TEXT("seat") : TEXT("clear"));
	if (!A.Drive.IsEmpty() && (A.Verb == EAshfallAssemblyVerb::Turn || A.Verb == EAshfallAssemblyVerb::Window)) SetParam(A.Drive, A.To);
	if (A.Verb == EAshfallAssemblyVerb::Wipe && !A.Target.IsEmpty())
	{
		FAshfallWipeMask* W = Wipe(A.Target);
		if (W->Coverage() < 1) { W->Fill(); Changed.Broadcast(TEXT("wipe"), A.Target); }
	}
	for (const FString& E : A.Effects) ApplyEffect(E);
}

bool FAshfallBenchState::ApplyEffect(const FString& InEffect)
{
	if (InEffect.TrimStartAndEnd().IsEmpty()) return false;
	const FString Effect = FAshfallAssemblyRecipeData::EffectBody(InEffect);
	if (Effect.StartsWith(TEXT("~")))
	{
		int32 Eq = INDEX_NONE;
		Effect.FindChar(TEXT('='), Eq);
		const FString Id = (Eq > 0 ? Effect.Mid(1, Eq - 1) : Effect.Mid(1)).TrimStartAndEnd();
		float Share = 1;
		if (Eq > 0)
		{
			const FString V = Effect.Mid(Eq + 1).TrimStartAndEnd();
			if (!V.IsNumeric()) { Unknown.Add(Effect); return false; }
			Share = FCString::Atof(*V);
		}
		const FAshfallBenchMarkerDef* Zone = Layout().Marker(Id);
		if (!Layout().WipeIds.Contains(Id) && !(Zone && Zone->Kind == EAshfallBenchMarkerKind::Zone)) { Unknown.Add(Effect); return false; }
		Wipe(Id)->Set(Share);
		Changed.Broadcast(TEXT("wipe"), Id);
		return true;
	}
	int32 At = INDEX_NONE;
	if (Effect.FindChar(TEXT('>'), At) && At > 0)
	{
		const FString PartId = Effect.Left(At).TrimStartAndEnd();
		if (!Layout().Part(PartId)) { Unknown.Add(Effect); return false; }
		Put(PartId, Effect.Mid(At + 1).TrimStartAndEnd());
		return true;
	}
	if (Effect.FindChar(TEXT('='), At) && At > 0)
	{
		const FString Id = Effect.Left(At).TrimStartAndEnd();
		const FString V = Effect.Mid(At + 1).TrimStartAndEnd();
		if (V.IsNumeric())
		{
			if (Layout().Param(Id)) { SetParam(Id, FCString::Atof(*V)); return true; }
			if (SetLamp(Id, FCString::Atof(*V))) return true;
		}
	}
	Unknown.Add(Effect);
	return false;
}

bool FAshfallBenchState::IsWaiting(const FString& PartId) const
{
	if (WaitingSpecs.Num() == 0) return false;
	TSet<FString> Seen;
	for (const FAshfallBenchPartDef* At = Layout().Part(PartId); At; At = Layout().Part(At->ParentId))
	{
		bool bAgain = false;
		Seen.Add(At->Id, &bAgain);
		if (bAgain) break;
		for (const FString& Spec : WaitingSpecs)
			if (Spec.EndsWith(TEXT(".")) ? At->Id.StartsWith(Spec, ESearchCase::CaseSensitive) : At->Id == Spec) return true;
	}
	return false;
}

void FAshfallBenchState::HideWaiting()
{
	for (const FAshfallBenchPartDef& P : Layout().Parts)
		if (!Hidden.Contains(P.Id) && IsWaiting(P.Id)) { Hidden.Add(P.Id); Changed.Broadcast(TEXT("shown"), P.Id); }
}

void FAshfallBenchState::SetWaiting(const TArray<FString>& Specs)
{
	TArray<FString> Next;
	for (const FString& S : Specs) if (!S.IsEmpty()) Next.AddUnique(S);
	if (Next == WaitingSpecs) { HideWaiting(); return; }
	for (const FString& H : Hidden) Changed.Broadcast(TEXT("shown"), H);
	Hidden.Reset();
	WaitingSpecs = Next;
	HideWaiting();
}

bool FAshfallBenchState::HeldInPlace(const FString& PartId, FString& OutBlocker, FString& OutLatch) const
{
	OutBlocker.Reset(); OutLatch.Reset();
	const FAshfallBenchPartDef* P = Layout().Part(PartId);
	if (!P || !OnParent(PartId)) return false;
	for (const FString& Id : P->HeldBy)
	{
		if (Layout().Param(Id)) { if (ParamValue(Id) < .5f) { OutLatch = Id; return true; } continue; }
		if (Layout().Part(Id) && Place(Id) == TEXT("seat") && Active(Id)) { OutBlocker = Id; return true; }
	}
	return false;
}

FString FAshfallBenchState::ClampOn(const FString& PartId) const
{
	const FAshfallBenchMarkerDef* At = Layout().Marker(Place(PartId));
	if (!At || At->HeldBy.IsEmpty() || !Layout().Param(At->HeldBy)) return FString();
	return ParamValue(At->HeldBy) >= At->HoldAbove ? At->HeldBy : FString();
}

FString FAshfallBenchState::Tool(const FString& IdOrTag) const
{
	if (Layout().Part(IdOrTag)) return IdOrTag;
	for (const FAshfallBenchPartDef& P : Layout().Parts) if (P.IsTool() && P.HasTag(IdOrTag)) return P.Id;
	return FString();
}
