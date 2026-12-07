#include "Tests/AshfallTestHelpers.h"

#if WITH_DEV_AUTOMATION_TESTS

#include "Camera/AshfallSequenceDirector.h"
#include "Engine/Engine.h"
#include "Engine/World.h"
#include "LevelSequence.h"
#include "MovieScene.h"

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallSequenceBeatMappingTest, "Ashfall.Sequence.BeatMappingAndPaths", AshfallTests::Flags)
bool FAshfallSequenceBeatMappingTest::RunTest(const FString& Parameters)
{
	const TArray<EAshfallStoryBeat> Beats = UAshfallSequenceDirector::AllStoryBeats();
	TestEqual(TEXT("three canonical story beats"), Beats.Num(), 3);

	TestEqual(
		TEXT("WardenIntro asset path"),
		UAshfallSequenceDirector::SequenceAssetPathForBeat(EAshfallStoryBeat::WardenIntro).ToString(),
		FString(TEXT("/Game/Ashfall/Cinematics/LS_WardenIntro.LS_WardenIntro")));
	TestEqual(
		TEXT("SpanCollapse asset path"),
		UAshfallSequenceDirector::SequenceAssetPathForBeat(EAshfallStoryBeat::SpanCollapse).ToString(),
		FString(TEXT("/Game/Ashfall/Cinematics/LS_SpanCollapse.LS_SpanCollapse")));
	TestEqual(
		TEXT("WardenRescue asset path"),
		UAshfallSequenceDirector::SequenceAssetPathForBeat(EAshfallStoryBeat::WardenRescue).ToString(),
		FString(TEXT("/Game/Ashfall/Cinematics/LS_WardenRescue.LS_WardenRescue")));

	TestEqual(TEXT("WardenIntro id"), UAshfallSequenceDirector::SequenceIdForBeat(EAshfallStoryBeat::WardenIntro), FString(TEXT("WardenIntro")));
	TestEqual(TEXT("SpanCollapse id"), UAshfallSequenceDirector::SequenceIdForBeat(EAshfallStoryBeat::SpanCollapse), FString(TEXT("SpanCollapse")));
	TestEqual(TEXT("WardenRescue id"), UAshfallSequenceDirector::SequenceIdForBeat(EAshfallStoryBeat::WardenRescue), FString(TEXT("WardenRescue")));

	EAshfallStoryBeat Parsed = EAshfallStoryBeat::WardenIntro;
	TestTrue(TEXT("parse LS_SpanCollapse"), UAshfallSequenceDirector::TryParseStoryBeat(TEXT("LS_SpanCollapse"), Parsed) && Parsed == EAshfallStoryBeat::SpanCollapse);
	TestTrue(TEXT("parse WardenRescue"), UAshfallSequenceDirector::TryParseStoryBeat(TEXT("wardenrescue"), Parsed) && Parsed == EAshfallStoryBeat::WardenRescue);
	TestFalse(TEXT("unknown beat returns false"), UAshfallSequenceDirector::TryParseStoryBeat(TEXT("NonExistentBeat"), Parsed));
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallSequenceQaBypassTest, "Ashfall.Sequence.QaBypassRules", AshfallTests::Flags)
bool FAshfallSequenceQaBypassTest::RunTest(const FString& Parameters)
{
	TestFalse(TEXT("no bypass when flags are all false"), UAshfallSequenceDirector::EvaluateQaBypass(TEXT("Ashfall -Windowed"), false, false));
	TestTrue(TEXT("bypass when -athen-qa is present"), UAshfallSequenceDirector::EvaluateQaBypass(TEXT("Ashfall -athen-qa"), false, false));
	TestTrue(TEXT("bypass when --athen-qa=1 is present"), UAshfallSequenceDirector::EvaluateQaBypass(TEXT("Ashfall --athen-qa=1"), false, false));
	TestTrue(TEXT("bypass when automation testing is active"), UAshfallSequenceDirector::EvaluateQaBypass(TEXT(""), true, false));
	TestTrue(TEXT("bypass when bForceBypassCinematics is set"), UAshfallSequenceDirector::EvaluateQaBypass(TEXT(""), false, true));

	UWorld* World = UWorld::CreateWorld(EWorldType::Game, false);
	if (!TestNotNull(TEXT("created transient world"), World))
	{
		return false;
	}
	FWorldContext& WorldCtx = GEngine->CreateNewWorldContext(EWorldType::Game);
	WorldCtx.SetCurrentWorld(World);
	World->InitializeActorsForPlay(FURL());

	bool bAllOk = true;
	UAshfallSequenceDirector* Director = UAshfallSequenceDirector::Get(World);
	bAllOk &= TestNotNull(TEXT("sequence director subsystem exists"), Director);
	if (Director)
	{
		bAllOk &= TestTrue(TEXT("ShouldBypassForQA returns true during automation testing"), Director->ShouldBypassForQA());
		bAllOk &= TestFalse(TEXT("PlayBeat does not block during QA/automation testing"), Director->PlayBeat(EAshfallStoryBeat::WardenIntro));
		bAllOk &= TestFalse(TEXT("beat is not playing after QA bypass"), Director->IsBeatPlaying());
	}

	GEngine->DestroyWorldContext(World);
	World->DestroyWorld(false);
	return bAllOk;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallSequenceSkipAndFallbackTest, "Ashfall.Sequence.PlaybackSkipAndNullFallback", AshfallTests::Flags)
bool FAshfallSequenceSkipAndFallbackTest::RunTest(const FString& Parameters)
{
	UWorld* World = UWorld::CreateWorld(EWorldType::Game, false);
	if (!TestNotNull(TEXT("created transient world"), World))
	{
		return false;
	}
	FWorldContext& WorldCtx = GEngine->CreateNewWorldContext(EWorldType::Game);
	WorldCtx.SetCurrentWorld(World);
	World->InitializeActorsForPlay(FURL());

	bool bAllOk = true;
	UAshfallSequenceDirector* Director = UAshfallSequenceDirector::Get(World);
	bAllOk &= TestNotNull(TEXT("sequence director subsystem exists"), Director);

	if (Director)
	{
		bAllOk &= TestFalse(TEXT("SkipActiveBeat when idle returns false"), Director->SkipActiveBeat());
		bAllOk &= TestFalse(TEXT("PlaySequenceAsset with null sequence handles fallback cleanly"), Director->PlaySequenceAsset(nullptr, EAshfallStoryBeat::SpanCollapse, /*bForce=*/true));
		bAllOk &= TestFalse(TEXT("IsBeatPlaying remains false after null sequence"), Director->IsBeatPlaying());

		ULevelSequence* TransientSeq = NewObject<ULevelSequence>(GetTransientPackage(), NAME_None, RF_Transient);
		TransientSeq->Initialize();
		if (UMovieScene* MovieScene = TransientSeq->GetMovieScene())
		{
			const FFrameNumber EndTick = MovieScene->GetTickResolution().AsFrameNumber(3.0);
			MovieScene->SetPlaybackRange(FFrameNumber(0), FMath::Max(1, EndTick.Value));
		}

		int32 StartCount = 0;
		int32 SkipCount = 0;
		int32 FinishCount = 0;
		bool bObservedSkippedFlag = false;

		Director->OnBeatStarted.AddLambda([&StartCount](EAshfallStoryBeat) { ++StartCount; });
		Director->OnBeatSkipped.AddLambda([&SkipCount](EAshfallStoryBeat) { ++SkipCount; });
		Director->OnBeatFinished.AddLambda([&FinishCount, &bObservedSkippedFlag](EAshfallStoryBeat, bool bWasSkipped)
		{
			++FinishCount;
			bObservedSkippedFlag = bWasSkipped;
		});

		const bool bStarted = Director->PlaySequenceAsset(TransientSeq, EAshfallStoryBeat::WardenRescue, /*bForce=*/true, /*BlendOutSeconds=*/0.f);
		bAllOk &= TestTrue(TEXT("transient LevelSequence starts cleanly with bForce=true"), bStarted);
		bAllOk &= TestTrue(TEXT("IsBeatPlaying is true while active"), Director->IsBeatPlaying());
		bAllOk &= TestEqual(TEXT("ActiveBeat is WardenRescue"), Director->GetActiveBeat(), EAshfallStoryBeat::WardenRescue);
		bAllOk &= TestEqual(TEXT("OnBeatStarted fired once"), StartCount, 1);
		bAllOk &= TestFalse(TEXT("cannot start overlapping beat while one is playing"), Director->PlaySequenceAsset(TransientSeq, EAshfallStoryBeat::WardenIntro, /*bForce=*/true, 0.f));

		const bool bSkipped = Director->SkipActiveBeat();
		bAllOk &= TestTrue(TEXT("SkipActiveBeat succeeds"), bSkipped);
		bAllOk &= TestFalse(TEXT("IsBeatPlaying becomes false after skip"), Director->IsBeatPlaying());
		bAllOk &= TestTrue(TEXT("WardenRescue recorded as played"), Director->HasPlayedBeat(EAshfallStoryBeat::WardenRescue));
		bAllOk &= TestEqual(TEXT("OnBeatSkipped fired once"), SkipCount, 1);
		bAllOk &= TestEqual(TEXT("OnBeatFinished fired once"), FinishCount, 1);
		bAllOk &= TestTrue(TEXT("OnBeatFinished reported bWasSkipped=true"), bObservedSkippedFlag);
		bAllOk &= TestFalse(TEXT("PlayBeatOnce skips already-played beat"), Director->PlayBeatOnce(EAshfallStoryBeat::WardenRescue, /*bForce=*/true));
	}

	GEngine->DestroyWorldContext(World);
	World->DestroyWorld(false);
	return bAllOk;
}

#endif
