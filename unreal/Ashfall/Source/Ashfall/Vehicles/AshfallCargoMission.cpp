#include "Vehicles/AshfallCargoMission.h"

#include "Game/AshfallQuestJournal.h"
#include "Game/AshfallRadioQueue.h"
#include "Game/AshfallSessionCore.h"

// ------------------------------------------------------------------ motion (C# CargoPlayerAnimation)

void FAshfallCargoMotion::Begin(bool bPick, float InDuration, bool bAuthoredContact, float WorkYaw, FAshfallCargoMotor& Motor)
{
	bBusy = true;
	bPicking = bPick;
	Duration = FMath::Max(.01f, InDuration);
	bNeedsContact = bAuthoredContact;
	Elapsed = 0;
	bReleased = false;
	bAttached = !bPick;
	bContactWaiting = false;
	ContactWaitSeconds = 0;
	bFramePrepared = false;
	Yaw = WorkYaw;
	bPreviousBlocked = Motor.bBlocked;
	PreviousTalkYaw = Motor.TalkYaw;
	bPreviousSnap = Motor.bTalkYawSnap;
	Motor.bBlocked = true;
	Motor.TalkYaw = WorkYaw;
	Motor.bTalkYawSnap = false;
	PhaseValue = EAshfallCargoPhase::Reaching;
}

void FAshfallCargoMotion::Advance(float Dt, bool bPlaying, const FAshfallContactSample& Sample, FAshfallCargoMotor& Motor)
{
	if (!bBusy) return;
	Motor.bBlocked = true;
	if (!bPlaying) return;
	Motor.TalkYaw = Yaw;
	Motor.bTalkYawSnap = false;
	const bool bPending = bPicking ? !bAttached : !bReleased;
	const float Contact = bPicking ? PickupContact : PlacementRelease;
	const bool bNeeds = bNeedsContact && Sample.bReady;
	if (bContactWaiting)
	{
		Elapsed = Contact * Duration;
		if (bFramePrepared && Sample.bReady && Sample.Version > ContactPoseVersion && Sample.Weight >= .98f && FMath::IsFinite(Sample.LeftError)
			&& FMath::IsFinite(Sample.RightError) && Sample.LeftError >= 0 && Sample.RightError >= 0 && Sample.LeftError <= MaxContactError && Sample.RightError <= MaxContactError)
		{
			bContactWaiting = false;
			Commit(Sample);
			return;
		}
		ContactWaitSeconds += FMath::Max(0.f, Dt);
		if (ContactWaitSeconds >= MaximumContactWait) Abort(Motor, bPlaying);
		return;
	}
	Elapsed = FMath::Min(Duration, Elapsed + FMath::Max(0.f, Dt));
	const float T = Normalized();
	if (bPending && T >= Contact && bNeeds)
	{
		Elapsed = Contact * Duration;
		bContactWaiting = true;
		ContactWaitSeconds = 0;
		bFramePrepared = false;
		ContactPoseVersion = Sample.Version;
		PhaseValue = EAshfallCargoPhase::Contact;
		return;
	}
	if (bPicking)
	{
		if (!bAttached && T >= PickupContact) Commit(Sample);
		PhaseValue = T < PickupContact ? EAshfallCargoPhase::Reaching : T < .84f ? EAshfallCargoPhase::Lifting : EAshfallCargoPhase::Recovering;
	}
	else
	{
		if (!bReleased && T >= PlacementRelease) Commit(Sample);
		PhaseValue = T < PlacementRelease ? EAshfallCargoPhase::Placing : T < .84f ? EAshfallCargoPhase::Releasing : EAshfallCargoPhase::Recovering;
	}
	if (T >= 1) Finish(Motor, bPlaying);
}

void FAshfallCargoMotion::LateUpdate(FAshfallCargoMotor& Motor)
{
	if (!bBusy) return;
	Motor.TalkYaw = Yaw;
	Motor.bTalkYawSnap = false;
	if (bContactWaiting) bFramePrepared = true;
}

void FAshfallCargoMotion::Commit(const FAshfallContactSample& Sample)
{
	LastContactPoseWeight = Sample.Weight;
	LastContactLeftError = Sample.LeftError;
	LastContactRightError = Sample.RightError;
	LastContactSampleVersion = Sample.Version;
	if (bPicking) { bAttached = true; PhaseValue = EAshfallCargoPhase::Lifting; }
	else { bReleased = true; bAttached = false; bHeld = false; PhaseValue = EAshfallCargoPhase::Releasing; }
	++ContactCount;
	if (OnContact) OnContact();
}

void FAshfallCargoMotion::Finish(FAshfallCargoMotor& Motor, bool bPlaying)
{
	if ((bPicking && !bAttached) || (!bPicking && !bReleased)) { Abort(Motor, bPlaying); return; }
	if (bPicking) { bHeld = true; bAttached = true; }
	bBusy = false;
	PhaseValue = bHeld ? EAshfallCargoPhase::Carrying : EAshfallCargoPhase::None;
	RestoreMotor(Motor, bPlaying);
	if (OnComplete) OnComplete();
}

void FAshfallCargoMotion::Cancel(FAshfallCargoMotor& Motor, bool bPlaying)
{
	const bool bHad = bBusy;
	bBusy = false;
	bHeld = false;
	bAttached = false;
	bReleased = false;
	bContactWaiting = false;
	ContactWaitSeconds = 0;
	bFramePrepared = false;
	PhaseValue = EAshfallCargoPhase::None;
	if (bHad) RestoreMotor(Motor, bPlaying);
}

void FAshfallCargoMotion::Abort(FAshfallCargoMotor& Motor, bool bPlaying)
{
	Cancel(Motor, bPlaying);
	if (OnFailed) OnFailed();
}

void FAshfallCargoMotion::RestoreMotor(FAshfallCargoMotor& Motor, bool bPlaying)
{
	Motor.bBlocked = !bPlaying || bPreviousBlocked;
	Motor.TalkYaw = PreviousTalkYaw;
	Motor.bTalkYawSnap = bPreviousSnap;
}

// ------------------------------------------------------------------ dispatch voice (C# KaraveenMissionVoice)

const FString FAshfallMissionVoice::TagPrefix = TEXT("karaveen:voice:");

const FAshfallMissionVoice::FRequest* FAshfallMissionVoice::Eligible() const
{
	if (!Radio || !(IsPlaying ? IsPlaying() : true) || !Radio->Showing() || Radio->Tag().IsEmpty()) return nullptr;
	const FRequest* R = Requests.Find(Radio->Tag());
	return R && !R->bComplete && R->Line && R->Line->bHasClip ? R : nullptr;
}

bool FAshfallMissionVoice::CaptionAllowsPlayback() const { return Eligible() != nullptr; }

void FAshfallMissionVoice::DropOwnPending()
{
	if (!Radio) return;
	Radio->Drop([](const FString& Tag) { return Tag.StartsWith(TagPrefix, ESearchCase::CaseSensitive); });
	const FString Visible = Radio->Showing() ? Radio->Tag() : FString();
	const TSet<FString> Pending(Radio->PendingTags());
	for (TPair<FString, FRequest>& R : Requests)
		if (R.Value.Tag != Visible && !Pending.Contains(R.Value.Tag)) R.Value.bComplete = true;
}

bool FAshfallMissionVoice::BeginRun()
{
	DropOwnPending();
	Once.Reset();
	++Run;
	return Say(TEXT("accepted"));
}

bool FAshfallMissionVoice::Say(const FString& Key)
{
	if (!Radio || Key.TrimStartAndEnd().IsEmpty()) return false;
	const FLine* Line = Lines.FindByPredicate([&Key](const FLine& L) { return L.Key == Key && !L.Text.TrimStartAndEnd().IsEmpty(); });
	if (!Line) return false;
	const bool bHelp = Key == TEXT("recover") || Key == TEXT("contact_fail");
	const float T = Now ? Now() : 0.f;
	if (bHelp)
	{
		if (const float* Previous = LastHelp.Find(Key); Previous && T - *Previous < RepeatedHelpCooldown) return false;
	}
	else if (Once.Contains(Key)) return false;
	if (Key == TEXT("cancel") || Key == TEXT("paid")) DropOwnPending();
	const FString Tag = FString::Printf(TEXT("%s%d:%s:%d"), *TagPrefix, Run, *Key, ++Serial);
	Radio->Say(Line->Text, Speaker, .15f, Tag);
	const bool bQueued = Radio->Tag() == Tag || Radio->PendingTags().Contains(Tag);
	if (bHelp) LastHelp.Add(Key, T); else Once.Add(Key);
	if (!bQueued) return false;
	FRequest R;
	R.Line = Line;
	R.Tag = Tag;
	Requests.Add(Tag, R);
	++QueuedCount;
	return true;
}

FAshfallMissionVoice::FAudio FAshfallMissionVoice::Update(bool bSourcePlaying)
{
	FAudio Out;
	const FRequest* E = Eligible();
	FRequest* Playing = PlayingTag.IsEmpty() ? nullptr : Requests.Find(PlayingTag);
	if (Playing && Playing != E)
	{
		const bool bWillResume = Radio && (Radio->PendingTags().Contains(Playing->Tag) || Radio->Tag() == Playing->Tag);
		if (bWillResume && !Playing->bComplete) { if (!bPaused) { Out.bPause = true; bPaused = true; } }
		else { Out.bStop = true; Playing->bComplete = true; PlayingTag.Reset(); bPaused = false; Playing = nullptr; }
	}
	if (!E) return Out;
	if (Playing == E)
	{
		if (bPaused) { bPaused = false; Out.bResume = true; }
		else if (E->bStarted && !bSourcePlaying) { Playing->bComplete = true; PlayingTag.Reset(); }
		return Out;
	}
	if (Playing) { Out.bStop = true; Playing->bComplete = true; }
	FRequest* Next = Requests.Find(E->Tag);
	Next->bStarted = true;
	PlayingTag = Next->Tag;
	bPaused = false;
	Out.PlayKey = Next->Line->Key;
	++PlayedCount;
	return Out;
}

// ------------------------------------------------------------------ mission (C# KaraveenCargoMission)

FAshfallCargoMission::FAshfallCargoMission(FAshfallSessionCore& InSession)
	: Session(InSession),
	  ProgressValue([&InSession](const FString& F) { return InSession.HasFlag(F); }, [&InSession](const FString& F) { InSession.SetFlag(F); },
		  [&InSession](const FString& F) { InSession.ClearFlag(F); })
{
	Voice.Radio = &Session.RadioLine();
	Voice.IsPlaying = [this]() { return World.CanUse ? World.CanUse() : true; };
	Voice.Now = [this]() { return Session.Now(); };
}

void FAshfallCargoMission::Tell(const FString& Text) { Session.Notify(Text, TEXT("Karaveen freight")); }

float FAshfallCargoMission::LoadedMassKg(bool bHandAttached) const
{
	const int32 InHands = Carried >= 0 && bFromVehicle && bHandAttached ? 1 : 0;
	return FMath::Max(0, ProgressValue.LoadedCount() - InHands) * CarryMassKg + (World.RescueBedMass ? World.RescueBedMass() : 0.f);
}

FString FAshfallCargoMission::Objective() const
{
	const FAshfallCargoProgress& P = ProgressValue;
	if (!P.Accepted()) return TEXT("Take a freight run at Karaveen dispatch.");
	if (P.Paid()) return TEXT("Freight received. First run complete.");
	if (P.ReadyToPay()) return TEXT("Log the delivery at Freight receiving to collect your pay.");
	if (HandlingCargo()) return TEXT("Handling freight · keep your footing while the crate is lifted or seated.");
	if (CarryingCrate()) return bFromVehicle ? TEXT("Carry this crate to the receiving pallet and press E.") : TEXT("Carry this crate to the Mule's loading rail and press E.");
	if (!P.AllLoaded()) return FString::Printf(TEXT("Load provision crates onto the Mule · %d/3."), LoadedCount());
	if (!(World.VehicleAtReceiver && World.VehicleAtReceiver())) return FString::Printf(TEXT("Drive the loaded Mule to %s. Park inside the marked bay."), *DestinationName);
	if (!(World.VehicleParked && World.VehicleParked())) return TEXT("Stop the Mule, apply the brake and step out to unload.");
	return FString::Printf(TEXT("Unload the Mule onto the receiving pallet · %d/3."), DeliveredCount());
}

FString FAshfallCargoMission::Stage() const
{
	const FAshfallCargoProgress& P = ProgressValue;
	if (!P.Accepted()) return TEXT("offer");
	if (P.Paid()) return TEXT("complete");
	if (P.ReadyToPay()) return TEXT("receipt");
	if (!P.AllLoaded()) return TEXT("loading");
	return World.VehicleAtReceiver && World.VehicleAtReceiver() ? TEXT("unloading") : TEXT("driving");
}

EAshfallCrateSeat FAshfallCargoMission::Seat(int32 Index) const
{
	if (Index == Carried) return EAshfallCrateSeat::Hands;
	if (ProgressValue.Delivered(Index)) return EAshfallCrateSeat::Receiver;
	if (ProgressValue.OnVehicle(Index)) return EAshfallCrateSeat::Cargo;
	return EAshfallCrateSeat::Source;
}

bool FAshfallCargoMission::CrateInteractive(int32 Index) const
{
	const bool bLoaded = ProgressValue.OnVehicle(Index);
	const bool bAt = World.VehicleAtReceiver && World.VehicleAtReceiver();
	const bool bParked = World.VehicleParked && World.VehicleParked();
	return ProgressValue.Active() && !ProgressValue.Delivered(Index) && !CarryingCrate() && (!bLoaded || (bAt && bParked));
}

FString FAshfallCargoMission::CratePrompt(int32 Index) const
{
	return ProgressValue.OnVehicle(Index) ? TEXT("E · Lift crate for receiving") : TEXT("E · Pick up provision crate");
}

FString FAshfallCargoMission::DispatchPrompt() const
{
	return ProgressValue.Paid() ? TEXT("E · Check freight receipt") : ProgressValue.Active() ? TEXT("E · Check or recover freight run")
		: FString::Printf(TEXT("E · Take a freight run · %d credits"), RewardCredits);
}

FString FAshfallCargoMission::ReceiverPrompt() const
{
	if (ProgressValue.ReadyToPay()) return FString::Printf(TEXT("E · Log delivery · %d credits"), RewardCredits);
	return CarryingCrate() && bFromVehicle ? TEXT("E · Place crate on receiving pallet") : TEXT("E · Check freight receiving");
}

bool FAshfallCargoMission::LoadingEnabled() const
{
	const bool bRescue = World.RescueInHands && World.RescueInHands();
	return !HandlingCargo() && (bRescue || (ProgressValue.Active() && Carried >= 0 && !bFromVehicle));
}

bool FAshfallCargoMission::CanHandle()
{
	if (!(World.VehicleParked && World.VehicleParked())) { Tell(TEXT("Park the Mule and step out before handling freight.")); return false; }
	return true;
}

FString FAshfallCargoMission::StarterCells()
{
	if (Session.HasFlag(StarterCellsFlag)) return FString();
	FString Why;
	if (Session.Shop().Grant(TEXT("nano_cell"), 2, 0, Why)) { Session.SetFlag(StarterCellsFlag); return TEXT(" Two dispatch nano cells added."); }
	return TEXT(" ") + Why + TEXT(" Make room for two dispatch nano cells and check dispatch again.");
}

void FAshfallCargoMission::UseDispatch()
{
	const bool bCan = World.CanUse && World.CanUse();
	if (!bCan || HandlingCargo() || !(World.PlayerNear && World.PlayerNear(TEXT("dispatch")))) return;
	if (ProgressValue.Paid()) { Tell(TEXT("The first load is already paid. The Mule remains available to drive.")); return; }
	if (ProgressValue.TryAccept())
	{
		const FString Cells = StarterCells();
		Sync();
		Voice.BeginRun();
		Tell(FString::Printf(TEXT("Load the three provision crates, drive to %s, and put them in the receiving area. %d credits on receipt. Stop and press H to recharge the Mule from a nano cell."),
			*DestinationName, RewardCredits) + Cells);
		if (Session.Journal()) Session.Journal()->Track(MissionId);
	}
	else
	{
		const FString Cells = StarterCells();
		RecoverRun();
		Tell(Objective() + TEXT(" The dispatch release post can stand the job down.") + Cells);
	}
}

bool FAshfallCargoMission::UseCrate(int32 Index)
{
	if (!(World.CanUse && World.CanUse()) || !ProgressValue.Active() || !FAshfallCargoProgress::Valid(Index)) return false;
	if (!(World.PlayerNear && World.PlayerNear(FString::Printf(TEXT("crate:%d"), Index)))) return false;
	if (CarryingCrate()) { Tell(TEXT("Finish placing the crate in your hands first.")); return false; }
	if (ProgressValue.Delivered(Index)) return false;
	const bool bVehicle = ProgressValue.OnVehicle(Index);
	const bool bAt = World.VehicleAtReceiver && World.VehicleAtReceiver();
	if (bVehicle && (!bAt || !CanHandle())) { if (!bAt) Tell(TEXT("Take this load to Freight receiving before unloading.")); return false; }
	if (!bVehicle && !CanHandle()) return false;
	if (World.BeginPickup && World.PlayerGrounded && !World.PlayerGrounded()) { Tell(TEXT("Put both feet on the ground before lifting the crate.")); return false; }
	Carried = Index;
	bFromVehicle = bVehicle;
	if (World.BeginPickup)
	{
		if (!World.BeginPickup(Index, bVehicle))
		{
			FinishCarry();
			Sync();
			Tell(TEXT("The approach is blocked. Stand on the clear side of the crate and press E."));
			return false;
		}
		Tell(Objective());
		return true;
	}
	if (World.SeatsChanged) World.SeatsChanged();
	Tell(Objective());
	return true;
}

void FAshfallCargoMission::LoadCarried()
{
	if (World.RescueInHands && World.RescueInHands()) return; // the rescue actor seats Pip's tray (C# robotRescue.LoadTray)
	if (!(World.CanUse && World.CanUse()) || HandlingCargo() || Carried < 0 || bFromVehicle || !(World.PlayerNear && World.PlayerNear(TEXT("loading"))) || !CanHandle()) return;
	const int32 Index = Carried;
	if (World.BeginPlacement)
	{
		if (!World.BeginPlacement(Index, true, [this, Index]() { CommitLoad(Index); })) Tell(TEXT("Stand beside the open bed on clear ground and press E to load."));
		return;
	}
	CommitLoad(Index);
}

void FAshfallCargoMission::CommitLoad(int32 Index)
{
	if (!ProgressValue.TryLoad(Index)) return;
	FinishCarry();
	Sync();
	Tell(Objective());
	if (LoadedCount() == 3) Voice.Say(TEXT("loaded"));
}

void FAshfallCargoMission::UseReceiver()
{
	if (!(World.CanUse && World.CanUse()) || HandlingCargo() || !(World.PlayerNear && World.PlayerNear(TEXT("receiver")))) return;
	if (!ProgressValue.Accepted()) { Tell(TEXT("Take a provision load from Karaveen dispatch first.")); return; }
	if (ProgressValue.Paid()) { Tell(TEXT("Three crates received and paid. Nothing else is owed on this run.")); return; }
	if (CarryingCrate())
	{
		if (!bFromVehicle) { Tell(TEXT("Seat that crate on the Mule before making the freight run.")); return; }
		const bool bAt = World.VehicleAtReceiver && World.VehicleAtReceiver();
		if (!bAt || !CanHandle()) { if (!bAt) Tell(TEXT("Keep the Mule parked in the receiving bay until the load is signed off.")); return; }
		const int32 Index = Carried;
		if (World.BeginPlacement)
		{
			if (!World.BeginPlacement(Index, false, [this, Index]() { CommitUnload(Index); })) Tell(TEXT("Stand in the clear receiving area and press E to put the crate down."));
			return;
		}
		CommitUnload(Index);
		return;
	}
	if (ProgressValue.ReadyToPay()) TryPay();
	else Tell(Objective());
}

void FAshfallCargoMission::CommitUnload(int32 Index)
{
	if (!ProgressValue.TryUnload(Index)) return;
	FinishCarry();
	Sync();
	if (ProgressValue.ReadyToPay()) TryPay(); else Tell(Objective());
}

bool FAshfallCargoMission::TryPay()
{
	FString Failure;
	const bool bPaid = ProgressValue.TryPay([this, &Failure]() { return Session.Shop().Grant(NAME_None, 0, RewardCredits, Failure); });
	if (bPaid)
	{
		Sync();
		if (Session.Hooks.Cue) Session.Hooks.Cue(TEXT("trade"));
		Tell(FString::Printf(TEXT("Three provision crates received. %d credits paid. The Mule is yours to keep working."), RewardCredits));
		Voice.Say(TEXT("paid"));
	}
	else if (ProgressValue.ReadyToPay()) Tell(Failure.IsEmpty() ? FString(TEXT("The payment could not be recorded. Use receiving again to claim it.")) : Failure);
	return bPaid;
}

void FAshfallCargoMission::CancelRun()
{
	if (!(World.CanUse && World.CanUse()) || HandlingCargo() || !(World.PlayerNear && World.PlayerNear(TEXT("cancel"))) || !ProgressValue.TryCancel()) return;
	FinishCarry();
	Sync();
	Tell(TEXT("Freight stood down. Unpaid crates are back at dispatch; take the job again when ready."));
	Voice.Say(TEXT("cancel"));
}

void FAshfallCargoMission::RecoverRun()
{
	bArrivalObserved = false;
	if (World.CancelMotion) World.CancelMotion();
	FinishCarry();
	Sync();
}

void FAshfallCargoMission::ContactFailed()
{
	if (Carried < 0) return;
	RecoverRun();
	Tell(TEXT("Move closer on clear, level ground and face the crate before handling it again."));
	Voice.Say(TEXT("contact_fail"));
}

void FAshfallCargoMission::FinishCarry()
{
	Carried = -1;
	bFromVehicle = false;
}

void FAshfallCargoMission::Sync()
{
	if (!ProgressValue.Active() && Carried >= 0) FinishCarry();
	if (World.SeatsChanged) World.SeatsChanged();
}

void FAshfallCargoMission::Tick(bool bPlaying)
{
	if (!bPlaying) { bArrivalObserved = false; return; }
	const bool bAt = World.VehicleAtReceiver && World.VehicleAtReceiver();
	if (bArrivalObserved && !bWasInReceiver && bAt && ProgressValue.Active() && ProgressValue.LoadedCount() == 3) Voice.Say(TEXT("arrival"));
	bWasInReceiver = bAt;
	bArrivalObserved = true;
}

TOptional<FAshfallMission> FAshfallCargoMission::BuildJournalMission(bool bScavengerCampDone) const
{
	const FAshfallCargoProgress& P = ProgressValue;
	FAshfallMission M;
	M.Id = MissionId;
	M.Title = TEXT("A Load for Freight");
	M.Giver = TEXT("Karaveen dispatch");
	if (!P.Accepted())
	{
		if (!bScavengerCampDone) return {};
		M.Area = TEXT("Karaveen arrival yard");
		M.Summary = TEXT("Growers needs provisions. The paid run opens the Mule workshop and Ossa’s relay rescue.");
		M.Objective = TEXT("Take the provision run at Karaveen dispatch. Pack food, water, a bandage and a nano cell for the road.");
		M.Reward = FString::Printf(TEXT("%d credits and access to the Mule workshop"), RewardCredits);
		M.TargetKey = TEXT("cargo:dispatch");
		M.TargetLabel = TEXT("KARAVEEN DISPATCH");
		return M;
	}
	M.Area = TEXT("Karaveen arrival yard → ") + DestinationName;
	M.Summary = FString::Printf(TEXT("Three provision crates are waiting at dispatch. Load the Mule, follow the north service lane and deliver to %s. Place cargo from anywhere in reach of the open bed or receiving area; the handler takes the final steps. Dispatch supplies two nano cells. Stop and press H to recharge."), *DestinationName);
	M.Objective = Objective();
	M.Reward = FString::Printf(TEXT("%d credits"), RewardCredits);
	M.Status = P.Paid() ? EAshfallMissionStatus::Complete : EAshfallMissionStatus::Active;
	M.Step(TEXT("Take the freight run"), P.Accepted());
	M.Step(TEXT("Load three provision crates onto the Mule"), P.AllLoaded());
	M.Step(TEXT("Drive the Mule to Freight receiving"), DeliveredCount() > 0 || P.Paid());
	M.Step(FString::Printf(TEXT("Unload the receiving pallet · %d/3"), DeliveredCount()), DeliveredCount() == 3);
	M.Step(TEXT("Log the receipt and collect payment"), P.Paid());
	if (M.IsActive())
	{
		M.MarkCurrent();
		const bool bAt = World.VehicleAtReceiver && World.VehicleAtReceiver();
		const bool bParked = World.VehicleParked && World.VehicleParked();
		if (CarryingCrate())
		{
			M.TargetKey = bFromVehicle ? TEXT("cargo:receiver") : TEXT("cargo:loading");
			M.TargetLabel = bFromVehicle ? TEXT("RECEIVING PALLET") : TEXT("MULE LOADING RAIL");
		}
		else if (!P.AllLoaded())
		{
			int32 I = 0;
			while (I < 3 && P.LoadedEver(I)) ++I;
			M.TargetKey = FString::Printf(TEXT("cargo:source:%d"), FMath::Min(I, 2));
			M.TargetLabel = TEXT("PROVISION CRATE");
		}
		else
		{
			M.TargetKey = bAt && bParked && !P.ReadyToPay() ? TEXT("cargo:vehicle") : TEXT("cargo:receiver");
			M.TargetLabel = bAt ? TEXT("UNLOAD FREIGHT") : TEXT("FREIGHT RECEIVING");
		}
	}
	return M;
}
