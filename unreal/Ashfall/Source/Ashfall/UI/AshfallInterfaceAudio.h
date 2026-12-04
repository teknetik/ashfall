// Interface cues (Unity CityAudio's interface source: CitySoundCue + Resources/Audio/Interface, imported by the `ui`
// importer step to /Game/Ashfall/UI/Audio). 2D, UI sounds (they play while the game is paused, which Unity's never
// did: its README asked for ignoreListenerPause), volume = master x effects (Settings > Sound). Four-way round robin,
// with no immediate repeat, for the cues that have _b/_c/_d takes. Played by the screens on the events listed in
// port/NOTES-interface.md (cue table).
#pragma once

#include "CoreMinimal.h"

class UObject;

enum class EAshfallCue : uint8
{
	SystemOpen, SystemClose, SystemMove, SystemSelect, SystemToggle, SystemSlider,
	LatticeNotice, LatticeWarning, LatticeCritical, LatticeSync, LatticeObjective, LatticeWaypoint, LatticeLevelUp,
	LatticeScanStart, LatticeScanLock, LatticeScanLost, LatticeCombatIn, LatticeCombatOut,
	AnchorRaise, AnchorProjectOn, AnchorProjectOff, AnchorLower, AnchorApp, AnchorHover, AnchorSelect, AnchorBack, AnchorError,
	AnchorEquip, AnchorUnequip, AnchorDrop, AnchorDragStart, AnchorDragEnd, AnchorInspect, AnchorRotateTick, AnchorInstall,
	// Legacy Inspector clips Unity still plays at stations and in conversation.
	Trade, Unavailable, Confirmation, LatticeOpen,
	Count
};

namespace AshfallInterfaceAudio
{
	ASHFALL_API void Play(const UObject* WorldContext, EAshfallCue Cue);
	ASHFALL_API const TCHAR* CueName(EAshfallCue Cue);
	/** The last cues played (newest last, at most 32), for the QA snapshot. */
	ASHFALL_API const TArray<FString>& Recent();
	/** Number of cues whose sound asset loaded (of Count). */
	ASHFALL_API int32 LoadedCount();
}
