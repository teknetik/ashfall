#include "Vehicles/AshfallMuleWorkshop.h"

#include "Companion/AshfallPipRules.h"
#include "Game/AshfallCraftingModel.h"
#include "Game/AshfallLootBook.h"
#include "Game/AshfallSessionCore.h"
#include "Vehicles/AshfallCargoProgress.h"

using namespace AshfallVehicleRules;

void FAshfallMuleWorkshop::Tell(const FString& Text, const FString& Speaker) { Session.Notify(Text, Speaker); }

bool FAshfallMuleWorkshop::HasOrder() const { return Session.HasFlag(WorkOrder); }

FString FAshfallMuleWorkshop::RepairPrompt() const
{
	return Mule.Condition() >= 99.9f ? TEXT("E · Check Mule · no repairs needed") : TEXT("E · Repair Mule · 3 scrap coils");
}

FString FAshfallMuleWorkshop::MotorPrompt() const
{
	if (!HasOrder() && !Mule.HasFittedWinding())
		return Mule.MotorUpgraded() ? TEXT("E · Take winding work order · improve +15% motor") : TEXT("E · Take motor winding work order");
	FAshfallCraftingModel* Craft = Session.Crafting();
	if ((Mule.HasFittedWinding() || Session.Shop().Quantity(StatorItem) > 0) && Mule.HasBetterWinding() && Craft)
	{
		const int32 Bonus = WindingBonus(Craft->BestCarried(CoilItem));
		return Mule.MotorUpgraded() ? FString::Printf(TEXT("E · Refit winding · +%d%% pull · free fitting"), Bonus)
			: FString::Printf(TEXT("E · Fit torque winding · +%d%% pull · %d credits"), Bonus, FittingFee);
	}
	if (Mule.HasFittedWinding()) return FString::Printf(TEXT("E · Check installed torque motor · +%d%% pull"), Mule.PullBonusPercent());
	return TEXT("E · Read winding instructions");
}

void FAshfallMuleWorkshop::UseRepairPost(const FAshfallVehicleWorld& World)
{
	FString Why;
	Mule.TryRepair(World, Why);
	Tell(Why, TEXT("Mule service"));
}

void FAshfallMuleWorkshop::UseMotorPost(const FAshfallVehicleWorld& World)
{
	FAshfallCraftingModel* Craft = Session.Crafting();
	if (!Craft) return;
	if (!HasOrder() && !Mule.HasFittedWinding())
	{
		Craft->Unlock(CoilRecipe);
		if (Mule.MotorUpgraded()) Session.SetFlag(FactoryRefit);
		Session.SetFlag(WorkOrder);
		if (Session.Journal()) Session.Journal()->Track(WorkOrder);
		const TOptional<FAshfallMission> M = BuildWindingMission();
		Tell(M ? M->Objective : FString(), TEXT("Karaveen workshop"));
		return;
	}
	FString Reason;
	const bool bFitted = Mule.TryUpgradeMotor(World, Reason);
	Tell(Reason, TEXT("Karaveen workshop"));
	if (bFitted && Session.Hooks.Cue) Session.Hooks.Cue(TEXT("trade"));
}

TOptional<FAshfallMission> FAshfallMuleWorkshop::BuildWindingMission() const
{
	const bool bAccepted = HasOrder(), bDone = Mule.HasFittedWinding();
	const bool bFactoryMotor = Mule.MotorUpgraded() && !bDone;
	FAshfallCraftingModel* Craft = Session.Crafting();
	const bool bCarryingCore = Session.Shop().Quantity(StatorItem) > 0;
	const bool bFoundCore = bCarryingCore || (Session.Loot() && Session.Loot()->HasCollected(StatorItem));
	FAshfallCargoProgress Delivery([this](const FString& F) { return Session.HasFlag(F); }, [](const FString&) {}, [](const FString&) {});
	const bool bHandledFreight = Delivery.Paid() || Delivery.LoadedEver(0) || Delivery.LoadedEver(1) || Delivery.LoadedEver(2);
	if (!bAccepted && (bDone || (!bFoundCore && !bHandledFreight && !bFactoryMotor))) return {};
	const bool bRecovered = bDone || bCarryingCore;
	const bool bWound = bDone || Mule.HasBetterWinding();
	const FAshfallCraftRecipe* Recipe = Craft ? Craft->Recipe(CoilRecipe) : nullptr;
	bool bStocked = bWound || (Craft && Craft->OnBenchRecipe(CoilRecipe));
	if (!bStocked && Craft && Recipe)
	{
		bStocked = true;
		for (const FAshfallRecipePartProgress& Part : Craft->PartsFor(Recipe)) bStocked &= Part.Needed == 0;
	}
	const bool bPrepaid = bFactoryMotor || Session.HasFlag(FactoryRefit);
	const FString Terms = bPrepaid ? FString(TEXT("The yard already has your fitting fee. Bring a Fine winding to improve the factory motor."))
		: FString::Printf(TEXT("The first fitting costs %d credits. A better winding fits for free."), FittingFee);
	FAshfallMission W;
	W.Id = WorkOrder;
	W.Title = TEXT("A Stronger Pull");
	W.Giver = TEXT("Karaveen workshop");
	W.Area = TEXT("Karaveen yard, machine depot and Salvage");
	W.Summary = TEXT("A loaded Mule is slow off the line. A worker or mining droid carries a slotted stator ring that fits its drive. The stranded machines at the depot still have their motor housings. Brann keeps a winding jig in his Salvage shop.");
	W.Reward = FString::Printf(TEXT("Pulling torque increases with the winding grade. Rough +%d%%, Standard +%d%%, Fine +%d%%. %s"),
		WindingBonus(EAshfallCraftQuality::Rough), WindingBonus(EAshfallCraftQuality::Standard), WindingBonus(EAshfallCraftQuality::Fine), *Terms);
	W.Status = bDone ? EAshfallMissionStatus::Complete : EAshfallMissionStatus::Active;
	W.Step(!bAccepted && bFoundCore ? TEXT("Take the drive housing markings to the TORQUE MOTOR post in the Karaveen yard.") : TEXT("Read the work order at the TORQUE MOTOR post in the Karaveen yard."), bAccepted);
	W.Step(SalvageObjective(), bRecovered);
	W.Step(TEXT("Gather two copper filaments and one more conductor, such as a scrap coil. Look in wrecks and scrap heaps."), bStocked);
	W.Step(bPrepaid ? TEXT("Make a Fine copper winding at Brann’s bench to improve the factory motor’s +15% pull.") : TEXT("Wind a coil on Brann’s workbench in Salvage, solder both tails and test continuity."), bWound);
	W.Step(bPrepaid ? FString(TEXT("Bring the stator and Fine winding to the torque motor post for a free fitting.")) : FString::Printf(TEXT("Bring the stator, wound coil and %d credits to the torque motor post."), FittingFee), bDone);
	if (bDone)
	{
		W.Objective = FString::Printf(TEXT("Winding installed · +%d%% pulling torque."), Mule.PullBonusPercent());
		return W;
	}
	for (FAshfallMissionStep& S : W.Steps)
		if (!S.bDone) { S.bCurrent = true; W.Objective = S.Text; break; }
	if (bAccepted && (!bRecovered || !bStocked)) { W.TargetKey = TEXT("depot"); W.TargetLabel = TEXT("MACHINE DEPOT"); }
	else if (bAccepted && !bWound) { W.TargetKey = TEXT("fabricator"); W.TargetLabel = TEXT("SALVAGE · BRANN’S BENCH"); }
	else { W.TargetKey = TEXT("mule:motor_post"); W.TargetLabel = TEXT("TORQUE MOTOR"); }
	return W;
}

// ------------------------------------------------------------------ journey

bool FAshfallMuleWorkshop::FreightPaid() const { return Session.HasFlag(FAshfallCargoProgress::PaidFlag); }
bool FAshfallMuleWorkshop::CanDispatchPip() const { return FreightPaid() && Mule.ExpeditionReady() && RescueComplete && RescueComplete(); }
bool FAshfallMuleWorkshop::PipAvailable() const { return Session.HasFlag(AshfallPipRecovery::Dispatched) || Session.HasFlag(AshfallPipRecovery::Heard); }
bool FAshfallMuleWorkshop::LegacyRescue() const { return Session.HasFlag(AshfallPipRecovery::Legacy); }

void FAshfallMuleWorkshop::Tick()
{
	if (Session.HasFlag(AshfallPipRecovery::Heard) && !Session.HasFlag(AshfallPipRecovery::Dispatched) && !Session.HasFlag(AshfallPipRecovery::Legacy))
		Session.SetFlag(AshfallPipRecovery::Legacy);
}

FString FAshfallMuleWorkshop::UpgradePrompt(int32 Index) const
{
	if (!Upgrades.IsValidIndex(Index)) return FString();
	const FAshfallMuleUpgradeOrder& O = Upgrades[Index];
	if (Mule.HasUpgrade(O.Kind)) return TEXT("E · Check ") + O.Title;
	if (!Session.HasFlag(O.Id)) return FString::Printf(TEXT("E · Take %s work order"), *O.Title);
	return FString::Printf(TEXT("E · Fit %s · %d credits"), *O.Title, O.FittingCredits);
}

void FAshfallMuleWorkshop::UseUpgrade(int32 Index, const FAshfallVehicleWorld& World, float PostDistance)
{
	FAshfallCraftingModel* Craft = Session.Crafting();
	if (!Upgrades.IsValidIndex(Index) || !Craft) return;
	const FAshfallMuleUpgradeOrder& O = Upgrades[Index];
	const TCHAR* Speaker = TEXT("Expedition workshop");
	if (!FreightPaid()) { Tell(TEXT("Deliver the provision load first. Dispatch releases the Mule for expedition work after payment."), Speaker); return; }
	for (int32 I = 0; I < Index; ++I)
		if (!Mule.HasUpgrade(Upgrades[I].Kind)) { Tell(TEXT("Start with the earlier workshop job: handling, then range, then speed."), Speaker); return; }
	if (Mule.HasUpgrade(O.Kind)) { Tell(O.Reward, Speaker); return; }
	if (!Session.HasFlag(O.Id))
	{
		Craft->Unlock(O.Recipe);
		Session.SetFlag(O.Id);
		if (Session.Journal()) Session.Journal()->Track(O.Id);
		Tell(O.Brief, Speaker);
		return;
	}
	FString Reason;
	const bool bFitted = Mule.TryFitExpeditionUpgrade(World, O, PostDistance, Reason);
	Tell(Reason, Speaker);
	if (bFitted && Session.Hooks.Cue) Session.Hooks.Cue(TEXT("trade"));
}

FString FAshfallMuleWorkshop::DeparturePrompt() const
{
	return Session.HasFlag(AshfallPipRecovery::Dispatched) ? TEXT("E · Review the far signal route")
		: CanDispatchPip() ? TEXT("E · Take the final Berms recovery job") : TEXT("E · Check expedition preparation");
}

FString FAshfallMuleWorkshop::ReadinessObjective() const
{
	if (!FreightPaid()) return TEXT("Finish A Load for Freight, then visit the Mule workshop in the Karaveen yard.");
	for (const FAshfallMuleUpgradeOrder& O : Upgrades)
		if (!Mule.HasUpgrade(O.Kind))
			return FString::Printf(TEXT("Complete %s at the Mule workshop in the Karaveen yard. Handling, range and speed are required for the far recovery."), *O.Title);
	if (!(RescueComplete && RescueComplete()))
		return TEXT("Search the scavenger’s camp for Ossa, then take her outpost distress call. Check the three survivors and recover the fallen Warden’s rifle.");
	return FString::Printf(TEXT("Read the recovery board at Second Shift by West Gate. Make room for %d nano cells."), ExpeditionCells);
}

void FAshfallMuleWorkshop::DispatchPip()
{
	const TCHAR* Speaker = TEXT("Expedition workshop");
	if (Session.HasFlag(AshfallPipRecovery::Heard) && !Session.HasFlag(AshfallPipRecovery::Dispatched))
	{ Tell(TEXT("Your recovery is already logged. Follow Pip’s journal entry at Second Shift."), Speaker); return; }
	if (Session.HasFlag(AshfallPipRecovery::Dispatched))
	{ Tell(TEXT("Use the western service opening at Growers, then follow the trail beyond the outpost to the far feeder reel. Carry nano cells for both directions; recover Pip and return here."), Speaker); return; }
	if (!CanDispatchPip()) { Tell(ReadinessObjective(), Speaker); return; }
	FString Why;
	if (!Session.Shop().Grant(TEXT("nano_cell"), ExpeditionCells, 0, Why)) { Tell(Why + TEXT(" Make room for the expedition's nano cells."), Speaker); return; }
	Session.SetFlag(AshfallPipRecovery::Dispatched);
	if (Session.Journal()) Session.Journal()->Track(TEXT("journey:far_signal"));
	Session.RadioSay(FString::Printf(TEXT("Last job before the outer road. A maintenance signal is answering from the far western feeder reel. Take the northern lane to Growers' western service opening; the range backstop is no vehicle route. Your Mule is ready. Take these %d nano cells, stop to recharge with H, and keep enough for the return. Bring the caller to Second Shift."), ExpeditionCells),
		TEXT("Second Shift · recovery dispatch"));
}

void FAshfallMuleWorkshop::AddMissions(TArray<FAshfallMission>& Missions, bool bAtTrail) const
{
	if (!FreightPaid()) return;
	FAshfallCraftingModel* Craft = Session.Crafting();
	for (int32 I = 0; I < Upgrades.Num(); ++I)
	{
		const FAshfallMuleUpgradeOrder& O = Upgrades[I];
		if (I > 0 && !Mule.HasUpgrade(Upgrades[I - 1].Kind)) break;
		const bool bFitted = Mule.HasUpgrade(O.Kind);
		const bool bAccepted = Session.HasFlag(O.Id);
		const bool bBuilt = bFitted || (Craft && Craft->FinishedAtBench(O.Recipe) && Session.Shop().Quantity(O.Part) > 0);
		const bool bDonor = bFitted || Session.Shop().Quantity(O.Donor) > 0;
		FAshfallMission M;
		M.Id = O.Id; M.Title = O.Title; M.Giver = TEXT("Karaveen workshop"); M.Area = TEXT("Ward and the Outer Berms");
		M.Summary = O.Brief; M.Reward = O.Reward; M.Status = bFitted ? EAshfallMissionStatus::Complete : EAshfallMissionStatus::Active;
		auto Add = [&M](bool bDone, const FString& Text, const FString& Key, const FString& Label)
		{
			const bool bCurrent = !bDone && M.Objective.IsEmpty();
			FAshfallMissionStep& S = M.Step(Text, bDone);
			S.bCurrent = bCurrent;
			if (bCurrent) { M.Objective = Text; M.TargetKey = Key; M.TargetLabel = Label; }
		};
		const FAshfallItemSpec* DonorSpec = Session.Catalog().FindItem(O.Donor);
		const FAshfallItemSpec* PartSpec = Session.Catalog().FindItem(O.Part);
		Add(bAccepted || bFitted, TEXT("Take the work order at its Mule workshop post."), TEXT("mule:upgrade:") + O.Id, TEXT("MULE WORKSHOP"));
		Add(bDonor, TEXT("Recover a ") + (DonorSpec ? DonorSpec->Name : O.Donor.ToString()) + TEXT(" from the marked salvage site."), TEXT("mule:salvage:") + O.Id, TEXT("DONOR SALVAGE"));
		Add(bBuilt, TEXT("Build and test a ") + (PartSpec ? PartSpec->Name : O.Part.ToString()) + TEXT(" at Brann's bench."), TEXT("fabricator"), TEXT("BRANN'S BENCH"));
		Add(bFitted, FString::Printf(TEXT("Bring both parts and %d credits to the workshop post for fitting."), O.FittingCredits), TEXT("mule:upgrade:") + O.Id, TEXT("MULE WORKSHOP"));
		if (bFitted) M.Objective = O.Reward;
		Missions.Add(MoveTemp(M));
	}
	if (LegacyRescue()) return;
	const bool bDispatched = Session.HasFlag(AshfallPipRecovery::Dispatched), bHeard = Session.HasFlag(AshfallPipRecovery::Heard);
	FAshfallMission Prep;
	Prep.Id = TEXT("journey:preparation"); Prep.Title = TEXT("Beyond the Yard"); Prep.Giver = TEXT("Second Shift"); Prep.Area = TEXT("Ward → Outer Berms");
	Prep.Summary = TEXT("The far western service trail is a vehicle journey. Stock your field kit, recover the Warden rifle and fit the three Mule upgrades to reach the caller.");
	Prep.Reward = FString::Printf(TEXT("The final Berms recovery job and %d nano cells"), ExpeditionCells);
	Prep.Status = bDispatched ? EAshfallMissionStatus::Complete : EAshfallMissionStatus::Active;
	Prep.Objective = ReadinessObjective();
	Prep.TargetKey = TEXT("journey:departure_board");
	Prep.TargetLabel = TEXT("SECOND SHIFT");
	for (const FAshfallMuleUpgradeOrder& O : Upgrades) Prep.Step(TEXT("Fit ") + O.Title, Mule.HasUpgrade(O.Kind));
	Prep.Step(TEXT("Rescue all three Wardens and recover the fallen Warden's rifle"), RescueComplete && RescueComplete());
	Prep.Step(TEXT("Read Second Shift's final recovery briefing"), bDispatched);
	Prep.MarkCurrent();
	Missions.Add(MoveTemp(Prep));
	if (bDispatched && !bHeard)
	{
		FAshfallMission Lead;
		Lead.Id = TEXT("journey:far_signal"); Lead.Title = TEXT("The Far Signal"); Lead.Giver = TEXT("Second Shift"); Lead.Area = TEXT("Outer Berms · western service trail");
		Lead.Summary = TEXT("A maintenance signal is repeating beside the far feeder reel, beyond the Warden outpost. This is the last recovery before the outer road.");
		Lead.Objective = bAtTrail ? TEXT("Follow the western service trail to the far feeder reel. Stop and press H to recharge; reserve cells for the return.")
			: TEXT("Drive via the northern lane to Growers' western service opening. Carry nano cells for the outward and return drive.");
		Lead.Reward = TEXT("Find the caller");
		Lead.TargetKey = bAtTrail ? TEXT("pip:field_seat") : TEXT("journey:trail_entry");
		Lead.TargetLabel = bAtTrail ? TEXT("FAR FEEDER REEL") : TEXT("WESTERN SERVICE OPENING");
		Missions.Add(MoveTemp(Lead));
	}
}

void FAshfallMuleWorkshop::AddGarageMissions(TArray<FAshfallMission>& Missions, const FAshfallVehicleModel* PersonalMule) const
{
	const bool bMetKess = Session.HasFlag(TEXT("garage:kess_met"));
	const bool bOwned = Session.HasFlag(TEXT("garage:mule_owned")) || (PersonalMule && PersonalMule->IsOwned());
	const bool bTestDrive = Session.HasFlag(TEXT("garage:test_drive_done"));
	const bool bGrowersReached = Session.HasFlag(TEXT("garage:shakedown_reached_growers"));
	const bool bOperational = Session.HasFlag(TEXT("garage:operational"));

	auto AssignCurrent = [](FAshfallMission& M, const FString& TargetKey, const FString& TargetLabel, const FString& CompleteObj)
	{
		for (FAshfallMissionStep& S : M.Steps)
		{
			if (!S.bDone)
			{
				S.bCurrent = true;
				M.Objective = S.Text;
				M.TargetKey = TargetKey;
				M.TargetLabel = TargetLabel;
				return;
			}
		}
		M.Status = EAshfallMissionStatus::Complete;
		M.Objective = CompleteObj;
	};

	{
		FAshfallMission Intro;
		Intro.Id = TEXT("garage:intro");
		Intro.Title = TEXT("Grease and Salvage");
		Intro.Giver = TEXT("Kess · Ward Engineering");
		Intro.Area = TEXT("East Gate Garage");
		Intro.Summary = TEXT("Kess is clearing space in Bay 1. Talk to her about claiming a stripped Karaveen Yard Mule chassis for rebuild.");
		Intro.Reward = TEXT("Bay 1 starter Yard Mule chassis access");
		Intro.Step(TEXT("Speak with Kess in the East Gate garage courtyard."), bMetKess || bOwned);
		Intro.Step(TEXT("Purchase the rundown Bay 1 starter Mule from Kess (2,725 credits)."), bOwned);
		AssignCurrent(Intro, (bMetKess || bOwned) ? TEXT("garage:bay1") : TEXT("garage:kess"), TEXT("EAST GATE GARAGE"), TEXT("Claimed the Bay 1 starter Yard Mule."));
		if (!bMetKess && !bOwned) Intro.TargetKey = TEXT("garage:kess");
		Missions.Add(MoveTemp(Intro));
	}

	if (!bOwned) return;

	const FAshfallMuleModularState* Mod = PersonalMule ? &PersonalMule->Modular() : nullptr;
	const bool bFourWheels = Mod && Mod->WheelCountInstalled() == 4;
	const bool bEngineFit = Mod && Mod->Engine != TEXT("none") && Mod->Engine != TEXT("burned");
	const bool bPowerFit = Mod && Mod->PowerCell != TEXT("none");

	{
		FAshfallMission Road;
		Road.Id = TEXT("garage:roadworthy");
		Road.Title = TEXT("Four Wheels and a Pulse");
		Road.Giver = TEXT("Kess · Ward Engineering");
		Road.Area = TEXT("East Gate Garage · Bay 1");
		Road.Summary = TEXT("Get your Bay 1 Mule off its jack stands: fit four road wheels, a working drive controller under the hood, and a seated nano-cell cassette.");
		Road.Reward = TEXT("Roadworthy personal Yard Mule");
		Road.Step(TEXT("Fit all four wheels on the Bay 1 Mule."), bFourWheels);
		Road.Step(TEXT("Open the hood and fit a working drive controller."), bEngineFit);
		Road.Step(TEXT("Slide open the rear tray and seat a nano-cell power cassette."), bPowerFit);
		Road.Step(TEXT("Take the rebuilt Mule out for a 25 m shakedown drive."), bTestDrive);
		const FString StepKey = (bFourWheels && bEngineFit && bPowerFit) ? TEXT("garage:bay1") : TEXT("garage:bench");
		const FString StepLabel = (bFourWheels && bEngineFit && bPowerFit) ? TEXT("BAY 1 MULE") : TEXT("ENGINEERING BENCH");
		AssignCurrent(Road, StepKey, StepLabel, TEXT("Personal Mule rebuilt and road-tested."));
		Missions.Add(MoveTemp(Road));
	}

	if (!bTestDrive) return;

	const bool bHasBed = Mod && Mod->Bed != TEXT("none");
	const bool bHasUtility = Mod && (Mod->Armor != TEXT("none") || Mod->WeaponMount != TEXT("none") || Mod->LuggageRack != TEXT("none"));
	const bool bHasPipMount = Mod && Mod->PipMount == TEXT("pip_bracket");

	{
		FAshfallMission Fit;
		Fit.Id = TEXT("garage:outfitting");
		Fit.Title = TEXT("Built for the Berms");
		Fit.Giver = TEXT("Kess · Ward Engineering");
		Fit.Area = TEXT("East Gate Garage");
		Fit.Summary = TEXT("Outfit your personal Mule at the Bay 1 assembly terminal and fabrication bench with beds, plating, racks, weapons, and Pip's docking cradle.");
		Fit.Reward = TEXT("Heavy Berms utility configuration & Pip hardpoint");
		Fit.Step(TEXT("Fit a cargo bed, passenger seating, or heavy rack module."), bHasBed);
		Fit.Step(TEXT("Install at least one utility kit (armor plating, pintle pulse mount, or luggage rack)."), bHasUtility);
		Fit.Step(TEXT("Fit a Pip docking bracket on the rollbar hardpoint."), bHasPipMount);
		AssignCurrent(Fit, TEXT("garage:bay1"), TEXT("BAY 1 ASSEMBLY"), TEXT("Mule outfitted for Berms exploration and Pip support."));
		Missions.Add(MoveTemp(Fit));
	}

	{
		FAshfallMission Run;
		Run.Id = TEXT("garage:shakedown");
		Run.Title = TEXT("East Gate Shakedown Run");
		Run.Giver = TEXT("Kess · Ward Engineering");
		Run.Area = TEXT("East Gate → Growers Depot");
		Run.Summary = TEXT("Prove the personal Mule's range and suspension on a loop out to Growers Receiving and back into Bay 1.");
		Run.Reward = TEXT("85 credits, 3 nano cells, fully operational personal Mule");
		Run.Step(TEXT("Drive your personal Mule out to Growers Receiving."), bGrowersReached || bOperational);
		Run.Step(TEXT("Return and park your personal Mule in Bay 1 at East Gate."), bOperational);
		AssignCurrent(Run, (bGrowersReached || bOperational) ? TEXT("garage:bay1") : TEXT("garage:growers_drop"),
			(bGrowersReached || bOperational) ? TEXT("EAST GATE BAY 1") : TEXT("GROWERS RECEIVING"),
			TEXT("Personal Mule cleared for full Berms operations."));
		Missions.Add(MoveTemp(Run));
	}
}
