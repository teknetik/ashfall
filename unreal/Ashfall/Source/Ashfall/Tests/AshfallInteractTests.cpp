// Ashfall.Interact.* and Ashfall.Photo.*: the world interactions' rules without a world (Interact/AshfallInteractRules,
// Interact/AshfallInteractData). Translations of Unity Edit Mode tests:
//   LatticeTerminalTests.PureLogicEnforcesKeyGatingPermanentUnlockAndCombatLock (whole),
//   LatticeTerminalTests.TwoWayFastTravelResolvesTargetsAndMovesPlayerBetweenWardAndWaystation (its pure resolution half),
//   LatticeTerminalTests.SaveRestorePersistsTerminalsAndContinueWakesAtLastUnlockedTerminal (ResolveWakeTerminalId half),
//   OpeningPacingTests.PackDropRules (whole),
//   HomeJournalHotbarTests.SceneHasTheLeasedHomeWiredOnTheSouthWall (against interact.json, the scene export),
//   ShowcaseCameraTests.FreeCameraStaysNearTheColonistAndMovesAtTheSetSpeed and CaptureNamesNeverOverwrite (whole).
// Added (no Unity test): the HomeDoor swing, the reach conversion and the Lattice Jack point.
// The scene-bound halves (live terminal, engaged droid, two-way teleport, Continue at the terminal) are covered by
// Tools/qa/check_interact.py in the running game.
#include "Tests/AshfallTestHelpers.h"

#if WITH_DEV_AUTOMATION_TESTS

#include "Game/AshfallGameTypes.h"
#include "Interact/AshfallBermsWorldData.h"
#include "Interact/AshfallInteractData.h"
#include "Interact/AshfallInteractRules.h"
#include "Misc/Paths.h"

using namespace AshfallLatticeTerminal;

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallInteractTerminalLogicTest, "Ashfall.Interact.LatticeTerminal.PureLogicEnforcesKeyGatingPermanentUnlockAndCombatLock", AshfallTests::Flags)
bool FAshfallInteractTerminalLogicTest::RunTest(const FString& Parameters)
{
	FString Msg;
	// Combat lock overrides everything.
	TestTrue(TEXT("engaged, locked"), EvaluateInteraction(false, true, true, Msg) == EOutcome::CombatBlocked);
	TestEqualSensitive(TEXT("blocked message"), Msg, FString(CombatBlockedMessage));
	TestTrue(TEXT("engaged, unlocked"), EvaluateInteraction(true, false, true, Msg) == EOutcome::CombatBlocked);
	FString Blocked;
	TestFalse(TEXT("cannot use while engaged"), CanUseTerminal(true, Blocked));
	TestEqualSensitive(TEXT("reason"), Blocked, FString(CombatBlockedMessage));
	TestTrue(TEXT("can use when clear"), CanUseTerminal(false, Blocked));
	TestTrue(TEXT("no reason"), Blocked.IsEmpty());
	// Locked without key -> MissingKey.
	TestTrue(TEXT("missing key"), EvaluateInteraction(false, false, false, Msg) == EOutcome::MissingKey);
	TestTrue(TEXT("names the key"), Msg.Contains(TEXT("Warden Relay Key")));
	// Locked with key -> Unlocked.
	TestTrue(TEXT("unlocks"), EvaluateInteraction(false, true, false, Msg) == EOutcome::Unlocked);
	TestTrue(TEXT("permanently online"), Msg.Contains(TEXT("permanently online")));
	// Once unlocked, key is no longer required -> Online.
	TestTrue(TEXT("online"), EvaluateInteraction(true, false, false, Msg) == EOutcome::Online);
	TestTrue(TEXT("no message"), Msg.IsEmpty());
	// Prompts (LatticeTerminalLogic.PromptText).
	TestEqualSensitive(TEXT("locked prompt"), PromptText(false, false, false), FString(TEXT("E · Lattice Terminal (Requires Warden Relay Key)")));
	TestEqualSensitive(TEXT("key prompt"), PromptText(false, true, false), FString(TEXT("E · Bring Lattice Terminal Online (Warden Relay Key)")));
	TestEqualSensitive(TEXT("armed prompt"), PromptText(true, false, true), FString(TEXT("E · Fast Travel to Ward (Lattice Jack)")));
	TestEqualSensitive(TEXT("online prompt"), PromptText(true, false, false, TEXT("Waystation Lattice Relay")), FString(TEXT("E · Waystation Lattice Relay (Save & Fast Travel)")));
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallInteractTerminalTargetsTest, "Ashfall.Interact.LatticeTerminal.TwoWayFastTravelResolvesTargets", AshfallTests::Flags)
bool FAshfallInteractTerminalTargetsTest::RunTest(const FString& Parameters)
{
	TArray<FAshfallTravelNode> Catalog;
	FAshfallTravelNode A; A.Id = TEXT("sector_a"); A.Name = TEXT("Sector A"); A.Description = TEXT("a");
	Catalog.Add(A);
	const TArray<FTravelTarget> Locked = ResolveWardJackDestinations(Catalog, {});
	TestEqual(TEXT("catalog only"), Locked.Num(), 1);
	TestFalse(TEXT("no fast-travel target while locked"), Locked.ContainsByPredicate([](const FTravelTarget& T) { return T.bFastTravel; }));
	const TArray<FTravelTarget> Unlocked = ResolveWardJackDestinations(Catalog, { TEXT("berms_mid"), TEXT("berms_mid"), TEXT("") });
	TestEqual(TEXT("one relay, no duplicates"), Unlocked.Num(), 2);
	const FTravelTarget* Way = Unlocked.FindByPredicate([](const FTravelTarget& T) { return T.TerminalId == TEXT("berms_mid"); });
	if (TestNotNull(TEXT("waystation target"), Way))
	{
		TestTrue(TEXT("fast travel"), Way->bFastTravel);
		TestEqualSensitive(TEXT("id"), Way->Id, FString(TEXT("terminal:berms_mid")));
		TestEqualSensitive(TEXT("label"), Way->Name, FString(WaystationGridLabel));
	}
	const TArray<FTravelTarget> Other = ResolveWardJackDestinations({}, { TEXT("east_post") }, { { TEXT("east_post"), TEXT("East Post Relay") } });
	TestEqualSensitive(TEXT("other label"), Other[0].Name, FString(TEXT("Outer Berms · East Post Relay")));
	const FTravelTarget Return = ResolveTerminalReturnTarget();
	TestEqualSensitive(TEXT("return id"), Return.Id, FString(WardJackDestinationId));
	TestTrue(TEXT("return is travel"), Return.bFastTravel);
	TestEqualSensitive(TEXT("parse"), ParseTerminalDestinationId(TEXT("terminal:berms_mid")), FString(TEXT("berms_mid")));
	TestTrue(TEXT("parse rejects a sector"), ParseTerminalDestinationId(TEXT("sector_a")).IsEmpty());
	TestTrue(TEXT("parse rejects an empty id"), ParseTerminalDestinationId(TEXT("terminal:")).IsEmpty());
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallInteractWakeTerminalTest, "Ashfall.Interact.LatticeTerminal.ContinueWakesOnlyAtAnUnlockedTerminal", AshfallTests::Flags)
bool FAshfallInteractWakeTerminalTest::RunTest(const FString& Parameters)
{
	TestTrue(TEXT("legacy save: nothing unlocked"), ResolveWakeTerminalId(TEXT("berms_mid"), {}).IsEmpty());
	TestEqualSensitive(TEXT("unlocked"), ResolveWakeTerminalId(TEXT("berms_mid"), { TEXT("berms_mid") }), FString(TEXT("berms_mid")));
	TestTrue(TEXT("case-sensitive"), ResolveWakeTerminalId(TEXT("Berms_Mid"), { TEXT("berms_mid") }).IsEmpty());
	TestTrue(TEXT("no last terminal"), ResolveWakeTerminalId(FString(), { TEXT("berms_mid") }).IsEmpty());
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallInteractPackDropRulesTest, "Ashfall.Interact.PackDropRules", AshfallTests::Flags)
bool FAshfallInteractPackDropRulesTest::RunTest(const FString& Parameters)
{
	const TMap<FName, int32> Now = { { FName(TEXT("scrap_alloy")), 2 }, { FName(TEXT("medkit")), 1 } };
	TestTrue(TEXT("a pickup adds"), AshfallPackDropRules::Adds(Now, { { FName(TEXT("scrap_alloy")), 3 }, { FName(TEXT("medkit")), 1 } }));
	TestFalse(TEXT("using a medkit does not"), AshfallPackDropRules::Adds(Now, { { FName(TEXT("scrap_alloy")), 2 } }));
	TestTrue(TEXT("a new item adds"), AshfallPackDropRules::Adds(Now, { { FName(TEXT("scrap_alloy")), 2 }, { FName(TEXT("medkit")), 1 }, { FName(TEXT("copper_filament")), 1 } }));
	TestTrue(TEXT("can set down"), AshfallPackDropRules::Refusal(true, true, true, true).IsEmpty());
	TestTrue(TEXT("walls"), AshfallPackDropRules::Refusal(true, true, false, true).Contains(TEXT("walls")));
	TestTrue(TEXT("no pack"), AshfallPackDropRules::Refusal(true, false, true, true).Contains(TEXT("no pack")));
	TestEqualSensitive(TEXT("busy"), AshfallPackDropRules::Refusal(false, true, true, true), FString(TEXT("busy")));
	TestEqualSensitive(TEXT("dead is busy"), AshfallPackDropRules::Refusal(true, true, true, false), FString(TEXT("busy")));
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallInteractHomeDoorTest, "Ashfall.Interact.HomeDoor.OpensForTheTenantAndClosesBehind", AshfallTests::Flags)
bool FAshfallInteractHomeDoorTest::RunTest(const FString& Parameters)
{
	FAshfallHomeDoorModel D;
	D.ClosedYaw = 0.f; D.OpenYaw = -176.f; D.DegreesPerSecond = 170.f;
	// Locked: E says who holds the roll; the door never moves and the leaf blocks.
	TestEqual(TEXT("locked: no cue"), D.Step(true, .5f), 0);
	TestEqual(TEXT("locked: shut"), D.OpenFraction, 0.f);
	TestTrue(TEXT("locked: leaf blocks"), D.LeafBlocks());
	// Leased and near: opens over |open - closed| / degreesPerSecond seconds (176 / 170 = 1.035 s).
	D.bLocked = false;
	TestEqual(TEXT("open cue"), D.Step(true, .1f), 1);
	TestTrue(TEXT("partly open, still blocks"), D.OpenFraction > 0.f && D.LeafBlocks());
	for (int32 I = 0; I < 12; ++I) D.Step(true, .1f);
	TestEqual(TEXT("fully open"), D.OpenFraction, 1.f);
	TestFalse(TEXT("leaf parked: no collision"), D.LeafBlocks());
	TestTrue(TEXT("open yaw (parks flat)"), FMath::IsNearlyEqual(D.Yaw(), -176.f, .01f));
	// The player walks away: closes, with the close cue once.
	TestEqual(TEXT("close cue"), D.Step(false, .1f), -1);
	TestEqual(TEXT("no repeat cue"), D.Step(false, .1f), 0);
	for (int32 I = 0; I < 12; ++I) D.Step(false, .1f);
	TestEqual(TEXT("shut again"), D.OpenFraction, 0.f);
	TestTrue(TEXT("closed yaw"), FMath::IsNearlyEqual(D.Yaw(), 0.f, .01f));
	// LerpAngle takes the short way round.
	TestTrue(TEXT("short way"), FMath::IsNearlyEqual(AshfallInteractRules::LerpAngle(170.f, -170.f, .5f), 180.f, .01f));
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallInteractReachTest, "Ashfall.Interact.ReachMatchesUnity3DDistance", AshfallTests::Flags)
bool FAshfallInteractReachTest::RunTest(const FString& Parameters)
{
	// WorldInteractable.Nearest: Vector3.Distance(item, feet) <= range. The locker at 1.5 m over a 0.5 m floor, range 1.6.
	TestTrue(TEXT("level"), FMath::IsNearlyEqual(AshfallInteractRules::HorizontalReach(1.6f, 0.f), 1.6f, 1e-4f));
	TestTrue(TEXT("one metre up"), FMath::IsNearlyEqual(AshfallInteractRules::HorizontalReach(1.6f, 1.f), FMath::Sqrt(1.56f), 1e-4f));
	TestEqual(TEXT("out of reach vertically"), AshfallInteractRules::HorizontalReach(1.6f, 1.7f), 0.f);
	TestTrue(TEXT("inside the box"), AshfallInteractRules::InsideBox(FVector(1, 1, 0), FVector(0, 1.2, 0), FVector(5.8, 2.3, 2.2)));
	TestFalse(TEXT("outside the box"), AshfallInteractRules::InsideBox(FVector(0, 1.2, 1.2), FVector(0, 1.2, 0), FVector(5.8, 2.3, 2.2)));
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallInteractSceneHomeTest, "Ashfall.Interact.SceneHasTheLeasedHomeWiredOnTheSouthWall", AshfallTests::Flags)
bool FAshfallInteractSceneHomeTest::RunTest(const FString& Parameters)
{
	FAshfallInteractData D;
	if (!TestTrue(TEXT("interact.json loads (port/tools/interact/export_interact.py)"), D.LoadFile(FAshfallInteractData::DefaultPath()))) return false;
	TestTrue(TEXT("the rust container on the south wall"), FVector::Dist(D.HomeRoot.Position, FVector(27.5, 0, -41.4)) < .6);
	TestEqual(TEXT("lease price"), D.LeasePrice, 40);
	TestEqual(TEXT("locker stacks"), D.LockerSlots, 60);
	TestTrue(TEXT("door"), D.Door.bValid);
	TestTrue(TEXT("leaf"), D.Leaf.bValid && !D.LeafMesh.IsEmpty());
	TestTrue(TEXT("leaf collider"), !D.LeafColliderSize.IsNearlyZero());
	TestTrue(TEXT("locked prompt"), D.DoorLocked.Pose.bValid);
	TestTrue(TEXT("locker"), D.Locker.Pose.bValid);
	TestTrue(TEXT("bunk"), D.Bunk.Pose.bValid);
	TestTrue(TEXT("locker point"), D.LockerPoint.bValid);
	TestTrue(TEXT("wake point"), D.WakePoint.bValid);
	TestTrue(TEXT("locker is not the bunk"), !D.Locker.Pose.Position.Equals(D.Bunk.Pose.Position));
	TestTrue(TEXT("open yaw parks the leaf flat"), FMath::IsNearlyEqual(D.OpenYaw, -176.f, .01f));
	TestTrue(TEXT("confine zone"), D.Zone.bValid);
	const FVector Local = D.Zone.Rotation.Inverse().RotateVector(D.WakePoint.Position + FVector(0, D.ChestHeight, 0) - D.Zone.Position) - D.ZoneCenter;
	TestTrue(TEXT("the wake point is inside the confined interior"), FMath::Abs(Local.X) <= D.ZoneSize.X / 2 && FMath::Abs(Local.Z) <= D.ZoneSize.Z / 2);
	// Ward's Lattice Jack and the Outer Berms relay (GameSession.latticePoint, LatticeTerminal).
	TestTrue(TEXT("lattice point"), D.LatticePoint.bValid && FVector::Dist(D.LatticePoint.Position, FVector(0, .5, 34.45)) < .05);
	TestTrue(TEXT("lattice range 3.15"), FMath::IsNearlyEqual(D.LatticeRange, 3.15f, 1e-3f));
	const FAshfallInteractTerminal* Relay = D.Terminals.FindByPredicate([](const FAshfallInteractTerminal& T) { return T.TerminalId == TEXT("berms_mid"); });
	if (TestNotNull(TEXT("the waystation relay"), Relay))
	{
		TestEqualSensitive(TEXT("key"), Relay->RequiredKeyId, FString(DefaultKeyId));
		TestTrue(TEXT("wake point"), Relay->Wake.bValid);
	}
	const FAshfallInteractStation* Brann = D.Stations.FindByPredicate([](const FAshfallInteractStation& S) { return S.Path == TEXT("Salvage shop interior/Workbench station"); });
	if (TestNotNull(TEXT("Brann's workbench"), Brann)) TestEqualSensitive(TEXT("station"), Brann->StationId, FString(TEXT("station_field_fabricator")));
	TestTrue(TEXT("pack reach"), FMath::IsNearlyEqual(D.PackReach, 3.5f, 1e-3f));
	TestEqual(TEXT("photo supersample"), D.PhotoSupersample, 2);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallPhotoFlightTest, "Ashfall.Photo.FreeCameraStaysNearTheColonistAndMovesAtTheSetSpeed", AshfallTests::Flags)
bool FAshfallPhotoFlightTest::RunTest(const FString& Parameters)
{
	using namespace AshfallPhotoFlight;
	const FVector Anchor(5, 1.5, 5);
	TestTrue(TEXT("within reach unchanged"), ClampToAnchor(Anchor, Anchor + FVector(3, 0, 0), 15).Equals(Anchor + FVector(3, 0, 0)));
	const FVector Far = ClampToAnchor(Anchor, Anchor + FVector(30, 40, 0), 15);
	TestTrue(TEXT("clamped to 15 m"), FMath::IsNearlyEqual(float(FVector::Dist(Far, Anchor)), 15.f, 1e-4f));
	const FVector Step = Displacement(0.f, 0.f, FVector2D(1, 1), 1, 3, .5f);
	TestTrue(TEXT("diagonal input is not faster"), FMath::IsNearlyEqual(float(Step.Size()), 1.5f, 1e-4f));
	TestEqual(TEXT("fast"), Speed(3, true, false), 12.f);
	TestEqual(TEXT("slow"), Speed(3, false, true), .75f);
	TestTrue(TEXT("wrap pitch"), FMath::IsNearlyEqual(WrapPitch(350), -10.f, 1e-4f));
	// Forward follows the view: yaw 90 looks along Unity +X, pitch 30 looks down.
	const FVector Fwd = Displacement(90.f, 30.f, FVector2D(0, 1), 0, 1, 1);
	TestTrue(TEXT("yaw 90 is +X"), Fwd.X > .8 && FMath::Abs(Fwd.Z) < 1e-4);
	TestTrue(TEXT("positive pitch goes down"), Fwd.Y < -.4);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallPhotoFilesTest, "Ashfall.Photo.CaptureNamesNeverOverwrite", AshfallTests::Flags)
bool FAshfallPhotoFilesTest::RunTest(const FString& Parameters)
{
	using namespace AshfallPhotoFiles;
	TSet<FString> Taken;
	const FDateTime When(2026, 11, 19, 14, 3, 22);
	const FString A = Stem(TEXT("/pics"), When, 2, [&](const FString& P) { return Taken.Contains(P); });
	TestTrue(TEXT("stem"), A.EndsWith(TEXT("Ashfall_20261119_140322")));
	Taken.Add(SupersampledPath(A, 2));
	const FString B = Stem(TEXT("/pics"), When, 2, [&](const FString& P) { return Taken.Contains(P); });
	TestTrue(TEXT("a second shot in the same second"), B != A && B.EndsWith(TEXT("-2")));
	TestTrue(TEXT("supersampled name"), SupersampledPath(B, 2).EndsWith(TEXT("-2_2x.png")));
	TestTrue(TEXT("default folder"), DefaultFolder().EndsWith(TEXT("Pictures/Ashfall")));
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallInteractBermsWorldExportTest, "Ashfall.Interact.BermsWorldJsonLoadsAllRemainingInteractables", AshfallTests::Flags)
bool FAshfallInteractBermsWorldExportTest::RunTest(const FString& Parameters)
{
	FAshfallBermsWorldData B;
	if (!TestTrue(TEXT("berms_world.json loads"), B.LoadFile(FAshfallBermsWorldData::DefaultPath()))) return false;
	TestEqual(TEXT("slates"), B.Slates.Num(), 6);
	TestEqual(TEXT("cairns"), B.Cairns.Num(), 3);
	TestEqual(TEXT("lockedCaches"), B.LockedCaches.Num(), 3);
	TestEqual(TEXT("freightPoints"), B.FreightPoints.Num(), 10);
	TestTrue(TEXT("notices >= 3"), B.Notices.Num() >= 3);
	TestTrue(TEXT("wardenRescue present"), B.WardenRescue.bPresent && B.WardenRescue.DistressPost.Pose.bValid && B.WardenRescue.FallenRifle.Pose.bValid);
	TestEqual(TEXT("wardens"), B.WardenRescue.Wardens.Num(), 3);

	const FAshfallFieldSlateEntry* North = FAshfallFieldSlateCatalog::Find(TEXT("slate_northgate_watch"));
	if (TestNotNull(TEXT("northgate slate catalog entry"), North))
	{
		TestEqualSensitive(TEXT("cipher"), North->CipherCode, FString(TEXT("417")));
		TestEqualSensitive(TEXT("flag"), North->Flag(), FString(TEXT("slate:slate_northgate_watch")));
		TestEqualSensitive(TEXT("cipher flag"), North->CipherFlag(), FString(TEXT("cipher:417")));
	}
	TestEqual(TEXT("total catalog slates"), FAshfallFieldSlateCatalog::All().Num(), 8);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallInteractShutterDoorTest, "Ashfall.Interact.ShutterDoor.TogglesSmoothlyAndBlocksWhenClosed", AshfallTests::Flags)
bool FAshfallInteractShutterDoorTest::RunTest(const FString& Parameters)
{
	FAshfallShutterDoorModel S;
	TestTrue(TEXT("starts open"), S.bWantOpen);
	TestEqual(TEXT("open fraction starts at 1"), S.OpenFraction, 1.f);
	TestFalse(TEXT("open shutter does not block"), S.BlocksPassage());
	TestTrue(TEXT("open prompt offers Close"), S.PromptText().Contains(TEXT("Close")));

	// Toggle closed.
	TestEqual(TEXT("toggle returns -1 when closing"), S.Toggle(), -1);
	TestFalse(TEXT("wants closed"), S.bWantOpen);
	TestTrue(TEXT("closed prompt offers Open"), S.PromptText().Contains(TEXT("Open")));

	int32 ClosedCueCount = 0;
	bool bBlockedDuringClose = false;
	for (int32 I = 0; I < 30; ++I)
	{
		const int32 Cue = S.Step(0.1f);
		if (Cue == -1) ++ClosedCueCount;
		if (S.OpenFraction < 0.72f && S.BlocksPassage()) bBlockedDuringClose = true;
	}
	TestEqual(TEXT("reached closed fraction 0"), S.OpenFraction, 0.f);
	TestEqual(TEXT("closed cue fires once"), ClosedCueCount, 1);
	TestTrue(TEXT("blocks passage once lowered below threshold"), bBlockedDuringClose && S.BlocksPassage());
	TestTrue(TEXT("bottom Z at ClosedZ"), FMath::IsNearlyEqual(S.BottomZ(0.f, 275.f), 0.f, 0.01f));

	// Toggle open again.
	TestEqual(TEXT("toggle returns +1 when opening"), S.Toggle(), 1);
	TestTrue(TEXT("wants open"), S.bWantOpen);
	int32 OpenCueCount = 0;
	for (int32 I = 0; I < 30; ++I)
	{
		const int32 Cue = S.Step(0.1f);
		if (Cue == 1) ++OpenCueCount;
	}
	TestEqual(TEXT("reached open fraction 1"), S.OpenFraction, 1.f);
	TestEqual(TEXT("open cue fires once"), OpenCueCount, 1);
	TestFalse(TEXT("unblocked when open"), S.BlocksPassage());
	TestTrue(TEXT("bottom Z at OpenZ"), FMath::IsNearlyEqual(S.BottomZ(0.f, 275.f), 275.f, 0.01f));
	return true;
}

#endif
