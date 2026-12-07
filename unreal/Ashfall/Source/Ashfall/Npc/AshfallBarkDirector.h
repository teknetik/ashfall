// Ambient barks (Unity Npc/BarkLogic.cs, BarkDirector.cs, NpcBarker.cs, BarkSet.cs; NPC life pass of 19 Nov 2026):
// short voiced lines outside dialogue, one speaker at a time, only during play.
//   Greeting     the player walks up to a colonist (edge-triggered with hysteresis, per-speaker cooldown)
//   Acknowledge  replaces the greeting once per save after a milestone (the line's condition)
//   OrderDone    a completed field order is news (field orders are not ported: never fires yet)
//   Idle         now and then while the player lingers close and in sight (lines may be tied to the hour)
//   Weapon       a weapon drawn inside the walls (weapons are not ported: never fires yet)
//   Passing      ambient walkers, when the player comes close
// Bark sets are port/data/barks_<set>.json (Content/Ashfall/Data/Json). Every line raises a caption event for the UI.
#pragma once

#include "CoreMinimal.h"
#include "Subsystems/WorldSubsystem.h"
#include "AshfallBarkDirector.generated.h"

class AAshfallPerson;
class FJsonObject;

enum class EAshfallBarkTrigger : uint8 { Greeting, Idle, Weapon, Acknowledge, OrderDone, Passing, Bump };

struct FAshfallBarkLine
{
	FString Id;
	EAshfallBarkTrigger Trigger = EAshfallBarkTrigger::Greeting;
	FString Text;
	FSoftObjectPath Voice;
	FString Requires;
	FVector2D Hours = FVector2D(0, 24);
	bool bOnce = false;
	float Weight = 1.f;
};

struct FAshfallBarkSet
{
	FString SpeakerId;
	FString DisplayName;
	TArray<FAshfallBarkLine> Lines;
	bool Has(EAshfallBarkTrigger Trigger) const;
	static bool Load(const FString& Path, FAshfallBarkSet& Out, FString& OutError);
};

/** Pure rules (Unity BarkRules), testable without a world. */
struct ASHFALL_API FAshfallBarkRules
{
	static bool InHours(const FVector2D& Hours, float Hour);
	static bool TimeSpecific(const FVector2D& Hours);
	static const FAshfallBarkLine* Pick(const TArray<FAshfallBarkLine>& Lines, EAshfallBarkTrigger Trigger, float Hour,
		TFunctionRef<bool(const FString&)> Holds, TFunctionRef<bool(const FAshfallBarkLine&)> SpentOnce, const TArray<FString>& Recent, double Roll);
	static float CaptionSeconds(const FString& Text, float ClipSeconds, float MinSeconds = 2.2f, float MaxSeconds = 8.f, float SecondsPerWord = .3f);
	static FString OnceFlag(const FString& SpeakerId, const FString& LineId) { return TEXT("bark.") + SpeakerId + TEXT(".") + LineId; }
	static const TCHAR* TriggerName(EAshfallBarkTrigger Trigger);
};

/** A bark caption to show (Speaker, Text) or hide (empty Text). Side: -1 speaker off screen left, +1 right, 0 on screen. */
DECLARE_MULTICAST_DELEGATE_ThreeParams(FAshfallBarkCaptionEvent, const FString& /*Speaker*/, const FString& /*Text*/, int32 /*Side*/);

UCLASS()
class ASHFALL_API UAshfallBarkDirector : public UTickableWorldSubsystem
{
	GENERATED_BODY()

public:
	static UAshfallBarkDirector* Get(const UObject* WorldContext);

	// Unity BarkDirector defaults (seconds)
	float GlobalGap = 7.f, GreetingCooldown = 150.f, PassingCooldown = 90.f, WeaponCooldown = 25.f;
	FVector2D IdleInterval = FVector2D(70, 150);
	float AfterWindowGrace = 3.f, AfterTalkHold = 60.f, ScanInterval = .2f;
	float CaptionMinSeconds = 2.2f, CaptionMaxSeconds = 8.f;
	bool bCaptionsEnabled = true;

	/** Raised when a caption should appear (Text set) or go (Text empty). The HUD binds this (UI area). */
	FAshfallBarkCaptionEvent OnCaption;

	// QA
	FString LastSpeaker, LastSpeakerId, LastLineId, LastText, LastTrigger;
	bool bLastVoiced = false;
	float LastTime = -1.f;
	int32 Count = 0;
	FString CaptionText, CaptionSpeaker;
	bool bCaptionShown = false;
	/** Fires an immediate casual non-aggressive "Hey!" bump reaction bark (works for all NPCs, even without a bark set). */
	bool TriggerBumpBark(AAshfallPerson* Person);
	/** Stops any active bark voice and caption (e.g. when a radio voice line begins). */
	void CancelActiveBark() { Cancel(); }
	void QaReset();
	void AppendQaSnapshot(const TSharedRef<FJsonObject>& Snapshot) const;

	virtual void Tick(float DeltaTime) override;
	virtual TStatId GetStatId() const override;
	virtual void OnWorldBeginPlay(UWorld& InWorld) override;

protected:
	virtual bool DoesSupportWorldType(const EWorldType::Type WorldType) const override;

private:
	struct FSpeaker
	{
		TWeakObjectPtr<AAshfallPerson> Person;
		const FAshfallBarkSet* Set = nullptr;
		bool bInside = false;      // ApproachGate
		float NextIdle = -1.f;
		bool Enter(float Distance, float Radius, float Margin);
	};
	void Gather();
	void Scan(float Now);
	void Approach(FSpeaker& S, float Now, const FVector& Player);
	bool TrySpeak(FSpeaker& S, EAshfallBarkTrigger Trigger, float Now, bool bCheckSight, const FVector& Player);
	void Speak(FSpeaker& S, const FAshfallBarkLine& Line, EAshfallBarkTrigger Trigger, float Now);
	void TickActive(bool bPlay, bool bPaused);
	void Finish();
	void Cancel();
	bool Available(const FSpeaker& S) const;
	bool InSight(const FSpeaker& S, const FVector& Player) const;
	int32 SpeakerSide(const FSpeaker& S) const;
	bool Ready(const FString& Speaker, EAshfallBarkTrigger Trigger, float Now) const;
	void Hold(const FString& Speaker, EAshfallBarkTrigger Trigger, float Until);
	FString SpeakerIdOf(const FSpeaker& S) const;

	/** Heap-held so speakers' pointers survive the map growing. */
	TMap<FName, TSharedPtr<FAshfallBarkSet>> Sets;
	TArray<FSpeaker> Speakers;
	bool bGathered = false;
	int32 Active = INDEX_NONE;
	const FAshfallBarkLine* ActiveLine = nullptr;
	float CaptionLeft = 0.f;
	bool bActiveVoiced = false;
	float NextScan = 0.f;
	float GlobalReadyAt = 0.f;
	float BumpGlobalReadyAt = 0.f;
	TWeakObjectPtr<AAshfallPerson> ActiveBumpPerson;
	FAshfallBarkLine BumpLineScratch;
	TMap<FString, float> ReadyAt;
	TMap<FString, TArray<FString>> Recent;
	bool bWasModal = true;
	TWeakObjectPtr<AActor> LastConversationNpc;
	FRandomStream Rng;
};
