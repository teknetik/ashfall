#include "Game/AshfallQuestJournal.h"

#include "Game/AshfallCraftingModel.h"
#include "Game/AshfallCraftingText.h"
#include "Game/AshfallFieldOrders.h"
#include "Game/AshfallJson.h"

namespace
{
	bool Same(const FString& A, const FString& B) { return A.Equals(B, ESearchCase::CaseSensitive); }
	bool Starts(const FString& Text, const TCHAR* Prefix) { return Text.StartsWith(Prefix, ESearchCase::CaseSensitive); }

	FString Name(const FAshfallJournalInputs& In, const FString& NpcId)
	{
		return In.NpcName && !NpcId.IsEmpty() ? In.NpcName(NpcId) : FString();
	}

	FString NameOr(const FAshfallJournalInputs& In, const FString& NpcId, const TCHAR* Fallback)
	{
		const FString N = Name(In, NpcId);
		return N.IsEmpty() ? FString(Fallback) : N;
	}

	FString Label(const FAshfallJournalInputs& In, const FString& Key)
	{
		if (Key.IsEmpty()) return FString();
		if (In.GuidanceLabel)
		{
			const FString L = In.GuidanceLabel(Key);
			if (!L.IsEmpty()) return L;
		}
		if (Starts(Key, TEXT("npc:")))
		{
			const FString Id = Key.Mid(4);
			const FString N = Name(In, Id);
			return (N.IsEmpty() ? Id : N).ToUpper();
		}
		return FString();
	}

	bool Flag(const FAshfallJournalInputs& In, const TCHAR* Id) { return In.HasFlag && In.HasFlag(Id); }

	FString RewardText(const FAshfallFieldOrder& O, const FAshfallCraftingModel& Model)
	{
		TArray<FString> Parts;
		if (O.RewardCredits > 0) Parts.Add(FString::Printf(TEXT("%d credits"), O.RewardCredits));
		for (const FAshfallItemStack& X : O.RewardItems)
		{
			if (X.Quantity > 0) Parts.Add(FString::Printf(TEXT("%s ×%d"), *FAshfallCraftingText::ItemName(&Model, X.ItemId), X.Quantity));
		}
		for (const FString& Id : O.RewardRecipes)
		{
			if (const FAshfallCraftRecipe* R = Model.Recipe(Id)) Parts.Add(R->Name + TEXT(" schematic"));
		}
		return FString::Join(Parts, TEXT(", "));
	}
}

// ---- Mission ----------------------------------------------------------------------------------------------------------

int32 FAshfallMission::StepsDone() const
{
	int32 N = 0;
	for (const FAshfallMissionStep& S : Steps) if (S.bDone) N++;
	return N;
}

FAshfallMissionStep& FAshfallMission::Step(const FString& Text, bool bDone)
{
	FAshfallMissionStep& S = Steps.AddDefaulted_GetRef();
	S.Text = Text;
	S.bDone = bDone;
	return S;
}

void FAshfallMission::MarkCurrent()
{
	for (FAshfallMissionStep& S : Steps)
	{
		if (!S.bDone)
		{
			if (IsActive()) S.bCurrent = true;
			return;
		}
	}
}

TSharedRef<FJsonObject> FAshfallJournalState::ToJson() const
{
	TSharedRef<FJsonObject> O = MakeShared<FJsonObject>();
	O->SetStringField(TEXT("tracked"), Tracked);
	O->SetBoolField(TEXT("chosen"), bChosen);
	return O;
}

FAshfallJournalState FAshfallJournalState::FromJson(const TSharedPtr<FJsonObject>& Object)
{
	FAshfallJournalState S;
	S.Tracked = AshfallJson::GetString(Object, TEXT("tracked"));
	S.bChosen = AshfallJson::GetBool(Object, TEXT("chosen"));
	return S;
}

// ---- Journal ----------------------------------------------------------------------------------------------------------

const FAshfallMission* FAshfallQuestJournal::Find(const FString& Id) const
{
	if (Id.IsEmpty()) return nullptr;
	return MissionList.FindByPredicate([&Id](const FAshfallMission& M) { return Same(M.Id, Id); });
}

bool FAshfallQuestJournal::Track(const FString& Id)
{
	const FAshfallMission* M = Find(Id);
	if (!M || !M->IsActive()) return false;
	if (Same(TrackedValue, Id) && bChosen) return true;
	TrackedValue = Id;
	bChosen = true;
	Changed.Broadcast();
	PendingNotices.Add(FString::Printf(TEXT("Tracking %s."), *M->Title));
	return true;
}

TArray<FString> FAshfallQuestJournal::TakeNotices()
{
	TArray<FString> Result = MoveTemp(PendingNotices);
	PendingNotices.Reset();
	return Result;
}

bool FAshfallQuestJournal::ConsumeChanged()
{
	const bool bWas = bChangedPending;
	bChangedPending = false;
	if (bWas) Changed.Broadcast();
	return bWas;
}

FAshfallJournalState FAshfallQuestJournal::Capture() const
{
	FAshfallJournalState S;
	S.Tracked = TrackedValue;
	S.bChosen = bChosen;
	return S;
}

void FAshfallQuestJournal::Restore(const FAshfallJournalState* State)
{
	TrackedValue = State ? State->Tracked : FString();
	bChosen = !TrackedValue.IsEmpty() && State && State->bChosen;
	bSilent = true;
	Announced.Reset();
	PendingNotices.Reset();
}

void FAshfallQuestJournal::Rebuild(const FAshfallJournalInputs& In)
{
	MissionList.Reset();
	Arrival(In);
	Primer(In);
	Orders(In);
	Errands(In);
	Home(In);
	if (In.AddMissions) In.AddMissions(MissionList);
	// the tracked mission: kept while active; otherwise the most pressing active one
	const FAshfallMission* Current = Find(TrackedValue);
	if (!Current || !Current->IsActive() || !bChosen)
	{
		if (!Current || !Current->IsActive()) bChosen = false;
		const FAshfallMission* Auto = AutoTrack(In);
		TrackedValue = Auto ? Auto->Id : FString();
	}
	for (const FAshfallMission& M : MissionList)
	{
		if (!M.IsActive() || Announced.Contains(M.Id)) continue;
		Announced.Add(M.Id);
		if (!bSilent && !Starts(M.Id, OrderPrefix))
		{
			PendingNotices.Add(FString::Printf(TEXT("New in your journal: %s · %s. Press J to read it."), *M.Title, *M.Giver));
		}
	}
	bSilent = false;
	// listeners hear about real changes only
	FString Sig = TrackedValue + TEXT("|");
	for (const FAshfallMission& M : MissionList)
	{
		TArray<FString> Done;
		for (const FAshfallMissionStep& S : M.Steps) Done.Add(S.bDone ? TEXT("1") : TEXT("0"));
		Sig += FString::Printf(TEXT("%s:%s:%s:%s:%s;"), *M.Id, M.IsActive() ? TEXT("Active") : TEXT("Complete"), *M.Objective, *M.TargetLabel,
			*FString::Join(Done, TEXT(",")));
	}
	if (!Same(Sig, Signature))
	{
		Signature = Sig;
		bChangedPending = true;
	}
}

const FAshfallMission* FAshfallQuestJournal::AutoTrack(const FAshfallJournalInputs& In) const
{
	auto First = [this](TFunctionRef<bool(const FAshfallMission&)> Pred) -> const FAshfallMission*
	{
		for (const FAshfallMission& M : MissionList)
		{
			if (M.IsActive() && Pred(M)) return &M;
		}
		return nullptr;
	};
	const FAshfallFieldOrders* Orders = In.Orders;
	const FString ForemanMission = FString(OrderPrefix) + FAshfallFieldOrders::ForemanId;
	const FAshfallMission* M = nullptr;
	if ((M = First([](const FAshfallMission& X) { return Same(X.Id, TEXT("karaveen:mule:first_run")); }))) return M;
	if ((M = First([](const FAshfallMission& X) { return Same(X.Id, TEXT("robot:pip:field")) || Same(X.Id, TEXT("robot:pip:rescue")); }))) return M;
	if ((M = First([](const FAshfallMission& X) { return Same(X.Id, TEXT("journey:far_signal")); }))) return M;
	if ((M = First([](const FAshfallMission& X) { return Same(X.Id, TEXT("journey:warden_rescue")); }))) return M;
	if ((M = First([](const FAshfallMission& X) { return Starts(X.Id, TEXT("journey:mule_")); }))) return M;
	if ((M = First([&In](const FAshfallMission& X) { return Same(X.Id, TEXT("journey:preparation")) && In.bCanDispatchPip; }))) return M;
	if ((M = First([](const FAshfallMission& X) { return Same(X.Id, TEXT("freight")) || Same(X.Id, TEXT("freight:second")); }))) return M;
	if ((M = First([&](const FAshfallMission& X) { return Same(X.Id, ForemanMission) && Orders && Orders->FreightHunt(); }))) return M;
	if ((M = First([](const FAshfallMission& X) { return Starts(X.Id, OrderPrefix); }))) return M;
	if ((M = First([&In](const FAshfallMission& X) { return Same(X.Id, PrimerId) && In.bHasPrimer && In.PrimerStep > EAshfallPrimerStep::Approach; }))) return M;
	if ((M = First([](const FAshfallMission& X) { return Same(X.Id, HomeId); }))) return M;
	if ((M = First([](const FAshfallMission& X) { return Same(X.Id, ArrivalId); }))) return M;
	return First([](const FAshfallMission&) { return true; });
}

void FAshfallQuestJournal::Arrival(const FAshfallJournalInputs& In)
{
	FAshfallMission M;
	M.Id = ArrivalId;
	M.Title = TEXT("Arrival in Ward");
	M.Giver = TEXT("Linn");
	M.Area = TEXT("Ward · the hill and the market avenue");
	M.Summary = TEXT("Linn asked you to meet her on the hill. Find your feet in Ward: climb to the Hill Tree, meet the colonists who keep the city running, trade at Basic General and open a link from the Lattice Jack.");
	M.Status = In.bCityComplete ? EAshfallMissionStatus::Complete : EAshfallMissionStatus::Active;
	M.Objective = In.CityObjective;
	M.Reward = TEXT("A place on the hill.");
	M.Step(TEXT("Reach the Hill Tree"), In.bVisitedHill);
	M.Step(FString::Printf(TEXT("Meet the colonists · %d/4 conversations"), FMath::Min(4, In.SpokenCount)), In.SpokenCount >= 4);
	M.Step(TEXT("Buy a water flask at Basic General"), In.bBoughtFlask);
	M.Step(TEXT("Sell your scrap at Basic General"), In.bSoldScrap);
	M.Step(TEXT("Use the Lattice Jack"), In.bLinked);
	M.MarkCurrent();
	if (M.IsActive())
	{
		if (!In.bVisitedHill)
		{
			M.TargetKey = TEXT("hill");
			M.TargetLabel = TEXT("HILL TREE");
		}
		else if (In.SpokenCount < 4)
		{
			if (!In.NextColonistId.IsEmpty())
			{
				M.TargetKey = TEXT("npc:") + In.NextColonistId;
				M.TargetLabel = NameOr(In, In.NextColonistId, *In.NextColonistId).ToUpper();
			}
		}
		else if (!In.bBoughtFlask || !In.bSoldScrap)
		{
			if (!Name(In, TEXT("npc_mira")).IsEmpty())
			{
				M.TargetKey = TEXT("npc:npc_mira");
				M.TargetLabel = TEXT("BASIC GENERAL");
			}
		}
		else if (!In.bLinked)
		{
			M.TargetKey = TEXT("lattice");
			M.TargetLabel = TEXT("LATTICE JACK");
		}
	}
	MissionList.Add(MoveTemp(M));
}

void FAshfallQuestJournal::Primer(const FAshfallJournalInputs& In)
{
	if (!In.bHasPrimer) return;
	const EAshfallPrimerStep S = In.PrimerStep;
	FAshfallMission M;
	M.Id = PrimerId;
	M.Title = TEXT("Warden's Primer");
	M.Giver = In.PrimerSpeaker;
	M.Area = TEXT("Outer Berms · the West Gate post");
	M.Summary = TEXT("Nobody walks the Berms unarmed. Warden Ossa keeps the West Gate post: draw a scrap pistol from her arms locker, learn it on the range, then help clear the feral machines nesting by the service road.");
	M.Status = S == EAshfallPrimerStep::Complete ? EAshfallMissionStatus::Complete : EAshfallMissionStatus::Active;
	M.Objective = In.PrimerObjective;
	M.Reward = FString::Printf(TEXT("%d credits and %d × scrap coil; Ossa's field orders"), In.PrimerRewardCredits, In.PrimerRewardScrap);
	M.Step(TEXT("Report to Warden Ossa at the West Gate post"), S > EAshfallPrimerStep::Approach);
	M.Step(TEXT("Take the scrap pistol from the arms locker"), S > EAshfallPrimerStep::TakePistol);
	M.Step(TEXT("Draw the pistol (2)"), S > EAshfallPrimerStep::Draw);
	M.Step(FString::Printf(TEXT("Knock down the range plates · %d/%d"), FMath::Min(In.TargetsDown, In.TargetCount), In.TargetCount), S > EAshfallPrimerStep::Targets);
	M.Step(TEXT("Put down the loose scrap drone"), S > EAshfallPrimerStep::FirstContact);
	M.Step(TEXT("Clear the machine depot"), S > EAshfallPrimerStep::Depot);
	M.MarkCurrent();
	if (M.IsActive())
	{
		M.TargetKey = In.PrimerGuidanceKey;
		M.TargetLabel = In.PrimerGuidanceLabel;
	}
	MissionList.Add(MoveTemp(M));
}

void FAshfallQuestJournal::Errands(const FAshfallJournalInputs& In)
{
	if (!In.Orders) return;
	const FAshfallFieldOrderProgress& Progress = In.Orders->Progress();
	const FAshfallCraftingModel& Model = In.Orders->Model();
	for (const FAshfallFieldOrder* E : Progress.AllErrands())
	{
		const EAshfallOrderStage Stage = Progress.ErrandStage(E);
		if (Stage == EAshfallOrderStage::NotStarted) continue;
		const bool bDone = Stage == EAshfallOrderStage::FreePlay;
		const FString Item = FAshfallCraftingText::ItemName(&Model, E->TargetItemId);
		const FString From = E->PickupFrom.IsEmpty() ? FString() : NameOr(In, E->PickupFrom, TEXT("the trader"));
		const FString To = NameOr(In, E->ReportTo, TEXT("the colonist"));
		FAshfallMission M;
		M.Id = FString(ErrandPrefix) + E->Id;
		M.Title = E->Title;
		M.Giver = From.IsEmpty() ? E->Speaker : From;
		M.Area = TEXT("Ward · side errand");
		M.Summary = FAshfallFieldOrderProgress::Fill(E->PickupBrief.IsEmpty() ? E->Brief : E->PickupBrief, { { TEXT("item"), Item } }).TrimStartAndEnd();
		M.Status = bDone ? EAshfallMissionStatus::Complete : EAshfallMissionStatus::Active;
		M.Objective = bDone ? FString() : Progress.ErrandObjective(E, &Model);
		M.Reward = RewardText(*E, Model);
		if (!From.IsEmpty()) M.Step(FString::Printf(TEXT("Collect the %s from %s"), *Item, *From), bDone || Stage == EAshfallOrderStage::Deliver);
		M.Step(FString::Printf(TEXT("Deliver it to %s"), *To), bDone);
		M.MarkCurrent();
		if (M.IsActive())
		{
			M.TargetKey = Progress.ErrandGuidanceKey(E);
			M.TargetLabel = Label(In, M.TargetKey);
		}
		MissionList.Add(MoveTemp(M));
	}
}

void FAshfallQuestJournal::Orders(const FAshfallJournalInputs& In)
{
	const FAshfallFieldOrders* Driver = In.Orders;
	if (!Driver || !Driver->Progress().Started()) return;
	const FAshfallFieldOrderProgress& Progress = Driver->Progress();
	const FAshfallCraftingModel& Model = Driver->Model();
	const FAshfallFieldOrderSet& Data = Progress.Data();
	const FAshfallFieldOrder* Hunt = Driver->FreightHunt();
	for (int32 I = 0; I < Data.Orders.Num(); I++)
	{
		const FAshfallFieldOrder& O = Data.Orders[I];
		// an order is done by record, not by place (an introduced order can follow done ones)
		const bool bDone = Progress.Completed(O.Id);
		const bool bParallel = &O == Hunt;
		if (!bDone && !bParallel && I != Progress.Index()) continue;
		const FString Item = FAshfallCraftingText::ItemName(&Model, O.TargetItemId);
		FAshfallMission M;
		M.Id = FString(OrderPrefix) + O.Id;
		M.Title = O.Title;
		M.Giver = O.Speaker;
		M.Area = FString::Printf(TEXT("Outer Berms · field order %d of %d"), I + 1, Data.Orders.Num());
		M.Summary = FAshfallFieldOrderProgress::Fill(O.Brief, { { TEXT("item"), Item } }).TrimStartAndEnd();
		M.Status = bDone ? EAshfallMissionStatus::Complete : EAshfallMissionStatus::Active;
		M.Objective = bDone ? FString() : bParallel ? FString(TEXT("Recover the Foreman’s control core at the depot. You can prepare equipment first.")) : Driver->Objective();
		M.Reward = RewardText(O, Model);
		const EAshfallOrderStage Stage = bDone ? EAshfallOrderStage::FreePlay : Driver->Stage();
		const bool bReport = !O.ReportTo.IsEmpty() && (O.Goal == EAshfallFieldOrderGoal::FitMod || O.Goal == EAshfallFieldOrderGoal::CraftItem);
		const FString ReportName = bReport ? NameOr(In, O.ReportTo, TEXT("the trader")) : FString();
		switch (O.Goal)
		{
		case EAshfallFieldOrderGoal::CollectItem:
			M.Step(FString::Printf(TEXT("Recover the %s"), *Item), bDone);
			break;
		case EAshfallFieldOrderGoal::Deliver:
			if (!O.PickupFrom.IsEmpty())
			{
				M.Step(FString::Printf(TEXT("Collect the %s from %s"), *Item, *NameOr(In, O.PickupFrom, TEXT("the trader"))), bDone || Progress.PickedUp(O.Id));
			}
			M.Step(FString::Printf(TEXT("Deliver it to %s"), *NameOr(In, O.ReportTo, TEXT("the Warden"))), bDone);
			break;
		case EAshfallFieldOrderGoal::CraftFromGroup:
			M.Step(TEXT("Fabricate one of the schematics Ossa named"), bDone);
			break;
		case EAshfallFieldOrderGoal::ProveItem:
		{
			int32 At = 0;
			if (bDone) At = 99;
			else if (Stage == EAshfallOrderStage::Report) At = 1;
			else if (Stage == EAshfallOrderStage::Fabricate) At = 2;
			else if (Stage == EAshfallOrderStage::Prove || Stage == EAshfallOrderStage::Repair) At = 3;
			M.Step(TEXT("Gather the parts"), At > 0);
			if (!O.ReportTo.IsEmpty()) M.Step(FString::Printf(TEXT("Take them to %s"), *NameOr(In, O.ReportTo, TEXT("the armourer"))), At > 1);
			const FAshfallCraftRecipe* R = Progress.RecipeFor(&Model, &O);
			M.Step(FAshfallFieldOrderProgress::Fill(Data.BenchStepFormatFor(R ? R->StationId : FString()), { { TEXT("item"), Item } }), At > 2);
			M.Step(FAshfallFieldOrderProgress::Fill(Data.ProveStepFormat, { { TEXT("item"), Item } }), bDone);
			break;
		}
		default:
		{
			// Gather → (Report) → Fabricate → (Fit → TestFire): a step is done once the order has moved past it; an order
			// whose schematic is identified by a colonist has an Identify step in between.
			const FAshfallCraftRecipe* Recipe = O.Goal == EAshfallFieldOrderGoal::CraftItem || O.Goal == EAshfallFieldOrderGoal::FitMod ? Progress.RecipeFor(&Model, &O) : nullptr;
			bool bIdentify = false;
			if (!O.IdentifyBrief.IsEmpty() && Recipe)
			{
				for (const FAshfallCraftUnlock& U : Recipe->Unlocks) if (Same(U.Type, TEXT("identify"))) bIdentify = true;
			}
			int32 At = 0;
			if (bDone) At = 99;
			else switch (Stage)
			{
			case EAshfallOrderStage::Identify: At = 1; break;
			case EAshfallOrderStage::Report: At = 2; break;
			case EAshfallOrderStage::Fabricate: At = 3; break;
			case EAshfallOrderStage::Fit: At = 4; break;
			case EAshfallOrderStage::TestFire: At = 5; break;
			default: At = 0; break;
			}
			if (!bIdentify && At > 0 && At < 99) At = Stage == EAshfallOrderStage::Identify ? 1 : At - 1;
			const int32 B = bIdentify ? 1 : 0;
			// a report-first order opens with the visit (Brann strips the broken pistol), then the gathering
			const bool bFirst = bReport && O.bReportFirst;
			if (bFirst) M.Step(FString::Printf(TEXT("Take it to %s"), *ReportName), bDone || Progress.Reported(O.Id));
			M.Step(TEXT("Gather the parts"), bFirst ? bDone || At > 1 + B : At > 0);
			if (bIdentify) M.Step(TEXT("Show the salvage to Warden Ossa"), bDone || At > 1 || Model.Knows(Recipe->Id));
			if (bReport && !bFirst) M.Step(FString::Printf(TEXT("Take them to %s"), *ReportName), At > 1 + B);
			// a part made by hand is built and fitted in one bench visit, so one step replaces Fabricate and Fit
			const bool bBench = Recipe && O.Goal == EAshfallFieldOrderGoal::FitMod && Model.HasAssembly(Recipe->Id)
				&& (bDone ? Model.HandMade(Recipe->Id)
					: Stage != EAshfallOrderStage::Fit && (Model.NeedsHandMade(Recipe->Id) || Model.OnBenchRecipe(Recipe->Id)
						|| (Stage == EAshfallOrderStage::TestFire && Model.HandMade(Recipe->Id))));
			if (bBench)
			{
				const FString StageLabel = !bDone && Stage == EAshfallOrderStage::Fabricate && Model.OnBenchRecipe(Recipe->Id) && !Model.AssemblyStageLabel.IsEmpty()
					? TEXT(" · ") + Model.AssemblyStageLabel : FString();
				M.Step(FAshfallFieldOrderProgress::Fill(Data.BenchStepFormatFor(Recipe->StationId), { { TEXT("item"), Item } }) + StageLabel, At > 3 + B);
				if (O.bRequireTestFire)
				{
					M.Step(O.TestFireRadius > 0 && !O.TestFireStep.IsEmpty() ? O.TestFireStep : FString(TEXT("Test-fire it in the Outer Berms")), bDone);
				}
			}
			else
			{
				M.Step(FString::Printf(TEXT("Fabricate the %s at the workbench"), *Item), At > 2 + B);
				if (O.Goal == EAshfallFieldOrderGoal::FitMod)
				{
					M.Step(FString::Printf(TEXT("Fit the %s"), *Item), At > 3 + B);
					if (O.bRequireTestFire) M.Step(TEXT("Test-fire it in the Outer Berms"), bDone);
				}
			}
			break;
		}
		}
		M.MarkCurrent();
		if (bParallel)
		{
			// the marker follows the encounter's live leader (the session resolves DroidEncounter), else the guidance target
			M.DroidEncounter = O.ActivateEncounter;
			M.TargetKey = O.Guidance;
			M.TargetLabel = Label(In, O.Guidance);
		}
		else if (M.IsActive())
		{
			FVector At;
			FString LineLabel;
			if (Driver->FiringLine(At, LineLabel))
			{
				M.TargetKey = TEXT("firing_line");
				M.TargetAt = At;
				M.TargetLabel = LineLabel;
			}
			else
			{
				M.TargetKey = Driver->GuidanceKey();
				M.TargetLabel = Label(In, M.TargetKey);
				M.DroidEncounter = M.TargetKey;
			}
		}
		MissionList.Add(MoveTemp(M));
	}
}

void FAshfallQuestJournal::Home(const FAshfallJournalInputs& In)
{
	const bool bLeased = Flag(In, LeasedFlag);
	const bool bStored = Flag(In, StoredFlag);
	const bool bStarted = bLeased || (In.bHasPrimer && In.PrimerStep == EAshfallPrimerStep::Complete);
	if (!bStarted) return;
	const int32 Price = In.bHasHome ? In.LeasePrice : 40;
	FAshfallMission M;
	M.Id = HomeId;
	M.Title = TEXT("A Roof in Ward");
	M.Giver = TEXT("Linn");
	M.Area = TEXT("Ward · the south wall");
	M.Summary = TEXT("The Berms will fill your pack faster than you can carry it. Linn on the hill keeps the housing roll: an empty container home on the south wall, with a bunk and a steel locker, is waiting for a tenant.");
	M.Status = bLeased && bStored ? EAshfallMissionStatus::Complete : EAshfallMissionStatus::Active;
	M.Reward = TEXT("Your own locker for salvage and a bunk to rest on.");
	M.Step(TEXT("Ask Linn on the hill about a place to stay"), bLeased || Flag(In, AskedFlag));
	M.Step(FString::Printf(TEXT("Take the lease on the container home · %d credits"), Price), bLeased);
	M.Step(TEXT("Store something in the home locker"), bStored);
	M.MarkCurrent();
	const FAshfallMissionStep* Current = M.Steps.FindByPredicate([](const FAshfallMissionStep& S) { return S.bCurrent; });
	M.Objective = Current ? Current->Text + TEXT(".") : FString(TEXT("Your home is on the south wall, behind the Nanofab yard."));
	if (M.IsActive())
	{
		if (!bLeased)
		{
			if (!Name(In, TEXT("npc_linn")).IsEmpty())
			{
				M.TargetKey = TEXT("npc:npc_linn");
				M.TargetLabel = TEXT("LINN");
			}
		}
		else if (In.bHasHome)
		{
			M.TargetKey = TEXT("home_locker");
			M.TargetLabel = TEXT("HOME LOCKER");
		}
	}
	MissionList.Add(MoveTemp(M));
}

// ---- Freight field notes ----------------------------------------------------------------------------------------------

namespace
{
	const TCHAR* Notebook = TEXT("freight:page");
	const TCHAR* Sketch = TEXT("freight:sketch");
	const TCHAR* Manifest = TEXT("freight:manifest");
	const TCHAR* Conflict = TEXT("freight:conflict");
	const TCHAR* WorkerDown = TEXT("freight:worker_down");
	const TCHAR* Seals = TEXT("freight:seals");
	const TCHAR* OrenHeard = TEXT("freight:oren");
	const TCHAR* CaravanHeard = TEXT("freight:caravan");
	const TCHAR* FirstDeliveryWater = TEXT("freight:first_water");
	const TCHAR* FirstDeliveryCaravan = TEXT("freight:first_caravan");
	const TCHAR* ForemanReviewed = TEXT("freight:foreman_reviewed");
	const TCHAR* Maintenance = TEXT("freight:maintenance");
	const TCHAR* Listening = TEXT("freight:listening");
	const TCHAR* SecondDelivery = TEXT("freight:second_delivery");
	const TCHAR* SealItem = TEXT("freight_pump_seals");

	struct FFreightEntry { const TCHAR* Flag; const TCHAR* Source; const TCHAR* Finding; };

	// The sequence follows the evidence trail. Each entry is unlocked by its own discovery.
	const FFreightEntry FreightEntries[] = {
		{ Notebook, TEXT("Scavenger’s last page"), TEXT("Three nights, the same worker. Match the two strokes in the drawing to the leaning spar at the survey cairn.") },
		{ Sketch, TEXT("Survey cairn"), TEXT("The notch in the wash aligns with the old loading rail. The pencil marks record a freight route.") },
		{ Manifest, TEXT("Pell’s manifest"), TEXT("Pell found the same stamp in the Node 07 tally. The receiver’s name is missing, but the consignment still has a loading rail.") },
		{ Conflict, TEXT("Worker record"), TEXT("IDENTITY CONFLICT. The worker read the wrist unit as a possible receiver. Its acknowledgement never arrived. The same record explains the pistol. The worker logged the loose sidearm as return freight and took it to the depot on its old shift.") },
		{ Seals, TEXT("Freight box"), TEXT("The consignment held pump seals. The ration court and the Karaveen both use this size.") },
		{ OrenHeard, TEXT("Oren"), TEXT("A dry tap costs the ration court a queue every morning. Bring seals to the court to put it back in service.") },
		{ CaravanHeard, TEXT("Daro"), TEXT("The cart supplies people beyond the Tube network. Bring seals to the goods dock to get it on the road.") },
		{ FirstDeliveryWater, TEXT("Ration court"), TEXT("The first shipment went into the tap. The Karaveen still need the second set.") },
		{ FirstDeliveryCaravan, TEXT("Node 07"), TEXT("The first shipment left on the cart. The ration court still needs the second set.") },
		{ Maintenance, TEXT("Waystation relay"), TEXT("The local bypass released the next consignment and restarted the loading rail.") },
		{ Listening, TEXT("Waystation receiver"), TEXT("A return pulse released the next consignment. It carried no station signature.") },
		{ SecondDelivery, TEXT("Delivery record"), TEXT("Both consignments reached their destinations.") },
	};

	bool HasSeals(const TArray<FAshfallItemStack>& Items)
	{
		return Items.ContainsByPredicate([](const FAshfallItemStack& X) { return X.ItemId == FName(SealItem) && X.Quantity > 0; });
	}
}

FString FAshfallFreightFieldNotes::Entries(const TSet<FString>& Flags)
{
	TArray<FString> Parts;
	for (const FFreightEntry& E : FreightEntries)
	{
		if (Flags.Contains(E.Flag)) Parts.Add(FString(E.Source) + TEXT("\n") + E.Finding);
	}
	return FString::Join(Parts, TEXT("\n\n"));
}

FString FAshfallFreightFieldNotes::StampAnswer(const TSet<FString>& Flags)
{
	if (!Flags.Contains(Sketch)) return FString();
	if (Flags.Contains(Manifest)) return TEXT("Node 07. Pell matched the mark on the scavenger’s sketch to a consignment in the dock ledger.");
	if (Flags.Contains(Conflict)) return TEXT("The worker’s loading rail and the scavenger’s route share this mark.");
	return TEXT("The sketch and the leaning spar share this mark. A dock tally might identify the receiver.");
}

bool FAshfallFreightFieldNotes::IsDiscovery(const FString& Flag)
{
	for (const FFreightEntry& E : FreightEntries) if (Same(Flag, E.Flag)) return true;
	return false;
}

FString FAshfallFreightFieldNotes::ContinueLead(const TSet<FString>& F)
{
	if (F.Contains(SecondDelivery)) return FString();
	if (F.Contains(Maintenance) || F.Contains(Listening))
		return F.Contains(FirstDeliveryWater) ? TEXT("Take the second shipment to Node 07.") : TEXT("Take the second shipment to the ration court.");
	if (F.Contains(FirstDeliveryWater) || F.Contains(FirstDeliveryCaravan))
		return F.Contains(ForemanReviewed) ? TEXT("Read the freight relay at the Warden waystation.") : TEXT("Follow the Foreman report to pursue the next shipment.");
	if (F.Contains(Seals)) return TEXT("Hear Oren and the Karaveen carrier, then allocate the first shipment.");
	if (F.Contains(Conflict)) return TEXT("Collect the pump seals at the loading rail.");
	if (F.Contains(Sketch)) return TEXT("Trace the freight worker or ask Pell about the manifest.");
	return F.Contains(Notebook) ? TEXT("Compare the notebook sketch at the freight survey cairn.") : FString();
}

FString FAshfallFreightFieldNotes::Resume(const TSet<FString>& Flags, const FString& LastDiscovery, const TArray<FAshfallItemStack>& Items,
	const TArray<FAshfallItemStack>& Stash, const FString& Fallback)
{
	const FFreightEntry* Latest = nullptr;
	for (const FFreightEntry& E : FreightEntries)
	{
		if (Same(LastDiscovery, E.Flag) && Flags.Contains(E.Flag)) { Latest = &E; break; }
	}
	if (!Latest)
	{
		for (const FFreightEntry& E : FreightEntries) if (Flags.Contains(E.Flag)) Latest = &E;
	}
	if (!Latest) return Fallback;
	FString Lead = ContinueLead(Flags);
	if (Flags.Contains(WorkerDown) && !Flags.Contains(Conflict)) Lead = TEXT("Read the worker’s cached report at the rail.");
	else if (Flags.Contains(Manifest) && !Flags.Contains(Conflict)) Lead = TEXT("Inspect the loading rail in Pell’s manifest.");
	const bool bAwaitingFirst = Flags.Contains(Seals) && !Flags.Contains(FirstDeliveryWater) && !Flags.Contains(FirstDeliveryCaravan);
	const bool bAwaitingSecond = (Flags.Contains(Maintenance) || Flags.Contains(Listening)) && !Flags.Contains(SecondDelivery);
	if (bAwaitingFirst)
	{
		if (!Flags.Contains(OrenHeard)) Lead = TEXT("Hear Oren at the ration court.");
		else if (!Flags.Contains(CaravanHeard)) Lead = TEXT("Find Daro and ask about the Karaveen cart.");
		else Lead = TEXT("Choose the ration taps or the Karaveen cart.");
	}
	if ((bAwaitingFirst || bAwaitingSecond) && !HasSeals(Items))
	{
		Lead = HasSeals(Stash) ? TEXT("Retrieve the seals from your locker.") : TEXT("Recover the seals at the loading rail.");
	}
	return FString(Latest->Source) + TEXT(" · ") + (Lead.IsEmpty() ? Fallback : Lead);
}
