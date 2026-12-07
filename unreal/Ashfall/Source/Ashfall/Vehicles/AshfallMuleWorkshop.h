// The Mule workshop and the far-signal journey without the scene: Unity YardMuleService (winding work order: prompts,
// verbs and the "A Stronger Pull" mission) and the vehicle/Pip parts of BermsJourney (three expedition work orders in
// order, the Second Shift dispatch to Pip, readiness and the journey missions). Field Supply's equipment orders in
// BermsJourney are not vehicles or Pip and are not ported here. Plain C++.
#pragma once

#include "CoreMinimal.h"
#include "Game/AshfallQuestJournal.h"
#include "Vehicles/AshfallVehicleModel.h"

class FAshfallSessionCore;

class ASHFALL_API FAshfallMuleWorkshop
{
public:
	FAshfallMuleWorkshop(FAshfallSessionCore& InSession, FAshfallVehicleModel& InMule) : Session(InSession), Mule(InMule) {}

	// ---- C# YardMuleService
	bool HasOrder() const;
	FString MotorPrompt() const;
	FString RepairPrompt() const;
	/** Motor post E: takes the work order first, then fits. World: the Mule's facts. */
	void UseMotorPost(const FAshfallVehicleWorld& World);
	void UseRepairPost(const FAshfallVehicleWorld& World);
	/** C# BuildWindingMission (TargetKey "depot", "fabricator" or "mule:motor_post"). Unset = not offered. */
	TOptional<FAshfallMission> BuildWindingMission() const;

	// ---- C# BermsJourney (vehicle and Pip parts)
	static constexpr int32 ExpeditionCells = 10;
	TArray<FAshfallMuleUpgradeOrder> Upgrades;
	/** WardenRescue.Complete (combat area's flags: journey:warden_rescue:rifle and the wave-2 rule). */
	TFunction<bool()> RescueComplete;
	bool FreightPaid() const;
	bool CanDispatchPip() const;
	bool PipAvailable() const;
	bool LegacyRescue() const;
	/** Per frame: an old save that already heard Pip keeps the nearby rescue (C# Update). */
	void Tick();
	/** Post E for upgrade order Index. PostDistance: Mule to that post (metres). */
	void UseUpgrade(int32 Index, const FAshfallVehicleWorld& World, float PostDistance);
	FString UpgradePrompt(int32 Index) const;
	/** Second Shift board E. */
	void DispatchPip();
	FString DeparturePrompt() const;
	FString ReadinessObjective() const;
	/** Upgrade work orders, "Beyond the Yard" and "The Far Signal" (C# AddMissions minus equipment). */
	void AddMissions(TArray<FAshfallMission>& Missions, bool bAtTrail) const;
	/** Four-stage Engineering & Logistics mission chain for the personal Bay 1 Mule. */
	void AddGarageMissions(TArray<FAshfallMission>& Missions, const FAshfallVehicleModel* PersonalMule) const;

private:
	void Tell(const FString& Text, const FString& Speaker);
	FAshfallSessionCore& Session;
	FAshfallVehicleModel& Mule;
};
