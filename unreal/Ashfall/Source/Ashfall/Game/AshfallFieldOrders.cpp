#include "Game/AshfallFieldOrders.h"

#include "Game/AshfallCharacterModel.h"
#include "Game/AshfallCraftingModel.h"
#include "Game/AshfallCraftingText.h"
#include "Game/AshfallRadioQueue.h"
#include "Game/AshfallShopModel.h"

namespace
{
	FString Join(const FString& A, const FString& B)
	{
		return A.IsEmpty() ? B : B.IsEmpty() ? A : A + TEXT(" ") + B;
	}
}

FAshfallFieldOrders::FAshfallFieldOrders(TSharedRef<const FAshfallFieldOrderSet> InData, FAshfallCraftingModel& InModel, FAshfallShopModel& InPack)
	: DataRef(InData), ModelRef(InModel), PackRef(InPack), ProgressValue(InData)
{
}

void FAshfallFieldOrders::Radio(const FString& Line, const FString& Speaker, float Delay, const FString& Tag, bool bUrgent, const FString& VoiceClip) const
{
	if (Hooks.RadioVoiced)
	{
		Hooks.RadioVoiced(Line, Speaker, Delay, Tag, bUrgent, VoiceClip);
		return;
	}
	if (Hooks.Radio) Hooks.Radio(Line, Speaker, Delay, Tag, bUrgent);
	if (!VoiceClip.IsEmpty()) Voice(VoiceClip, Delay);
}

void FAshfallFieldOrders::Notify(const FString& Text, const FString& Title) const
{
	if (Hooks.Notify) Hooks.Notify(Text, Title);
}

void FAshfallFieldOrders::Voice(const FString& Clip, float Delay) const
{
	if (!Clip.IsEmpty() && Hooks.Voice) Hooks.Voice(Clip, FMath::Max(0.f, Delay));
}

FString FAshfallFieldOrders::NpcName(const FString& NpcId) const
{
	const FString Name = Hooks.NpcName ? Hooks.NpcName(NpcId) : FString();
	return Name.IsEmpty() ? NpcId : Name;
}

bool FAshfallFieldOrders::Owns(FName ItemId) const
{
	if (ItemId.IsNone()) return false;
	if (PackRef.Quantity(ItemId) > 0) return true;
	if (const FAshfallCharacterModel* Character = ModelRef.Character())
	{
		for (const TPair<FString, FName>& Pair : Character->EquippedItems())
		{
			if (Pair.Value == ItemId) return true;
		}
	}
	return false;
}

bool FAshfallFieldOrders::Collected(FName ItemId) const
{
	return (Hooks.LootCollected && Hooks.LootCollected(ItemId)) || Owns(ItemId);
}

void FAshfallFieldOrders::Tick(bool bPrimerComplete, float Now, const TOptional<FVector>& PlayerPosition)
{
	if (!ProgressValue.Started() && bPrimerComplete)
	{
		BeginOrder(ProgressValue.Begin(), true);
		bDirty = true;
	}
	if (bDirty)
	{
		bDirty = false;
		Evaluate();
	}
	if (PlayerPosition.IsSet()) RangeArrival(PlayerPosition.GetValue(), Now);
	else RangeVisit.Reset();
	EngageWarning();
}

void FAshfallFieldOrders::OnShot(const FVector& Direction, const TOptional<FVector>& From, float Now)
{
	const FAshfallFieldOrder* O = ProgressValue.Current();
	EAshfallTestFireVerdict Verdict;
	const bool bDone = ProgressValue.NoteShot(&ModelRef, Direction, From, Verdict);
	if (Verdict == EAshfallTestFireVerdict::OffRange && Now > OffRangeNotice)
	{
		OffRangeNotice = Now + 8.f;
		Notify(TEXT("Ossa wants the test from the firing line at the Warden range, by her post. Those shots don't count."), O->Speaker);
	}
	// a bench-built part's test fire is a judged string; Ossa answers the group
	if (O && (Verdict == EAshfallTestFireVerdict::Tight || Verdict == EAshfallTestFireVerdict::Poor || Verdict == EAshfallTestFireVerdict::Again))
	{
		const bool bTight = Verdict == EAshfallTestFireVerdict::Tight;
		const FString& Line = bTight ? O->TestFireTightLine : O->TestFirePoorLine;
		const FString& Clip = bTight ? O->TestFireTightVoice : O->TestFirePoorVoice;
		if (!Line.IsEmpty())
		{
			Radio(Line, O->Speaker, 0.f, FAshfallRadioQueue::RadioTag(OrderIndex(O), TEXT("group")), true, Clip);
		}
		else if (!Clip.IsEmpty())
		{
			Voice(Clip, 0.f);
		}
	}
	if (bDone || Verdict != EAshfallTestFireVerdict::None) bDirty = true;
}

void FAshfallFieldOrders::OnBenchBuilt(const FString& RecipeId)
{
	const FAshfallFieldOrder* O = ProgressValue.Current();
	// the range line is spoken when the player reaches the firing line (RangeArrival), not here
	ProgressValue.NoteBenchBuilt(RecipeId, &ModelRef);
	// a repair job replaces a cracked plate; the item stays at the quality it was made at (Rough)
	if (O && O->Goal == EAshfallFieldOrderGoal::ProveItem && O->RepairRecipeId.Equals(RecipeId, ESearchCase::CaseSensitive) && !O->TargetItemId.IsNone())
	{
		ModelRef.TakeForEquip(O->TargetItemId);
		ModelRef.ReturnFromEquip(O->TargetItemId, EAshfallCraftQuality::Rough);
	}
	bDirty = true;
}

void FAshfallFieldOrders::OnTalked(const FString& NpcId)
{
	if (NpcId.IsEmpty()) return;
	// not while the salvage is still unidentified (Brann sends the player to Ossa first; that is not the report)
	if (ProgressValue.Stage(&ModelRef, &PackRef) != EAshfallOrderStage::Identify && ProgressValue.NoteReport(NpcId)) bDirty = true;
	// Deliver orders and side errands hand over and receive their item in conversation
	if (const FAshfallFieldOrder* Pick = ProgressValue.PickupFor(NpcId))
	{
		const int32 N = FMath::Max(1, Pick->DeliverQuantity);
		FString Why;
		// the item first: a full pack leaves the errand at Pickup, to try again after making room
		if (!PackRef.Grant(Pick->TargetItemId, N, 0, Why))
		{
			Notify(Why, NpcName(NpcId));
			return;
		}
		ProgressValue.NotePickup(NpcId);
		Notify(FString::Printf(TEXT("%s ×%d into your pack."), *FAshfallCraftingText::ItemName(&ModelRef, Pick->TargetItemId), N), NpcName(NpcId));
		bDirty = true;
		ErrandsChanged.Broadcast();
	}
	const FAshfallFieldOrder* Give = ProgressValue.DeliveryFor(NpcId, &PackRef);
	if (Give && ProgressValue.NoteDelivery(NpcId, &PackRef))
	{
		FString Ignored;
		PackRef.Remove(Give->TargetItemId, FMath::Max(1, Give->DeliverQuantity), Ignored);
		if (IsErrand(Give))
		{
			const FString RewardText = Reward(*Give);
			if (!Give->CompleteLine.IsEmpty())
			{
				Radio(Give->CompleteLine, Give->Speaker.IsEmpty() ? NpcName(NpcId) : Give->Speaker, 0.f, TEXT("errand:") + Give->Id + TEXT(":done"), false, Give->CompleteVoice);
			}
			else if (!Give->CompleteVoice.IsEmpty())
			{
				Voice(Give->CompleteVoice, 0.f);
			}
			if (!RewardText.IsEmpty()) Notify(RewardText, TEXT("Errand · ") + Give->Title);
			ErrandCompleted.Broadcast(*Give);
		}
		bDirty = true;
		ErrandsChanged.Broadcast();
	}
}

void FAshfallFieldOrders::OpenErrands(bool bSpeak)
{
	const TArray<const FAshfallFieldOrder*> Opened = ProgressValue.OpenErrands();
	if (Opened.Num() == 0) return;
	if (bSpeak)
	{
		for (const FAshfallFieldOrder* E : Opened)
		{
			GrantStartItems(*E);
			if (!E->StartLine.IsEmpty())
			{
				Radio(E->StartLine, E->Speaker, 1.0f, TEXT("errand:") + E->Id + TEXT(":brief"), false, E->StartVoice);
			}
			else if (!E->StartVoice.IsEmpty())
			{
				Voice(E->StartVoice, DataRef->NextLineDelay * 2);
			}
		}
	}
	ErrandsChanged.Broadcast();
}

void FAshfallFieldOrders::RangeArrival(const FVector& Position, float Now)
{
	const FAshfallFieldOrder* O = ProgressValue.Current();
	const bool bProve = O && O->Goal == EAshfallFieldOrderGoal::ProveItem && ProgressValue.Stage(&ModelRef, &PackRef) == EAshfallOrderStage::Prove;
	const bool bAtLine = O && (bProve || (ProgressValue.RangeTest(O) && ProgressValue.Stage(&ModelRef, &PackRef) == EAshfallOrderStage::TestFire))
		&& FAshfallFieldOrderProgress::AtFiringLine(O, Position);
	if (!bAtLine)
	{
		RangeVisit.Reset();
		return;
	}
	const bool bArrival = !RangeVisit.Equals(O->Id, ESearchCase::CaseSensitive);
	RangeVisit = O->Id;
	// Every visit prepares the plates. A second string also raises them automatically; the practice reset is never a
	// prerequisite for finishing a field order.
	const int32 Plates = Hooks.PlateCount ? Hooks.PlateCount() : 0;
	if (!bProve && (bArrival || (Plates > 0 && Hooks.AllPlatesDown && Hooks.AllPlatesDown() && Now >= NextRangeRaise)))
	{
		if (Hooks.RaiseDownPlates) Hooks.RaiseDownPlates();
		NextRangeRaise = Now + 1.25f;
	}
	if (!RangeGreeted.Contains(O->Id))
	{
		RangeGreeted.Add(O->Id);
		if (!O->TestFireLine.IsEmpty())
		{
			Radio(O->TestFireLine, O->Speaker, 0.f, FAshfallRadioQueue::RadioTag(OrderIndex(O), TEXT("testfire")), true, O->TestFireVoice);
		}
		else if (!O->TestFireVoice.IsEmpty())
		{
			Voice(O->TestFireVoice, 0.f);
		}
	}
}

bool FAshfallFieldOrders::StaleRadioTag(const FString& Tag) const
{
	return FAshfallRadioQueue::IsOrderTagStale(Tag, ProgressValue.Index());
}

void FAshfallFieldOrders::EngageWarning()
{
	const FAshfallFieldOrder* Hunt = FreightHunt();
	const FAshfallFieldOrder* O = Hunt ? Hunt : ProgressValue.Current();
	if (!O || O->EngageLine.IsEmpty()) return;
	const int32 Index = OrderIndex(O);
	if (EngageSpoken.Contains(Index)) return;
	if (!Hooks.EncounterLeaderEngaged || O->ActivateEncounter.IsEmpty() || !Hooks.EncounterLeaderEngaged(O->ActivateEncounter)) return;
	EngageSpoken.Add(Index);
	Radio(O->EngageLine, O->Speaker, 0.f, FAshfallRadioQueue::RadioTag(Index, TEXT("engage")), true);
}

const FAshfallFieldOrder* FAshfallFieldOrders::FreightHunt() const
{
	if (!ProgressValue.Started() || !Hooks.HasFlag || !Hooks.HasFlag(FreightConflictFlag) || ProgressValue.Completed(ForemanId)) return nullptr;
	const FAshfallFieldOrder* Current = ProgressValue.Current();
	if (Current && Current->Id.Equals(ForemanId, ESearchCase::CaseSensitive)) return nullptr;
	return DataRef->FindOrder(ForemanId);
}

void FAshfallFieldOrders::Evaluate()
{
	const FAshfallFieldOrderProgress::FCollected IsCollected = [this](FName Id) { return Collected(Id); };
	if (const FAshfallFieldOrder* Hunt = FreightHunt())
	{
		if (Hooks.EncounterSpawned && !Hunt->ActivateEncounter.IsEmpty() && !Hooks.EncounterSpawned(Hunt->ActivateEncounter))
		{
			BeginOrder(Hunt, false, false);
			Radio(TEXT("That loading rail answers to the depot Foreman. Watch for the red flare, dodge the slam, then fire while its arm resets. You can finish your kit before you go."),
				TEXT("Warden Ossa"));
		}
		if (ProgressValue.CompleteParallelHunt(Hunt, &ModelRef, IsCollected))
		{
			const FString Payment = Reward(*Hunt);
			Radio(Hunt->CompleteLine, Hunt->Speaker);
			if (!Payment.IsEmpty()) Notify(Payment, TEXT("Field Orders"));
			Completed.Broadcast(*Hunt);
		}
	}
	const TArray<const FAshfallFieldOrder*> Done = ProgressValue.Advance(&ModelRef, IsCollected);
	for (const FAshfallFieldOrder* Order : Done)
	{
		const FString RewardText = Reward(*Order);
		// Ossa's words go on the radio; the reward (credits, schematics) is a notice.
		if (Order == Done.Last())
		{
			const float CompleteGap = Order->bRequireTestFire ? 0.6f : 0.f;
			if (!Order->CompleteLine.IsEmpty())
			{
				Radio(Order->CompleteLine, Order->Speaker, CompleteGap, FAshfallRadioQueue::RadioTag(OrderIndex(Order), TEXT("done")), false, Order->CompleteVoice);
			}
			else if (!Order->CompleteVoice.IsEmpty())
			{
				Voice(Order->CompleteVoice, ProgressValue.Benched(Order->Id) ? 2.5f : 0.f);
			}
			if (!RewardText.IsEmpty()) Notify(RewardText, TEXT("Field Orders"));
		}
		Completed.Broadcast(*Order);
	}
	// Lines queued while the player was busy must not replay late.
	if (Done.Num() > 0)
	{
		if (Hooks.DropRadio) Hooks.DropRadio();
		BeginOrder(ProgressValue.Current(), false);
	}
	if (ProgressValue.Completed(ForemanId) && Hooks.SetFlag) Hooks.SetFlag(FreightForemanReviewedFlag);
	OpenErrands(true);
	Refresh();
}

void FAshfallFieldOrders::BeginOrder(const FAshfallFieldOrder* Order, bool bImmediate, bool bSpeak)
{
	if (!Order) return;
	const TArray<const FAshfallCraftRecipe*> Discovered = ModelRef.OrderStarted(Order->Id);
	Activate(Order->ActivateEncounter);
	if (!bSpeak) return;
	GrantStartItems(*Order);
	const FString Line = Join(Order->StartLine, FAshfallCraftingText::Discovered(Discovered));
	if (Line.IsEmpty())
	{
		if (!Order->StartVoice.IsEmpty()) Voice(Order->StartVoice, bImmediate || Order->bUrgentStart ? 0.f : 1.0f);
		return;
	}
	const float Delay = bImmediate || Order->bUrgentStart ? 0.f : 1.0f;
	Radio(Line, Order->Speaker, Delay, FAshfallRadioQueue::RadioTag(OrderIndex(Order), TEXT("brief")), Order->bUrgentStart, Order->StartVoice);
}

void FAshfallFieldOrders::Activate(const FString& Key)
{
	if (Key.IsEmpty() || !Hooks.ActivateEncounter) return;
	if (Hooks.EncounterSpawned && Hooks.EncounterSpawned(Key)) return;
	Hooks.ActivateEncounter(Key);
}

void FAshfallFieldOrders::GrantStartItems(const FAshfallFieldOrder& Order)
{
	TArray<FString> Given;
	for (const FAshfallItemStack& X : Order.StartItems)
	{
		if (X.Quantity <= 0 || !PackRef.Spec(X.ItemId)) continue;
		FString Why;
		if (PackRef.Grant(X.ItemId, X.Quantity, 0, Why))
		{
			Given.Add(FString::Printf(TEXT("%s ×%d"), *FAshfallCraftingText::ItemName(&ModelRef, X.ItemId), X.Quantity));
		}
	}
	if (Given.Num() > 0)
	{
		Notify(Order.StartItemsNotice.IsEmpty() ? TEXT("Into your pack: ") + FString::Join(Given, TEXT(", ")) + TEXT(".") : Order.StartItemsNotice, Order.Speaker);
	}
}

FString FAshfallFieldOrders::Reward(const FAshfallFieldOrder& Order)
{
	TArray<FString> Parts;
	const int32 Credits = FMath::Max(0, Order.RewardCredits);
	TArray<TPair<FName, int32>> Items;
	for (const FAshfallItemStack& X : Order.RewardItems)
	{
		if (X.Quantity <= 0 || !PackRef.Spec(X.ItemId)) continue;
		const int32 N = FMath::Min(X.Quantity, PackRef.Room(X.ItemId));
		if (N > 0) Items.Emplace(X.ItemId, N);
	}
	FString Why;
	if (PackRef.TryApply(Items, Credits, Why))
	{
		if (Credits > 0) Parts.Add(FString::Printf(TEXT("%d credits"), Credits));
		for (const TPair<FName, int32>& X : Items) Parts.Add(FString::Printf(TEXT("%s ×%d"), *FAshfallCraftingText::ItemName(&ModelRef, X.Key), X.Value));
	}
	else if (Credits > 0 && PackRef.TryApply({}, Credits, Why))
	{
		Parts.Add(FString::Printf(TEXT("%d credits"), Credits));
	}
	TArray<const FAshfallCraftRecipe*> Unlocked;
	for (const FString& Id : Order.RewardRecipes)
	{
		if (ModelRef.Unlock(Id)) Unlocked.Add(ModelRef.Recipe(Id));
	}
	const FString Text = Parts.Num() > 0 ? TEXT("Reward: ") + FString::Join(Parts, TEXT(", ")) + TEXT(".") : FString();
	return Join(Text, FAshfallCraftingText::Discovered(Unlocked));
}

void FAshfallFieldOrders::Refresh()
{
	StageValue = ProgressValue.Stage(&ModelRef, &PackRef);
	ObjectiveValue = ProgressValue.Objective(&ModelRef, &PackRef);
	const FAshfallFieldOrder* O = ProgressValue.Current();
	HeadingValue = O ? FString::Printf(TEXT("FIELD ORDER %d/%d · %s"), ProgressValue.Index() + 1, DataRef->Orders.Num(), *O->Title.ToUpper())
		: ProgressValue.FreePlay() ? FString(TEXT("OUTER BERMS · FREE HUNTING")) : FString();
	GuidanceKeyValue = ProgressValue.GuidanceKey(&ModelRef, &PackRef);
	Changed.Broadcast();
}

bool FAshfallFieldOrders::FiringLine(FVector& OutAt, FString& OutLabel) const
{
	const FAshfallFieldOrder* Current = ProgressValue.Current();
	if (!Current) return false;
	if (StageValue == EAshfallOrderStage::Prove)
	{
		OutAt = Current->TestFireAt;
		OutLabel = Current->TestFireLabel.IsEmpty() ? TEXT("PROOF POST") : Current->TestFireLabel;
		return true;
	}
	if (StageValue == EAshfallOrderStage::TestFire && ProgressValue.RangeTest(Current))
	{
		OutAt = Current->TestFireAt;
		OutLabel = Current->TestFireLabel.IsEmpty() ? TEXT("FIRING LINE") : Current->TestFireLabel;
		return true;
	}
	return false;
}

EAshfallProofVerdict FAshfallFieldOrders::NoteProofHit(EAshfallCraftQuality Quality)
{
	const FAshfallFieldOrder* O = ProgressValue.Current();
	const EAshfallProofVerdict V = ProgressValue.NoteProofHit(&ModelRef, &PackRef, Quality);
	if (O && V == EAshfallProofVerdict::Crack && !O->ProofCrackLine.IsEmpty())
	{
		Radio(O->ProofCrackLine, O->Speaker, 0.f, FAshfallRadioQueue::RadioTag(OrderIndex(O), TEXT("crack")), true, O->ProofCrackVoice);
	}
	if (O && V == EAshfallProofVerdict::Pass && !O->ProofFlag.IsEmpty() && Hooks.SetFlag) Hooks.SetFlag(O->ProofFlag);
	if (V != EAshfallProofVerdict::None) bDirty = true;
	return V;
}

EAshfallCraftQuality FAshfallFieldOrders::QualityOf(FAshfallCraftingModel* Model, const FAshfallCharacterModel* Character, FName ItemId, const FString& Slot)
{
	if (Character && !Slot.IsEmpty() && Character->Equipped(Slot) == ItemId) return Character->EquippedQuality(Slot);
	return Model ? Model->BestCarried(ItemId) : EAshfallCraftQuality::Standard;
}

void FAshfallFieldOrders::Restore(const FAshfallFieldOrderState* State)
{
	EngageSpoken.Reset();
	RangeGreeted.Reset();
	RangeVisit.Reset();
	NextRangeRaise = 0.f;
	// an order introduced since an older save, whose item the player already owns, is done
	ProgressValue.Restore(State, [this](FName Id) { return Owns(Id); });
	OpenErrands(false);
	for (int32 I = 0; I < DataRef->Orders.Num(); I++)
	{
		const FAshfallFieldOrder& O = DataRef->Orders[I];
		if (I == ProgressValue.Index() || ProgressValue.Completed(O.Id)) BeginOrder(&O, true, false);
	}
	bDirty = true;
}

// ---- Quest state adapter -------------------------------------------------------------------------------------------

FString FAshfallOrdersQuestState::CurrentOrderId(const FAshfallFieldOrders* Orders)
{
	const FAshfallFieldOrder* O = Orders ? Orders->Progress().Current() : nullptr;
	return O ? O->Id : FString();
}

EAshfallOrderStage FAshfallOrdersQuestState::Stage(const FAshfallFieldOrders* Orders)
{
	return Orders ? Orders->Progress().Stage(&Orders->Model(), &Orders->Pack()) : EAshfallOrderStage::NotStarted;
}

bool FAshfallOrdersQuestState::CurrentReported(const FAshfallFieldOrders* Orders)
{
	return Orders && Orders->Progress().CurrentReported();
}

EAshfallOrderStage FAshfallOrdersQuestState::ErrandStage(const FAshfallFieldOrders* Orders, const FString& ErrandId)
{
	if (!Orders) return EAshfallOrderStage::NotStarted;
	const FAshfallFieldOrder* E = Orders->Progress().Errand(ErrandId);
	return E ? Orders->Progress().ErrandStage(E) : EAshfallOrderStage::NotStarted;
}
