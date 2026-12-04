// QA entry points of the atmosphere area (audio mix, footsteps, weather, effects) for the --athen-qa mailbox.
//
// The QA bridge (Qa/AshfallQaBridge.cpp, people area) should call, next to the people subsystem's hooks:
//     if (FAshfallAtmosphereQa::HandleQaCommand(World, Action, Command, Folder, OutError)) { return OutError.IsEmpty(); }
//     FAshfallAtmosphereQa::AppendQaSnapshot(World, Root);
// Until it does, a side mailbox in the same QA folder serves the same commands (Tick, development builds only):
// write atmosphere-command.json {"id", "action", ...}; the game answers atmosphere-ack.json {"id", "success", "error"}
// and writes atmosphere.json (the snapshot keys below) every 0.2 s. Tools/qa/check_atmosphere.py uses either.
//
// Commands (Unity names where Unity had them): dev.weather.set {state, instant}, dev.weather.reset {instant},
// dev.weather.state, dev.audio.next, dev.audio.volumes {master, music, ambience, effects, muted}, dev.audio.state,
// dev.effects.enable {on}, dev.effects.state, dev.atmosphere.reducedMotion {on}.
// Snapshot keys: audio, footsteps (Unity NativeQa names), weather (Unity WeatherDirector.QaSnapshot), effects.
#pragma once

#include "CoreMinimal.h"

class FJsonObject;
class UWorld;

struct ASHFALL_API FAshfallAtmosphereQa
{
	static bool HandleQaCommand(UWorld* World, const FString& Action, const TSharedPtr<FJsonObject>& Command, const FString& Folder, FString& OutError);
	static void AppendQaSnapshot(UWorld* World, const TSharedRef<FJsonObject>& Root);
	/** Side mailbox (see above); called every frame by UAshfallAudioSubsystem. */
	static void TickSideMailbox(UWorld* World, float DeltaTime);
};
