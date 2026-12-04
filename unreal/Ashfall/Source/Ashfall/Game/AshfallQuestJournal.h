// The mission journal and the freight field notes. Translation of Unity Scripts/Journal/QuestJournal.cs (Mission,
// MissionStep, MissionStatus, JournalState, QuestJournal) and Journal/FreightFieldNotes.cs. JournalPanel.cs (UI) and
// FreightSketch.cs (a UI Toolkit drawing) are not ported here. Plain C++.
//
// The journal is rebuilt from the live story state the session gathers into FAshfallJournalInputs. Targets are not world
// transforms but keys the session resolves: "hill", "lattice", "home_locker", "npc:ID", an order guidance key, or
// "firing_line" (then TargetAt holds the Unity position). Missions of other systems (cargo, Pip, the Mule winding, the
// journey, the freight investigation) are appended through AddMissions.
#pragma once

#include "CoreMinimal.h"
#include "Dom/JsonObject.h"
#include "Game/AshfallLootBook.h"

class FAshfallFieldOrders;

enum class EAshfallMissionStatus : uint8
{
	Active,
	Complete
};

/** C# BermsStep (the primer), same order and names. */
enum class EAshfallPrimerStep : uint8
{
	Approach,
	TakePistol,
	Draw,
	Targets,
	FirstContact,
	Depot,
	Complete
};

struct ASHFALL_API FAshfallMissionStep
{
	FString Text;
	bool bDone = false;
	bool bCurrent = false;
};

/** One journal entry (C# Mission). */
struct ASHFALL_API FAshfallMission
{
	FString Id, Title, Giver, Area, Summary, Objective, Reward, TargetLabel;
	EAshfallMissionStatus Status = EAshfallMissionStatus::Active;
	TArray<FAshfallMissionStep> Steps;
	/** Where the tracked marker points (see the file comment); empty = nowhere. */
	FString TargetKey;
	FVector TargetAt = FVector::ZeroVector;
	/** The marker follows an encounter's live leader (C# droid): the encounter key. */
	FString DroidEncounter;

	int32 StepsDone() const;
	bool IsActive() const { return Status == EAshfallMissionStatus::Active; }
	FAshfallMissionStep& Step(const FString& Text, bool bDone);
	/** Marks the first unfinished step as current. */
	void MarkCurrent();
};

/** C# JournalState (WardSaveData.journal). */
struct ASHFALL_API FAshfallJournalState
{
	FString Tracked;
	bool bChosen = false;

	TSharedRef<FJsonObject> ToJson() const;
	static FAshfallJournalState FromJson(const TSharedPtr<FJsonObject>& Object);
};

/** The live state the journal reads, filled by the session before each Rebuild. */
struct ASHFALL_API FAshfallJournalInputs
{
	// City visit (GameSession)
	bool bCityComplete = false;
	FString CityObjective;
	bool bVisitedHill = false;
	int32 SpokenCount = 0;
	bool bBoughtFlask = false;
	bool bSoldScrap = false;
	bool bLinked = false;
	/** The nearest colonist not yet spoken to (counts for the city visit), or empty. */
	FString NextColonistId;
	// Primer (BermsTutorial); unset when there is no primer
	bool bHasPrimer = false;
	EAshfallPrimerStep PrimerStep = EAshfallPrimerStep::Approach;
	FString PrimerObjective;
	FString PrimerSpeaker = TEXT("Warden Ossa");
	FString PrimerGuidanceKey;
	FString PrimerGuidanceLabel;
	int32 PrimerRewardCredits = 0;
	int32 PrimerRewardScrap = 0;
	int32 TargetsDown = 0;
	int32 TargetCount = 0;
	// Home
	bool bHasHome = true;
	int32 LeasePrice = 40;
	/** BermsJourney.CanDispatchPip (auto-tracks the preparation mission). */
	bool bCanDispatchPip = false;
	TFunction<bool(const FString&)> HasFlag;
	/** Display name of a colonist present in the scene; empty = not present. */
	TFunction<FString(const FString& NpcId)> NpcName;
	/** Label for a guidance key (scene target label; "npc:ID" defaults to the upper-case name). */
	TFunction<FString(const FString& Key)> GuidanceLabel;
	/** The field orders (may be null). */
	const FAshfallFieldOrders* Orders = nullptr;
	/** Missions of other systems, appended after the home (cargo, Pip, winding, journey, freight). */
	TFunction<void(TArray<FAshfallMission>&)> AddMissions;
};

class ASHFALL_API FAshfallQuestJournal
{
public:
	static constexpr const TCHAR* ArrivalId = TEXT("arrival");
	static constexpr const TCHAR* PrimerId = TEXT("primer");
	static constexpr const TCHAR* HomeId = TEXT("home");
	static constexpr const TCHAR* OrderPrefix = TEXT("order:");
	static constexpr const TCHAR* ErrandPrefix = TEXT("errand:");
	/** WardHome flags. */
	static constexpr const TCHAR* AskedFlag = TEXT("home_asked");
	static constexpr const TCHAR* LeasedFlag = TEXT("home_leased");
	static constexpr const TCHAR* StoredFlag = TEXT("home_stored");

	/** Rebuilds every mission and the tracking from the inputs (C# Rebuild with dirty set). */
	void Rebuild(const FAshfallJournalInputs& Inputs);
	const TArray<FAshfallMission>& Missions() const { return MissionList; }
	const FAshfallMission* Find(const FString& Id) const;
	const FString& TrackedId() const { return TrackedValue; }
	bool TrackedChosen() const { return bChosen; }
	const FAshfallMission* Tracked() const { return Find(TrackedValue); }
	/** Journal → Track: only an active mission (of the last rebuild) can be tracked. */
	bool Track(const FString& Id);

	/** Raised when what is shown changed (drained by the session after a rebuild, as C# Update). */
	TMulticastDelegate<void()> Changed;
	/** Notices to show ("New in your journal…", "Tracking …"), title "Journal"; the session drains them. */
	TArray<FString> TakeNotices();
	/** True once after a rebuild that changed something shown. */
	bool ConsumeChanged();

	FAshfallJournalState Capture() const;
	/** The tracked mission; every mission already active counts as announced. */
	void Restore(const FAshfallJournalState* State);

private:
	void Arrival(const FAshfallJournalInputs& In);
	void Primer(const FAshfallJournalInputs& In);
	void Orders(const FAshfallJournalInputs& In);
	void Errands(const FAshfallJournalInputs& In);
	void Home(const FAshfallJournalInputs& In);
	const FAshfallMission* AutoTrack(const FAshfallJournalInputs& In) const;

	TArray<FAshfallMission> MissionList;
	TSet<FString> Announced;
	bool bSilent = true;
	FString TrackedValue;
	bool bChosen = false;
	FString Signature;
	TArray<FString> PendingNotices;
	bool bChangedPending = false;
};

/** C# FreightFieldNotes: the freight investigation's journal notes and the Continue line. */
struct ASHFALL_API FAshfallFreightFieldNotes
{
	/** Each unlocked entry as "source\nfinding", joined by blank lines. */
	static FString Entries(const TSet<FString>& Flags);
	static FString StampAnswer(const TSet<FString>& Flags);
	static bool IsDiscovery(const FString& Flag);
	/** The Continue summary from a save's city flags, last discovery, pack items and locker. */
	static FString Resume(const TSet<FString>& Flags, const FString& LastDiscovery, const TArray<FAshfallItemStack>& Items,
		const TArray<FAshfallItemStack>& Stash, const FString& Fallback);
	/** C# FreightInvestigation.ContinueLead (needed by Resume; the investigation itself is not ported here). */
	static FString ContinueLead(const TSet<FString>& Flags);
};
