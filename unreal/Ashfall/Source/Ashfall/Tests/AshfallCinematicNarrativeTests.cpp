#include "Tests/AshfallTestHelpers.h"

#if WITH_DEV_AUTOMATION_TESTS

#include "Camera/AshfallCinematicSubsystem.h"
#include "Camera/AshfallConversationCamera.h"
#include "Companion/AshfallPip.h"
#include "Game/AshfallDataLoader.h"
#include "Game/AshfallQuestConditions.h"
#include "HAL/FileManager.h"
#include "Interact/AshfallBermsWorldData.h"
#include "Misc/Paths.h"
#include "Npc/AshfallBarkDirector.h"
#include "Npc/AshfallPerson.h"

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallCinematicSequencesTest, "Ashfall.Cinematic.SequencesBuildCleanly", AshfallTests::Flags)
bool FAshfallCinematicSequencesTest::RunTest(const FString& Parameters)
{
	const TArray<FString> Ids = UAshfallCinematicSubsystem::KnownSequenceIds();
	TestTrue(TEXT("at least 8 cinematic sequences"), Ids.Num() >= 8);
	for (const FString& Id : Ids)
	{
		FAshfallCinematicSequence Seq;
		TestTrue(*FString::Printf(TEXT("sequence %s builds"), *Id), UAshfallCinematicSubsystem::BuildSequence(Id, Seq));
		TestTrue(*FString::Printf(TEXT("sequence %s has beats"), *Id), Seq.Beats.Num() > 0);
		for (const FAshfallCinematicBeat& B : Seq.Beats)
		{
			TestFalse(*FString::Printf(TEXT("%s:%s speaker non-empty"), *Id, *B.BeatId), B.Speaker.IsEmpty());
			TestFalse(*FString::Printf(TEXT("%s:%s caption non-empty"), *Id, *B.BeatId), B.Caption.IsEmpty());
		}
	}

	FAshfallCinematicSequence Intro;
	TestTrue(TEXT("intro builds"), UAshfallCinematicSubsystem::BuildSequence(TEXT("intro_crash_awakening"), Intro));
	TestEqual(TEXT("intro complete flag"), Intro.CompleteFlag, FString(TEXT("intro:complete")));
	TestTrue(TEXT("intro marks boot seen"), Intro.bMarkBootSeen);
	TestEqual(TEXT("intro has 10 beats"), Intro.Beats.Num(), 10);
	bool bHasTab = false, bHasScan = false, bHasBotPing = false, bHasPartnership = false;
	bool bHasSolenOrTessa = false, bHasFpBed = false, bHasFpStandUp = false, bHasFpStanding = false;
	bool bHasDrLeeSpeaker = false;
	for (const FAshfallCinematicBeat& B : Intro.Beats)
	{
		if (B.InteractKind == EAshfallCineInteractKind::LatticeTab) bHasTab = true;
		if (B.InteractKind == EAshfallCineInteractKind::LatticeScan) bHasScan = true;
		if (B.BeatId == TEXT("lattice_bot_ping")) bHasBotPing = true;
		if (B.BeatId == TEXT("infirmary_partnership")) bHasPartnership = true;
		if (B.Speaker.Contains(TEXT("SOLEN")) || B.Speaker.Contains(TEXT("TESSA"))) bHasSolenOrTessa = true;
		if (B.Speaker == TEXT("DR. LEE")) bHasDrLeeSpeaker = true;
		if (B.CameraMode == EAshfallCineCameraMode::FirstPersonBed && B.bHidePlayerBody) bHasFpBed = true;
		if (B.CameraMode == EAshfallCineCameraMode::FirstPersonStandUp && B.bHidePlayerBody) bHasFpStandUp = true;
		if (B.CameraMode == EAshfallCineCameraMode::FirstPersonStanding && B.bHidePlayerBody) bHasFpStanding = true;
	}
	TestTrue(TEXT("intro has bot ping beat"), bHasBotPing);
	TestTrue(TEXT("intro has interactive Lattice Tab beat"), bHasTab);
	TestTrue(TEXT("intro has interactive Lattice Scan beat"), bHasScan);
	TestTrue(TEXT("intro has warm partnership beat"), bHasPartnership);
	TestTrue(TEXT("intro has Dr. Lee speaker"), bHasDrLeeSpeaker);
	TestTrue(TEXT("intro has FirstPersonBed beat"), bHasFpBed);
	TestTrue(TEXT("intro has FirstPersonStandUp beat"), bHasFpStandUp);
	TestTrue(TEXT("intro has FirstPersonStanding beat"), bHasFpStanding);
	TestFalse(TEXT("intro has no Solen or Tessa speaker"), bHasSolenOrTessa);

	FAshfallCinematicSequence Conflict;
	TestTrue(TEXT("identity conflict builds"), UAshfallCinematicSubsystem::BuildSequence(TEXT("identity_conflict"), Conflict));
	TestEqual(TEXT("identity conflict unlocks discovery"), Conflict.CompleteDiscovery, FString(TEXT("signal:identity_conflict")));
	TestTrue(TEXT("identity conflict includes Dr. Lee check-in beat"), Conflict.Beats.Num() >= 2 && Conflict.Beats[1].BeatId == TEXT("id_lee_check"));

	FAshfallCinematicSequence WestGate;
	TestTrue(TEXT("gate_first_berms builds"), UAshfallCinematicSubsystem::BuildSequence(TEXT("gate_first_berms"), WestGate));
	TestEqual(TEXT("west gate complete flag"), WestGate.CompleteFlag, FString(TEXT("cine:west_gate")));
	TestEqual(TEXT("west gate has 2 beats"), WestGate.Beats.Num(), 2);
	if (WestGate.Beats.Num() == 2)
	{
		const FAshfallCinematicBeat& Hail = WestGate.Beats[0];
		const FAshfallCinematicBeat& Brief = WestGate.Beats[1];
		TestEqual(TEXT("hail beat id"), Hail.BeatId, FString(TEXT("gate_ossa_hail")));
		TestEqual(TEXT("hail camera mode"), Hail.CameraMode, EAshfallCineCameraMode::PullOutFollowApproach);
		TestTrue(TEXT("hail triggers hero approach"), Hail.bApproachActor);
		TestTrue(TEXT("hail triggers Osa beckon"), Hail.bActorBeckon);
		TestEqual(TEXT("hail actor npc_ossa"), Hail.ActorNpcId, FString(TEXT("npc_ossa")));
		TestFalse(TEXT("hail keeps hero body visible"), Hail.bHidePlayerBody);
		TestFalse(TEXT("hail caption has no brackets"), Hail.Caption.Contains(TEXT("[")) || Hail.Caption.Contains(TEXT("]")));

		TestEqual(TEXT("briefing beat id"), Brief.BeatId, FString(TEXT("gate_ossa_briefing")));
		TestEqual(TEXT("briefing camera mode"), Brief.CameraMode, EAshfallCineCameraMode::OverTheShoulder);
		TestEqual(TEXT("briefing actor npc_ossa"), Brief.ActorNpcId, FString(TEXT("npc_ossa")));
		TestTrue(TEXT("briefing uses shallow aperture for background blur"), Brief.Aperture <= 2.0f);
		TestFalse(TEXT("briefing keeps hero body visible"), Brief.bHidePlayerBody);
		TestFalse(TEXT("briefing caption has no brackets"), Brief.Caption.Contains(TEXT("[")) || Brief.Caption.Contains(TEXT("]")));
	}
	const FString HailAudioAsset = FPaths::Combine(FPaths::ProjectContentDir(), TEXT("Ashfall/Ported/Audio/ElevenLabs/Cutscenes/cine_gate_ossa_hail.uasset"));
	TestTrue(TEXT("cine_gate_ossa_hail uasset exists"), IFileManager::Get().FileExists(*HailAudioAsset));
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallWestGateBeckonAndOtsTest, "Ashfall.Cinematic.WestGateBeckonAndOts", AshfallTests::Flags)
bool FAshfallWestGateBeckonAndOtsTest::RunTest(const FString& Parameters)
{
	const FVector Feet(0.f, 0.f, 0.f);
	const FVector Fwd(1.f, 0.f, 0.f);
	const FVector Right(0.f, 1.f, 0.f);
	FVector H0, P0, H1, P1, H2, P2, HEnd, PEnd;
	float W0 = -1.f, W1 = -1.f, W2 = -1.f, WEnd = -1.f;
	AAshfallPerson::ComputeBeckonHandPose(Feet, Fwd, Right, 0.0f, H0, P0, W0);
	AAshfallPerson::ComputeBeckonHandPose(Feet, Fwd, Right, 0.65f, H1, P1, W1);
	AAshfallPerson::ComputeBeckonHandPose(Feet, Fwd, Right, 1.25f, H2, P2, W2);
	AAshfallPerson::ComputeBeckonHandPose(Feet, Fwd, Right, 4.3f, HEnd, PEnd, WEnd);
	TestEqual(TEXT("beckon starts at 0 weight"), W0, 0.f, 1e-4f);
	TestTrue(TEXT("beckon active weight > 0.85"), W1 > 0.85f && W2 > 0.85f);
	TestTrue(TEXT("beckon hand raised above shoulder"), H1.Z > 135.f && H2.Z > 135.f);
	TestTrue(TEXT("beckon hand oscillates during wave"), FVector::Dist(H1, H2) > 5.f);
	TestEqual(TEXT("beckon fades back to 0"), WEnd, 0.f, 1e-4f);

	const FVector PlayerHead(0.f, 0.f, 158.f);
	const FVector NpcHead(215.f, 0.f, 155.f);
	FAshfallConversationFraming::FShot Shot;
	Shot.FieldOfView = 40.f;
	const FAshfallConversationFraming::FPose Pose = FAshfallConversationFraming::SolveUnreal(PlayerHead, NpcHead, 1.f, Shot, 16.f / 9.f);
	TestFalse(TEXT("OTS pose finite"), Pose.Position.ContainsNaN() || Pose.Rotation.ContainsNaN());
	TestTrue(TEXT("OTS camera positioned behind player"), Pose.Position.X < PlayerHead.X);
	const FVector CamFwd = Pose.Rotation.GetForwardVector();
	TestTrue(TEXT("OTS camera aimed toward NPC"), FVector::DotProduct(CamFwd, (NpcHead - Pose.Position).GetSafeNormal()) > 0.7f);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallNarrativeJsonValidationTest, "Ashfall.Narrative.AllNpcAndBarkDataValid", AshfallTests::Flags)
bool FAshfallNarrativeJsonValidationTest::RunTest(const FString& Parameters)
{
	const FString Dir = FAshfallDataLoader::JsonDirectory();
	TArray<FString> Errors;
	const TMap<FName, FAshfallNpcDefinition> Npcs = FAshfallDataLoader::LoadAllNpcDefinitions(Dir, Errors);
	for (const FString& E : Errors) AddError(E);
	TestTrue(TEXT("at least 12 NPCs loaded"), Npcs.Num() >= 12);
	TestTrue(TEXT("Dr. Lee comms NPC loaded"), Npcs.Contains(FName(TEXT("npc_dr_lee"))));
	TestFalse(TEXT("legacy Tessa Lind NPC removed"), Npcs.Contains(FName(TEXT("npc_tessa_lind"))));

	for (const TPair<FName, FAshfallNpcDefinition>& Pair : Npcs)
	{
		const FAshfallNpcDefinition& Def = Pair.Value;
		TestNotNull(*FString::Printf(TEXT("%s has greeting"), *Def.Id.ToString()), Def.FindNode(TEXT("greeting")));

		for (const FAshfallDialogueEntry& Entry : Def.Entries)
		{
			TestNotNull(*FString::Printf(TEXT("%s entry %s exists"), *Def.Id.ToString(), *Entry.Node), Def.FindNode(Entry.Node));
			const TArray<FString> Problems = FAshfallQuestConditions::Problems(Entry.Requires);
			TestEqual(*FString::Printf(TEXT("%s entry %s condition valid"), *Def.Id.ToString(), *Entry.Node), Problems.Num(), 0);
		}
		for (const FAshfallDialogueNode& Node : Def.Nodes)
		{
			TestFalse(*FString::Printf(TEXT("%s:%s text non-empty"), *Def.Id.ToString(), *Node.Id), Node.Text.IsEmpty());
			if (!Node.Voice.IsEmpty())
			{
				TestFalse(*FString::Printf(TEXT("%s:%s voice path valid"), *Def.Id.ToString(), *Node.Id), Node.VoiceAsset.IsNull());
			}
			for (const FAshfallDialogueChoice& Choice : Node.Choices)
			{
				const TArray<FString> Problems = FAshfallQuestConditions::Problems(Choice.Requires);
				TestEqual(*FString::Printf(TEXT("%s:%s choice %s condition valid"), *Def.Id.ToString(), *Node.Id, *Choice.Id), Problems.Num(), 0);
				if (Choice.Action.IsEmpty() || Choice.Action == TEXT("lease_home"))
				{
					TestNotNull(*FString::Printf(TEXT("%s:%s choice %s target %s exists"), *Def.Id.ToString(), *Node.Id, *Choice.Id, *Choice.Next), Def.FindNode(Choice.Next));
				}
			}
		}
	}

	TArray<FString> BarkFiles;
	IFileManager::Get().FindFiles(BarkFiles, *FPaths::Combine(Dir, TEXT("barks_*.json")), true, false);
	TestTrue(TEXT("at least 14 bark sets"), BarkFiles.Num() >= 14);
	for (const FString& File : BarkFiles)
	{
		FAshfallBarkSet Set;
		FString Err;
		TestTrue(*FString::Printf(TEXT("%s loads"), *File), FAshfallBarkSet::Load(FPaths::Combine(Dir, File), Set, Err));
		for (const FAshfallBarkLine& L : Set.Lines)
		{
			const TArray<FString> Problems = FAshfallQuestConditions::Problems(L.Requires);
			TestEqual(*FString::Printf(TEXT("%s:%s condition valid"), *File, *L.Id), Problems.Num(), 0);
		}
	}
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallNarrativePipAndSlatesTest, "Ashfall.Narrative.PipLoreAndSlatesValid", AshfallTests::Flags)
bool FAshfallNarrativePipAndSlatesTest::RunTest(const FString& Parameters)
{
	const TArray<AAshfallPip::FAshfallPipLoreCue>& Cues = AAshfallPip::LoreCues();
	TestEqual(TEXT("16 Pip lore cues"), Cues.Num(), 16);
	TSet<FString> Ids;
	for (const AAshfallPip::FAshfallPipLoreCue& Cue : Cues)
	{
		TestFalse(TEXT("cue id non-empty"), FString(Cue.Id).IsEmpty());
		TestFalse(*FString::Printf(TEXT("unique cue id %s"), Cue.Id), Ids.Contains(Cue.Id));
		Ids.Add(Cue.Id);
	}

	const FString CalmNote = FAshfallFieldSlateCatalog::ArchiveFootnote(TEXT("slate_aquifer_loop"), false, false);
	const FString ConflictNote = FAshfallFieldSlateCatalog::ArchiveFootnote(TEXT("slate_aquifer_loop"), true, false);
	const FString ListenNote = FAshfallFieldSlateCatalog::ArchiveFootnote(TEXT("slate_aquifer_loop"), true, true);
	TestTrue(TEXT("footnote changes on conflict"), CalmNote != ConflictNote);
	TestTrue(TEXT("footnote escalates on listening"), ConflictNote != ListenNote);

	const FString PortraitAsset = FPaths::Combine(FPaths::ProjectContentDir(), TEXT("Ashfall/UI/Portraits/T_Portrait_DrLee.uasset"));
	TestTrue(TEXT("Dr. Lee portrait uasset exists"), IFileManager::Get().FileExists(*PortraitAsset));
	return true;
}

#endif
