#include "Game/AshfallFieldOrderProgress.h"

#include "Game/AshfallCharacterModel.h"
#include "Game/AshfallCraftingModel.h"
#include "Game/AshfallCraftingText.h"
#include "Game/AshfallJson.h"
#include "Game/AshfallShopModel.h"
#include "Game/AshfallWeaponLoadout.h"
#include "Policies/CondensedJsonPrintPolicy.h"
#include "Serialization/JsonSerializer.h"
#include "Serialization/JsonWriter.h"

namespace
{
	const FVector UnityForward(0.0, 0.0, 1.0);

	/** C# Vector3.normalized. */
	FVector UnityNormalized(const FVector& V)
	{
		const double Magnitude = V.Size();
		return Magnitude > 1e-5 ? V / Magnitude : FVector::ZeroVector;
	}

	/** C# Vector3.Angle (degrees). */
	float UnityAngle(const FVector& A, const FVector& B)
	{
		const double Denominator = FMath::Sqrt(A.SizeSquared() * B.SizeSquared());
		if (Denominator < 1e-15) return 0.f;
		const double Dot = FMath::Clamp(FVector::DotProduct(A, B) / Denominator, -1.0, 1.0);
		return static_cast<float>(FMath::RadiansToDegrees(FMath::Acos(Dot)));
	}

	bool Same(const FString& A, const FString& B) { return A.Equals(B, ESearchCase::CaseSensitive); }

	TArray<FString> Ordinal(const TSet<FString>& Set)
	{
		TArray<FString> Result = Set.Array();
		Result.Sort([](const FString& A, const FString& B) { return A.Compare(B, ESearchCase::CaseSensitive) < 0; });
		return Result;
	}

	TArray<TSharedPtr<FJsonValue>> StringValues(const TArray<FString>& Values)
	{
		TArray<TSharedPtr<FJsonValue>> Result;
		for (const FString& V : Values) Result.Add(MakeShared<FJsonValueString>(V));
		return Result;
	}
}

const TCHAR* LexToString(EAshfallProofVerdict Verdict)
{
	switch (Verdict)
	{
	case EAshfallProofVerdict::None: return TEXT("None");
	case EAshfallProofVerdict::Counting: return TEXT("Counting");
	case EAshfallProofVerdict::Crack: return TEXT("Crack");
	case EAshfallProofVerdict::Pass: return TEXT("Pass");
	}
	return TEXT("None");
}

const TCHAR* LexToString(EAshfallTestFireVerdict Verdict)
{
	switch (Verdict)
	{
	case EAshfallTestFireVerdict::None: return TEXT("None");
	case EAshfallTestFireVerdict::Counting: return TEXT("Counting");
	case EAshfallTestFireVerdict::Again: return TEXT("Again");
	case EAshfallTestFireVerdict::Tight: return TEXT("Tight");
	case EAshfallTestFireVerdict::Poor: return TEXT("Poor");
	case EAshfallTestFireVerdict::OffRange: return TEXT("OffRange");
	}
	return TEXT("None");
}

EAshfallProofVerdict FAshfallProofRules::Verdict(int32 Hits, EAshfallCraftQuality Quality, bool bRepaired, int32 Need, int32 CrackAt)
{
	if (Hits <= 0) return EAshfallProofVerdict::None;
	if (Quality == EAshfallCraftQuality::Rough && !bRepaired && Hits >= FMath::Max(1, CrackAt)) return EAshfallProofVerdict::Crack;
	return Hits >= FMath::Max(1, Need) ? EAshfallProofVerdict::Pass : EAshfallProofVerdict::Counting;
}

// ---- FAshfallFieldOrderState ----------------------------------------------------------------------------------------

TSharedRef<FJsonObject> FAshfallFieldOrderState::ToJson() const
{
	TSharedRef<FJsonObject> O = MakeShared<FJsonObject>();
	O->SetNumberField(TEXT("index"), Index);
	O->SetStringField(TEXT("id"), Id);
	O->SetArrayField(TEXT("testFired"), StringValues(TestFired));
	O->SetArrayField(TEXT("reported"), StringValues(Reported));
	O->SetArrayField(TEXT("benched"), StringValues(Benched));
	if (Completed.IsSet()) O->SetArrayField(TEXT("completed"), StringValues(Completed.GetValue()));
	O->SetArrayField(TEXT("proved"), StringValues(Proved));
	TArray<TSharedPtr<FJsonValue>> CrackedRows;
	for (const FAshfallOrderCount& C : Cracked)
	{
		TSharedRef<FJsonObject> Row = MakeShared<FJsonObject>();
		Row->SetStringField(TEXT("id"), C.Id);
		Row->SetNumberField(TEXT("count"), C.Count);
		CrackedRows.Add(MakeShared<FJsonValueObject>(Row));
	}
	O->SetArrayField(TEXT("cracked"), CrackedRows);
	O->SetArrayField(TEXT("pickedUp"), StringValues(PickedUp));
	O->SetArrayField(TEXT("delivered"), StringValues(Delivered));
	O->SetArrayField(TEXT("errands"), StringValues(Errands));
	return O;
}

FAshfallFieldOrderState FAshfallFieldOrderState::FromJson(const TSharedPtr<FJsonObject>& O)
{
	using namespace AshfallJson;
	FAshfallFieldOrderState S;
	if (!O.IsValid()) return S;
	S.Index = GetInt(O, TEXT("index"), -1);
	S.Id = GetString(O, TEXT("id"));
	S.TestFired = GetStringArray(O, TEXT("testFired"));
	S.Reported = GetStringArray(O, TEXT("reported"));
	S.Benched = GetStringArray(O, TEXT("benched"));
	const TSharedPtr<FJsonValue> CompletedValue = O->TryGetField(TEXT("completed"));
	if (CompletedValue.IsValid() && CompletedValue->Type == EJson::Array) S.Completed = GetStringArray(O, TEXT("completed"));
	S.Proved = GetStringArray(O, TEXT("proved"));
	for (const TSharedPtr<FJsonObject>& Row : GetObjectArray(O, TEXT("cracked")))
	{
		FAshfallOrderCount C;
		C.Id = GetString(Row, TEXT("id"));
		C.Count = GetInt(Row, TEXT("count"));
		S.Cracked.Add(C);
	}
	S.PickedUp = GetStringArray(O, TEXT("pickedUp"));
	S.Delivered = GetStringArray(O, TEXT("delivered"));
	S.Errands = GetStringArray(O, TEXT("errands"));
	return S;
}

FString FAshfallFieldOrderState::ToJsonString() const
{
	FString Out;
	const TSharedRef<TJsonWriter<TCHAR, TCondensedJsonPrintPolicy<TCHAR>>> Writer = TJsonWriterFactory<TCHAR, TCondensedJsonPrintPolicy<TCHAR>>::Create(&Out);
	FJsonSerializer::Serialize(ToJson(), Writer);
	return Out;
}

bool FAshfallFieldOrderState::FromJsonString(const FString& Text, FAshfallFieldOrderState& OutState, FString& OutError)
{
	TSharedPtr<FJsonObject> Object;
	if (!AshfallJson::ParseObject(Text, Object, OutError)) return false;
	OutState = FromJson(Object);
	return true;
}

// ---- FAshfallFieldOrderProgress ---------------------------------------------------------------------------------------

FAshfallFieldOrderProgress::FAshfallFieldOrderProgress(TSharedRef<const FAshfallFieldOrderSet> InData)
	: DataRef(InData)
{
}

const FAshfallFieldOrder* FAshfallFieldOrderProgress::Current() const
{
	return Started() && !FreePlay() ? &DataRef->Orders[IndexValue] : nullptr;
}

const FAshfallFieldOrder* FAshfallFieldOrderProgress::Begin()
{
	if (Started()) return nullptr;
	IndexValue = NextOpen(0);
	return Current();
}

int32 FAshfallFieldOrderProgress::NextOpen(int32 From) const
{
	const TArray<FAshfallFieldOrder>& List = DataRef->Orders;
	int32 I = FMath::Max(0, From);
	while (I < List.Num() && CompletedSet.Contains(List[I].Id)) I++;
	return I;
}

bool FAshfallFieldOrderProgress::Fitted(const FAshfallCraftingModel* Model, FName ItemId)
{
	if (!Model || ItemId.IsNone()) return false;
	for (const FAshfallWeaponLoadout* Loadout : Model->Loadouts())
	{
		for (const FAshfallWeaponLoadout::FFittedPair& Pair : Loadout->FittedMods())
		{
			if (Pair.Value == ItemId) return true;
		}
	}
	return false;
}

bool FAshfallFieldOrderProgress::CurrentReported() const
{
	const FAshfallFieldOrder* O = Current();
	return O && ReportedSet.Contains(O->Id);
}

bool FAshfallFieldOrderProgress::HasReport(const FAshfallFieldOrder* O)
{
	return O && (O->Goal == EAshfallFieldOrderGoal::FitMod || O->Goal == EAshfallFieldOrderGoal::CraftItem || O->Goal == EAshfallFieldOrderGoal::ProveItem)
		&& !O->ReportTo.IsEmpty();
}

bool FAshfallFieldOrderProgress::NoteReport(const FString& NpcId)
{
	const FAshfallFieldOrder* O = Current();
	if (!HasReport(O) || !Same(O->ReportTo, NpcId) || ReportedSet.Contains(O->Id)) return false;
	ReportedSet.Add(O->Id);
	return true;
}

bool FAshfallFieldOrderProgress::NotePickup(const FString& NpcId)
{
	const FAshfallFieldOrder* O = PickupFor(NpcId);
	if (!O || PickedUpSet.Contains(O->Id)) return false;
	PickedUpSet.Add(O->Id);
	return true;
}

bool FAshfallFieldOrderProgress::NoteDelivery(const FString& NpcId, const FAshfallShopModel* Pack)
{
	const FAshfallFieldOrder* O = DeliveryFor(NpcId, Pack);
	if (!O || DeliveredSet.Contains(O->Id)) return false;
	DeliveredSet.Add(O->Id);
	return true;
}

const FAshfallFieldOrder* FAshfallFieldOrderProgress::PickupFor(const FString& NpcId) const
{
	if (NpcId.IsEmpty()) return nullptr;
	for (const FAshfallFieldOrder* O : Deliverables())
	{
		if (Same(O->PickupFrom, NpcId) && !O->PickupFrom.IsEmpty() && !PickedUpSet.Contains(O->Id)) return O;
	}
	return nullptr;
}

const FAshfallFieldOrder* FAshfallFieldOrderProgress::DeliveryFor(const FString& NpcId, const FAshfallShopModel* Pack) const
{
	if (NpcId.IsEmpty() || !Pack) return nullptr;
	for (const FAshfallFieldOrder* O : Deliverables())
	{
		if (Same(O->ReportTo, NpcId) && (O->PickupFrom.IsEmpty() || PickedUpSet.Contains(O->Id))
			&& Pack->Quantity(O->TargetItemId) >= FMath::Max(1, O->DeliverQuantity))
		{
			return O;
		}
	}
	return nullptr;
}

TArray<const FAshfallFieldOrder*> FAshfallFieldOrderProgress::Deliverables() const
{
	TArray<const FAshfallFieldOrder*> Result;
	const FAshfallFieldOrder* O = Current();
	if (O && O->Goal == EAshfallFieldOrderGoal::Deliver && !DeliveredSet.Contains(O->Id)) Result.Add(O);
	Result.Append(ActiveErrands());
	return Result;
}

TArray<const FAshfallFieldOrder*> FAshfallFieldOrderProgress::AllErrands() const
{
	TArray<const FAshfallFieldOrder*> Result;
	for (const FAshfallFieldOrder& E : DataRef->Errands)
	{
		if (!E.Id.IsEmpty()) Result.Add(&E);
	}
	return Result;
}

TArray<const FAshfallFieldOrder*> FAshfallFieldOrderProgress::ActiveErrands() const
{
	TArray<const FAshfallFieldOrder*> Result;
	for (const FAshfallFieldOrder* E : AllErrands())
	{
		if (ErrandsOpenSet.Contains(E->Id) && !DeliveredSet.Contains(E->Id)) Result.Add(E);
	}
	return Result;
}

TArray<const FAshfallFieldOrder*> FAshfallFieldOrderProgress::OpenErrands()
{
	TArray<const FAshfallFieldOrder*> Opened;
	if (!Started()) return Opened;
	for (const FAshfallFieldOrder* E : AllErrands())
	{
		if (!ErrandsOpenSet.Contains(E->Id) && (E->AvailableAfter.IsEmpty() || CompletedSet.Contains(E->AvailableAfter)))
		{
			ErrandsOpenSet.Add(E->Id);
			Opened.Add(E);
		}
	}
	return Opened;
}

EAshfallOrderStage FAshfallFieldOrderProgress::ErrandStage(const FAshfallFieldOrder* E) const
{
	if (!E || !ErrandsOpenSet.Contains(E->Id)) return EAshfallOrderStage::NotStarted;
	if (DeliveredSet.Contains(E->Id)) return EAshfallOrderStage::FreePlay;
	return !E->PickupFrom.IsEmpty() && !PickedUpSet.Contains(E->Id) ? EAshfallOrderStage::Pickup : EAshfallOrderStage::Deliver;
}

const FAshfallFieldOrder* FAshfallFieldOrderProgress::Errand(const FString& Id) const
{
	for (const FAshfallFieldOrder* E : AllErrands())
	{
		if (Same(E->Id, Id)) return E;
	}
	return nullptr;
}

FString FAshfallFieldOrderProgress::ErrandObjective(const FAshfallFieldOrder* E, const FAshfallCraftingModel* Model) const
{
	const FString Item = FAshfallCraftingText::ItemName(Model, E ? E->TargetItemId : FName());
	switch (ErrandStage(E))
	{
	case EAshfallOrderStage::Pickup: return Fill(E->PickupBrief, { { TEXT("item"), Item } }).TrimStartAndEnd();
	case EAshfallOrderStage::Deliver: return Fill(E->Brief, { { TEXT("item"), Item } }).TrimStartAndEnd();
	default: return FString();
	}
}

FString FAshfallFieldOrderProgress::ErrandGuidanceKey(const FAshfallFieldOrder* E) const
{
	switch (ErrandStage(E))
	{
	case EAshfallOrderStage::Pickup: return E->PickupGuidance;
	case EAshfallOrderStage::Deliver: return E->ReportGuidance.IsEmpty() && !E->ReportTo.IsEmpty() ? TEXT("npc:") + E->ReportTo : E->ReportGuidance;
	default: return FString();
	}
}

bool FAshfallFieldOrderProgress::NoteShot(const FAshfallCraftingModel* Model)
{
	EAshfallTestFireVerdict Ignored;
	return NoteShot(Model, UnityForward, TOptional<FVector>(), Ignored);
}

bool FAshfallFieldOrderProgress::NoteShot(const FAshfallCraftingModel* Model, const FVector& Direction, EAshfallTestFireVerdict& OutVerdict)
{
	return NoteShot(Model, Direction, TOptional<FVector>(), OutVerdict);
}

bool FAshfallFieldOrderProgress::RangeTest(const FAshfallFieldOrder* O) const
{
	if (!O) O = Current();
	return O && O->Goal == EAshfallFieldOrderGoal::FitMod && O->bRequireTestFire && O->TestFireShots > 1 && O->TestFireRadius > 0
		&& BenchedSet.Contains(O->Id) && !TestFiredSet.Contains(O->Id);
}

bool FAshfallFieldOrderProgress::AtFiringLine(const FAshfallFieldOrder* O, const FVector& Position)
{
	if (!O || O->TestFireRadius <= 0) return true;
	const float Dx = static_cast<float>(Position.X - O->TestFireAt.X);
	const float Dz = static_cast<float>(Position.Z - O->TestFireAt.Z);
	return Dx * Dx + Dz * Dz <= O->TestFireRadius * O->TestFireRadius;
}

bool FAshfallFieldOrderProgress::NoteBenchBuilt(const FString& RecipeId, const FAshfallCraftingModel* Model)
{
	const FAshfallFieldOrder* O = Current();
	const FAshfallCraftRecipe* R = RecipeFor(Model, O);
	if (!O || !R || !Same(R->Id, RecipeId) || BenchedSet.Contains(O->Id)) return false;
	BenchedSet.Add(O->Id);
	TestShotList.Reset();
	TestStrings = 0;
	return true;
}

bool FAshfallFieldOrderProgress::NoteShot(const FAshfallCraftingModel* Model, const FVector& Direction, const TOptional<FVector>& From, EAshfallTestFireVerdict& OutVerdict)
{
	OutVerdict = EAshfallTestFireVerdict::None;
	const FAshfallFieldOrder* O = Current();
	if (!O || O->Goal != EAshfallFieldOrderGoal::FitMod || !O->bRequireTestFire || !Fitted(Model, O->TargetItemId) || TestFiredSet.Contains(O->Id)) return false;
	if (O->TestFireShots <= 1 || !BenchedSet.Contains(O->Id))
	{
		TestFiredSet.Add(O->Id);
		return true;
	}
	if (From.IsSet() && !AtFiringLine(O, From.GetValue()))
	{
		TestShotList.Reset();
		OutVerdict = EAshfallTestFireVerdict::OffRange;
		return false;
	}
	TestShotList.Add(Direction.SizeSquared() > 0 ? UnityNormalized(Direction) : UnityForward);
	if (TestShotList.Num() < O->TestFireShots)
	{
		OutVerdict = EAshfallTestFireVerdict::Counting;
		return false;
	}
	float Widest = 0.f;
	for (int32 I = 0; I < TestShotList.Num(); I++)
	{
		for (int32 J = I + 1; J < TestShotList.Num(); J++) Widest = FMath::Max(Widest, UnityAngle(TestShotList[I], TestShotList[J]));
	}
	LastGroupDegreesValue = Widest;
	TestShotList.Reset();
	TestStrings++;
	const bool bTight = Widest <= O->TestFireTightDegrees;
	if (!bTight && TestStrings < 2)
	{
		OutVerdict = EAshfallTestFireVerdict::Again;
		return false;
	}
	OutVerdict = bTight ? EAshfallTestFireVerdict::Tight : EAshfallTestFireVerdict::Poor;
	TestFiredSet.Add(O->Id);
	return true;
}

bool FAshfallFieldOrderProgress::IsComplete(const FAshfallFieldOrder* O, const FAshfallCraftingModel* Model, const FCollected& Collected) const
{
	if (!O || !Model) return false;
	switch (O->Goal)
	{
	case EAshfallFieldOrderGoal::FitMod: return Fitted(Model, O->TargetItemId) && (!O->bRequireTestFire || TestFiredSet.Contains(O->Id));
	case EAshfallFieldOrderGoal::CollectItem: return Collected && Collected(O->TargetItemId);
	case EAshfallFieldOrderGoal::CraftFromGroup:
		for (const FAshfallCraftRecipe& R : Model->Data().Recipes)
		{
			if (R.Group == O->TargetGroup && Model->CraftCount(R.Id) > 0) return true;
		}
		return false;
	case EAshfallFieldOrderGoal::CraftItem:
	{
		const FAshfallCraftRecipe* R = RecipeFor(Model, O);
		return R && Model->CraftCount(R->Id) > 0;
	}
	case EAshfallFieldOrderGoal::ProveItem: return ProvedSet.Contains(O->Id);
	case EAshfallFieldOrderGoal::Deliver: return DeliveredSet.Contains(O->Id);
	}
	return false;
}

bool FAshfallFieldOrderProgress::CompleteParallelHunt(const FAshfallFieldOrder* Order, const FAshfallCraftingModel* Model, const FCollected& Collected)
{
	if (!Started() || !Order || Order == Current() || Order->Goal != EAshfallFieldOrderGoal::CollectItem || DataRef->IndexOfOrder(Order) == INDEX_NONE
		|| Completed(Order->Id) || !IsComplete(Order, Model, Collected))
	{
		return false;
	}
	CompletedSet.Add(Order->Id);
	return true;
}

TArray<const FAshfallFieldOrder*> FAshfallFieldOrderProgress::Advance(const FAshfallCraftingModel* Model, const FCollected& Collected)
{
	TArray<const FAshfallFieldOrder*> Done;
	while (const FAshfallFieldOrder* O = Current())
	{
		if (!IsComplete(O, Model, Collected)) break;
		Done.Add(O);
		CompletedSet.Add(O->Id);
		ProofHits = 0;
		IndexValue = NextOpen(IndexValue + 1);
	}
	return Done;
}

bool FAshfallFieldOrderProgress::Owns(const FAshfallCraftingModel* Model, const FAshfallShopModel* Pack, FName ItemId)
{
	if (ItemId.IsNone()) return false;
	if (Pack && Pack->Quantity(ItemId) > 0) return true;
	if (Model && Model->Character())
	{
		for (const TPair<FString, FName>& Pair : Model->Character()->EquippedItems())
		{
			if (Pair.Value == ItemId) return true;
		}
	}
	return false;
}

bool FAshfallFieldOrderProgress::RepairDone(const FAshfallCraftingModel* Model, const FAshfallFieldOrder* O, int32 CountAtCrack) const
{
	return Model && !O->RepairRecipeId.IsEmpty() && Model->CraftCount(O->RepairRecipeId) > CountAtCrack;
}

const FAshfallCraftRecipe* FAshfallFieldOrderProgress::BenchRecipe(const FAshfallCraftingModel* Model, const FAshfallShopModel* Pack) const
{
	const FAshfallFieldOrder* O = Current();
	if (O && O->Goal == EAshfallFieldOrderGoal::ProveItem && Stage(Model, Pack) == EAshfallOrderStage::Repair) return Model ? Model->Recipe(O->RepairRecipeId) : nullptr;
	return RecipeFor(Model, O);
}

EAshfallProofVerdict FAshfallFieldOrderProgress::NoteProofHit(const FAshfallCraftingModel* Model, const FAshfallShopModel* Pack, EAshfallCraftQuality Quality)
{
	const FAshfallFieldOrder* O = Current();
	if (!O || O->Goal != EAshfallFieldOrderGoal::ProveItem || ProvedSet.Contains(O->Id) || Stage(Model, Pack) != EAshfallOrderStage::Prove) return EAshfallProofVerdict::None;
	const int32* At = CrackedMap.Find(O->Id);
	const bool bRepaired = At && RepairDone(Model, O, *At);
	const EAshfallProofVerdict V = FAshfallProofRules::Verdict(++ProofHits, Quality, bRepaired, O->ProofHits, O->ProofCrackAt);
	if (V == EAshfallProofVerdict::Crack)
	{
		CrackedMap.Add(O->Id, Model && !O->RepairRecipeId.IsEmpty() ? Model->CraftCount(O->RepairRecipeId) : 0);
		ProofHits = 0;
	}
	else if (V == EAshfallProofVerdict::Pass)
	{
		ProvedSet.Add(O->Id);
		ProofHits = 0;
	}
	return V;
}

const FAshfallCraftRecipe* FAshfallFieldOrderProgress::RecipeFor(const FAshfallCraftingModel* Model, const FAshfallFieldOrder* O) const
{
	if (!Model || !O || O->TargetItemId.IsNone()) return nullptr;
	for (const FAshfallCraftRecipe& R : Model->Data().Recipes)
	{
		if (R.OutputItemId == O->TargetItemId) return &R;
	}
	return nullptr;
}

bool FAshfallFieldOrderProgress::BenchWaiting(const FAshfallCraftingModel* Model)
{
	const TArray<FAshfallCraftIngredient> Waiting = Model->AssemblyWaitingFor();
	for (const FAshfallCraftIngredient& I : Waiting)
	{
		if (Model->Available(I) < I.Quantity) return true;
	}
	return false;
}

bool FAshfallFieldOrderProgress::BenchCanOpen(const FAshfallCraftingModel* Model, const FAshfallCraftRecipe* R)
{
	if (!R || !Model->HasAssembly(R->Id) || !Model->NeedsHandMade(R->Id)) return false;
	bool bStaged = false;
	for (const FAshfallCraftIngredient& I : R->Inputs)
	{
		if (!I.Stage.IsEmpty()) bStaged = true;
	}
	FString Reason;
	return bStaged && Model->CanBeginAssembly(R->Id, R->StationId, Reason);
}

bool FAshfallFieldOrderProgress::ReportPending(const FAshfallFieldOrder* O) const
{
	return O && O->bReportFirst && HasReport(O) && !ReportedSet.Contains(O->Id);
}

EAshfallOrderStage FAshfallFieldOrderProgress::Stage(const FAshfallCraftingModel* Model, const FAshfallShopModel* Pack) const
{
	if (!Started() || !Model || !Pack) return EAshfallOrderStage::NotStarted;
	const FAshfallFieldOrder* O = Current();
	if (!O) return EAshfallOrderStage::FreePlay;
	FString Reason;
	// Gather or Identify when the schematic cannot be crafted yet; Report or Fabricate when it can (the shared tail).
	auto GatherOrReport = [&](const FAshfallCraftRecipe* R) -> EAshfallOrderStage
	{
		if (!R || !Model->CanCraft(R->Id, R->StationId, Reason))
		{
			return R && Model->UnidentifiedCarried(R->Id) ? EAshfallOrderStage::Identify : EAshfallOrderStage::Gather;
		}
		return HasReport(O) && !ReportedSet.Contains(O->Id) ? EAshfallOrderStage::Report : EAshfallOrderStage::Fabricate;
	};
	switch (O->Goal)
	{
	case EAshfallFieldOrderGoal::ProveItem:
	{
		if (const int32* At = CrackedMap.Find(O->Id)) return RepairDone(Model, O, *At) ? EAshfallOrderStage::Prove : EAshfallOrderStage::Repair;
		if (Owns(Model, Pack, O->TargetItemId)) return EAshfallOrderStage::Prove;
		const FAshfallCraftRecipe* Made = RecipeFor(Model, O);
		if (Made && Model->OnBenchRecipe(Made->Id)) return EAshfallOrderStage::Fabricate;
		return GatherOrReport(Made);
	}
	case EAshfallFieldOrderGoal::Deliver:
		return !O->PickupFrom.IsEmpty() && !PickedUpSet.Contains(O->Id) ? EAshfallOrderStage::Pickup : EAshfallOrderStage::Deliver;
	case EAshfallFieldOrderGoal::CollectItem: return EAshfallOrderStage::Hunt;
	case EAshfallFieldOrderGoal::CraftFromGroup: return EAshfallOrderStage::Craft;
	case EAshfallFieldOrderGoal::CraftItem:
	{
		const FAshfallCraftRecipe* R = RecipeFor(Model, O);
		if (R && Model->OnBenchRecipe(R->Id)) return BenchWaiting(Model) ? EAshfallOrderStage::Gather : EAshfallOrderStage::Fabricate;
		if (ReportPending(O)) return EAshfallOrderStage::Report;
		if (BenchCanOpen(Model, R) && (!HasReport(O) || ReportedSet.Contains(O->Id))) return EAshfallOrderStage::Fabricate;
		return GatherOrReport(R);
	}
	case EAshfallFieldOrderGoal::FitMod:
		break;
	}
	if (Fitted(Model, O->TargetItemId)) return EAshfallOrderStage::TestFire;
	const FAshfallCraftRecipe* Recipe = RecipeFor(Model, O);
	// With the job open on the bench the inputs are reserved there, so it stays Fabricate; the bench fits the part in the
	// same visit, so Fit is only seen for parts made on the timer.
	if (Recipe && Model->OnBenchRecipe(Recipe->Id)) return BenchWaiting(Model) ? EAshfallOrderStage::Gather : EAshfallOrderStage::Fabricate;
	if (Pack->Quantity(O->TargetItemId) > 0) return EAshfallOrderStage::Fit;
	if (ReportPending(O)) return EAshfallOrderStage::Report;
	if (BenchCanOpen(Model, Recipe) && (!HasReport(O) || ReportedSet.Contains(O->Id))) return EAshfallOrderStage::Fabricate;
	return GatherOrReport(Recipe);
}

bool FAshfallFieldOrderProgress::BenchRoute(const FAshfallCraftingModel* Model, const FAshfallFieldOrder* O) const
{
	if (!O) O = Current();
	const FAshfallCraftRecipe* R = RecipeFor(Model, O);
	return R && Model->HasAssembly(R->Id) && (Model->NeedsHandMade(R->Id) || Model->OnBenchRecipe(R->Id));
}

FString FAshfallFieldOrderProgress::GuidanceKey(const FAshfallCraftingModel* Model, const FAshfallShopModel* Pack) const
{
	const FAshfallFieldOrder* O = Current();
	switch (Stage(Model, Pack))
	{
	case EAshfallOrderStage::Fabricate:
	case EAshfallOrderStage::Fit:
	case EAshfallOrderStage::Craft:
	{
		const FAshfallCraftRecipe* R = RecipeFor(Model, O);
		return DataRef->GuidanceFor(R ? R->StationId : FString());
	}
	case EAshfallOrderStage::Repair:
	{
		const FAshfallCraftRecipe* R = Model->Recipe(O->RepairRecipeId);
		return DataRef->GuidanceFor(R ? R->StationId : FString());
	}
	case EAshfallOrderStage::Prove: return FString();
	case EAshfallOrderStage::Gather:
	case EAshfallOrderStage::Hunt: return O->Guidance;
	case EAshfallOrderStage::Report: return O->ReportGuidance;
	case EAshfallOrderStage::Identify: return O->IdentifyGuidance;
	case EAshfallOrderStage::Pickup: return O->PickupGuidance;
	case EAshfallOrderStage::Deliver: return O->ReportGuidance;
	case EAshfallOrderStage::FreePlay: return DataRef->FreePlayGuidance;
	default: return FString();
	}
}

FString FAshfallFieldOrderProgress::NotesLine(const FString& Text)
{
	const FString Trimmed = Text.TrimStartAndEnd();
	const int32 Cut = Trimmed.Find(TEXT(". "), ESearchCase::CaseSensitive);
	return Cut > 0 ? Trimmed.Left(Cut + 1) : Trimmed;
}

FString FAshfallFieldOrderProgress::InputLine(const FString& Line, bool bDone)
{
	return bDone ? TEXT("<color=#8C877A>") + Line + TEXT("</color>") : Line;
}

FString FAshfallFieldOrderProgress::Fill(const FString& Template, std::initializer_list<TPair<FString, FString>> Values)
{
	FString Result = Template;
	for (const TPair<FString, FString>& Pair : Values)
	{
		Result.ReplaceInline(*(TEXT("{") + Pair.Key + TEXT("}")), *Pair.Value, ESearchCase::CaseSensitive);
	}
	return Result;
}

FString FAshfallFieldOrderProgress::Objective(const FAshfallCraftingModel* Model, const FAshfallShopModel* Pack) const
{
	const EAshfallOrderStage S = Stage(Model, Pack);
	if (S == EAshfallOrderStage::NotStarted) return FString();
	if (S == EAshfallOrderStage::FreePlay) return DataRef->FreePlayObjective;
	const FAshfallFieldOrder* O = Current();
	const FAshfallCraftRecipe* Recipe = RecipeFor(Model, O);
	const FString Item = FAshfallCraftingText::ItemName(Model, O->TargetItemId);
	if (S == EAshfallOrderStage::Identify) return NotesLine(Fill(O->IdentifyBrief, { { TEXT("item"), Item } }));
	if (S == EAshfallOrderStage::Report) return NotesLine(Fill(O->ReportBrief, { { TEXT("item"), Item } }));
	if (S == EAshfallOrderStage::Pickup) return NotesLine(Fill(O->PickupBrief, { { TEXT("item"), Item } }));
	if (S == EAshfallOrderStage::Deliver) return NotesLine(Fill(O->Brief, { { TEXT("item"), Item } }));
	const FString Station = Recipe ? Recipe->StationId : FString();
	FString Template;
	switch (S)
	{
	case EAshfallOrderStage::Gather: Template = DataRef->GatherFormat; break;
	case EAshfallOrderStage::Fabricate:
		Template = BenchRoute(Model, O) && !DataRef->BenchFormatFor(Station).IsEmpty() ? DataRef->BenchFormatFor(Station) : DataRef->FabricateFormat;
		break;
	case EAshfallOrderStage::Fit: Template = DataRef->FitFormat; break;
	case EAshfallOrderStage::TestFire: Template = RangeTest(O) && !O->TestFireBrief.IsEmpty() ? O->TestFireBrief : DataRef->TestFireFormat; break;
	case EAshfallOrderStage::Hunt: Template = DataRef->CollectFormat; break;
	case EAshfallOrderStage::Prove: Template = DataRef->ProveFormat; break;
	case EAshfallOrderStage::Repair: Template = DataRef->RepairFormat; break;
	default: Template = DataRef->CraftGroupFormat; break;
	}
	// a job open on the bench lists only what it still waits for (the rest is on the bench)
	FString Inputs;
	TArray<FAshfallCraftIngredient> Listed;
	if (Recipe)
	{
		const TArray<FAshfallCraftIngredient> Waiting = Model->AssemblyWaitingFor();
		Listed = Model->OnBenchRecipe(Recipe->Id) && Waiting.Num() > 0 ? Waiting : Recipe->Inputs;
	}
	TArray<FString> Lines;
	for (const FAshfallCraftIngredient& I : Listed)
	{
		const int32 Have = Model->Available(I);
		Lines.Add(InputLine(Fill(DataRef->InputFormat, { { TEXT("name"), FAshfallCraftingText::InputName(Model, I) },
			{ TEXT("have"), FString::FromInt(FMath::Min(I.Quantity, Have)) }, { TEXT("need"), FString::FromInt(I.Quantity) } }), Have >= I.Quantity));
	}
	Inputs = FString::Join(Lines, *DataRef->InputSeparator);
	int32 Count = 0;
	if (O->Goal == EAshfallFieldOrderGoal::ProveItem)
	{
		Count = FMath::Max(1, O->ProofHits) - ProofHits;
	}
	else if (O->Goal == EAshfallFieldOrderGoal::CraftFromGroup)
	{
		for (const FAshfallCraftRecipe& R : Model->Data().Recipes)
		{
			if (R.Group == O->TargetGroup && Model->Knows(R.Id)) Count++;
		}
	}
	const FString Brief = NotesLine(Fill(O->Brief, { { TEXT("item"), Item } }));
	const FString StageLabel = S == EAshfallOrderStage::Fabricate && Recipe && Model->OnBenchRecipe(Recipe->Id) && !Model->AssemblyStageLabel.IsEmpty()
		? Model->AssemblyStageLabel : FString();
	const FString Result = Fill(Template, { { TEXT("brief"), Brief }, { TEXT("stage"), StageLabel }, { TEXT("item"), Item },
		{ TEXT("weapon"), Model->Loadout().WeaponName() }, { TEXT("recipe"), Recipe ? Recipe->Name : Item }, { TEXT("inputs"), Inputs },
		{ TEXT("count"), FString::FromInt(Count) } }).TrimStartAndEnd();
	return S == EAshfallOrderStage::TestFire && RangeTest(O)
		? FString::Printf(TEXT("%s\nTest shots · %d/%d"), *Result, TestShotList.Num(), O->TestFireShots)
		: Result;
}

FAshfallFieldOrderState FAshfallFieldOrderProgress::Capture() const
{
	FAshfallFieldOrderState S;
	S.Index = IndexValue;
	const FAshfallFieldOrder* O = Current();
	S.Id = FreePlay() ? FString(FAshfallFieldOrderState::FreePlayId) : O ? O->Id : FString();
	S.TestFired = Ordinal(TestFiredSet);
	S.Reported = Ordinal(ReportedSet);
	S.Benched = Ordinal(BenchedSet);
	TArray<FString> Done;
	for (const FAshfallFieldOrder& Order : DataRef->Orders)
	{
		if (CompletedSet.Contains(Order.Id)) Done.Add(Order.Id);
	}
	S.Completed = Done;
	S.Proved = Ordinal(ProvedSet);
	S.PickedUp = Ordinal(PickedUpSet);
	S.Errands = Ordinal(ErrandsOpenSet);
	S.Delivered = Ordinal(DeliveredSet);
	TArray<FString> CrackedIds;
	CrackedMap.GetKeys(CrackedIds);
	CrackedIds.Sort([](const FString& A, const FString& B) { return A.Compare(B, ESearchCase::CaseSensitive) < 0; });
	for (const FString& Id : CrackedIds) S.Cracked.Add({ Id, CrackedMap[Id] });
	return S;
}

void FAshfallFieldOrderProgress::Restore(const FAshfallFieldOrderState* State, const TFunction<bool(FName)>& OwnsItem)
{
	TestFiredSet.Reset();
	ReportedSet.Reset();
	BenchedSet.Reset();
	TestShotList.Reset();
	TestStrings = 0;
	CompletedSet.Reset();
	ProvedSet.Reset();
	CrackedMap.Reset();
	PickedUpSet.Reset();
	DeliveredSet.Reset();
	ErrandsOpenSet.Reset();
	ProofHits = 0;
	MigratedIntroducedList.Reset();
	if (!State || State->Index < 0)
	{
		IndexValue = -1;
		return;
	}
	const TArray<FAshfallFieldOrder>& List = DataRef->Orders;
	auto AddAll = [](TSet<FString>& Set, const TArray<FString>& Ids) { for (const FString& Id : Ids) if (!Id.IsEmpty()) Set.Add(Id); };
	AddAll(TestFiredSet, State->TestFired);
	AddAll(ReportedSet, State->Reported);
	AddAll(BenchedSet, State->Benched);
	AddAll(ProvedSet, State->Proved);
	AddAll(PickedUpSet, State->PickedUp);
	AddAll(DeliveredSet, State->Delivered);
	AddAll(ErrandsOpenSet, State->Errands);
	for (const FAshfallOrderCount& C : State->Cracked)
	{
		if (!C.Id.IsEmpty()) CrackedMap.Add(C.Id, C.Count);
	}
	if (State->Completed.IsSet())
	{
		// a save that records what is done (22 Nov 2026 on)
		AddAll(CompletedSet, State->Completed.GetValue());
	}
	else
	{
		// An older save: done is everything before its place in the list as it is now, less the orders introduced since
		// (those stay to be played). With no id (or one no longer in the list), its index on the list as it was.
		TSet<FString> IntroducedSet(DataRef->Introduced);
		TArray<int32> Old;
		for (int32 I = 0; I < List.Num(); I++)
		{
			if (!IntroducedSet.Contains(List[I].Id)) Old.Add(I);
		}
		int32 At;
		if (Same(State->Id, FAshfallFieldOrderState::FreePlayId))
		{
			At = List.Num();
		}
		else
		{
			int32 ById = INDEX_NONE;
			if (!State->Id.IsEmpty())
			{
				ById = List.IndexOfByPredicate([State](const FAshfallFieldOrder& O) { return Same(O.Id, State->Id); });
			}
			if (ById >= 0)
			{
				At = ById;
			}
			else
			{
				const int32 OldIndex = FMath::Min(Old.Num(), State->Index);
				At = OldIndex >= Old.Num() ? List.Num() : Old[OldIndex];
			}
		}
		for (int32 I = 0; I < At && I < List.Num(); I++)
		{
			const FAshfallFieldOrder& O = List[I];
			if (IntroducedSet.Contains(O.Id))
			{
				MigratedIntroducedList.Add(O.Id);
				if (OwnsItem && !O.TargetItemId.IsNone() && OwnsItem(O.TargetItemId)) CompletedSet.Add(O.Id);
			}
			else
			{
				CompletedSet.Add(O.Id);
			}
		}
	}
	IndexValue = NextOpen(0);
}
