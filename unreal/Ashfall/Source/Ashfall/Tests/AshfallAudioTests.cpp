// Unity MusicMixTests, WorldAtmospherePolishTests (audio mix and footstep null-safety) and CharacterFeelTests'
// footstep coverage translated (Ashfall.Audio.<Unity test name>), plus the rolloff translation and the shipped data.
#include "Tests/AshfallTestHelpers.h"

#if WITH_DEV_AUTOMATION_TESTS

#include "Audio/AshfallAudioMix.h"
#include "Audio/AshfallFootstepModel.h"
#include "Game/AshfallJson.h"
#include "Game/AshfallSessionSubsystem.h"

#include <limits>

namespace AshfallAudioTests
{
	TArray<FString> Clips(int32 N)
	{
		TArray<FString> Out;
		for (int32 I = 0; I < N; ++I) Out.Add(FString::Printf(TEXT("track_%d"), I));
		return Out;
	}

	TSharedPtr<FJsonObject> Data(FAutomationTestBase& Test, const TCHAR* File)
	{
		TSharedPtr<FJsonObject> Root;
		FString Error;
		if (!AshfallJson::LoadObjectFile(AshfallTests::PortData(File), Root, Error)) Test.AddError(FString(File) + TEXT(": ") + Error);
		return Root;
	}
}

using namespace AshfallAudioTests;

// ------------------------------------------------------------------------------------------------ MusicMixTests

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallAudioShuffledOrder, "Ashfall.Audio.ShuffledOrderHoldsEachPlayableTrackOnceAndNeverOpensOnTheAvoidedOne", AshfallTests::Flags)
bool FAshfallAudioShuffledOrder::RunTest(const FString&)
{
	const TArray<FString> C = Clips(6);
	const TArray<FString> List = { C[0], FString(), C[1], C[2], C[3], FString(), C[4], C[5] };
	const TArray<int32> Playable = { 0, 2, 3, 4, 6, 7 };
	for (int32 Seed = 0; Seed < 300; ++Seed)
	{
		const int32 Avoid = Playable[Seed % Playable.Num()];
		FRandomStream R(Seed);
		TArray<int32> Order = FAshfallAudioMix::ShuffledOrder(List, Avoid, R);
		TArray<int32> Sorted = Order;
		Sorted.Sort();
		if (Sorted != Playable) { AddError(FString::Printf(TEXT("seed %d: not each playable once"), Seed)); return false; }
		if (Order[0] == Avoid) { AddError(FString::Printf(TEXT("seed %d: opens on the avoided track"), Seed)); return false; }
	}
	FRandomStream R(1);
	TestEqual(TEXT("empty"), FAshfallAudioMix::ShuffledOrder(TArray<FString>(), 0, R).Num(), 0);
	TestEqual(TEXT("all missing"), FAshfallAudioMix::ShuffledOrder({ FString(), FString() }, 0, R).Num(), 0);
	const TArray<int32> Lone = FAshfallAudioMix::ShuffledOrder({ C[0] }, 0, R);
	TestTrue(TEXT("a lone track still plays"), Lone.Num() == 1 && Lone[0] == 0);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallAudioShuffleRounds, "Ashfall.Audio.ShuffleNeverRepeatsATrackAndPlaysEveryTrackEachRound", AshfallTests::Flags)
bool FAshfallAudioShuffleRounds::RunTest(const FString&)
{
	const TArray<FString> C = Clips(6);
	for (int32 Seed = 0; Seed < 40; ++Seed)
	{
		FRandomStream R(Seed);
		TArray<int32> Order = FAshfallAudioMix::ShuffledOrder(C, -1, R);
		int32 Position = 0, Current = Order[0];
		TSet<int32> Round = { Current };
		for (int32 Step = 1; Step < 600; ++Step)
		{
			const int32 Next = FAshfallAudioMix::AdvanceShuffle(C, Order, Position, Current, R);
			if (Next == Current) { AddError(FString::Printf(TEXT("seed %d step %d: same track twice in a row"), Seed, Step)); return false; }
			if (Next < 0 || Next >= C.Num()) { AddError(TEXT("out of range")); return false; }
			if (Step % C.Num() == 0)
			{
				if (Round.Num() != C.Num()) { AddError(FString::Printf(TEXT("seed %d: a round missed a track"), Seed)); return false; }
				Round.Reset();
			}
			Round.Add(Next);
			Current = Next;
		}
	}
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallAudioShuffleEdges, "Ashfall.Audio.ShuffleHandlesOneTrackNoTracksAndTracksThatDisappear", AshfallTests::Flags)
bool FAshfallAudioShuffleEdges::RunTest(const FString&)
{
	const TArray<FString> C = Clips(3);
	FRandomStream R(7);
	TArray<int32> Order;
	int32 Position = -1;
	TestEqual(TEXT("the only track plays again"), FAshfallAudioMix::AdvanceShuffle({ C[0] }, Order, Position, 0, R), 0);
	Order.Reset(); Position = -1;
	TestEqual(TEXT("missing only"), FAshfallAudioMix::AdvanceShuffle({ FString() }, Order, Position, 0, R), -1);
	Order.Reset(); Position = -1;
	TestEqual(TEXT("none"), FAshfallAudioMix::AdvanceShuffle(TArray<FString>(), Order, Position, 0, R), -1);
	TArray<FString> List = { C[0], C[1], C[2] };
	Order = { 0, 1, 2 }; Position = 0;
	List[1].Reset(); // a clip lost mid-round is skipped
	TestEqual(TEXT("skips the lost clip"), FAshfallAudioMix::AdvanceShuffle(List, Order, Position, 0, R), 2);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallAudioOpeners, "Ashfall.Audio.EachSessionOpensOnADifferentTrackFromTheLast", AshfallTests::Flags)
bool FAshfallAudioOpeners::RunTest(const FString&)
{
	const TArray<FString> C = Clips(6);
	FRandomStream R(11);
	FString Last;
	TSet<FString> Openers;
	for (int32 Session = 0; Session < 200; ++Session)
	{
		const TArray<int32> Order = FAshfallAudioMix::ShuffledOrder(C, FAshfallAudioMix::IndexOfTrack(C, Last), R);
		const FString Name = C[Order[0]];
		if (Name == Last) { AddError(FString::Printf(TEXT("session %d repeats the opener"), Session)); return false; }
		Openers.Add(Name);
		Last = Name;
	}
	TestEqual(TEXT("every track gets to open a session"), Openers.Num(), C.Num());
	TestEqual(TEXT("missing"), FAshfallAudioMix::IndexOfTrack(C, TEXT("missing")), -1);
	TestEqual(TEXT("empty name"), FAshfallAudioMix::IndexOfTrack(C, FString()), -1);
	TestEqual(TEXT("empty list"), FAshfallAudioMix::IndexOfTrack(TArray<FString>(), TEXT("track_0")), -1);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallAudioPlaylist, "Ashfall.Audio.ScenePlaylistKeepsTheOriginalOrderAndAddsTheNewTracksOnce", AshfallTests::Flags)
bool FAshfallAudioPlaylist::RunTest(const FString&)
{
	const TSharedPtr<FJsonObject> Root = Data(*this, TEXT("atmosphere_audio.json"));
	if (!Root) return false;
	const TSharedPtr<FJsonObject> City = AshfallJson::GetObject(Root, TEXT("cityAudio"));
	TArray<FString> Names;
	for (const FString& P : AshfallJson::GetStringArray(City, TEXT("playlist"))) Names.Add(FPaths::GetBaseFilename(P));
	const TCHAR* Original[] = { TEXT("Oasis of Ruins"), TEXT("Dust of the Giants"), TEXT("Dust of Alshain") };
	const TCHAR* Added[] = { TEXT("Lamps of the Water Court"), TEXT("Cairns of the Outer Berms"), TEXT("Quiet of the Old Machines") };
	for (int32 I = 0; I < 3; ++I) TestTrue(TEXT("existing tracks first, in their order"), Names.IsValidIndex(I) && Names[I] == Original[I]);
	for (const TCHAR* T : Added)
	{
		int32 Count = 0;
		for (const FString& N : Names) Count += N == T ? 1 : 0;
		TestEqual(FString(T), Count, 1);
	}
	TestFalse(TEXT("no missing entry"), Names.Contains(FString()));
	TestEqual(TEXT("music source in the Music group"), AshfallJson::GetString(City, TEXT("musicSource")), FString(TEXT("City Audio/City soundtrack")));
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallAudioCombatPlaylist, "Ashfall.Audio.CombatPlaylistDefinesVariedShortTracksAndTransitions", AshfallTests::Flags)
bool FAshfallAudioCombatPlaylist::RunTest(const FString&)
{
	const TSharedPtr<FJsonObject> Root = Data(*this, TEXT("atmosphere_audio.json"));
	if (!Root) return false;
	const TSharedPtr<FJsonObject> City = AshfallJson::GetObject(Root, TEXT("cityAudio"));
	const TArray<FString> Combat = AshfallJson::GetStringArray(City, TEXT("combatPlaylist"));
	TestTrue(TEXT("at least 5 combat tracks"), Combat.Num() >= 5);
	TSet<FString> Unique;
	for (const FString& P : Combat)
	{
		TestFalse(TEXT("non-empty combat entry"), P.IsEmpty());
		TestTrue(P + TEXT(" is wav"), P.EndsWith(TEXT(".wav"), ESearchCase::IgnoreCase));
		Unique.Add(P);
	}
	TestEqual(TEXT("combat tracks are unique"), Unique.Num(), Combat.Num());
	const float FadeIn = AshfallJson::GetNumber(City, TEXT("combatFadeInSeconds"), -1.f);
	const float FadeOut = AshfallJson::GetNumber(City, TEXT("combatFadeOutSeconds"), -1.f);
	const float Cooldown = AshfallJson::GetNumber(City, TEXT("combatCooldownSeconds"), -1.f);
	TestTrue(TEXT("combatFadeInSeconds > 0"), FadeIn > 0.f && FadeIn <= 3.f);
	TestTrue(TEXT("combatFadeOutSeconds > 0"), FadeOut > 0.f);
	TestTrue(TEXT("combatCooldownSeconds > 0"), Cooldown > 0.f);
	return true;
}

// ------------------------------------------------------------------------------------------------ WorldAtmospherePolishTests

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallAudioDuck, "Ashfall.Audio.CityAudioMixDucksForDialogueMenusAndTravel", AshfallTests::Flags)
bool FAshfallAudioDuck::RunTest(const FString&)
{
	TestEqual(TEXT("play"), FAshfallAudioMix::TargetMusicDuck(TEXT("Play"), .65f, .4f), 1.f);
	TestEqual(TEXT("dialogue"), FAshfallAudioMix::TargetMusicDuck(TEXT("Dialogue"), .65f, .4f), .65f, 1e-4f);
	TestEqual(TEXT("stash"), FAshfallAudioMix::TargetMusicDuck(TEXT("Stash"), .65f, .4f), .65f, 1e-4f);
	TestEqual(TEXT("rest"), FAshfallAudioMix::TargetMusicDuck(TEXT("Rest"), .65f, .4f), .65f, 1e-4f);
	TestEqual(TEXT("map"), FAshfallAudioMix::TargetMusicDuck(TEXT("Map"), .65f, .4f), .65f, 1e-4f);
	TestEqual(TEXT("grid"), FAshfallAudioMix::TargetMusicDuck(TEXT("Grid"), .65f, .4f), .4f, 1e-4f);
	// Port: the session's modals map onto the Unity state names.
	TestEqual(TEXT("modal None is Play"), FAshfallAudioMix::UnityStateName(EAshfallModal::None), FString(TEXT("Play")));
	TestEqual(TEXT("modal Shop"), FAshfallAudioMix::TargetMusicDuck(FAshfallAudioMix::UnityStateName(EAshfallModal::Shop), .65f, .4f), .65f, 1e-4f);
	TestEqual(TEXT("modal Paused"), FAshfallAudioMix::TargetMusicDuck(FAshfallAudioMix::UnityStateName(EAshfallModal::Paused), .65f, .4f), .65f, 1e-4f);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallAudioAttack, "Ashfall.Audio.CityAudioMixDucksFasterThanItRecoversAndUsesEqualPowerCrossfade", AshfallTests::Flags)
bool FAshfallAudioAttack::RunTest(const FString&)
{
	const float AfterAttack = FAshfallAudioMix::StepDuck(1.f, .5f, .2f, .45f, 1.6f);
	const float AfterRelease = FAshfallAudioMix::StepDuck(.5f, 1.f, .2f, .45f, 1.6f);
	TestTrue(TEXT("attack is faster than release"), 1.f - AfterAttack > AfterRelease - .5f);
	for (float T : { 0.f, .25f, .5f, .75f, 1.f })
	{
		float O = 0, I = 0;
		FAshfallAudioMix::EqualPowerCrossfade(T, O, I);
		TestEqual(FString::Printf(TEXT("constant power at t=%.2f"), T), O * O + I * I, 1.f, 1e-4f);
	}
	TestEqual(TEXT("NaN current snaps to target"), FAshfallAudioMix::StepDuck(std::numeric_limits<float>::quiet_NaN(), .65f, .1f, .45f, 1.6f), .65f);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallAudioSkipNull, "Ashfall.Audio.CityAudioMixSkipsNullPlaylistEntries", AshfallTests::Flags)
bool FAshfallAudioSkipNull::RunTest(const FString&)
{
	const TArray<FString> List = { TEXT("track_a"), FString(), TEXT("track_b"), FString() };
	TestEqual(TEXT("0 -> 2"), FAshfallAudioMix::NextPlayableTrack(List, 0), 2);
	TestEqual(TEXT("2 -> 0"), FAshfallAudioMix::NextPlayableTrack(List, 2), 0);
	TestEqual(TEXT("none"), FAshfallAudioMix::NextPlayableTrack({ FString(), FString() }, 0), -1);
	TestEqual(TEXT("empty"), FAshfallAudioMix::NextPlayableTrack(TArray<FString>(), 0), -1);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallAudioFootNull, "Ashfall.Audio.FootstepAudioHandlesMissingMotorAndEmptyMapsSafely", AshfallTests::Flags)
bool FAshfallAudioFootNull::RunTest(const FString&)
{
	FAshfallFootstepModel M;
	M.DefaultSurface = EAshfallFootSurface::Concrete;
	TestTrue(TEXT("no names -> default"), M.SurfaceAt(TArray<FString>(), FVector::ZeroVector) == EAshfallFootSurface::Concrete);
	TestTrue(TEXT("empty variety map -> default"), M.VarietySurface(FVector::ZeroVector) == EAshfallFootSurface::Concrete);
	TestTrue(TEXT("empty Berms map -> sand"), M.BermsSurface(FVector::ZeroVector) == EAshfallFootSurface::Sand);
	TestTrue(TEXT("no boxes -> default"), M.SurfaceFromBoxes(FVector::ZeroVector) == EAshfallFootSurface::Concrete);
	EAshfallFootSurface Used;
	const FAshfallFootstepSet* Set = nullptr;
	TestNull(TEXT("no sets -> silent"), M.Clips(EAshfallFootSurface::Metal, 0, Used, Set));
	return true;
}

// ------------------------------------------------------------------------------------------------ CharacterFeelTests (footsteps)

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallAudioFootCoverage, "Ashfall.Audio.PlayerFootstepsCoverEverySurfaceAndReplaceTheDistanceCadence", AshfallTests::Flags)
bool FAshfallAudioFootCoverage::RunTest(const FString&)
{
	const TSharedPtr<FJsonObject> Root = Data(*this, TEXT("atmosphere_footsteps.json"));
	FAshfallFootstepModel M;
	FString Error;
	if (!M.LoadJson(Root, Error)) { AddError(Error); return false; }
	for (int32 I = 0; I < static_cast<int32>(EAshfallFootSurface::Count); ++I)
	{
		const EAshfallFootSurface S = static_cast<EAshfallFootSurface>(I);
		const FAshfallFootstepSet* Set = M.Find(S);
		const FString N = FAshfallFootstepModel::SurfaceName(S);
		if (!TestNotNull(N + TEXT(" set"), Set)) continue;
		TestTrue(N + TEXT(" walk variants >= 8"), Set->Walk.Num() >= 8);
		TestTrue(N + TEXT(" run variants >= 8"), Set->Run.Num() >= 8);
		for (const FString& C : Set->Walk) TestFalse(N + TEXT(" missing clip"), C.IsEmpty());
	}
	TestEqual(TEXT("Berms map size"), M.BermsSurfaces.Num(), M.BermsWidth * M.BermsHeight);
	TSet<uint8> Distinct(M.BermsSurfaces);
	TestTrue(TEXT("Berms map holds sand and gravel"), Distinct.Num() >= 2);
	TestEqual(TEXT("variety map size"), M.VarietySurfaces.Num(), M.VarietyWidth * M.VarietyHeight);
	TestTrue(TEXT("player steps not too loud"), M.Volume < .8f);
	TestTrue(TEXT("foot bones"), M.LeftFootBone == TEXT("LeftFoot") && M.RightFootBone == TEXT("RightFoot"));
	// The concrete apron by path (mesh colliders keep their Unity path) and by the primitive box table.
	TestTrue(TEXT("apron by name"), M.SurfaceAtPath(TEXT("Outer Berms/Warden training range/Concrete apron"), FVector::ZeroVector) == EAshfallFootSurface::Concrete);
	TestTrue(TEXT("primitive collider boxes exported"), M.Boxes.Num() > 100);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallAudioFootRules, "Ashfall.Audio.FootstepSurfacesFollowUnityRuleOrder", AshfallTests::Flags)
bool FAshfallAudioFootRules::RunTest(const FString&)
{
	const TSharedPtr<FJsonObject> Root = Data(*this, TEXT("atmosphere_footsteps.json"));
	FAshfallFootstepModel M;
	FString Error;
	if (!M.LoadJson(Root, Error)) { AddError(Error); return false; }
	// Leaf first, then parents (Unity walks transform.parent); the first matching rule wins.
	TestTrue(TEXT("crate on a porch is wood"), M.SurfaceAtPath(TEXT("Shop/porch/crate stack"), FVector::ZeroVector) == EAshfallFootSurface::Wood);
	TestTrue(TEXT("porch is stone"), M.SurfaceAtPath(TEXT("AuthoredWorld/COL_BLD_general_porch"), FVector::ZeroVector) == EAshfallFootSurface::Stone);
	TestTrue(TEXT("sibling suffix ignored"), M.SurfaceAtPath(TEXT("Yard/Hesco#2"), FVector::ZeroVector) == EAshfallFootSurface::Sand);
	TestTrue(TEXT("unmatched -> default"), M.SurfaceAtPath(TEXT("Nothing/Here"), FVector::ZeroVector) == M.DefaultSurface);
	// Berms ground reads the baked map: every map cell is a valid surface and a known gravel cell reads back.
	int32 GravelIndex = M.BermsSurfaces.IndexOfByKey(uint8(EAshfallFootSurface::Gravel));
	if (GravelIndex != INDEX_NONE)
	{
		const int32 X = GravelIndex % M.BermsWidth, Y = GravelIndex / M.BermsWidth;
		const FVector P(M.BermsRect.X + (X + .5f) / (M.BermsRect.Z * M.BermsWidth), 0, M.BermsRect.Y + (Y + .5f) / (M.BermsRect.W * M.BermsHeight));
		TestTrue(TEXT("gravel road cell"), M.SurfaceAtPath(TEXT("Outer Berms/Berms ground"), P) == EAshfallFootSurface::Gravel);
	}
	// Variety colliders match "parent/child".
	TestTrue(TEXT("variety key"), M.VarietyColliders.Contains(TEXT("berms expanse/ground")));
	// No immediate repeats.
	FRandomStream R(3);
	int32 Last = -1;
	for (int32 I = 0; I < 200; ++I)
	{
		const int32 Idx = M.PickIndex(EAshfallFootSurface::Gravel, 0, 11, R);
		if (Idx == Last) { AddError(TEXT("repeat")); break; }
		Last = Idx;
	}
	// Fallback: land on a surface without land clips uses its run clips.
	EAshfallFootSurface Used;
	const FAshfallFootstepSet* Set = nullptr;
	TestNotNull(TEXT("land clips or fallback"), M.Clips(EAshfallFootSurface::Wood, 2, Used, Set));
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallAudioFootContact, "Ashfall.Audio.FootContactStepsOncePerPlantAndLandsAfterAFall", AshfallTests::Flags)
bool FAshfallAudioFootContact::RunTest(const FString&)
{
	FAshfallFootstepModel M;
	M.ContactHeight = .165f; M.LiftHeight = .21f; M.MinInterval = .18f; M.MoveThreshold = .25f; M.LandingAirTime = .28f;
	FAshfallFootContact C;
	bool bRun = false;
	float Land = 1.f;
	int32 Steps = 0;
	float Now = 0.f;
	// Walk: feet alternate between 0.05 m and 0.3 m every 0.35 s for 10 s -> about one step per plant.
	for (int32 I = 0; I < 600; ++I)
	{
		Now += 1.f / 60.f;
		const float Phase = FMath::Fmod(Now, .7f) / .7f;
		const float L = Phase < .5f ? .05f : .3f, R = Phase < .5f ? .3f : .05f;
		if (C.Update(M, Now, 1.f / 60.f, true, true, 1.6f, L, R, bRun, Land) == FAshfallFootContact::EEvent::Step) ++Steps;
	}
	TestTrue(FString::Printf(TEXT("about 28 steps in 10 s (%d)"), Steps), Steps >= 26 && Steps <= 30);
	// Standing still: no steps.
	int32 Idle = 0;
	for (int32 I = 0; I < 120; ++I) { Now += 1.f / 60.f; Idle += C.Update(M, Now, 1.f / 60.f, true, true, 0.f, .05f, .05f, bRun, Land) != FAshfallFootContact::EEvent::None; }
	TestEqual(TEXT("no steps standing"), Idle, 0);
	// A 0.6 s fall lands once with a louder scale.
	for (int32 I = 0; I < 36; ++I) { Now += 1.f / 60.f; C.Update(M, Now, 1.f / 60.f, false, true, 0.f, .5f, .5f, bRun, Land); }
	Now += 1.f / 60.f;
	TestTrue(TEXT("lands"), C.Update(M, Now, 1.f / 60.f, true, true, 0.f, .05f, .05f, bRun, Land) == FAshfallFootContact::EEvent::Land);
	TestTrue(TEXT("land scale"), Land > .6f && Land <= 1.f);
	// Out of play (a menu): nothing.
	TestTrue(TEXT("menus silence steps"), C.Update(M, Now + 1.f, .1f, true, false, 3.f, .05f, .3f, bRun, Land) == FAshfallFootContact::EEvent::None);
	// The Unreal rig plants its ankle 0.14 m up and swings 10 cm: thresholds follow the planted height.
	FAshfallFootContact H;
	int32 HighSteps = 0;
	float Now2 = 0.f;
	for (int32 I = 0; I < 600; ++I)
	{
		Now2 += 1.f / 60.f;
		const float Phase = FMath::Fmod(Now2, .7f) / .7f;
		const float L = Phase < .5f ? .14f : .24f, R = Phase < .5f ? .24f : .14f;
		HighSteps += H.Update(M, Now2, 1.f / 60.f, true, true, 1.6f, L, R, bRun, Land) == FAshfallFootContact::EEvent::Step;
	}
	TestTrue(FString::Printf(TEXT("planted at 0.14 m still steps (%d)"), HighSteps), HighSteps >= 26 && HighSteps <= 30);
	// A rig whose feet barely move falls back to the distance cadence.
	FAshfallFootContact Flat;
	int32 FlatSteps = 0;
	for (int32 I = 0; I < 600; ++I) FlatSteps += Flat.Update(M, I / 60.f, 1.f / 60.f, true, true, 1.6f, .145f, .149f, bRun, Land) == FAshfallFootContact::EEvent::Step;
	TestTrue(FString::Printf(TEXT("flat feet use the cadence (%d)"), FlatSteps), FlatSteps >= 14 && FlatSteps <= 17);
	// No foot bones: the distance cadence (0.95 m walk stride).
	FAshfallFootContact D;
	int32 Cadence = 0;
	for (int32 I = 0; I < 600; ++I) Cadence += D.Update(M, I / 60.f, 1.f / 60.f, true, true, 1.6f, -1.f, -1.f, bRun, Land) == FAshfallFootContact::EEvent::Step;
	TestTrue(FString::Printf(TEXT("16 m at 0.95 m strides (%d)"), Cadence), Cadence >= 16 && Cadence <= 17);
	return true;
}

// ------------------------------------------------------------------------------------------------ rolloff

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallAudioRolloff, "Ashfall.Audio.UnityRolloffTranslatesToUnrealAttenuation", AshfallTests::Flags)
bool FAshfallAudioRolloff::RunTest(const FString&)
{
	// Market murmur: linear, 4 .. 22 m, 3D.
	const FAshfallAttenuationPlan Lin = FAshfallAttenuationPlan::FromUnity(EAshfallRolloff::Linear, 4, 22, 1, {});
	TestTrue(TEXT("spatial"), Lin.bSpatial && Lin.bLinear);
	TestEqual(TEXT("inner 400 cm"), Lin.InnerRadius, 400.f, .01f);
	TestEqual(TEXT("falloff 1800 cm"), Lin.FalloffDistance, 1800.f, .01f);
	for (float D : { 0.f, 3.f, 4.f, 10.f, 13.f, 21.f, 22.f, 40.f })
	{
		TestEqual(FString::Printf(TEXT("linear gain at %.0f m"), D), Lin.GainAt(D), FAshfallAttenuationPlan::UnityGain(EAshfallRolloff::Linear, 4, 22, {}, D), .01f);
	}
	// Logarithmic, 3 .. 25 m: Min/d inside the falloff.
	const FAshfallAttenuationPlan Log = FAshfallAttenuationPlan::FromUnity(EAshfallRolloff::Logarithmic, 3, 25, 1, {});
	for (float D : { 2.f, 3.f, 5.f, 8.f, 12.f, 20.f, 24.f })
	{
		TestEqual(FString::Printf(TEXT("log gain at %.0f m"), D), Log.GainAt(D), FAshfallAttenuationPlan::UnityGain(EAshfallRolloff::Logarithmic, 3, 25, {}, D), .03f);
	}
	// Custom curve over distance / max.
	const TArray<FVector2f> Curve = { FVector2f(0, 1), FVector2f(.5f, .8f), FVector2f(1, 0) };
	const FAshfallAttenuationPlan Cus = FAshfallAttenuationPlan::FromUnity(EAshfallRolloff::Custom, 1, 20, 1, Curve);
	TestEqual(TEXT("custom at 10 m"), Cus.GainAt(10), .8f, .01f);
	TestEqual(TEXT("custom at 15 m"), Cus.GainAt(15), .4f, .01f);
	// 2D sources do not attenuate.
	const FAshfallAttenuationPlan Flat = FAshfallAttenuationPlan::FromUnity(EAshfallRolloff::Linear, 2, 16, 0, {});
	TestFalse(TEXT("2D"), Flat.bSpatial);
	TestEqual(TEXT("2D gain"), Flat.GainAt(100), 1.f);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallAudioSources, "Ashfall.Audio.EveryPlacedSourceIsAccountedFor", AshfallTests::Flags)
bool FAshfallAudioSources::RunTest(const FString&)
{
	const TSharedPtr<FJsonObject> Root = Data(*this, TEXT("atmosphere_audio.json"));
	if (!Root) return false;
	int32 WithoutClip = 0, Unexplained = 0;
	for (const TSharedPtr<FJsonObject>& S : AshfallJson::GetObjectArray(Root, TEXT("sources")))
	{
		if (!AshfallJson::GetString(S, TEXT("clip")).IsEmpty()) continue;
		++WithoutClip;
		// A source without a clip is a one-shot voice of a script; the export names that script.
		if (AshfallJson::GetObjectArray(S, TEXT("usedBy")).Num() == 0 && AshfallJson::GetBool(S, TEXT("activeInHierarchy"), true))
		{
			++Unexplained;
			AddInfo(TEXT("no script plays ") + AshfallJson::GetString(S, TEXT("path")));
		}
	}
	TestTrue(TEXT("sources without a clip exist (script one-shots)"), WithoutClip > 0);
	TestTrue(FString::Printf(TEXT("active sources without a clip and without a script (%d)"), Unexplained), Unexplained == 0);
	return true;
}

#endif
