#include "Camera/AshfallCinematicSubsystem.h"

#include "Audio/AshfallAudioSubsystem.h"
#include "Camera/AshfallConversationCamera.h"
#include "Camera/AshfallSequenceDirector.h"
#include "Camera/CameraTypes.h"
#include "Camera/PlayerCameraManager.h"
#include "CineCameraComponent.h"
#include "Companion/AshfallPip.h"
#include "Components/AudioComponent.h"
#include "Core/AshfallCommandLine.h"
#include "Core/AshfallMath.h"
#include "Core/AshfallUnitySpace.h"
#include "Dom/JsonObject.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Game/AshfallDataLoader.h"
#include "Game/AshfallGameLog.h"
#include "Game/AshfallLatticeModel.h"
#include "Game/AshfallNpc.h"
#include "Game/AshfallSessionCore.h"
#include "Game/AshfallSessionSubsystem.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "Kismet/GameplayStatics.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Player/AshfallCharacter.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"
#include "Sound/SoundBase.h"
#include "UI/AshfallSettings.h"

#include UE_INLINE_GENERATED_CPP_BY_NAME(AshfallCinematicSubsystem)

namespace AshfallCineLocal
{
	struct FAshfallInfirmaryLayout
	{
		FVector BedHeadEyeUnity = FVector(39.4, 1.12, -32.2);
		FVector StandFeetUnity = FVector(37.4, 0.05, -31.8);
		FVector StandEyeUnity = FVector(37.4, 1.70, -31.8);
		FVector LeeFeetUnity = FVector(36.3, 0.05, -32.2);
		FVector LeeHeadUnity = FVector(36.3, 1.65, -32.2);
		FVector DoorExitUnity = FVector(38.35, 0.05, -27.2);
		float StandYawUnity = -90.f;
	};

	static FVector ParseUnityVec(const TSharedPtr<FJsonObject>& Obj, const TCHAR* Key, const FVector& Fallback)
	{
		const TArray<TSharedPtr<FJsonValue>>* Arr = nullptr;
		if (Obj.IsValid() && Obj->TryGetArrayField(Key, Arr) && Arr && Arr->Num() >= 3)
		{
			return FVector((*Arr)[0]->AsNumber(), (*Arr)[1]->AsNumber(), (*Arr)[2]->AsNumber());
		}
		return Fallback;
	}

	static FAshfallInfirmaryLayout LoadInfirmaryLayout()
	{
		FAshfallInfirmaryLayout Layout;
		const FString Path = FPaths::Combine(FPaths::ProjectContentDir(), TEXT("Ashfall/Data/Json/infirmary_layout.json"));
		FString Raw;
		if (!FFileHelper::LoadFileToString(Raw, *Path))
		{
			return Layout;
		}
		TSharedPtr<FJsonObject> Root;
		const TSharedRef<TJsonReader<>> Reader = TJsonReaderFactory<>::Create(Raw);
		if (!FJsonSerializer::Deserialize(Reader, Root) || !Root.IsValid())
		{
			return Layout;
		}
		Layout.BedHeadEyeUnity = ParseUnityVec(Root, TEXT("bedHeadEyeUnity"), Layout.BedHeadEyeUnity);
		Layout.StandFeetUnity = ParseUnityVec(Root, TEXT("standFeetUnity"), Layout.StandFeetUnity);
		Layout.StandEyeUnity = ParseUnityVec(Root, TEXT("standEyeUnity"), Layout.StandEyeUnity);
		Layout.LeeFeetUnity = ParseUnityVec(Root, TEXT("leeFeetUnity"), Layout.LeeFeetUnity);
		Layout.LeeHeadUnity = ParseUnityVec(Root, TEXT("leeHeadUnity"), Layout.LeeHeadUnity);
		Layout.DoorExitUnity = ParseUnityVec(Root, TEXT("doorExitUnity"), Layout.DoorExitUnity);
		double Yaw = Layout.StandYawUnity;
		if (Root->TryGetNumberField(TEXT("standYawUnity"), Yaw))
		{
			Layout.StandYawUnity = static_cast<float>(Yaw);
		}
		return Layout;
	}

	static FString LineAudio(const TCHAR* Subfolder, const TCHAR* File)
	{
		if (!Subfolder || !*Subfolder)
		{
			return FString::Printf(TEXT("Assets/AthenHill/Audio/ElevenLabs/%s.wav"), File);
		}
		return FString::Printf(TEXT("Assets/AthenHill/Audio/ElevenLabs/%s/%s.wav"), Subfolder, File);
	}

	static FAshfallCinematicBeat MakeBeat(
		const FString& Id,
		const FString& Speaker,
		const FString& Caption,
		const FString& VoicePath,
		float Duration,
		EAshfallCineCameraMode Mode = EAshfallCineCameraMode::WorldRail)
	{
		FAshfallCinematicBeat B;
		B.BeatId = Id;
		B.Speaker = Speaker;
		B.Caption = Caption;
		B.VoicePath = VoicePath;
		B.DurationSeconds = Duration;
		B.CameraMode = Mode;
		return B;
	}
}

UAshfallCinematicSubsystem* UAshfallCinematicSubsystem::Get(const UObject* WorldContext)
{
	const UWorld* World = WorldContext ? WorldContext->GetWorld() : nullptr;
	return World ? World->GetSubsystem<UAshfallCinematicSubsystem>() : nullptr;
}

bool UAshfallCinematicSubsystem::ShouldBypassForQa()
{
	return FAshfallCommandLine::HasSwitch(TEXT("athen-qa")) && !FAshfallCommandLine::HasSwitch(TEXT("athen-cinematics"));
}

bool UAshfallCinematicSubsystem::DoesSupportWorldType(const EWorldType::Type WorldType) const
{
	return WorldType == EWorldType::Game || WorldType == EWorldType::PIE;
}

TStatId UAshfallCinematicSubsystem::GetStatId() const
{
	RETURN_QUICK_DECLARE_CYCLE_STAT(UAshfallCinematicSubsystem, STATGROUP_Tickables);
}

void UAshfallCinematicSubsystem::OnWorldBeginPlay(UWorld& InWorld)
{
	Super::OnWorldBeginPlay(InWorld);
}

void UAshfallCinematicSubsystem::Deinitialize()
{
	if (bPlaying)
	{
		if (AAshfallNpc* Lee = FindNpcById(TEXT("npc_dr_lee")))
		{
			Lee->ClearLookAtTargetOverride();
		}
		if (AAshfallNpc* Ossa = FindNpcById(TEXT("npc_ossa")))
		{
			Ossa->ClearLookAtTargetOverride();
			Ossa->SetCinematicBeckon(false);
		}
		if (AAshfallNpc* Prev = TrackedLookAtNpc.Get())
		{
			Prev->ClearLookAtTargetOverride();
		}
		if (AAshfallNpc* SpeakerNpc = ActiveNpcSpeaker.Get())
		{
			SpeakerNpc->SetCinematicBeckon(false);
		}
		if (AAshfallCharacter* Ch = Cast<AAshfallCharacter>(UGameplayStatics::GetPlayerPawn(GetWorld(), 0)))
		{
			Ch->ClearCinematicMoveTarget();
			Ch->ClearCinematicFaceTarget();
		}
		StopAudio();
		bPlaying = false;
	}
	TrackedLookAtNpc.Reset();
	bCineCamNearPlayerHead = false;
	bHasApproachTarget = false;
	State = FAshfallCinematicViewState();
	Super::Deinitialize();
}

TArray<FString> UAshfallCinematicSubsystem::KnownSequenceIds()
{
	return {
		TEXT("intro_crash_awakening"),
		TEXT("gate_first_berms"),
		TEXT("identity_conflict"),
		TEXT("warden_rescue_arrival"),
		TEXT("warden_rescue_hale"),
		TEXT("warden_rescue_maren"),
		TEXT("warden_rescue_corv"),
		TEXT("warden_rescue_rifle"),
		TEXT("warden_rescue_salute"),
		TEXT("pip_at_the_gate")
	};
}

bool UAshfallCinematicSubsystem::BuildSequence(const FString& SequenceId, FAshfallCinematicSequence& OutSequence, const FVector& AnchorUnity)
{
	using namespace AshfallCineLocal;
	OutSequence = FAshfallCinematicSequence();
	OutSequence.Id = SequenceId;

	if (SequenceId == TEXT("intro_crash_awakening"))
	{
		const FAshfallInfirmaryLayout Infirmary = LoadInfirmaryLayout();
		OutSequence.CompleteFlag = TEXT("intro:complete");
		OutSequence.CompleteDiscovery = TEXT("record:infirmary_intake");
		OutSequence.bMarkBootSeen = true;

		// Beat 0: Sweeping outer dunes & crash telemetry title card
		{
			FAshfallCinematicBeat B = MakeBeat(
				TEXT("crash_sky"),
				TEXT("TRANSIT TELEMETRY"),
				TEXT("Approach vector unstable. Hull integrity failing across atmospheric entry..."),
				LineAudio(TEXT("Intro"), TEXT("intro_01_telemetry")),
				6.5f,
				EAshfallCineCameraMode::WorldRail);
			B.TitleKicker = TEXT("TIR · CORPORATE HOLDING 41-B · CONTACT LOST");
			B.TitleHeadline = TEXT("ASHFALL");
			B.SfxPath = LineAudio(TEXT(""), TEXT("desert_wind"));
			B.CamStartUnity = FVector(-140.0, 26.0, -45.0);
			B.CamEndUnity = FVector(-85.0, 14.0, -18.0);
			B.LookStartUnity = FVector(-40.0, 4.0, 0.0);
			B.LookEndUnity = FVector(-12.0, 2.0, 4.0);
			B.StartFov = 50.f; B.EndFov = 42.f;
			B.FadeBlack = 0.85f; B.EndFadeBlack = 0.15f;
			B.GlitchStrength = 0.35f; B.bCrimsonGlitch = true;
			OutSequence.Beats.Add(MoveTemp(B));
		}

		// Beat 1: FPS on medical bed — Dr. Lee looking down, reassuring hero after the crash
		{
			FAshfallCinematicBeat B = MakeBeat(
				TEXT("infirmary_waking"),
				TEXT("DR. LEE"),
				TEXT("Easy... stay still for a moment, you're safe. You're in the Ward Nano-Infirmary. Karaveen haulers pulled you out of the western crash wreckage—you took a hard impact, but your vitals are stable. You're going to be okay."),
				LineAudio(TEXT("Intro"), TEXT("intro_02_lee_waking_bed")),
				9.5f,
				EAshfallCineCameraMode::FirstPersonBed);
			B.ActorNpcId = TEXT("npc_dr_lee");
			B.bHidePlayerBody = true;
			B.TerminalLines = TEXT("WARD NANO-INFIRMARY · TRIAGE BAY 02\nPATIENT: UNIDENTIFIED SURVIVOR\nVITALS: STABILISING");
			B.SfxPath = LineAudio(TEXT(""), TEXT("lattice_hum"));
			B.CamStartUnity = Infirmary.BedHeadEyeUnity;
			B.CamEndUnity = Infirmary.BedHeadEyeUnity + FVector(0.0, 0.03, 0.0);
			B.StartFov = 54.f; B.EndFov = 46.f;
			B.FadeBlack = 0.92f; B.EndFadeBlack = 0.06f;
			B.BlurStrength = 0.45f;
			OutSequence.Beats.Add(MoveTemp(B));
		}

		// Beat 2: FPS on medical bed — explaining emergency cortical Lattice & wrist Anchor after the crash
		{
			FAshfallCinematicBeat B = MakeBeat(
				TEXT("infirmary_crash_ok"),
				TEXT("DR. LEE"),
				TEXT("Ordinary trauma care wasn't going to save your optic nerve after that crash. I took a chance and wired a salvaged pre-Fall Neural Lattice into your cortex, with an Anchor processor bridged to your wrist."),
				LineAudio(TEXT("Intro"), TEXT("intro_03_lee_crash_ok")),
				9.0f,
				EAshfallCineCameraMode::FirstPersonBed);
			B.ActorNpcId = TEXT("npc_dr_lee");
			B.bHidePlayerBody = true;
			B.TerminalLines = TEXT("TRAUMA LOG: OCULAR NERVE REBUILT\nHARDWARE: SALVAGED NEURAL LATTICE + WRIST ANCHOR\nSYNTHETIC BRIDGING: NOMINAL");
			B.CamStartUnity = Infirmary.BedHeadEyeUnity + FVector(0.0, 0.03, 0.0);
			B.CamEndUnity = Infirmary.BedHeadEyeUnity + FVector(0.0, 0.05, 0.0);
			B.StartFov = 46.f; B.EndFov = 44.f;
			B.FadeBlack = 0.06f; B.EndFadeBlack = 0.0f;
			B.BlurStrength = 0.0f;
			OutSequence.Beats.Add(MoveTemp(B));
		}

		// Beat 3: Canonical Lattice Boot sequence (lore.md L111-118) while still lying on the bed
		{
			FAshfallCinematicBeat B = MakeBeat(
				TEXT("lattice_boot"),
				TEXT("ANCHOR SYSTEM"),
				TEXT("Optical interface detected. Neural link stabilised. Lattice online."),
				LineAudio(TEXT("Intro"), TEXT("intro_04_lattice_boot")),
				6.0f,
				EAshfallCineCameraMode::FirstPersonBed);
			B.ActorNpcId = TEXT("npc_dr_lee");
			B.bHidePlayerBody = true;
			B.TerminalLines = TEXT("OPTICAL INTERFACE DETECTED\nNEURAL LINK: DEGRADED\nEXTERNAL PROCESSOR: SEARCHING\nLATTICE INTERFACE DETECTED\nLINKING...\nLATTICE ONLINE");
			B.SfxPath = LineAudio(TEXT(""), TEXT("lattice_open"));
			B.CamStartUnity = Infirmary.BedHeadEyeUnity + FVector(0.0, 0.05, 0.0);
			B.CamEndUnity = Infirmary.BedHeadEyeUnity + FVector(0.0, 0.05, 0.0);
			B.StartFov = 44.f; B.EndFov = 44.f;
			B.GlitchStrength = 0.25f;
			OutSequence.Beats.Add(MoveTemp(B));
		}

		// Beat 4: FPS Stand-Up beside the medical bed — camera smoothly rises from bed height to eye height
		{
			FAshfallCinematicBeat B = MakeBeat(
				TEXT("infirmary_stand_up"),
				TEXT("DR. LEE"),
				TEXT("Good—carrier lock is clean. Take it slow and try standing up beside the bed when you're ready. Let's make sure your balance and visual link hold upright."),
				LineAudio(TEXT("Intro"), TEXT("intro_05_lee_stand_up")),
				7.0f,
				EAshfallCineCameraMode::FirstPersonStandUp);
			B.ActorNpcId = TEXT("npc_dr_lee");
			B.bHidePlayerBody = true;
			B.TerminalLines = TEXT("MOTOR TELEMETRY: RE-ACQUIRING UPRIGHT POSTURE\nVESTIBULAR SYNC: STEADY");
			B.CamStartUnity = Infirmary.BedHeadEyeUnity + FVector(0.0, 0.05, 0.0);
			B.CamEndUnity = Infirmary.StandEyeUnity;
			B.StartFov = 44.f; B.EndFov = 48.f;
			OutSequence.Beats.Add(MoveTemp(B));
		}

		// Beat 5: FPS Standing beside Dr. Lee — explaining implants, HUD, wrist Anchor & anomalous match
		{
			FAshfallCinematicBeat B = MakeBeat(
				TEXT("infirmary_implants_lattice"),
				TEXT("DR. LEE"),
				TEXT("That's it—steady on your feet. The ocular and neural implants feed directly into the Lattice HUD in your sight, while your wrist Anchor runs modules and storage. What stunned me is that salvaged unit rejected every test rig for two years, yet synced to your pulse on the first beat."),
				LineAudio(TEXT("Intro"), TEXT("intro_06_lee_implants_lattice")),
				11.5f,
				EAshfallCineCameraMode::FirstPersonStanding);
			B.ActorNpcId = TEXT("npc_dr_lee");
			B.bHidePlayerBody = true;
			B.TerminalLines = TEXT("IMPLANT SUITE: OCULAR OVERLAY + CORTICAL BRIDGE\nANCHOR MATCH INDEX: 99.8% [UNPRECEDENTED]");
			B.CamStartUnity = Infirmary.StandEyeUnity;
			B.CamEndUnity = Infirmary.StandEyeUnity;
			B.StartFov = 48.f; B.EndFov = 45.f;
			OutSequence.Beats.Add(MoveTemp(B));
		}

		// Beat 6: Unsolicited Western Bot Handshake Packet (first spark of Pip)
		{
			FAshfallCinematicBeat B = MakeBeat(
				TEXT("lattice_bot_ping"),
				TEXT("DR. LEE"),
				TEXT("Wait—did you see that trace?! The moment you stood up and your Anchor went full carrier, something beyond the western berms answered it. A derelict maintenance unit just sent back a live handshake... It's never done that for anyone before."),
				LineAudio(TEXT("Intro"), TEXT("intro_07_lee_bot_ping")),
				9.5f,
				EAshfallCineCameraMode::FirstPersonStanding);
			B.ActorNpcId = TEXT("npc_dr_lee");
			B.bHidePlayerBody = true;
			B.TerminalLines = TEXT("LATTICE CARRIER TONE · ACTIVE\nUNSOLICITED HANDSHAKE PACKET · BEARING: WEST BERMS\nREMOTE UNIT: MAINTENANCE CHASSIS [SIGNAL WEAK] · STATUS: LISTENING");
			B.SfxPath = LineAudio(TEXT(""), TEXT("lattice_link"));
			B.CamStartUnity = Infirmary.StandEyeUnity;
			B.CamEndUnity = Infirmary.StandEyeUnity;
			B.StartFov = 45.f; B.EndFov = 43.f;
			B.GlitchStrength = 0.22f;
			B.bCrimsonGlitch = false;
			OutSequence.Beats.Add(MoveTemp(B));
		}

		// Beat 7: Interactive Lattice Mini-Tutorial Step 1 — Capacity (Tab)
		{
			FAshfallCinematicBeat B = MakeBeat(
				TEXT("lattice_tut_capacity"),
				TEXT("DR. LEE"),
				TEXT("Keep an eye on your Anchor's Lattice Capacity. Every scan suite, nano program, or companion link shares that finite budget. Press [Tab] anytime to balance what you carry."),
				LineAudio(TEXT("Intro"), TEXT("intro_08_lee_capacity")),
				14.0f,
				EAshfallCineCameraMode::FirstPersonStanding);
			B.ActorNpcId = TEXT("npc_dr_lee");
			B.bHidePlayerBody = true;
			B.InteractKind = EAshfallCineInteractKind::LatticeTab;
			B.bShowLatticeCapacity = true;
			B.PromptHint = TEXT("Press [Tab] or [Space] to calibrate Anchor Lattice Capacity");
			B.TerminalLines = TEXT("ANCHOR WORKSPACE · LATTICE CAPACITY: 4 / 8 USED\n[EMP DISRUPTOR: 1]  [NANO OVERCHARGE: 1]\n[CARTOGRAPHY MK I: MODULE NOT INSTALLED]");
			B.SfxPath = LineAudio(TEXT(""), TEXT("terminal_click"));
			B.CamStartUnity = Infirmary.StandEyeUnity;
			B.CamEndUnity = Infirmary.StandEyeUnity;
			B.StartFov = 45.f; B.EndFov = 45.f;
			OutSequence.Beats.Add(MoveTemp(B));
		}

		// Beat 8: Interactive Lattice Mini-Tutorial Step 2 — Knowledge as Loot (F)
		{
			FAshfallCinematicBeat B = MakeBeat(
				TEXT("lattice_tut_scan"),
				TEXT("DR. LEE"),
				TEXT("The Lattice assistant isn't magic—it only knows what you discover. Scan old machines, read field slates, and talk to Ward's elders to build your Archive."),
				LineAudio(TEXT("Intro"), TEXT("intro_09_lee_scan")),
				14.0f,
				EAshfallCineCameraMode::FirstPersonStanding);
			B.ActorNpcId = TEXT("npc_dr_lee");
			B.bHidePlayerBody = true;
			B.InteractKind = EAshfallCineInteractKind::LatticeScan;
			B.bShowScanModules = true;
			B.PromptHint = TEXT("Press [F] or [Space] to run your first Lattice diagnostic scan");
			B.TerminalLines = TEXT("ARCHIVE SYNC: LOCAL DISCOVERY ONLY\nKNOWN SITES: WARD OASIS  |  OUTER BERMS: UNCHARTED\nSTATUS: READY FOR FIELD TELEMETRY");
			B.SfxPath = LineAudio(TEXT(""), TEXT("lattice_link"));
			B.CamStartUnity = Infirmary.StandEyeUnity;
			B.CamEndUnity = Infirmary.StandEyeUnity;
			B.StartFov = 45.f; B.EndFov = 45.f;
			OutSequence.Beats.Add(MoveTemp(B));
		}

		// Beat 9: Warm Partnership, [K] Comms Channel & Exit doorway toward Linn
		{
			FAshfallCinematicBeat B = MakeBeat(
				TEXT("infirmary_partnership"),
				TEXT("DR. LEE"),
				TEXT("I've left a private comms frequency open on your Anchor—press [K] anytime out in the desert to reach me, especially if you find that bot. Head out the door whenever you're ready; Linn is waiting beneath the Hill Tree."),
				LineAudio(TEXT("Intro"), TEXT("intro_10_lee_partnership_exit")),
				10.5f,
				EAshfallCineCameraMode::FirstPersonStanding);
			B.ActorNpcId = TEXT("npc_dr_lee");
			B.bHidePlayerBody = true;
			B.TerminalLines = TEXT("LATTICE COMMS LINK · PAIRED WITH WARD NANO-INFIRMARY\nPRESS [K] ANYTIME IN THE FIELD TO RADIO DR. LEE");
			B.CamStartUnity = Infirmary.StandEyeUnity;
			B.CamEndUnity = Infirmary.StandEyeUnity;
			B.LookEndUnity = Infirmary.DoorExitUnity + FVector(0.0, 1.4, 0.0);
			B.StartFov = 45.f; B.EndFov = 48.f;
			B.EndFadeBlack = 0.0f;
			OutSequence.Beats.Add(MoveTemp(B));
		}
		return true;
	}

	if (SequenceId == TEXT("gate_first_berms"))
	{
		OutSequence.CompleteFlag = TEXT("cine:west_gate");
		// Beat 0: Pull out from current view (even first-person) and follow the hero walking up as Osa hails & beckons.
		{
			FAshfallCinematicBeat B0 = MakeBeat(
				TEXT("gate_ossa_hail"),
				TEXT("WARDEN OSSA"),
				TEXT("Hey\u2014you! Survivor, over here! Hold up a second before you wander past the wire."),
				LineAudio(TEXT("Cutscenes"), TEXT("cine_gate_ossa_hail")),
				4.8f,
				EAshfallCineCameraMode::PullOutFollowApproach);
			B0.SfxPath = LineAudio(TEXT(""), TEXT("desert_wind"));
			B0.ActorNpcId = TEXT("npc_ossa");
			B0.bApproachActor = true;
			B0.bActorBeckon = true;
			B0.ApproachDistanceM = 2.15f;
			B0.OverShoulderSide = 1.f;
			B0.bHidePlayerBody = false;
			B0.StartFov = 50.f; B0.EndFov = 42.f;
			B0.Aperture = 2.8f;
			OutSequence.Beats.Add(MoveTemp(B0));
		}
		// Beat 1: Over-the-shoulder dialogue framing on Osa with shallow DoF (blurred background) as she delivers her briefing.
		{
			FAshfallCinematicBeat B1 = MakeBeat(
				TEXT("gate_ossa_briefing"),
				TEXT("WARDEN OSSA"),
				TEXT("West Gate. Beyond those barriers, Ward's claim ends and the old industrial belt takes over. Watch the service road, watch your heat, and don't mistake a working machine for a friendly one."),
				LineAudio(TEXT("Cutscenes"), TEXT("cine_gate_ossa")),
				9.0f,
				EAshfallCineCameraMode::OverTheShoulder);
			B1.ActorNpcId = TEXT("npc_ossa");
			B1.ApproachDistanceM = 2.15f;
			B1.OverShoulderSide = 1.f;
			B1.bHidePlayerBody = false;
			B1.StartFov = 42.f; B1.EndFov = 35.f;
			B1.Aperture = 1.8f;
			OutSequence.Beats.Add(MoveTemp(B1));
		}
		return true;
	}

	if (SequenceId == TEXT("identity_conflict"))
	{
		OutSequence.CompleteFlag = TEXT("cine:identity_conflict");
		OutSequence.CompleteDiscovery = TEXT("signal:identity_conflict");

		FAshfallCinematicBeat B1 = MakeBeat(
			TEXT("id_pulse"),
			TEXT("LATTICE ANOMALY"),
			TEXT("Your vision shears with static as the old freight terminal locks onto your wrist unit—not as a stranger, but as an unresolved receiver."),
			LineAudio(TEXT("Cutscenes"), TEXT("cine_identity_conflict")),
			7.0f,
			EAshfallCineCameraMode::WorldRail);
		B1.TerminalLines = TEXT("REMOTE NODE DETECTED\nLEGACY NETWORK RESPONSE\nAUTHENTICATION ATTEMPT...\nIDENTITY CONFLICT");
		B1.SfxPath = LineAudio(TEXT(""), TEXT("access_denied"));
		B1.GlitchStrength = 0.85f;
		B1.bCrimsonGlitch = true;
		const FVector Center = AnchorUnity.IsNearlyZero() ? FVector(-175.0, 0.0, 20.0) : AnchorUnity;
		B1.CamStartUnity = Center + FVector(4.5, 2.2, 4.5);
		B1.CamEndUnity = Center + FVector(1.8, 1.5, 2.2);
		B1.LookStartUnity = Center + FVector(0.0, 1.0, 0.0);
		B1.LookEndUnity = Center + FVector(0.0, 1.2, 0.0);
		B1.StartFov = 42.f; B1.EndFov = 30.f;
		OutSequence.Beats.Add(MoveTemp(B1));

		FAshfallCinematicBeat B2 = MakeBeat(
			TEXT("id_lee_check"),
			TEXT("DR. LEE"),
			TEXT("Hey—hold still a second! Your optical telemetry just spiked crimson across my Infirmary monitor! Are you hurt? Radio me on [K] as soon as the corridor is clear—we need to read what that terminal just saw."),
			LineAudio(TEXT("Cutscenes"), TEXT("cine_id_lee_check")),
			8.0f,
			EAshfallCineCameraMode::WorldRail);
		B2.bShowDoctorPortrait = true;
		B2.TerminalLines = TEXT("INCOMING LATTICE VOICE PACKET · DR. LEE\nPRESS [K] AFTER CLEARANCE TO DEBRIEF ANOMALY");
		B2.GlitchStrength = 0.22f;
		B2.bCrimsonGlitch = false;
		B2.CamStartUnity = Center + FVector(1.8, 1.5, 2.2);
		B2.CamEndUnity = Center + FVector(2.6, 1.8, 3.2);
		B2.LookStartUnity = Center + FVector(0.0, 1.2, 0.0);
		B2.LookEndUnity = Center + FVector(0.0, 1.2, 0.0);
		B2.StartFov = 32.f; B2.EndFov = 36.f;
		OutSequence.Beats.Add(MoveTemp(B2));
		return true;
	}

	if (SequenceId == TEXT("warden_rescue_arrival"))
	{
		OutSequence.CompleteFlag = TEXT("cine:rescue_arrival");
		FAshfallCinematicBeat B1 = MakeBeat(
			TEXT("rescue_arrival"),
			TEXT("WARDEN HALE"),
			TEXT("Over here! Three of us behind the relay barricade—and the machines are closing in from the wash!"),
			LineAudio(TEXT("WardenRescue"), TEXT("arrival_hale")),
			5.5f,
			EAshfallCineCameraMode::WorldRail);
		const FVector Center = AnchorUnity.IsNearlyZero() ? FVector(-326.0, 0.5, 42.0) : AnchorUnity;
		B1.CamStartUnity = Center + FVector(14.0, 6.0, -10.0);
		B1.CamEndUnity = Center + FVector(5.0, 2.4, -3.5);
		B1.LookStartUnity = Center + FVector(0.0, 1.2, 0.0);
		B1.LookEndUnity = Center + FVector(0.0, 1.4, 0.0);
		OutSequence.Beats.Add(MoveTemp(B1));
		return true;
	}

	if (SequenceId == TEXT("warden_rescue_hale"))
	{
		FAshfallCinematicBeat B1 = MakeBeat(
			TEXT("aid_hale"),
			TEXT("WARDEN HALE"),
			TEXT("Thought the relay had gone dead for good. Kell drew their fire so we could reach the wall... check Maren and Corv, then don't leave Kell's rifle in the dirt."),
			LineAudio(TEXT("WardenRescue"), TEXT("aid_hale")),
			6.0f,
			EAshfallCineCameraMode::WorldRail);
		const FVector Center = AnchorUnity.IsNearlyZero() ? FVector(-326.0, 0.5, 42.0) : AnchorUnity;
		B1.CamStartUnity = Center + FVector(1.8, 1.9, -2.4);
		B1.CamEndUnity = Center + FVector(1.3, 1.75, -1.9);
		B1.LookStartUnity = Center + FVector(0.0, 1.5, 0.0);
		B1.LookEndUnity = Center + FVector(0.0, 1.55, 0.0);
		B1.StartFov = 36.f; B1.EndFov = 32.f;
		OutSequence.Beats.Add(MoveTemp(B1));
		return true;
	}

	if (SequenceId == TEXT("warden_rescue_maren"))
	{
		FAshfallCinematicBeat B1 = MakeBeat(
			TEXT("aid_maren"),
			TEXT("WARDEN MAREN"),
			TEXT("Plate's cracked and my charge cell's spent, but I'm breathing. We held the line because Kell bought us twenty seconds. Make sure everyone's clear."),
			LineAudio(TEXT("WardenRescue"), TEXT("aid_maren")),
			6.0f,
			EAshfallCineCameraMode::WorldRail);
		const FVector Center = AnchorUnity.IsNearlyZero() ? FVector(-328.0, 0.5, 45.0) : AnchorUnity;
		B1.CamStartUnity = Center + FVector(-2.0, 1.9, -2.2);
		B1.CamEndUnity = Center + FVector(-1.4, 1.75, -1.7);
		B1.LookStartUnity = Center + FVector(0.0, 1.5, 0.0);
		B1.LookEndUnity = Center + FVector(0.0, 1.55, 0.0);
		B1.StartFov = 36.f; B1.EndFov = 32.f;
		OutSequence.Beats.Add(MoveTemp(B1));
		return true;
	}

	if (SequenceId == TEXT("warden_rescue_corv"))
	{
		FAshfallCinematicBeat B1 = MakeBeat(
			TEXT("aid_corv"),
			TEXT("WARDEN CORV"),
			TEXT("Ossa actually sent someone. Tell Rell at the gate Kell didn't fold—not once. Help us keep watch until the dust settles."),
			LineAudio(TEXT("WardenRescue"), TEXT("aid_corv")),
			6.0f,
			EAshfallCineCameraMode::WorldRail);
		const FVector Center = AnchorUnity.IsNearlyZero() ? FVector(-324.0, 0.5, 44.0) : AnchorUnity;
		B1.CamStartUnity = Center + FVector(2.1, 1.9, 2.0);
		B1.CamEndUnity = Center + FVector(1.5, 1.75, 1.5);
		B1.LookStartUnity = Center + FVector(0.0, 1.5, 0.0);
		B1.LookEndUnity = Center + FVector(0.0, 1.55, 0.0);
		B1.StartFov = 36.f; B1.EndFov = 32.f;
		OutSequence.Beats.Add(MoveTemp(B1));
		return true;
	}

	if (SequenceId == TEXT("warden_rescue_rifle"))
	{
		FAshfallCinematicBeat B1 = MakeBeat(
			TEXT("rescue_rifle"),
			TEXT("WARDEN HALE"),
			TEXT("Keep Kell's rifle in service—movement on the ridge! Second pack incoming!"),
			LineAudio(TEXT("WardenRescue"), TEXT("wave2_alert_hale")),
			5.0f,
			EAshfallCineCameraMode::WorldRail);
		const FVector Center = AnchorUnity.IsNearlyZero() ? FVector(-325.0, 0.5, 43.0) : AnchorUnity;
		B1.CamStartUnity = Center + FVector(2.2, 1.6, -2.5);
		B1.CamEndUnity = Center + FVector(4.5, 2.8, -5.0);
		B1.LookStartUnity = Center + FVector(0.0, 0.7, 0.0);
		B1.LookEndUnity = Center + FVector(-8.0, 1.8, 3.0);
		B1.StartFov = 34.f; B1.EndFov = 46.f;
		OutSequence.Beats.Add(MoveTemp(B1));
		return true;
	}

	if (SequenceId == TEXT("warden_rescue_salute"))
	{
		OutSequence.CompleteFlag = TEXT("cine:rescue_salute");
		FAshfallCinematicBeat B1 = MakeBeat(
			TEXT("rescue_salute"),
			TEXT("WARDEN HALE"),
			TEXT("Relay outpost is clear. Three Wardens walking back because you showed up. Keep Kell's rifle clean—the road west only gets harder."),
			LineAudio(TEXT("WardenRescue"), TEXT("wave2_clear_hale")),
			6.0f,
			EAshfallCineCameraMode::WorldRail);
		const FVector Center = AnchorUnity.IsNearlyZero() ? FVector(-326.0, 0.5, 42.0) : AnchorUnity;
		B1.CamStartUnity = Center + FVector(4.0, 2.2, -5.5);
		B1.CamEndUnity = Center + FVector(7.0, 3.5, -8.5);
		B1.LookStartUnity = Center + FVector(0.0, 1.5, 0.0);
		B1.LookEndUnity = Center + FVector(0.0, 1.8, 0.0);
		OutSequence.Beats.Add(MoveTemp(B1));
		return true;
	}

	if (SequenceId == TEXT("pip_at_the_gate"))
	{
		OutSequence.CompleteFlag = TEXT("cine:pip_gate");
		FAshfallCinematicBeat B1 = MakeBeat(
			TEXT("pip_gate_ossa"),
			TEXT("WARDEN OSSA"),
			TEXT("Hold right there. That maintenance walker has a live drive and a Ward repair stamp. Give me one good reason not to put a bolt through its knee before it crosses my gate."),
			LineAudio(TEXT("Cutscenes"), TEXT("cine_pip_gate_ossa")),
			7.5f,
			EAshfallCineCameraMode::SpeakerCloseUp);
		B1.ActorNpcId = TEXT("npc_ossa");
		B1.CamStartUnity = FVector(-67.2, 0.4, -1.6);
		B1.CamEndUnity = FVector(-67.8, 0.35, -2.1);
		B1.LookStartUnity = FVector(-69.4, 0.1, -3.25);
		B1.LookEndUnity = FVector(-69.4, 0.15, -3.25);
		B1.StartFov = 38.f; B1.EndFov = 33.f;
		OutSequence.Beats.Add(MoveTemp(B1));

		FAshfallCinematicBeat B2 = MakeBeat(
			TEXT("pip_gate_pip"),
			TEXT("PIP"),
			TEXT("Lattice link verified. My chassis obeys the colonist's signal, Warden. I kept them breathing on the western trail."),
			LineAudio(TEXT("Cutscenes"), TEXT("cine_pip_gate_pip")),
			5.5f,
			EAshfallCineCameraMode::TwoShot);
		B2.CamStartUnity = FVector(-67.0, 0.2, -1.2);
		B2.CamEndUnity = FVector(-66.4, 0.3, -0.8);
		B2.LookStartUnity = FVector(-69.0, 0.0, -3.0);
		B2.LookEndUnity = FVector(-69.4, 0.1, -3.25);
		B2.StartFov = 42.f; B2.EndFov = 40.f;
		OutSequence.Beats.Add(MoveTemp(B2));

		FAshfallCinematicBeat B3 = MakeBeat(
			TEXT("pip_gate_ossa_end"),
			TEXT("WARDEN OSSA"),
			TEXT("Then keep its signal tight and its claws holstered inside the walls. If it turns, it's on your tally."),
			LineAudio(TEXT("Cutscenes"), TEXT("cine_pip_gate_ossa_end")),
			5.5f,
			EAshfallCineCameraMode::SpeakerCloseUp);
		B3.ActorNpcId = TEXT("npc_ossa");
		B3.CamStartUnity = FVector(-67.8, 0.35, -2.1);
		B3.CamEndUnity = FVector(-68.2, 0.4, -2.4);
		B3.LookStartUnity = FVector(-69.4, 0.15, -3.25);
		B3.LookEndUnity = FVector(-69.4, 0.15, -3.25);
		OutSequence.Beats.Add(MoveTemp(B3));
		return true;
	}

	return false;
}

bool UAshfallCinematicSubsystem::StartSequence(const FString& SequenceId, bool bForce, const FVector& AnchorUnity)
{
	if (bPlaying)
	{
		return false;
	}
	if (!bForce && ShouldBypassForQa())
	{
		// Even when bypassed for automated QA, immediately honor completion flags/discoveries so progression never stalls.
		FAshfallCinematicSequence Seq;
		if (BuildSequence(SequenceId, Seq, AnchorUnity))
		{
			if (UAshfallSessionSubsystem* Session = UAshfallSessionSubsystem::Get(GetWorld()))
			{
				FAshfallSessionCore& Core = Session->GetCore();
				for (const FAshfallCinematicBeat& B : Seq.Beats)
				{
					ApplyBeatEffects(B);
				}
				if (!Seq.CompleteFlag.IsEmpty()) Core.SetFlag(Seq.CompleteFlag);
				if (!Seq.CompleteDiscovery.IsEmpty() && Core.Device()) Core.Device()->Discover(Seq.CompleteDiscovery);
				if (Seq.bMarkBootSeen && Core.Device()) Core.Device()->MarkBootSeen();
			}
		}
		return false;
	}
	if (!BuildSequence(SequenceId, ActiveSequence, AnchorUnity) || ActiveSequence.Beats.Num() == 0)
	{
		return false;
	}

	SequenceAnchorUnity = AnchorUnity;
	bPlaying = true;
	BeatIndex = 0;
	BeatElapsed = 0.f;
	bCineCamNearPlayerHead = false;
	bHasApproachTarget = false;
	ApproachTargetUe = FVector::ZeroVector;
	TrackedLookAtNpc.Reset();
	State = FAshfallCinematicViewState();
	State.bActive = true;
	State.SequenceId = ActiveSequence.Id;
	State.TotalBeats = ActiveSequence.Beats.Num();
	State.LetterboxAlpha = 1.f;

	AAshfallCharacter* Player = Cast<AAshfallCharacter>(UGameplayStatics::GetPlayerPawn(GetWorld(), 0));
	bStartedInFirstPerson = Player ? Player->IsFirstPerson() : false;
	InitialVertFov = Player ? Player->VerticalFieldOfView : 50.f;
	if (APlayerController* PC = Player ? Cast<APlayerController>(Player->GetController()) : nullptr; PC && PC->PlayerCameraManager)
	{
		InitialCamLocUe = PC->PlayerCameraManager->GetCameraLocation();
		InitialCamRotUe = PC->PlayerCameraManager->GetCameraRotation();
	}
	else if (Player)
	{
		InitialCamLocUe = Player->GetFeetLocation() + FVector(0.0, 0.0, 165.0);
		InitialCamRotUe = Player->GetActorRotation();
	}

	if (ActiveSequence.Id == TEXT("intro_crash_awakening"))
	{
		const AshfallCineLocal::FAshfallInfirmaryLayout Layout = AshfallCineLocal::LoadInfirmaryLayout();
		if (Player)
		{
			Player->TeleportFeetTo(FAshfallUnitySpace::PositionToUnreal(Layout.StandFeetUnity));
			Player->SetViewAngles(Layout.StandYawUnity, 0.f);
		}
	}
	else if (ActiveSequence.Id == TEXT("gate_first_berms"))
	{
		const AAshfallNpc* Osa = FindNpcById(TEXT("npc_ossa"));
		const FVector OsaFeetUe = Osa ? Osa->GetFeetLocation() : FAshfallUnitySpace::PositionToUnreal(FVector(-69.4, -1.59236, -3.25));
		const FVector OsaHeadUe = Osa ? Osa->GetHeadLocation() : (OsaFeetUe + FVector(0.0, 0.0, 155.0));
		ApproachTargetUe = ResolveApproachTargetUe(Osa, 2.15f);
		bHasApproachTarget = true;

		if (Player)
		{
			const float Dist2D = static_cast<float>(FVector::Dist2D(Player->GetFeetLocation(), OsaFeetUe));
			if (Dist2D > 1600.f || Dist2D < 140.f)
			{
				FVector StageUe = FAshfallUnitySpace::PositionToUnreal(FVector(-60.8, -0.35, 0.35));
				if (UWorld* World = GetWorld())
				{
					FCollisionQueryParams Params(SCENE_QUERY_STAT(AshfallCineStageTrace), false, Player);
					if (Osa) { Params.AddIgnoredActor(Osa); }
					FHitResult Hit;
					if (World->LineTraceSingleByChannel(Hit, StageUe + FVector(0.0, 0.0, 200.0), StageUe - FVector(0.0, 0.0, 300.0), ECC_Visibility, Params))
					{
						StageUe.Z = Hit.ImpactPoint.Z;
					}
				}
				Player->TeleportFeetTo(StageUe);
				const FVector HeroEye = StageUe + FVector(0.0, 0.0, bStartedInFirstPerson ? 165.0 : 150.0);
				const FRotator FacingRot = (OsaHeadUe - HeroEye).Rotation();
				Player->SetViewAngles(FAshfallUnitySpace::YawToUnity(FacingRot.Yaw), FAshfallUnitySpace::PitchToUnity(FacingRot.Pitch));
				const FVector DirToOsa = (OsaHeadUe - HeroEye).GetSafeNormal2D(UE_SMALL_NUMBER, FVector::ForwardVector);
				InitialCamLocUe = bStartedInFirstPerson
					? HeroEye
					: (HeroEye - DirToOsa * 260.0 + FVector(0.0, 0.0, 50.0));
				InitialCamRotUe = (OsaHeadUe - InitialCamLocUe).Rotation();
			}
		}
	}
	EnterBeat(0);
	if (Player)
	{
		Player->UpdateBodyVisibility();
	}
	OnSequenceStarted.Broadcast(ActiveSequence.Id);
	return true;
}

void UAshfallCinematicSubsystem::ApplyBeatEffects(const FAshfallCinematicBeat& Beat)
{
	UAshfallSessionSubsystem* Session = UAshfallSessionSubsystem::Get(GetWorld());
	if (!Session) return;
	FAshfallSessionCore& Core = Session->GetCore();
	if (!Beat.GrantFlag.IsEmpty()) Core.SetFlag(Beat.GrantFlag);
	if (!Beat.GrantDiscovery.IsEmpty() && Core.Device()) Core.Device()->Discover(Beat.GrantDiscovery);
}

AAshfallNpc* UAshfallCinematicSubsystem::FindNpcById(const FString& NpcId) const
{
	if (NpcId.IsEmpty() || !GetWorld()) return nullptr;
	const FName Target(*NpcId);
	for (TActorIterator<AAshfallNpc> It(GetWorld()); It; ++It)
	{
		if (It->NpcId == Target) return *It;
	}
	return nullptr;
}

void UAshfallCinematicSubsystem::StopAudio()
{
	if (ActiveVoice2D) { ActiveVoice2D->Stop(); ActiveVoice2D = nullptr; }
	if (ActiveSfx2D) { ActiveSfx2D->Stop(); ActiveSfx2D = nullptr; }
	if (AAshfallNpc* Npc = ActiveNpcSpeaker.Get())
	{
		Npc->StopSpeaking();
		Npc->SetTalking(false);
		Npc->SetCinematicBeckon(false);
	}
	ActiveNpcSpeaker.Reset();
}

void UAshfallCinematicSubsystem::EnterBeat(int32 Index)
{
	if (!ActiveSequence.Beats.IsValidIndex(Index))
	{
		FinishSequence();
		return;
	}
	if (AAshfallNpc* PrevLook = TrackedLookAtNpc.Get())
	{
		PrevLook->ClearLookAtTargetOverride();
		TrackedLookAtNpc.Reset();
	}
	StopAudio();
	BeatIndex = Index;
	BeatElapsed = 0.f;
	const FAshfallCinematicBeat& B = ActiveSequence.Beats[Index];

	State.BeatIndex = Index;
	State.BeatElapsed = 0.f;
	State.BeatDuration = FMath::Max(0.5f, B.DurationSeconds);
	State.Speaker = B.Speaker;
	State.Caption = B.Caption;
	State.TitleHeadline = B.TitleHeadline;
	State.TitleKicker = B.TitleKicker;
	State.TerminalLines = B.TerminalLines;
	State.PromptHint = B.PromptHint;
	State.InteractKind = B.InteractKind;
	State.CameraMode = B.CameraMode;
	State.bShowLatticeCapacity = B.bShowLatticeCapacity;
	State.bShowScanModules = B.bShowScanModules;
	State.FadeAlpha = B.FadeBlack;
	State.GlitchAlpha = B.GlitchStrength;
	State.bCrimsonGlitch = B.bCrimsonGlitch;
	State.bHidePlayerBody = B.bHidePlayerBody || IsFirstPersonCameraMode(B.CameraMode);
	State.bShowDoctorPortrait = B.bShowDoctorPortrait;
	State.PortraitAssetPath = !B.PortraitAssetPath.IsEmpty()
		? B.PortraitAssetPath
		: (State.bShowDoctorPortrait ? FString(TEXT("/Game/Ashfall/UI/Portraits/T_Portrait_DrLee.T_Portrait_DrLee")) : FString());

	AAshfallNpc* BeatNpc = FindNpcById(B.ActorNpcId);
	if (BeatNpc && B.bActorBeckon)
	{
		BeatNpc->SetCinematicBeckon(true);
	}

	if (AAshfallCharacter* Player = Cast<AAshfallCharacter>(UGameplayStatics::GetPlayerPawn(GetWorld(), 0)))
	{
		const FVector NpcHeadUe = BeatNpc
			? BeatNpc->GetHeadLocation()
			: FAshfallUnitySpace::PositionToUnreal(FVector(-69.4, 0.0, -3.25));
		if (B.bApproachActor && bHasApproachTarget)
		{
			const float Dist2DCm = static_cast<float>(FVector::Dist2D(Player->GetFeetLocation(), ApproachTargetUe));
			const float WalkCms = FMath::Clamp(Dist2DCm / FMath::Max(2.2f, State.BeatDuration - 0.85f), 190.f, 300.f);
			Player->SetCinematicMoveTarget(ApproachTargetUe, WalkCms);
			Player->SetCinematicFaceTarget(NpcHeadUe);
		}
		else if (B.CameraMode == EAshfallCineCameraMode::OverTheShoulder)
		{
			if (bHasApproachTarget && FVector::Dist2D(Player->GetFeetLocation(), ApproachTargetUe) > 75.f)
			{
				Player->TeleportFeetTo(ApproachTargetUe);
				FVector ToNpc = NpcHeadUe - ApproachTargetUe;
				ToNpc.Z = 0.0;
				if (ToNpc.SizeSquared() > 25.0)
				{
					Player->SetActorRotation(FRotator(0.0, ToNpc.Rotation().Yaw, 0.0));
				}
			}
			Player->ClearCinematicMoveTarget();
			Player->SetCinematicFaceTarget(NpcHeadUe);
		}
		else
		{
			Player->ClearCinematicMoveTarget();
			Player->ClearCinematicFaceTarget();
		}
		bCineCamNearPlayerHead = false;
		Player->UpdateBodyVisibility();
	}

	UAshfallAudioSubsystem* Audio = UAshfallAudioSubsystem::Get(GetWorld());
	auto LoadAudio = [Audio](const FString& Path) -> USoundBase*
	{
		if (Path.IsEmpty()) return nullptr;
		if (Audio)
		{
			if (USoundBase* S = Audio->LoadSound(Path)) return S;
		}
		const FSoftObjectPath ObjPath = FAshfallDataLoader::AudioAssetPath(Path);
		return ObjPath.IsNull() ? nullptr : Cast<USoundBase>(ObjPath.TryLoad());
	};

	if (USoundBase* Voice = LoadAudio(B.VoicePath))
	{
		if (BeatNpc)
		{
			ActiveNpcSpeaker = BeatNpc;
			BeatNpc->SetTalking(true);
			FAshfallDialogueNode TempNode;
			TempNode.Id = B.BeatId;
			TempNode.Text = B.Caption;
			TempNode.Voice = B.VoicePath;
			TempNode.VoiceAsset = FAshfallDataLoader::AudioAssetPath(B.VoicePath);
			BeatNpc->Speak(TempNode);
			if (BeatNpc->Voice && (B.CameraMode == EAshfallCineCameraMode::PullOutFollowApproach || B.CameraMode == EAshfallCineCameraMode::OverTheShoulder))
			{
				BeatNpc->Voice->AttenuationOverrides.FalloffDistance = 2800.f;
				BeatNpc->Voice->AdjustAttenuation(BeatNpc->Voice->AttenuationOverrides);
				BeatNpc->Voice->SetVolumeMultiplier(1.0f);
			}
		}
		else if (Audio)
		{
			ActiveVoice2D = Audio->PlayOneShot2D(Voice, EAshfallAudioGroup::Voice, 1.f);
		}
		else if (GetWorld())
		{
			ActiveVoice2D = UGameplayStatics::SpawnSound2D(GetWorld(), Voice, 1.f);
		}
		const float Dur = Voice->GetDuration();
		if (Dur > 0.5f && Dur < 120.f && B.InteractKind == EAshfallCineInteractKind::None)
		{
			State.BeatDuration = FMath::Max(B.DurationSeconds, Dur + 0.65f);
		}
	}

	if (USoundBase* Sfx = LoadAudio(B.SfxPath))
	{
		if (Audio)
		{
			ActiveSfx2D = Audio->PlayOneShot2D(Sfx, EAshfallAudioGroup::Interface, 0.7f);
		}
		else if (GetWorld())
		{
			ActiveSfx2D = UGameplayStatics::SpawnSound2D(GetWorld(), Sfx, 0.7f);
		}
	}
}

bool UAshfallCinematicSubsystem::AdvanceBeat()
{
	if (!bPlaying) return false;
	if (ActiveSequence.Beats.IsValidIndex(BeatIndex))
	{
		ApplyBeatEffects(ActiveSequence.Beats[BeatIndex]);
	}
	if (BeatIndex + 1 < ActiveSequence.Beats.Num())
	{
		EnterBeat(BeatIndex + 1);
	}
	else
	{
		FinishSequence();
	}
	return true;
}

void UAshfallCinematicSubsystem::SkipSequence()
{
	if (UAshfallSequenceDirector* SeqDir = UAshfallSequenceDirector::Get(GetWorld()))
	{
		SeqDir->SkipActiveBeat();
	}
	if (!bPlaying) return;
	for (int32 I = BeatIndex; I < ActiveSequence.Beats.Num(); ++I)
	{
		ApplyBeatEffects(ActiveSequence.Beats[I]);
	}
	FinishSequence();
}

void UAshfallCinematicSubsystem::FinishSequence()
{
	StopAudio();
	if (AAshfallNpc* Lee = FindNpcById(TEXT("npc_dr_lee")))
	{
		Lee->ClearLookAtTargetOverride();
	}
	if (AAshfallNpc* Ossa = FindNpcById(TEXT("npc_ossa")))
	{
		Ossa->ClearLookAtTargetOverride();
		Ossa->SetCinematicBeckon(false);
	}
	if (AAshfallNpc* PrevLook = TrackedLookAtNpc.Get())
	{
		PrevLook->ClearLookAtTargetOverride();
	}
	TrackedLookAtNpc.Reset();
	const FString FinishedId = ActiveSequence.Id;
	if (UAshfallSessionSubsystem* Session = UAshfallSessionSubsystem::Get(GetWorld()))
	{
		FAshfallSessionCore& Core = Session->GetCore();
		if (!ActiveSequence.CompleteFlag.IsEmpty()) Core.SetFlag(ActiveSequence.CompleteFlag);
		if (!ActiveSequence.CompleteDiscovery.IsEmpty() && Core.Device()) Core.Device()->Discover(ActiveSequence.CompleteDiscovery);
		if (ActiveSequence.bMarkBootSeen && Core.Device()) Core.Device()->MarkBootSeen();
		if (FinishedId == TEXT("pip_at_the_gate"))
		{
			Core.Notify(TEXT("Lattice Comms: Press [K] to radio Dr. Lee about Pip."), TEXT("DR. LEE"));
		}
	}
	bPlaying = false;
	bCineCamNearPlayerHead = false;
	bHasApproachTarget = false;
	ActiveSequence = FAshfallCinematicSequence();
	State = FAshfallCinematicViewState();
	BeatIndex = 0;
	BeatElapsed = 0.f;
	if (AAshfallCharacter* Ch = Cast<AAshfallCharacter>(UGameplayStatics::GetPlayerPawn(GetWorld(), 0)))
	{
		Ch->ClearCinematicMoveTarget();
		Ch->ClearCinematicFaceTarget();
		if (FinishedId == TEXT("intro_crash_awakening"))
		{
			const AshfallCineLocal::FAshfallInfirmaryLayout Layout = AshfallCineLocal::LoadInfirmaryLayout();
			const FVector StandFeetUe = FAshfallUnitySpace::PositionToUnreal(Layout.StandFeetUnity);
			const FVector StandEyeUe = FAshfallUnitySpace::PositionToUnreal(Layout.StandEyeUnity);
			const AAshfallNpc* Lee = FindNpcById(TEXT("npc_dr_lee"));
			const FVector LeeHeadUe = Lee ? Lee->GetHeadLocation() : FAshfallUnitySpace::PositionToUnreal(Layout.LeeHeadUnity);
			const FRotator FacingRot = (LeeHeadUe - StandEyeUe).Rotation();
			Ch->TeleportFeetTo(StandFeetUe);
			Ch->SetViewAngles(FAshfallUnitySpace::YawToUnity(FacingRot.Yaw), FAshfallUnitySpace::PitchToUnity(FacingRot.Pitch));
		}
		else if (FinishedId == TEXT("gate_first_berms"))
		{
			const AAshfallNpc* Osa = FindNpcById(TEXT("npc_ossa"));
			const FVector OsaHeadUe = Osa ? Osa->GetHeadLocation() : FAshfallUnitySpace::PositionToUnreal(FVector(-69.4, 0.0, -3.25));
			const FVector HeroEyeUe = Ch->GetFeetLocation() + FVector(0.0, 0.0, 155.0);
			const FRotator FacingRot = (OsaHeadUe - HeroEyeUe).Rotation();
			Ch->SetViewAngles(FAshfallUnitySpace::YawToUnity(FacingRot.Yaw), FAshfallUnitySpace::PitchToUnity(FacingRot.Pitch));
		}
		Ch->UpdateBodyVisibility();
	}
	OnSequenceFinished.Broadcast(FinishedId);
}

void UAshfallCinematicSubsystem::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);
	if (bPlaying && ActiveSequence.Beats.IsValidIndex(BeatIndex))
	{
		const FAshfallCinematicBeat& B = ActiveSequence.Beats[BeatIndex];
		BeatElapsed += DeltaTime;
		State.BeatElapsed = BeatElapsed;
		const float Alpha = AshfallMath::SmoothStep01(BeatElapsed / FMath::Max(0.5f, State.BeatDuration));
		State.FadeAlpha = FMath::Lerp(B.FadeBlack, B.EndFadeBlack, Alpha);

		const bool bInteractive = B.InteractKind == EAshfallCineInteractKind::LatticeTab || B.InteractKind == EAshfallCineInteractKind::LatticeScan;
		if (!bInteractive && BeatElapsed >= State.BeatDuration)
		{
			AdvanceBeat();
		}
		return;
	}

	// Proximity triggers during normal play (skipped automatically if modal open or QA bypass)
	TriggerCheckTimer += DeltaTime;
	if (TriggerCheckTimer >= 0.4f)
	{
		TriggerCheckTimer = 0.f;
		UpdateProximityTriggers();
	}
}

void UAshfallCinematicSubsystem::UpdateProximityTriggers()
{
	if (ShouldBypassForQa()) return;
	UWorld* World = GetWorld();
	UAshfallSessionSubsystem* Session = UAshfallSessionSubsystem::Get(World);
	if (!World || !Session || !Session->IsDataLoaded() || Session->IsModalOpen()) return;
	const FAshfallSessionCore& Core = Session->GetCore();
	if (!Core.bStarted) return;

	const AAshfallCharacter* Player = Cast<AAshfallCharacter>(UGameplayStatics::GetPlayerPawn(World, 0));
	if (!Player) return;
	const FVector PlayerUnity = FAshfallUnitySpace::PositionToUnity(Player->GetFeetLocation());

	// 1. First approach to West Gate / Berms threshold (as soon as hero exits the West Gate arch)
	if (!Core.HasFlag(TEXT("cine:west_gate")) && !Core.PrimerComplete())
	{
		const FVector WestGateUnity(-63.0, -0.5, -1.5);
		if (PlayerUnity.X <= -58.5f && FVector::Dist2D(FVector(PlayerUnity.X, PlayerUnity.Z, 0.f), FVector(WestGateUnity.X, WestGateUnity.Z, 0.f)) <= 7.5f)
		{
			StartSequence(TEXT("gate_first_berms"));
			return;
		}
	}

	// 2. Bringing Pip to West Gate once trusted
	if (Core.HasFlag(TEXT("robot:pip:trusted")) && !Core.HasFlag(TEXT("cine:pip_gate")))
	{
		const FVector OssaUnity(-67.0, -1.0, -2.5);
		if (FVector::Dist2D(FVector(PlayerUnity.X, PlayerUnity.Z, 0.f), FVector(OssaUnity.X, OssaUnity.Z, 0.f)) <= 7.5f)
		{
			StartSequence(TEXT("pip_at_the_gate"));
			return;
		}
	}
}

FVector UAshfallCinematicSubsystem::ResolveApproachTargetUe(const AAshfallNpc* Npc, float DistanceM) const
{
	const FVector OsaFeetUe = Npc
		? Npc->GetFeetLocation()
		: FAshfallUnitySpace::PositionToUnreal(FVector(-69.4, -1.59236, -3.25));
	// Osa's default Unity yaw is 35.0 deg -> Unity forward (+sin(35), 0, +cos(35)) out onto the open apron toward the West Gate.
	const float Rad = FMath::DegreesToRadians(35.0f);
	const FVector UnityFwd(FMath::Sin(Rad), 0.f, FMath::Cos(Rad));
	const FVector FwdDirUe = FAshfallUnitySpace::DirectionToUnreal(UnityFwd).GetSafeNormal2D(UE_SMALL_NUMBER, FVector::ForwardVector);
	FVector TargetUe = OsaFeetUe + FwdDirUe * (FMath::Max(1.2f, DistanceM) * 100.f);
	TargetUe.Z = OsaFeetUe.Z;
	if (UWorld* World = GetWorld())
	{
		FCollisionQueryParams Params(SCENE_QUERY_STAT(AshfallCineApproachTrace), false);
		if (Npc) { Params.AddIgnoredActor(Npc); }
		if (const APawn* Player = UGameplayStatics::GetPlayerPawn(World, 0)) { Params.AddIgnoredActor(Player); }
		FHitResult Hit;
		if (World->LineTraceSingleByChannel(Hit, TargetUe + FVector(0.0, 0.0, 200.0), TargetUe - FVector(0.0, 0.0, 300.0), ECC_Visibility, Params))
		{
			TargetUe.Z = Hit.ImpactPoint.Z;
		}
	}
	return TargetUe;
}

FVector UAshfallCinematicSubsystem::SweepCameraClear(const FVector& PivotCm, const FVector& DesiredCm, const AActor* IgnoreA, const AActor* IgnoreB) const
{
	const FVector Offset = DesiredCm - PivotCm;
	const float LengthCm = static_cast<float>(Offset.Size());
	float HitCm = -1.f;
	if (LengthCm > 1e-2f && GetWorld())
	{
		FCollisionQueryParams Params(SCENE_QUERY_STAT(AshfallCineCamSweep), false);
		if (IgnoreA) { Params.AddIgnoredActor(IgnoreA); }
		if (IgnoreB) { Params.AddIgnoredActor(IgnoreB); }
		FCollisionResponseParams Responses;
		Responses.CollisionResponse.SetAllChannels(ECR_Overlap);
		TArray<FHitResult> Hits;
		GetWorld()->SweepMultiByChannel(Hits, PivotCm, DesiredCm, FQuat::Identity, ECC_Camera, FCollisionShape::MakeSphere(18.f), Params, Responses);
		for (const FHitResult& H : Hits)
		{
			if (!H.bStartPenetrating && !Cast<AAshfallPerson>(H.GetActor()))
			{
				HitCm = static_cast<float>(H.Distance);
				break;
			}
		}
	}
	float Unused = 0.f;
	return FAshfallConversationFraming::PullIn(PivotCm, DesiredCm, HitCm, 5.f, Unused);
}

void UAshfallCinematicSubsystem::EvaluateCameraPose(const FAshfallCinematicBeat& Beat, float Alpha, float Aspect, FVector& OutCamUnreal, FRotator& OutRotUnreal, float& OutFov, float& OutFocusCm) const
{
	bCineCamNearPlayerHead = false;
	const bool bReduced = FAshfallSettings::Get().bReducedMotion;
	const float T = bReduced ? 1.f : AshfallMath::SmoothStep01(Alpha);

	if (Beat.CameraMode == EAshfallCineCameraMode::PullOutFollowApproach || Beat.CameraMode == EAshfallCineCameraMode::OverTheShoulder)
	{
		const AAshfallCharacter* Player = Cast<AAshfallCharacter>(UGameplayStatics::GetPlayerPawn(GetWorld(), 0));
		const AAshfallNpc* Npc = FindNpcById(Beat.ActorNpcId);
		const FVector HeroHeadUe = Player
			? (Player->GetFeetLocation() + FVector(0.0, 0.0, 158.0))
			: FAshfallUnitySpace::PositionToUnreal(FVector(-67.8, 0.0, -1.6));
		const FVector NpcHeadUe = Npc
			? Npc->GetHeadLocation()
			: FAshfallUnitySpace::PositionToUnreal(FVector(-69.4, 0.0, -3.25));

		FAshfallConversationFraming::FShot Shot;
		Shot.Back = 1.25f;
		Shot.Height = 0.04f;
		Shot.MaxShoulder = 0.72f;
		Shot.NpcViewport = FVector2D(0.64f, 0.58f);
		Shot.PlayerViewportX = 0.24f;
		Shot.MinDepth = 0.8f;

		if (Beat.CameraMode == EAshfallCineCameraMode::PullOutFollowApproach)
		{
			const FVector DirToNpc = (NpcHeadUe - HeroHeadUe).GetSafeNormal2D(UE_SMALL_NUMBER, FVector::ForwardVector);
			const FVector Right = FVector::CrossProduct(FVector::UpVector, DirToNpc);
			const FVector TrackPos = HeroHeadUe - DirToNpc * 255.0 + Right * 105.0 + FVector(0.0, 0.0, 32.0);
			const FVector TrackLook = FMath::Lerp(HeroHeadUe, NpcHeadUe, 0.72);
			const FRotator TrackRot = (TrackLook - TrackPos).Rotation();

			Shot.FieldOfView = Beat.EndFov;
			const FAshfallConversationFraming::FPose OtsPose = FAshfallConversationFraming::SolveUnreal(
				HeroHeadUe, NpcHeadUe, Beat.OverShoulderSide, Shot, Aspect);

			const float PullWeight = bReduced ? 1.f : FMath::SmoothStep(0.0f, 0.36f, Alpha);
			const float OtsWeight = bReduced ? 1.f : FMath::SmoothStep(0.48f, 1.0f, Alpha);

			const FVector DesiredPos = FMath::Lerp(FMath::Lerp(InitialCamLocUe, TrackPos, PullWeight), OtsPose.Position, OtsWeight);
			const FQuat DesiredRot = FQuat::Slerp(
				FQuat::Slerp(InitialCamRotUe.Quaternion(), TrackRot.Quaternion(), PullWeight),
				OtsPose.Rotation,
				OtsWeight);

			OutCamUnreal = (PullWeight > 0.15f) ? SweepCameraClear(HeroHeadUe, DesiredPos, Player, Npc) : DesiredPos;
			OutRotUnreal = DesiredRot.Rotator();
			OutRotUnreal.Roll = 0.f;
			bCineCamNearPlayerHead = (FVector::Dist(OutCamUnreal, HeroHeadUe) < 50.0);
			OutFov = FMath::Lerp(FMath::Lerp(InitialVertFov, Beat.StartFov, PullWeight), Beat.EndFov, OtsWeight);
			OutFocusCm = FMath::Max(60.f, static_cast<float>(FVector::Dist(OutCamUnreal, NpcHeadUe)));
			return;
		}

		// OverTheShoulder
		OutFov = FMath::Lerp(Beat.StartFov, Beat.EndFov, T);
		Shot.FieldOfView = OutFov;
		const FAshfallConversationFraming::FPose OtsPose = FAshfallConversationFraming::SolveUnreal(
			HeroHeadUe, NpcHeadUe, Beat.OverShoulderSide, Shot, Aspect);
		OutCamUnreal = SweepCameraClear(HeroHeadUe, OtsPose.Position, Player, Npc);
		OutRotUnreal = OtsPose.Rotation.Rotator();
		OutRotUnreal.Roll = 0.f;
		OutFocusCm = FMath::Max(60.f, static_cast<float>(FVector::Dist(OutCamUnreal, NpcHeadUe)));
		return;
	}

	FVector CamUnity = FMath::Lerp(Beat.CamStartUnity, Beat.CamEndUnity, T);
	FVector LookUnity = FMath::Lerp(Beat.LookStartUnity, Beat.LookEndUnity, T);

	if (IsFirstPersonCameraMode(Beat.CameraMode))
	{
		const AshfallCineLocal::FAshfallInfirmaryLayout Layout = AshfallCineLocal::LoadInfirmaryLayout();
		if (Beat.CameraMode == EAshfallCineCameraMode::FirstPersonStandUp)
		{
			const float HorizT = bReduced ? 1.f : FMath::SmoothStep(0.15f, 1.0f, T);
			const float VertT = bReduced ? 1.f : FMath::SmoothStep(0.0f, 0.92f, T);
			CamUnity.X = FMath::Lerp(Beat.CamStartUnity.X, Beat.CamEndUnity.X, HorizT);
			CamUnity.Z = FMath::Lerp(Beat.CamStartUnity.Z, Beat.CamEndUnity.Z, HorizT);
			CamUnity.Y = FMath::Lerp(Beat.CamStartUnity.Y, Beat.CamEndUnity.Y, VertT);
		}
		if (!bReduced)
		{
			CamUnity.Y += 0.008 * FMath::Sin(BeatElapsed * 1.4f);
		}
		FVector LiveHeadUnity = Layout.LeeHeadUnity;
		if (!Beat.ActorNpcId.IsEmpty())
		{
			if (const AAshfallNpc* Npc = FindNpcById(Beat.ActorNpcId))
			{
				LiveHeadUnity = FAshfallUnitySpace::PositionToUnity(Npc->GetHeadLocation());
			}
		}
		const FVector StartLook = Beat.LookStartUnity.IsNearlyZero() ? LiveHeadUnity : Beat.LookStartUnity;
		const FVector EndLook = Beat.LookEndUnity.IsNearlyZero() ? LiveHeadUnity : Beat.LookEndUnity;
		LookUnity = FMath::Lerp(StartLook, EndLook, T);
	}
	else if (Beat.CameraMode == EAshfallCineCameraMode::SpeakerCloseUp && !Beat.ActorNpcId.IsEmpty())
	{
		if (const AAshfallNpc* Npc = FindNpcById(Beat.ActorNpcId))
		{
			const FVector HeadUnity = FAshfallUnitySpace::PositionToUnity(Npc->GetHeadLocation());
			LookUnity = HeadUnity;
			const FVector Offset = FMath::Lerp(Beat.CamStartUnity - Beat.LookStartUnity, Beat.CamEndUnity - Beat.LookEndUnity, T);
			CamUnity = HeadUnity + Offset;
		}
	}

	OutCamUnreal = FAshfallUnitySpace::PositionToUnreal(CamUnity);
	const FVector LookUnreal = FAshfallUnitySpace::PositionToUnreal(LookUnity);
	OutRotUnreal = (LookUnreal - OutCamUnreal).Rotation();
	OutRotUnreal.Roll = 0.f;
	OutFov = FMath::Lerp(Beat.StartFov, Beat.EndFov, T);
	const float DistCm = float(FVector::Dist(OutCamUnreal, LookUnreal));
	OutFocusCm = Beat.BlurStrength > 0.05f ? FMath::Lerp(DistCm, 45.f, Beat.BlurStrength * (1.f - 0.6f * T)) : FMath::Max(60.f, DistCm);
}

bool UAshfallCinematicSubsystem::ComposeCamera(float DeltaSeconds, FMinimalViewInfo& InOutView)
{
	if (!bPlaying || !ActiveSequence.Beats.IsValidIndex(BeatIndex))
	{
		return false;
	}
	const FAshfallCinematicBeat& B = ActiveSequence.Beats[BeatIndex];
	const float Alpha = BeatElapsed / FMath::Max(0.5f, State.BeatDuration);
	const float Aspect = InOutView.AspectRatio > 0.1f ? InOutView.AspectRatio : 16.f / 9.f;
	FVector CamLoc;
	FRotator CamRot;
	float VertFov = 40.f;
	float FocusCm = 250.f;
	EvaluateCameraPose(B, Alpha, Aspect, CamLoc, CamRot, VertFov, FocusCm);

	AAshfallCharacter* Player = Cast<AAshfallCharacter>(UGameplayStatics::GetPlayerPawn(GetWorld(), 0));
	if (AAshfallNpc* TargetNpc = FindNpcById(B.ActorNpcId))
	{
		if (IsFirstPersonCameraMode(B.CameraMode))
		{
			TargetNpc->SetLookAtTargetOverride(CamLoc);
			TrackedLookAtNpc = TargetNpc;
		}
		else if ((B.CameraMode == EAshfallCineCameraMode::PullOutFollowApproach || B.CameraMode == EAshfallCineCameraMode::OverTheShoulder) && Player)
		{
			TargetNpc->SetLookAtTargetOverride(Player->GetFeetLocation() + FVector(0.0, 0.0, 158.0));
			TrackedLookAtNpc = TargetNpc;
		}
		else
		{
			TargetNpc->ClearLookAtTargetOverride();
			if (TrackedLookAtNpc.Get() == TargetNpc) { TrackedLookAtNpc.Reset(); }
		}
	}

	InOutView.Location = CamLoc;
	InOutView.Rotation = CamRot;
	InOutView.FOV = FAshfallUnitySpace::VerticalToHorizontalFov(VertFov, Aspect);

	// Physical CineCamera optics: shallow depth-of-field + mild filmic vignette
	const float FStop = FMath::Max(1.4f, B.Aperture);
	if (UCineCameraComponent* Cine = Player ? Player->GetConversationCineCamera() : nullptr)
	{
		constexpr float SensorWidthMm = 36.f;
		constexpr float SensorHeightMm = 20.25f;
		Cine->Filmback.SensorWidth = SensorWidthMm;
		Cine->Filmback.SensorHeight = SensorHeightMm;
		Cine->LensSettings.DiaphragmBladeCount = 7;
		Cine->FocusSettings.FocusMethod = ECameraFocusMethod::Manual;
		Cine->FocusSettings.ManualFocusDistance = FocusCm;
		Cine->SetCurrentFocalLength(FAshfallConversationFraming::FocalLengthFromVerticalFovMm(VertFov, SensorHeightMm));
		Cine->SetCurrentAperture(FStop);
		Cine->SetWorldLocationAndRotation(CamLoc, CamRot);

		FMinimalViewInfo CineView;
		Cine->GetCameraView(DeltaSeconds, CineView);
		InOutView.PostProcessSettings.bOverride_DepthOfFieldFocalDistance = true;
		InOutView.PostProcessSettings.DepthOfFieldFocalDistance = CineView.PostProcessSettings.DepthOfFieldFocalDistance;
		InOutView.PostProcessSettings.bOverride_DepthOfFieldFstop = true;
		InOutView.PostProcessSettings.DepthOfFieldFstop = CineView.PostProcessSettings.DepthOfFieldFstop;
		InOutView.PostProcessSettings.bOverride_DepthOfFieldSensorWidth = true;
		InOutView.PostProcessSettings.DepthOfFieldSensorWidth = CineView.PostProcessSettings.DepthOfFieldSensorWidth;
		InOutView.PostProcessSettings.bOverride_DepthOfFieldBladeCount = true;
		InOutView.PostProcessSettings.DepthOfFieldBladeCount = 7;
	}
	else
	{
		InOutView.PostProcessSettings.bOverride_DepthOfFieldFocalDistance = true;
		InOutView.PostProcessSettings.DepthOfFieldFocalDistance = FocusCm;
		InOutView.PostProcessSettings.bOverride_DepthOfFieldFstop = true;
		InOutView.PostProcessSettings.DepthOfFieldFstop = FStop;
		InOutView.PostProcessSettings.bOverride_DepthOfFieldSensorWidth = true;
		InOutView.PostProcessSettings.DepthOfFieldSensorWidth = 36.f;
		InOutView.PostProcessSettings.bOverride_DepthOfFieldBladeCount = true;
		InOutView.PostProcessSettings.DepthOfFieldBladeCount = 7;
	}
	InOutView.PostProcessSettings.bOverride_VignetteIntensity = true;
	InOutView.PostProcessSettings.VignetteIntensity = 0.42f;
	InOutView.PostProcessBlendWeight = 1.f;
	return true;
}

void UAshfallCinematicSubsystem::AppendQaSnapshot(const TSharedRef<FJsonObject>& Root) const
{
	const TSharedRef<FJsonObject> Cine = MakeShared<FJsonObject>();
	Cine->SetBoolField(TEXT("active"), bPlaying);
	Cine->SetStringField(TEXT("id"), State.SequenceId);
	Cine->SetNumberField(TEXT("beat"), State.BeatIndex);
	Cine->SetNumberField(TEXT("totalBeats"), State.TotalBeats);
	Cine->SetStringField(TEXT("speaker"), State.Speaker);
	Cine->SetStringField(TEXT("caption"), State.Caption);
	Cine->SetStringField(TEXT("titleHeadline"), State.TitleHeadline);
	Cine->SetStringField(TEXT("promptHint"), State.PromptHint);
	Cine->SetBoolField(TEXT("interactive"), State.InteractKind != EAshfallCineInteractKind::None);
	Cine->SetBoolField(TEXT("showDoctorPortrait"), State.bShowDoctorPortrait);
	Cine->SetBoolField(TEXT("hidesPlayerBody"), HidesPlayerBody());
	Cine->SetStringField(TEXT("activeNpcSpeaker"), ActiveNpcSpeaker.IsValid() ? ActiveNpcSpeaker->NpcId.ToString() : FString());
	const TCHAR* ModeStr = TEXT("WorldRail");
	switch (State.CameraMode)
	{
	case EAshfallCineCameraMode::FirstPersonBed: ModeStr = TEXT("FirstPersonBed"); break;
	case EAshfallCineCameraMode::FirstPersonStandUp: ModeStr = TEXT("FirstPersonStandUp"); break;
	case EAshfallCineCameraMode::FirstPersonStanding: ModeStr = TEXT("FirstPersonStanding"); break;
	case EAshfallCineCameraMode::SpeakerCloseUp: ModeStr = TEXT("SpeakerCloseUp"); break;
	case EAshfallCineCameraMode::TwoShot: ModeStr = TEXT("TwoShot"); break;
	case EAshfallCineCameraMode::PullOutFollowApproach: ModeStr = TEXT("PullOutFollowApproach"); break;
	case EAshfallCineCameraMode::OverTheShoulder: ModeStr = TEXT("OverTheShoulder"); break;
	case EAshfallCineCameraMode::Blackout: ModeStr = TEXT("Blackout"); break;
	default: break;
	}
	Cine->SetStringField(TEXT("cameraMode"), ModeStr);
	Root->SetObjectField(TEXT("cinematic"), Cine);
}
