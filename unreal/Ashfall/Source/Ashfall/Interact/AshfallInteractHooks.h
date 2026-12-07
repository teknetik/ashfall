// The places other areas call into the world interactions without depending on their types. Set by
// UAshfallInteractSubsystem while a game world runs; unset = no interactions in this world.
#pragma once

#include "CoreMinimal.h"

struct ASHFALL_API FAshfallInteractHooks
{
	/** Dialogue action "fabricator" when no hands-on bench job is due: closes the conversation and opens the colonist's
	 * workbench in the fabricator window (Unity GameSession.Choose). True when it opened. */
	static TFunction<bool(const UObject* /*WorldContext*/, FName /*NpcId*/)> OpenFabricatorForNpc;
	/** PackDrop.steadyScale while the pack is down (1 otherwise): combat may multiply its shot cone by it
	 * (Unity PlayerCombat.SteadyScale). */
	static float PackSteadyScale(const UObject* WorldContext);
	/** PackDrop.speedBonus while the pack is down (1 otherwise): combat movement speed calculation multiplies by it. */
	static float PackSpeedScale(const UObject* WorldContext);
	/** The pack is on the ground (Unity PackDrop.Down). */
	static bool PackDown(const UObject* WorldContext);
	/** Unity-space ground position of the dropped pack (true while set down). */
	static bool PackLocationUnity(const UObject* WorldContext, FVector& OutUnity);
};
