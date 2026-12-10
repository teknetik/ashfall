// The Anchor's device apps (2 Dec 2026, anchor area): the Ward Archive the Field Slate reads (pages, gates, search, the
// offline Archivist) and the world map's discovery and save state. Names Ashfall.Ui.Anchor.Device.*.
#include "CoreMinimal.h"
#include "Dom/JsonObject.h"
#include "Dom/JsonValue.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Tests/AshfallTestHelpers.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/StaticMesh.h"
#include "Engine/Texture2D.h"
#include "Game/AshfallCharacterModel.h"
#include "Game/AshfallSessionCore.h"
#include "Materials/MaterialInterface.h"
#include "Misc/Paths.h"
#include "UI/AshfallDraw.h"
#include "UI/AshfallStyle.h"
#include "UI/Anchor/AshfallAnchorDeviceApps.h"
#include "UI/Anchor/AshfallAnchorPreview.h"
#include "UI/Anchor/AshfallAnchorWristRig.h"
#include "UI/Anchor/AshfallSlateArchive.h"

#if WITH_DEV_AUTOMATION_TESTS

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallAnchorSlateHtml, "Ashfall.Ui.Anchor.Device.SlatePagesReadAsBlocksAndLinks", AshfallTests::Flags)
bool FAshfallAnchorSlateHtml::RunTest(const FString& Parameters)
{
	const FAshfallSlateDoc Doc = FAshfallSlateArchive::ParseHtml(TEXT("<h1>The bench</h1><p class=\"lede\">Built by hand.</p><h2>Steps</h2>")
		TEXT("<ul><li>Seat the <a href=\"parts/grip\">grip</a></li></ul><hr><p>Ask <a href=\"/records/brann\">Brann</a> &amp; Torr.</p>"));
	TestEqual(TEXT("title"), Doc.Title, FString(TEXT("The bench")));
	TestTrue(TEXT("blocks"), Doc.Blocks.Num() >= 5);
	TestEqual(TEXT("lede kept"), Doc.Blocks[1].Kind, FString(TEXT("lede")));
	TestEqual(TEXT("two links"), Doc.Links.Num(), 2);
	if (Doc.Links.Num() == 2)
	{
		TestEqual(TEXT("first link"), Doc.Links[0].Key, FString(TEXT("parts/grip")));
		TestEqual(TEXT("link text"), Doc.Links[1].Value, FString(TEXT("Brann")));
	}
	TestTrue(TEXT("entities decoded"), Doc.Blocks.Last().Text.Contains(TEXT("& Torr")));
	TestEqual(TEXT("addresses normalise"), FAshfallSlateArchive::Normalise(TEXT("archive://ward/guides/the-bench")), FString(TEXT("guides/the-bench")));
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallAnchorSlateArchive, "Ashfall.Ui.Anchor.Device.ArchiveSealsSearchesAndAnswersOffline", AshfallTests::Flags)
bool FAshfallAnchorSlateArchive::RunTest(const FString& Parameters)
{
	FAshfallSlateArchive A;
	const FString Dir = FPaths::Combine(FPaths::ProjectContentDir(), TEXT("Ashfall/Data/Json/UI/Slate"));
	if (!TestTrue(TEXT("the archive copied by the ui importer step loads"), A.Load(Dir)))
	{
		return false;
	}
	TestTrue(TEXT("over a hundred pages"), A.Pages().Num() > 100);
	const FAshfallSlateDoc Home = A.Open(A.Home());
	TestTrue(TEXT("home has links"), Home.Links.Num() > 3);
	TSet<FString> Open;
	A.Gate = [&Open](const FString& G) { return Open.Contains(G); };
	const FAshfallSlateDoc Sealed = A.Open(TEXT("records/basic-general"));
	TestTrue(TEXT("an unmet gate seals the page"), Sealed.bSealed);
	Open.Add(TEXT("npc:npc_mira"));
	TestFalse(TEXT("met: open"), A.Open(TEXT("records/basic-general")).bSealed);
	TestEqual(TEXT("missing page"), A.Open(TEXT("no/such/page")).Title, FString(TEXT("Page not found")));
	const TArray<FAshfallSlateHit> Hits = A.Search(TEXT("bench"), 8);
	TestTrue(TEXT("search finds pages"), Hits.Num() > 0);
	TArray<const FAshfallSlatePage*> Sources;
	const FString Answer = A.AskOffline(TEXT("How do I make money?"), Sources);
	TestTrue(TEXT("the Archivist answers"), !Answer.IsEmpty() && Sources.Num() > 0);
	TestTrue(TEXT("and lists what to read"), Answer.Contains(TEXT("See:")));
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallAnchorWorldMap, "Ashfall.Ui.Anchor.Device.MapDiscoversSitesWithinTheirRadiusAndSavesThem", AshfallTests::Flags)
bool FAshfallAnchorWorldMap::RunTest(const FString& Parameters)
{
	FAshfallWorldMap Map;
	if (!TestTrue(TEXT("world_map.json (copied by the ui importer step) loads"), Map.Load(AshfallTests::PortData(TEXT("UI/Map/world_map.json")))))
	{
		return false;
	}
	TestEqual(TEXT("two survey layers"), Map.Layers.Num(), 2);
	TestEqual(TEXT("respawn at the gate before the waystation"), Map.RespawnAt(), FVector2f(-69.f, -3.f));
	// Relay knoll at (-312, 7.5): 50 m away finds it, 60 m does not.
	TestEqual(TEXT("outside the radius"), Map.Visit(FVector2f(-312.f + 60.f, 7.47f), true).Num(), 0);
	const TArray<FString> Found = Map.Visit(FVector2f(-312.f + 50.f, 7.47f), true);
	TestTrue(TEXT("inside the radius"), Found.Contains(TEXT("site:relay_knoll")));
	TestEqual(TEXT("found once"), Map.Visit(FVector2f(-312.f, 7.47f), true).Num(), 0);
	// The depot waits for the primer's Depot step (WorldMapDiscovery.PrimerAllows).
	TestFalse(TEXT("depot gated"), Map.Visit(FVector2f(-80.6f, -36.2f), false).Contains(TEXT("site:machine_depot")));
	TestTrue(TEXT("depot after the step"), Map.Visit(FVector2f(-80.6f, -36.2f), true).Contains(TEXT("site:machine_depot")));
	// The waystation is found by checking in, never by walking past.
	TestFalse(TEXT("walking past the waystation"), Map.Visit(Map.WaystationAt(), true).Contains(Map.WaystationId));
	Map.Found.Add(Map.WaystationId);
	TestEqual(TEXT("respawn moves to the waystation"), Map.RespawnAt(), Map.WaystationAt());
	Map.bDowned = true;
	Map.DownedAt = FVector2f(-100.f, 5.f);
	FAshfallWorldMap Copy;
	Copy.Apply(Map.Capture());
	TestEqual(TEXT("discoveries saved"), Copy.Found.Num(), Map.Found.Num());
	TestTrue(TEXT("knock-down saved"), Copy.bDowned && Copy.DownedAt == FVector2f(-100.f, 5.f));
	const TSharedPtr<FJsonObject> O = Map.Capture()->AsObject();
	TestTrue(TEXT("Unity MapState field names"), O->HasField(TEXT("discovered")) && O->HasField(TEXT("downedX")) && O->HasField(TEXT("downedZ")));
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallAnchorWristRigTest, "Ashfall.Ui.Anchor.Device.FirstPersonWristRigAndImportedMesh", AshfallTests::Flags)
bool FAshfallAnchorWristRigTest::RunTest(const FString& Parameters)
{
	UAshfallAnchorWristRig* Rig = NewObject<UAshfallAnchorWristRig>(GetTransientPackage(), NAME_None, RF_Transient);
	TestNotNull(TEXT("wrist rig allocates"), Rig);
	const FTransform Down = Rig->ComputePose(0.f, 0.f);
	const FTransform Up = Rig->ComputePose(1.f, 0.f);
	TestTrue(TEXT("raised pose brings wrist up and forward"), Up.GetLocation().Z > Down.GetLocation().Z + 10.f && Up.GetLocation().X > Down.GetLocation().X);
	const FTransform WarmupPose = Rig->ComputeCastPose(EAshfallNanoCastPhase::Warmup, 1.f, 0.f);
	const FTransform ThrustPose = Rig->ComputeCastPose(EAshfallNanoCastPhase::Thrust, 1.f, 0.f);
	const FTransform RecoverDone = Rig->ComputeCastPose(EAshfallNanoCastPhase::Recover, 1.f, 0.f);
	TestTrue(TEXT("cast warmup raises wrist above lowered pose"), WarmupPose.GetLocation().Z > Down.GetLocation().Z + 10.f);
	TestTrue(TEXT("cast thrust extends substantially further forward than warmup and raised"),
		ThrustPose.GetLocation().X > WarmupPose.GetLocation().X + 10.f && ThrustPose.GetLocation().X > Up.GetLocation().X + 10.f);
	TestTrue(TEXT("cast recover finishes at lowered pose"), RecoverDone.GetLocation().Equals(Down.GetLocation(), 1e-2f));
	TestTrue(TEXT("device relative transform sits on wrist"), UAshfallAnchorWristRig::DeviceRelativeTransform().GetScale3D().X > 0.5f);
	UStaticMesh* Mesh = LoadObject<UStaticMesh>(nullptr, UAshfallAnchorWristRig::DeviceAssetPath());
	TestNotNull(TEXT("imported SM_AnchorDevice static mesh loads"), Mesh);

	USkeletalMesh* PilotMesh = LoadObject<USkeletalMesh>(nullptr, TEXT("/Game/Ashfall/MetaHumans/Assembled/MHC_Pilot_Male/Body/SKM_MHC_Pilot_Male_BodyMesh.SKM_MHC_Pilot_Male_BodyMesh"), nullptr, LOAD_NoWarn | LOAD_Quiet);
	if (TestNotNull(TEXT("MetaHuman Pilot body mesh loads for wrist reach check"), PilotMesh))
	{
		const FReferenceSkeleton& Ref = PilotMesh->GetRefSkeleton();
		auto CompSpaceOf = [&Ref](const TCHAR* BoneName) -> FTransform
		{
			int32 Idx = Ref.FindBoneIndex(FName(BoneName));
			FTransform Acc = FTransform::Identity;
			while (Idx != INDEX_NONE)
			{
				Acc = Acc * Ref.GetRefBonePose()[Idx];
				Idx = Ref.GetParentIndex(Idx);
			}
			return Acc;
		};
		const FVector UpperLoc = CompSpaceOf(TEXT("upperarm_l")).GetLocation();
		const FVector LowerLoc = CompSpaceOf(TEXT("lowerarm_l")).GetLocation();
		const FVector HandLoc = CompSpaceOf(TEXT("hand_l")).GetLocation();
		const double ArmLength = FVector::Dist(UpperLoc, LowerLoc) + FVector::Dist(LowerLoc, HandLoc);

		FVector MeshRelLoc = FVector::ZeroVector;
		FTransform WristInCam = FTransform::Identity;
		FVector LeftHandCam = FVector::ZeroVector;
		UAshfallAnchorWristRig::ComputeRaisedArmGeometryForTest(MeshRelLoc, WristInCam, LeftHandCam);

		const FTransform MeshInCam(FRotator(0.0, -90.0, 0.0), MeshRelLoc, FVector::OneVector);
		const FVector ShoulderCam = MeshInCam.TransformPosition(UpperLoc);
		const double TargetReach = FVector::Dist(ShoulderCam, LeftHandCam);
		TestTrue(FString::Printf(TEXT("raised hand target %.1f cm is within arm reach %.1f cm"), TargetReach, ArmLength), TargetReach <= ArmLength * 0.96);
		TestTrue(TEXT("hand sits further forward than wrist device so it does not occlude"), LeftHandCam.X > WristInCam.GetLocation().X);
		TestTrue(TEXT("hand sits lower than wrist device so dorsal emitter stays clear"), LeftHandCam.Z < WristInCam.GetLocation().Z);
	}
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallAnchorBlueXrayAndPreviewStudioTest, "Ashfall.Ui.Anchor.Device.BlueXrayAndPreviewStudioContracts", AshfallTests::Flags)
bool FAshfallAnchorBlueXrayAndPreviewStudioTest::RunTest(const FString& Parameters)
{
	const FString PngPath = FPaths::Combine(FPaths::ProjectContentDir(), TEXT("Ashfall/Data/Json/UI/Anchor/ImplantXray.png"));
	TestTrue(TEXT("ImplantXray.png exists in staged UI anchor data"), FPaths::FileExists(PngPath));

	UTexture2D* XrayTex = LoadObject<UTexture2D>(nullptr, TEXT("/Game/Ashfall/UI/Textures/T_ImplantXray.T_ImplantXray"));
	TestNotNull(TEXT("T_ImplantXray asset loads"), XrayTex);

	UMaterialInterface* PreviewMat = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Ashfall/UI/Materials/M_AnchorPreview3D.M_AnchorPreview3D"));
	TestNotNull(TEXT("M_AnchorPreview3D asset loads"), PreviewMat);

	TestTrue(TEXT("WrapYawDeg preserves 0"), FMath::IsNearlyEqual(AAshfallAnchorPreviewActor::WrapYawDeg(0.f), 0.f, 0.01f));
	TestTrue(TEXT("WrapYawDeg wraps negative angles"), FMath::IsNearlyEqual(AAshfallAnchorPreviewActor::WrapYawDeg(-45.f), 315.f, 0.01f));
	TestTrue(TEXT("WrapYawDeg wraps >= 360 angles"), FMath::IsNearlyEqual(AAshfallAnchorPreviewActor::WrapYawDeg(405.f), 45.f, 0.01f));

	TUniquePtr<FAshfallSessionCore> Core = MakeUnique<FAshfallSessionCore>();
	FString LoadError;
	TestTrue(*FString::Printf(TEXT("session data loads (%s)"), *LoadError),
		Core->LoadData(FPaths::GetPath(AshfallTests::PortData(TEXT("city_catalog.json"))), LoadError));
	Core->NewSession(1729);
	FAshfallCharacterModel* Ch = Core->Character();
	TestNotNull(TEXT("character model is valid"), Ch);
	if (Ch)
	{
		const FString BaseSig = AAshfallAnchorPreviewActor::BuildSignature(Ch, Core->Crafting());
		FString EquipErr;
		TestTrue(TEXT("equip scrap_pistol in secondary"), Ch->TryGrantEquipped(FName(TEXT("scrap_pistol")), TEXT("secondary"), EquipErr));
		const FString ArmedSig = AAshfallAnchorPreviewActor::BuildSignature(Ch, Core->Crafting());
		TestNotEqual(TEXT("equipment signature changes when secondary weapon is equipped"), ArmedSig, BaseSig);

		TestTrue(TEXT("equip rifle_sling in sling"), Ch->TryGrantEquipped(FName(TEXT("rifle_sling")), TEXT("sling"), EquipErr));
		const FString SlingSig = AAshfallAnchorPreviewActor::BuildSignature(Ch, Core->Crafting());
		TestNotEqual(TEXT("equipment signature changes when sling is equipped"), SlingSig, ArmedSig);

		TestTrue(TEXT("unequip sling restores prior signature"), Ch->TryUnequip(TEXT("sling"), EquipErr));
		const FString UnslingSig = AAshfallAnchorPreviewActor::BuildSignature(Ch, Core->Crafting());
		TestEqual(TEXT("signature returns to pre-sling signature after unequipping sling"), UnslingSig, ArmedSig);
	}

	const FSlateFontInfo SmallFont = AshfallStyle::Font(AshfallStyle::Type::Body);
	TestEqual(TEXT("AshfallDraw::Ellipsize preserves short string"),
		AshfallDraw::Ellipsize(TEXT("Anchor"), SmallFont, 400.f), FString(TEXT("Anchor")));
	const FString LongClipped = AshfallDraw::Ellipsize(TEXT("VeryLongSchematicOrArchiveTitleThatCannotFitInsideNarrowRow"), SmallFont, 72.f);
	TestTrue(TEXT("AshfallDraw::Ellipsize appends ellipsis when truncated"), LongClipped.EndsWith(TEXT("…")) && LongClipped.Len() < 30);

	return true;
}

#endif
