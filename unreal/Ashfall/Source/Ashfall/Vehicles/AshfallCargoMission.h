// "A Load for Freight" without the scene: Unity KaraveenCargoMission (verbs, objective, prompts, journal mission,
// durable crate seats), CargoPlayerAnimation (the handling timeline: contact/release commit once, modal pause, contact
// gate and timeout, motor block/facing restore) and KaraveenMissionVoice (dispatch lines that play only under their own
// visible caption). The actors give positions; this decides. Plain C++.
#pragma once

#include "CoreMinimal.h"
#include "Game/AshfallQuestJournal.h"
#include "Vehicles/AshfallCargoProgress.h"

class FAshfallSessionCore;
class FAshfallRadioQueue;

/** Where a crate durably sits (C# SyncVisuals' seat choice) or that it is in the player's hands. */
enum class EAshfallCrateSeat : uint8 { Source, Cargo, Receiver, Hands };

/** C# CargoPlayerAnimation.MotionPhase. */
enum class EAshfallCargoPhase : uint8 { None, Reaching, Contact, Lifting, Placing, Releasing, Recovering, Carrying, Approaching };

/** The player motor fields cargo handling borrows (C# PlayerMotor.Blocked / TalkYaw / TalkYawSnap). */
struct ASHFALL_API FAshfallCargoMotor
{
	bool bBlocked = false;
	TOptional<float> TalkYaw;
	bool bTalkYawSnap = false;
	bool bGrounded = true;
};

/** The contact pose's last solve (C# CargoCarryPose Weight/LeftError/RightError/SampleVersion). */
struct ASHFALL_API FAshfallContactSample
{
	bool bReady = false;
	float Weight = 0.f;
	float LeftError = -1.f, RightError = -1.f;
	int32 Version = 0;
};

/** C# CargoPlayerAnimation's timeline. The actor moves the crate and samples clips from Normalized(). */
class ASHFALL_API FAshfallCargoMotion
{
public:
	float PickupContact = .36f;
	float PlacementRelease = .74f;
	float MaximumContactWait = .75f;
	float MaxContactError = .08f;

	bool Busy() const { return bBusy; }
	bool Picking() const { return bPicking; }
	bool Attached() const { return bAttached; }
	bool Released() const { return bReleased; }
	bool ContactWaiting() const { return bContactWaiting; }
	EAshfallCargoPhase Phase() const { return PhaseValue; }
	float Normalized() const { return bBusy ? FMath::Clamp(Elapsed / FMath::Max(.01f, Duration), 0.f, 1.f) : 0.f; }
	int32 Contacts() const { return ContactCount; }
	float LastContactPoseWeight = 0.f, LastContactLeftError = -1.f, LastContactRightError = -1.f;
	int32 LastContactSampleVersion = 0;

	/**
	 * Starts a pickup (bPick) or placement. Duration: the clip length (>= .6) or the fallback. bAuthoredContact: a clip
	 * and a ready contact pose exist (then the hand-off waits for a solved pose). WorkYaw: facing for the motor.
	 */
	void Begin(bool bPick, float InDuration, bool bAuthoredContact, float WorkYaw, FAshfallCargoMotor& Motor);
	/** One frame (C# Advance). bPlaying = CityState.Play. Fires OnContact / OnComplete / OnFailed. */
	void Advance(float Dt, bool bPlaying, const FAshfallContactSample& Sample, FAshfallCargoMotor& Motor);
	/** C# LateUpdate's facing claim and "contact frame prepared" for this frame. */
	void LateUpdate(FAshfallCargoMotor& Motor);
	/** C# Cancel: restores the motor (an open modal keeps it blocked). */
	void Cancel(FAshfallCargoMotor& Motor, bool bPlaying);
	void SetHolding(bool bHolding) { bHeld = bHolding; if (!bBusy) PhaseValue = bHolding ? EAshfallCargoPhase::Carrying : EAshfallCargoPhase::None; }
	bool Holding() const { return bHeld; }

	TFunction<void()> OnContact;
	TFunction<void()> OnComplete;
	TFunction<void()> OnFailed;

private:
	void Commit(const FAshfallContactSample& Sample);
	void Finish(FAshfallCargoMotor& Motor, bool bPlaying);
	void Abort(FAshfallCargoMotor& Motor, bool bPlaying);
	void RestoreMotor(FAshfallCargoMotor& Motor, bool bPlaying);

	bool bBusy = false, bPicking = false, bAttached = false, bReleased = false, bHeld = false;
	bool bContactWaiting = false, bNeedsContact = false, bFramePrepared = false;
	float Elapsed = 0, Duration = 1, ContactWaitSeconds = 0, Yaw = 0;
	int32 ContactPoseVersion = 0, ContactCount = 0;
	EAshfallCargoPhase PhaseValue = EAshfallCargoPhase::None;
	bool bPreviousBlocked = false, bPreviousSnap = false;
	TOptional<float> PreviousTalkYaw;
};

/** Dispatch lines (C# KaraveenMissionVoice). Audio plays only while its own caption is visible. */
class ASHFALL_API FAshfallMissionVoice
{
public:
	static const FString TagPrefix;
	struct FLine { FString Key, Text; bool bHasClip = false; };
	TArray<FLine> Lines;
	FString Speaker = TEXT("Karaveen dispatch");
	float RepeatedHelpCooldown = 6.f;

	/** The radio and the play state come from the session; Now = unscaled seconds. */
	FAshfallRadioQueue* Radio = nullptr;
	TFunction<bool()> IsPlaying;
	TFunction<float()> Now;

	bool BeginRun();
	bool Say(const FString& Key);
	bool CaptionAllowsPlayback() const;
	/** C# LateUpdate as a decision: which key to play (empty = stop), whether to pause. */
	struct FAudio { FString PlayKey; bool bPause = false; bool bResume = false; bool bStop = false; };
	FAudio Update(bool bSourcePlaying);
	int32 Queued() const { return QueuedCount; }
	int32 Played() const { return PlayedCount; }

private:
	struct FRequest { const FLine* Line = nullptr; FString Tag; bool bStarted = false, bComplete = false; };
	const FRequest* Eligible() const;
	void DropOwnPending();
	TMap<FString, FRequest> Requests;
	TSet<FString> Once;
	TMap<FString, float> LastHelp;
	FString PlayingTag;
	bool bPaused = false;
	int32 Run = 0, Serial = 0, QueuedCount = 0, PlayedCount = 0;
};

/** World answers the mission needs from the actors. */
struct ASHFALL_API FAshfallCargoWorld
{
	/** HasStarted, CityState.Play, not photo mode, player present. */
	TFunction<bool()> CanUse;
	/** Vehicle not occupied and below maxHandlingSpeed. */
	TFunction<bool()> VehicleParked;
	/** Vehicle root within receiverBayRadius (flat) of the receiving bay. */
	TFunction<bool()> VehicleAtReceiver;
	/** Player within the handling range of a named point ("dispatch", "loading", "receiver", "cancel", "crate:N"). */
	TFunction<bool(const FString&)> PlayerNear;
	TFunction<bool()> PlayerGrounded;
	/** Animated handling: starts the motion (true when it began); null = place immediately (C# non-animated path). */
	TFunction<bool(int32 Index, bool bFromVehicle)> BeginPickup;
	/** Placement onto the bed (bBed) or the receiving slot; calls Commit at release. */
	TFunction<bool(int32 Index, bool bBed, TFunction<void()> Commit)> BeginPlacement;
	/** The handling motion is busy (C# HandlingCargo). */
	TFunction<bool()> Handling;
	/** Cancel any handling motion (C# playerAnimation.Cancel). */
	TFunction<void()> CancelMotion;
	/** Pip's tray is in the player's hands (C# robotRescue.InHands) and its bed mass (kg). */
	TFunction<bool()> RescueInHands;
	TFunction<float()> RescueBedMass;
	/** Seats changed: the actor re-parents crates from Seat(i). */
	TFunction<void()> SeatsChanged;
};

class ASHFALL_API FAshfallCargoMission
{
public:
	static constexpr const TCHAR* MissionId = TEXT("karaveen:mule:first_run");
	static constexpr const TCHAR* StarterCellsFlag = TEXT("karaveen:mule:starter_cells");
	int32 RewardCredits = 30;
	FString DestinationName = TEXT("Freight receiving");
	float CarryMassKg = 18.f;

	/** Session (flags, shop, notices, radio, journal). Must outlive the mission. */
	explicit FAshfallCargoMission(FAshfallSessionCore& InSession);
	FAshfallCargoWorld World;
	FAshfallMissionVoice Voice;

	FAshfallCargoProgress& Progress() { return ProgressValue; }
	const FAshfallCargoProgress& Progress() const { return ProgressValue; }
	int32 CarriedIndex() const { return Carried; }
	bool CarriedFromVehicle() const { return bFromVehicle; }
	bool HandlingCargo() const { return World.Handling && World.Handling(); }
	bool CarryingCrate() const { return Carried >= 0 || HandlingCargo() || (World.RescueInHands && World.RescueInHands()); }
	int32 LoadedCount() const { return ProgressValue.LoadedCount(); }
	int32 DeliveredCount() const { return ProgressValue.DeliveredCount(); }
	/** C# LoadedMassKg; HandAttached: the motion has the crate attached. */
	float LoadedMassKg(bool bHandAttached = true) const;
	FString Objective() const;
	EAshfallCrateSeat Seat(int32 Index) const;
	/** Crates the player can pick up now (C# UpdatePrompts' crate interaction). */
	bool CrateInteractive(int32 Index) const;
	FString CratePrompt(int32 Index) const;
	FString DispatchPrompt() const;
	FString ReceiverPrompt() const;
	bool ReceiverEnabled() const { return ProgressValue.Accepted(); }
	bool LoadingEnabled() const;
	bool CancelEnabled() const { return ProgressValue.Active(); }
	FString Stage() const;

	// ---- Verbs (E on the posts and crates)
	void UseDispatch();
	bool UseCrate(int32 Index);
	void LoadCarried();
	void UseReceiver();
	void CancelRun();
	/** Before a vehicle reset or a save apply: hand-held cargo returns to its durable seat; receipts are kept. */
	void RecoverRun();
	void AnnounceServiceRecovery() { Voice.Say(TEXT("recover")); }
	/** Contact lost during an animated lift (C# OnContactFailed). */
	void ContactFailed();
	/** The vehicle arrived at the receiving bay (C# Update's arrival edge). */
	void Tick(bool bPlaying);

	/** C# BuildJournalMission (TargetKey "cargo:dispatch|loading|receiver|vehicle|source:N"). Null when not offered. */
	TOptional<FAshfallMission> BuildJournalMission(bool bScavengerCampDone) const;

private:
	void Tell(const FString& Text);
	FString StarterCells();
	void CommitLoad(int32 Index);
	void CommitUnload(int32 Index);
	bool TryPay();
	bool CanHandle();
	void FinishCarry();
	void Sync();

	FAshfallSessionCore& Session;
	FAshfallCargoProgress ProgressValue;
	int32 Carried = -1;
	bool bFromVehicle = false;
	bool bArrivalObserved = false, bWasInReceiver = false;
};
