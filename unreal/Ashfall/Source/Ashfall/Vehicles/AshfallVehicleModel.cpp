#include "Vehicles/AshfallVehicleModel.h"

#include "Game/AshfallCraftingModel.h"
#include "Game/AshfallSessionCore.h"
#include "Vehicles/AshfallCargoProgress.h"

using namespace AshfallVehicleRules;

namespace
{
	const TCHAR* GradeName(EAshfallCraftQuality Q)
	{
		switch (Q)
		{
		case EAshfallCraftQuality::Rough: return TEXT("Rough");
		case EAshfallCraftQuality::Fine: return TEXT("Fine");
		default: return TEXT("Standard");
		}
	}
	const FString PipStableFlag = TEXT("robot:pip:stable");
}

bool FAshfallVehicleModel::HasFlag(const FString& Flag) const { return Session && Session->HasFlag(Flag); }

bool FAshfallVehicleModel::HasUpgrade(EAshfallMuleUpgrade Kind) const
{
	switch (Kind)
	{
	case EAshfallMuleUpgrade::Handling: return HandlingUpgraded();
	case EAshfallMuleUpgrade::Range: return RangeUpgraded();
	case EAshfallMuleUpgrade::Speed: return SpeedUpgraded();
	}
	return false;
}

bool FAshfallVehicleModel::HasBetterWinding() const
{
	FAshfallCraftingModel* Craft = Session ? Session->Crafting() : nullptr;
	return Craft && Craft->FinishedAtBench(CoilRecipe) && Session->Shop().Quantity(CoilItem) > 0
		&& WindingBonus(Craft->BestCarried(CoilItem)) > PullBonusPercent();
}

FString FAshfallVehicleModel::FuelReadout() const
{
	const int32 Cells = Session ? Session->Shop().Quantity(TEXT("nano_cell")) : 0;
	return FString::Printf(TEXT("Mule fuel · %.0f/%.0f m estimated range · %d nano cells"), Fuel, FuelCapacity(), Cells);
}

FString FAshfallVehicleModel::DrivingPrompt(const FAshfallVehicleWorld& W) const
{
	const FString Controls = !Parked(W) ? TEXT("W/S · Drive   A/D · Steer   Space · Brake   Stop to step out")
		: TEXT("W/S · Drive   A/D · Steer   Space · Brake   E · Step out");
	if (!IsPrimary()) return Controls;
	return FuelReadout() + TEXT("\n") + Controls + (Parked(W) ? TEXT("   H · Recharge") : TEXT(""));
}

FString FAshfallVehicleModel::EntryPrompt(bool bSessionStarted) const
{
	FString P = ConditionValue < 25 ? FString::Printf(TEXT("E · Drive %s · worn power train"), *DisplayName) : FString::Printf(TEXT("E · Drive %s"), *DisplayName);
	if (IsPrimary() && bSessionStarted) P += FString::Printf(TEXT(" · %.0f m fuel · H to recharge"), Fuel);
	return P;
}

bool FAshfallVehicleModel::CanService(const FAshfallVehicleWorld& W, FString& OutWhy) const
{
	if (W.bOccupied || !Parked(W)) { OutWhy = FString::Printf(TEXT("Park the %s and step out first."), *ShortName()); return false; }
	if (!Session || !Session->IsReady() || !W.bPlaying) { OutWhy = FString::Printf(TEXT("%s service is unavailable right now."), *ShortName()); return false; }
	if (W.bCargoBlocks) { OutWhy = FString::Printf(TEXT("Place the crate before servicing the %s."), *ShortName()); return false; }
	OutWhy.Reset();
	return true;
}

bool FAshfallVehicleModel::TryRepair(const FAshfallVehicleWorld& W, FString& OutMessage)
{
	if (!CanService(W, OutMessage)) return false;
	if (ConditionValue >= 99.9f) { OutMessage = FString::Printf(TEXT("The %s needs no repairs."), *ShortName()); return false; }
	if (!Session->Shop().TryApply(TArray<FAshfallShopModel::FChange>{ FAshfallShopModel::FChange(FName(TEXT("scrap_coil")), -3) }, 0, OutMessage)) return false;
	ConditionValue = 100;
	OutMessage = FString::Printf(TEXT("%s repaired. Three scrap coils used."), *ShortName());
	Changed.Broadcast();
	return true;
}

bool FAshfallVehicleModel::TryUpgradeMotor(const FAshfallVehicleWorld& W, FString& OutMessage)
{
	if (!CanService(W, OutMessage)) return false;
	if (IsPrimary()) return FitWinding(OutMessage);
	if (bMotorUpgraded) { OutMessage = TEXT("The torque motor is already installed."); return false; }
	if (!Session->Shop().TryApply(TArray<FAshfallShopModel::FChange>{ FAshfallShopModel::FChange(FName(TEXT("scrap_coil")), -5) }, -20, OutMessage)) return false;
	bMotorUpgraded = true;
	OutMessage = TEXT("Torque motor installed. Pulling torque increased by 15%.");
	Changed.Broadcast();
	return true;
}

bool FAshfallVehicleModel::FitWinding(FString& OutMessage)
{
	FAshfallShopModel& Shop = Session->Shop();
	if (!HasFittedWinding() && Shop.Quantity(StatorItem) < 1) { OutMessage = SalvageObjective(); return false; }
	FAshfallCraftingModel* Craft = Session->Crafting();
	if (!Craft || !Craft->FinishedAtBench(CoilRecipe) || Shop.Quantity(CoilItem) == 0)
	{
		if (!bMotorUpgraded) OutMessage = TEXT("Wind a copper coil at Brann’s bench in Salvage and bring it here.");
		else
		{
			OutMessage = FString::Printf(TEXT("The installed winding gives +%d%% pulling torque."), PullBonusPercent());
			if (PullBonusPercent() < WindingBonus(EAshfallCraftQuality::Fine)) OutMessage += TEXT(" Bring a better winding from Brann’s bench for a free refit.");
		}
		return false;
	}
	const EAshfallCraftQuality Quality = Craft->BestCarried(CoilItem);
	const int32 Bonus = WindingBonus(Quality);
	if (Bonus <= PullBonusPercent())
	{
		OutMessage = FString::Printf(TEXT("The installed winding gives +%d%% pull. Your best spare would give +%d%%."), PullBonusPercent(), Bonus);
		return false;
	}
	const int32 Cost = bMotorUpgraded ? 0 : FittingFee;
	FString Reason;
	if (!Craft->TrySpendGradedPart(CoilItem, HasFittedWinding() ? NAME_None : FName(StatorItem), Cost, Reason))
	{
		OutMessage = Reason == TEXT("insufficient_credits") ? FString::Printf(TEXT("Fitting costs %d credits. Your coil is still in your pack."), Cost)
			: TEXT("The fitting could not be completed. ") + Reason;
		return false;
	}
	WindingBonusPercent = Bonus;
	bMotorUpgraded = true;
	OutMessage = FString::Printf(TEXT("%s winding fitted. The Mule now has +%d%% pulling torque. Try a standing start in the yard."), GradeName(Quality), Bonus);
	Changed.Broadcast();
	return true;
}

bool FAshfallVehicleModel::TryRecharge(const FAshfallVehicleWorld& W, FString& OutMessage)
{
	if (!IsPrimary() || !Session || !Session->IsReady()) { OutMessage = TEXT("No Mule charge port is available."); return false; }
	if (!W.bPlaying || !Parked(W) || W.bCargoBlocks) { OutMessage = TEXT("Stop the Mule and finish handling cargo before recharging."); return false; }
	if (!W.bOccupied && W.PlayerDistance > EntryRange + 1) { OutMessage = TEXT("Stand beside the Mule to recharge it."); return false; }
	if (Fuel >= FuelCapacity() - .1f) { OutMessage = TEXT("The Mule is fully charged."); return false; }
	FString Why;
	if (!Session->Shop().Remove(TEXT("nano_cell"), 1, Why))
	{
		OutMessage = TEXT("Carry a Nano Recharge Cell from Tamsin at Field Supply. Recovery to dispatch is free.");
		return false;
	}
	const float Added = FMath::Min(CellRangeMetres, FuelCapacity() - Fuel);
	Fuel += Added;
	bLowFuelAnnounced = false;
	OutMessage = FString::Printf(TEXT("Nano cell fitted · +%.0f m. Estimated range %.0f m."), Added, Fuel);
	Changed.Broadcast();
	return true;
}

bool FAshfallVehicleModel::TryFitExpeditionUpgrade(const FAshfallVehicleWorld& W, const FAshfallMuleUpgradeOrder& Order, float PostDistance, FString& OutMessage)
{
	if (!CanService(W, OutMessage)) return false;
	if (!IsPrimary()) { OutMessage = TEXT("This work order is for the Yard Mule."); return false; }
	if (!HasFlag(FAshfallCargoProgress::PaidFlag)) { OutMessage = TEXT("Finish A Load for Freight before fitting expedition parts."); return false; }
	if (HasUpgrade(Order.Kind)) { OutMessage = Order.Title + TEXT(" is already fitted."); return false; }
	if (PostDistance > 25) { OutMessage = TEXT("Bring the Mule back to the Karaveen workshop yard before fitting its expedition parts."); return false; }
	if ((Order.Kind == EAshfallMuleUpgrade::Range && !HandlingUpgraded()) || (Order.Kind == EAshfallMuleUpgrade::Speed && !RangeUpgraded()))
	{
		OutMessage = TEXT("Fit the earlier workshop upgrade first.");
		return false;
	}
	FAshfallCraftingModel* Craft = Session->Crafting();
	if (!Craft || !Craft->FinishedAtBench(Order.Recipe)) { OutMessage = TEXT("Build and test the part at Brann's bench before fitting it."); return false; }
	FString Why;
	if (!Craft->TrySpendGradedPart(Order.Part, Order.Donor, Order.FittingCredits, Why))
	{
		OutMessage = Why == TEXT("insufficient_credits") ? FString::Printf(TEXT("Fitting costs %d credits. Your parts stay in your pack."), Order.FittingCredits)
			: TEXT("Bring the built part and the donor component listed in the work order.");
		return false;
	}
	switch (Order.Kind)
	{
	case EAshfallMuleUpgrade::Handling: bHandling = true; break;
	case EAshfallMuleUpgrade::Range: bRange = true; break;
	case EAshfallMuleUpgrade::Speed: bSpeed = true; break;
	}
	OutMessage = Order.Reward;
	Changed.Broadcast();
	return true;
}

void FAshfallVehicleModel::ApplyImpact(float Speed, float Now)
{
	if (!FMath::IsFinite(Speed) || Speed <= 3 || ConditionValue <= 0 || Now - LastCollision < .75f) return;
	LastCollision = Now;
	ConditionValue = FMath::Max(0.f, ConditionValue - FMath::Min(8.f, (Speed - 3) * 2));
	Changed.Broadcast();
}

FAshfallDriveOutput FAshfallVehicleModel::Drive(const FVector2D& Move, bool bBraking, float SignedSpeed, float Speed, float FixedDt, int32 WheelCount)
{
	const float Handling = HandlingUpgraded() ? 1.35f : 1.f;
	// C# Mathf.MoveTowards(steer, move.x, steerRate x handling / maxSteerAngle x fixedDeltaTime).
	const float MaxDelta = SteerRate * Handling / FMath::Max(1.f, MaxSteerAngle) * FixedDt;
	const float Target = float(Move.X);
	Steer = FMath::Abs(Target - Steer) <= MaxDelta ? Target : Steer + FMath::Sign(Target - Steer) * MaxDelta;
	FAshfallDriveOutput Out;
	float T = bBraking ? 0.f : float(Move.Y);
	if (IsPrimary() && Fuel <= 0) T = 0;
	if ((T > 0 && SignedSpeed >= ForwardSpeedLimit()) || (T < 0 && SignedSpeed <= -MaxReverseSpeed)) T = 0;
	Throttle = T;
	Out.Throttle = T;
	Out.Steer = Steer;
	const float Torque = T * MotorTorque * (1.f + .01f * PullBonusPercent()) * (.55f + .45f * ConditionValue / 100.f);
	Out.TorquePerWheel = Torque / FMath::Max(1, WheelCount);
	Out.BrakeTorque = bBraking ? BrakeTorque : FMath::Abs(T) < .02f ? 80.f : 0.f;
	const float Centre = FMath::DegreesToRadians(Steer * MaxSteerAngle * (HandlingUpgraded() ? 1.2f : 1.f)
		* FMath::Lerp(1.f, HandlingUpgraded() ? .7f : 1.f, FMath::Clamp(Speed / ForwardSpeedLimit(), 0.f, 1.f)));
	Out.SteerLeft = SteeringDegrees(Centre, -1, HalfTrack, AxleReference);
	Out.SteerRight = SteeringDegrees(Centre, 1, HalfTrack, AxleReference);
	Out.SpeedCap = SignedSpeed < -.1f ? MaxReverseSpeed : ForwardSpeedLimit();
	return Out;
}

bool FAshfallVehicleModel::ConsumeJourney(float Distance, float FixedDt, bool bPlayInput, bool bOccupied, bool bParked, float LoadedMassKg)
{
	if (!IsPrimary() || !bOccupied || !bPlayInput || Distance <= 0 || Distance > ForwardSpeedLimit() * FixedDt * 2 + .2f) return false;
	if (bParked && FMath::Abs(Throttle) < .02f) return false;
	Fuel = SpendEnergy(Fuel, Distance, 1 + LoadedMassKg / FMath::Max(1.f, BaseMass) * .4f);
	const int32 Band = FMath::FloorToInt(Fuel / 10);
	if (Band == LastFuelBand) return false;
	LastFuelBand = Band;
	Changed.Broadcast();
	return true;
}

bool FAshfallVehicleModel::TakeLowChargeNotice(bool bOccupied, bool bPlayInput)
{
	if (!IsPrimary() || !bOccupied || !bPlayInput || Fuel >= 25 || bLowFuelAnnounced) return false;
	bLowFuelAnnounced = true;
	return true;
}

FAshfallVehicleState FAshfallVehicleModel::Capture(const FVector& Position, float Yaw) const
{
	FAshfallVehicleState S;
	S.Position = Position;
	S.Yaw = Yaw;
	S.Condition = ConditionValue;
	S.bMotorUpgraded = bMotorUpgraded;
	S.WindingBonusPercent = WindingBonusPercent;
	S.EnergyVersion = 1;
	S.FuelMetres = Fuel;
	S.bHandlingUpgraded = bHandling;
	S.bRangeUpgraded = bRange;
	S.bSpeedUpgraded = bSpeed;
	return S;
}

void FAshfallVehicleModel::Restore(const FAshfallVehicleState* S)
{
	ConditionValue = S && FMath::IsFinite(S->Condition) ? FMath::Clamp(S->Condition, 0.f, 100.f) : 100.f;
	bMotorUpgraded = S && S->bMotorUpgraded;
	const int32 Saved = S ? S->WindingBonusPercent : 0;
	WindingBonusPercent = bMotorUpgraded && IsPrimary() && (Saved == 10 || Saved == 15 || Saved == 20) ? Saved : 0;
	bHandling = IsPrimary() && S && S->bHandlingUpgraded;
	bRange = IsPrimary() && S && S->bRangeUpgraded;
	bSpeed = IsPrimary() && S && S->bSpeedUpgraded;
	Fuel = RestoreEnergy(S ? S->FuelMetres : 0.f, FuelCapacity(), S && S->EnergyVersion > 0);
	bLowFuelAnnounced = false;
	LastFuelBand = -1;
}

bool FAshfallVehicleModel::ValidPoseForThisVehicle(const FAshfallVehicleState* S) const
{
	if (!S || S->Version != 1 || !Finite(S->Position) || !FMath::IsFinite(S->Yaw)) return false;
	if (!IsPrimary()) return BoundsContain(SavedEnvelopeCentre, SavedEnvelopeSize, S->Position);
	if (ValidSavedPose(S)) return true;
	const bool bJourney = BoundsContain(JourneyEnvelopeCentre, JourneyEnvelopeSize, S->Position)
		&& (HasFlag(FAshfallCargoProgress::AcceptedFlag) || HasFlag(FAshfallCargoProgress::PaidFlag));
	const bool bRescue = !RescueRoadSize.IsNearlyZero() && HasFlag(PipStableFlag) && BoundsContain(RescueRoadCentre, RescueRoadSize, S->Position);
	return bJourney || bRescue;
}
