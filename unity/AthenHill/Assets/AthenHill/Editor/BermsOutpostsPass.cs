using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using Object = UnityEngine.Object;

namespace AthenHill.Editor
{
    public static class BermsOutpostsPass
    {
        const string Scene = "Assets/AthenHill/Scenes/AthenHill.unity";
        const string Art = "Assets/AthenHill/Art/BermsOutposts/";
        const string Root = "Outpost extensions";
        // World X/Z. The first three extend existing sites. The standards stand beside the two Warden trails.
        static readonly (string kit, string name, float x, float z, float yaw)[] Layout = {
            ("GateWindSleeve", "West Gate wind sleeve", -78.35f, -16.15f, 162f),
            ("GateIntake", "West Gate dust intake", -72f, -12.2f, 8f),
            ("WaystationWater", "Waystation water fly", -277f, 60.7f, 141f),
            ("FansService", "West Fans service arch", -502f, -31f, 77f),
            ("FansSailLoft", "West Fans sail loft", -503.8f, -12.6f, 171f),
            ("SailHoistFrame", "West Fans hoisting frame", -510f, -17.5f, 156f),
            ("TornMadderSail", "West Fans torn sail", -510f, -17.5f, 156f),
            ("CanvasTreadle", "West Fans canvas treadle", -505.12f, -12.13f, 171f),
            ("SailMendingJob", "West Fans mending job", -505.12f, -12.13f, 171f),
            ("LoftingBattens", "West Fans lofting battens", -503.8f, -12.6f, 171f),
            ("CanvasBoltRack", "West Fans canvas stock", -505.33f, -10.9f, 171f),
            ("FansWindSailer", "West Fans sailer in cradles", -501.22f, -28.82f, 77f),
            ("BeamInspectionLamp", "West Fans beam lamp", -497.74f, -29.46f, 77f),
            ("SteeringRunnerJig", "West Fans runner jig", -497.01f, -27.01f, 101f),
            ("TrailStandard", "Depot trail standard", -134f, 38f, 21f),
            ("TrailStandard", "Eastern trail standard", -192f, 52f, 8f),
            ("TrailStandard", "Waystation trail standard", -253f, 56f, 17f),
            ("TrailStandard", "Relay trail standard", -305f, 21f, -24f),
            ("TrailStandard", "Western trail standard", -406f, -7f, -8f),
            ("TrailStandard", "Fans trail standard", -470f, -14f, -22f),
            ("WindstoneShelves", "Depot trail shelves", -144f, 46f, 18f),
            ("WindstoneShelves", "Waystation approach shelves", -228f, 29f, -155f),
            ("WindstoneFins", "Relay trail fins", -308f, 40f, -8f),
            ("WindstoneShelves", "Wash trail shelves", -393f, -21f, 28f),
            ("WindstoneFins", "West Fans approach fins", -455f, -53f, 164f),
            ("InspectionAwning", "West Gate inspection bay", -65.6f, -13.0f, -20f),
            ("CartridgeRack", "West Gate filter spares", -76.6f, -12.2f, 47f),
            ("FieldBerths", "Waystation field berths", -271.1f, 67.4f, 153f),
            ("RefillBasket", "Waystation return stand", -273.4f, 53.9f, 124f),
            ("FansReceiver", "West Fans damaged receiver", -497.2f, -41f, 143f),
            ("FeederReel", "West Fans feeder reel", -502.5f, -23.4f, 38f),
            ("KaraveenCarriage", "Karaveen goods carriage", -211f, 87f, 117f),
            ("GoodsScale", "Caravan weighing frame", -206f, 85f, 138f),
            ("CaravanUnpackingFly", "Karaveen unpacking trestle", -216.00f, 89.55f, 117f),
            ("SlipwareJarPair", "Karaveen water jars", -216.34f, 88.88f, 117f),
            ("NestedSlipBowls", "Karaveen nested bowls", -215.63f, 90.27f, 117f),
            ("RushFreightHamper", "Karaveen rush pannier", -216.93f, 87.50f, 102f),
            ("BrokenFreightJar", "Karaveen broken cargo jar", -218.08f, 87.54f, 4f),
            ("WheelTruingFrame", "Caravan wheel repair", -209.1f, 82.6f, 133f),
            ("SpokeShavingHorse", "Caravan spoke bench", -205.8f, 81.4f, -27f),
            ("StatorHoist", "Scrapper stator hoist", -217f, -51f, 22f),
            ("ScrapSort", "Scrapper sorting bins", -212f, -51f, 14f),
            ("ScrapperLouvre", "Scrapper sorting shade", -212f, -51f, 14f),
            ("PorcelainRecovery", "Scrapper porcelain rack", -208.3f, -52.4f, -20f),
            ("DeadLetterOffice", "Post dispatch shelves", -438f, 35f, 141f),
            ("ReturnsCounter", "Post parcel return counter", -435.18f, 36.27f, 141f),
            ("BlueCupParcel", "Post parcel seventeen", -434.54f, 36.70f, 141f),
            ("CourierPannier", "Post courier pannier", -433.41f, 37.58f, 147f),
            ("PostSemaphore", "Post route semaphore", -431f, 35f, 125f),
            ("PumpBypass", "South wash bypass", -258f, -141f, 102f),
            ("FlumeGauge", "South wash flume", -264f, -145f, 122f),
            ("MineralRunoff", "South wash mineral pools", -257.15f, -135.4f, 180f),
            ("SaltDryingRack", "South wash drying screens", -260.8f, -134.5f, 76f),
            ("WashTrumpet", "South wash trumpet by the rack", -262.32f, -132.87f, 37f),
            ("WashTrumpet", "South wash trumpet above the pool", -254.60f, -131.58f, 138f),
            ("WashTrumpet", "South wash trumpet at the bend", -265.12f, -136.10f, -42f),
            ("WashSeedCapsules", "South wash split capsules", -261.15f, -131.94f, -71f),
            ("WashSeedlings", "South wash young rosettes", -260.02f, -132.17f, 113f),
            ("WashSeedlings", "South wash gravel rosettes", -255.60f, -131.25f, 41f),
            ("AquiferWindpump", "Derrick windpump", -310f, 126f, 131f),
            ("WashSnag", "North wash snag", -247f, 32f, 17f),
            ("WashSnag", "Western wash snag", -394f, 56f, 143f),
            ("Floodwood", "Scrapyard driftwood", -276f, -83f, -18f),
            ("Floodwood", "Lower fan driftwood", -453f, -131f, 27f),
            ("SpentRosettes", "North wash seed stalks", -241f, 30f, 34f),
            ("SpentRosettes", "Waystation wash seed stalks", -273f, 37f, 185f),
            ("SpentRosettes", "South wash seed stalks", -186f, -62f, -58f),
            ("SpentRosettes", "Far wash seed stalks", -444f, 51f, 9f),
            ("NurseLedge", "Scrapyard nursery ledge", -281f, -85f, 40f),
            ("NurseLedge", "Far south nursery ledge", -446f, -125f, 109f),
            ("NurseLedge", "East wash nursery ledge", -185f, -65.6f, 131f),
            ("NurseLedge", "Pump trail nursery ledge", -301f, 124f, -40f),
            ("FieldLamp", "Gate inspection lamp", -66.2f, -10.4f, 26f),
            ("FieldLamp", "Field berth lamp", -273.7f, 64.4f, 142f),
            ("WindCutEastBank", "North dunes eastern cut bank", -493.5f, 127f, 108f),
            ("WindCutWestBank", "North dunes western cut bank", -493.5f, 127f, 108f),
            ("WedgedChockstone", "North dunes wedged stone", -493.5f, 127f, 108f),
            ("CutBedfall", "North dunes fallen beds", -487.09f, 120.37f, 108f),
            ("DuneSurveyCrawler", "North dunes survey wreck", -479f, 142f, 128f),
            ("DuneFieldCamera", "North dunes field camera", -474.6f, 144.85f, 158f),
            ("PlateChangingChest", "North dunes changing chest", -477.55f, 147.15f, 145f),
            ("SurveyPrintLine", "North dunes contact prints", -475.3f, 148.55f, 338f),
            ("DryPlateCarrier", "North dunes plate carrier", -473.4f, 146.2f, 127f),
            ("SplitTubeCollar", "Ruptured Tube coupling", -432f, -109f, 47f),
            ("GoodsCapsule", "Goods carrier spill", -438f, -105f, 72f),
            ("ReceivingVault", "Tube receiving shed", -437.5f, -113.9f, 13f),
            ("FreightRollers", "Tube unloading rollers", -438.22f, -110.87f, 13f),
            ("MembraneCrate", "Tube aquifer membranes", -438.91f, -114.24f, 13f),
            ("FreightBarrow", "Tube freight barrow", -436.20f, -114.76f, 38f),
            ("MesaCollector", "Mesa folding collector", -377f, 95f, 83f),
            ("MesaSurveyTerrace", "Mesa survey terrace", -356f, 95.5f, 90f),
            ("SightingTable", "Mesa sighting table", -356.95f, 96.05f, 180f),
            ("ReaperConveyor", "North wash conveyor line", -246f, 157f, 21f),
            ("DenDustCyclone", "North wash dust cyclone", -256f, 156f, 180f),
            ("HopperDustHood", "North wash hopper exhaust hood", -256f, 156f, 180f),
            ("CollectorSkip", "North wash fines skip", -256f, 156f, 180f),
            ("TransferHopper", "North wash transfer hopper", -251.6f, 159.15f, 21f),
            ("SilicifiedBole", "Western wash fallen fossil tree", -371.95f, 9.4f, -146f),
            ("ButtressedFossilStump", "Western wash fossil stump", -365.55f, 11.25f, 83f),
            ("RadialStoneRound", "Western wash broken round", -373.43f, 6.40f, -115f),
            ("QuartzBranchHollow", "Western wash quartz hollow", -376.35f, 3.92f, 168f),
            ("RelayTestHouse", "Relay Knoll line test house", -336.90f, 31.60f, 180f),
            ("BridgeTestBench", "Knoll bridge bench", -337.02f, 34.25f, 180f),
            ("RoundChartRecorder", "Knoll chart recorder", -336.32f, 34.45f, 180f),
            ("CableHeadFrame", "Knoll cable heads", -339.06f, 31.68f, 90f),
            ("RelayOilCooler", "Knoll oil cooler", -334f, 25f, -34f),
            ("WindWindow", "South ridge wind window", -346f, -195f, 23f),
            ("MudNestColony", "South ridge mud nests", -344.30f, -195.61f, 23f),
            ("PerchedRidgeBird", "South ridge nesting bird", -343.61f, -195.57f, 47f),
            ("FlyingRidgeBird", "South ridge circling bird", -347f, -193f, 23f),
            ("FallenNestShell", "South ridge fallen nest", -343.12f, -193.66f, 193f),
            ("CarbonFrondLedge", "South ridge frond bed", -346.95f, -204.15f, 340f),
            ("SplitFanLeaf", "South ridge split fan", -351.9f, -208.1f, 323f),
            ("AncientRippleSteps", "South ridge ripple casts", -341.78f, -201.91f, 355f),
            ("BurrowCast", "South ridge burrow traces", -342.75f, -207.9f, 316f),
            ("FansCampGalley", "Fans camp galley", -480f, -120.7f, 169f),
            ("CampBakeOven", "Fans camp bread oven", -485.70f, -122.90f, 167f),
            ("RotaryHandQuern", "Fans camp hand mill", -482.75f, -124.00f, 186f),
            ("GalleySeedLoaf", "Fans galley seed loaf", -479.137f, -120.736f, 169f),
            ("GalleyServingLamp", "Fans galley serving lamp", -478.598f, -121.049f, 169f),
            ("BakePeelStand", "Fans bake peel rest", -487.48f, -122.64f, 151f),
            ("EnamelRack", "Fans camp drying rack", -477.5f, -124.2f, -55f),
            ("SurveyOffice", "Waystation chart room", -257f, 66f, 210f),
            ("SpecimenCabinet", "Waystation specimen cabinet", -255.154f, 64.357f, 300f),
            ("RidgeFieldFolio", "Waystation field folio", -254.967f, 64.711f, 300f),
            ("FanSpecimenTray", "Waystation fan specimen", -255.422f, 63.877f, 300f),
            ("FoldingFieldLoupe", "Waystation field loupe", -255.475f, 63.820f, 300f),
            ("OpticalLevel", "Waystation survey level", -253.0f, 61.5f, 103f),
            ("HeaderTrough", "Aquifer header trough", -307.05f, 129.4f, 131f),
            ("DeliveryHead", "Aquifer delivery riser", -308.08f, 128.22f, 131f),
            ("DrawPail", "Aquifer graduation pail", -307.10f, 130.75f, 311f),
            ("CoreArchive", "Derrick core archive", -307.8f, 120.5f, 145f),
            ("TipperWagon", "Northgate tipping wagon", -140f, 73f, -23f),
            ("PillarFieldBoard", "Northgate wash field card", -139.50f, 82.95f, 130f),
            ("WashPillarOverhang", "Wash pillar alcove", -162.40f, 102.25f, 135f),
            ("GypsumRosette", "Wash pillar gypsum twins", -162.904f, 100.607f, 73.5f),
            ("FracturedVeinBlock", "Wash pillar split vein", -154.51f, 96.39f, 108f),
            ("TafoniShelf", "Wash pillar honeycomb shelf", -158.30f, 103.05f, 127f),
            ("NorthgateWeighDeck", "Northgate rail weighbridge", -133.998f, 75.548f, -23f),
            ("NorthgateScaleHouse", "Northgate weigh house", -136.046f, 80.371f, 157f),
            ("TramBeamScale", "Northgate weigh beam", -136.578f, 80.677f, 157f),
            ("WagonTicketPress", "Northgate wagon ticket", -134.910f, 79.180f, 157f),
            ("TestWeightSet", "Northgate check weights", -138.413f, 78.910f, 157f),
            ("TramStop", "Northgate lost rail spur", -145.19f, 70.8f, -23f),
            ("RotaryScreen", "Wash rotary screen", -285f, -126.5f, -24f),
            ("WashLaunder", "Wash classifier launder", -279.98f, -124.27f, 156f),
            ("FieldLamp", "Fans repair light", -499.2f, -33.75f, 81f),
            ("WashFanPalms", "North wash fan palms", -296f, 48f, 137f),
            ("WashFanSeedlings", "North wash young palms", -292.85f, 48.50f, 16f),
            ("WashFanWindfall", "North wash fallen palm fruit", -294.72f, 47.13f, 137f),
            ("WashCulvert", "North wash broken culvert", -285.4f, 43f, 80f),
            ("FloodWrack", "North wash high water line", -279.6f, 39.5f, 68f),
            ("ScourGravel", "North wash outlet gravel", -281.3f, 42.7f, 8f),
            ("Saltbush", "North wash bank saltbush", -289.8f, 45.7f, 13f),
            ("FloodWrack", "South wash high water line", -347.4f, -97.5f, 67f),
            ("ScourGravel", "South wash coarse bar", -326.8f, -97.5f, 20f),
            ("Saltbush", "Western wash bank saltbush", -369.8f, 53.6f, 34f),
        };

        static IEnumerable<string> Kits => Layout.Select(row => row.kit).Distinct();

        static Material Surface(Material source)
        {
            var name = source.name;
            var paths = AssetDatabase.FindAssets(name + " t:Material", new[] { "Assets/AthenHill/Art" })
                .Select(AssetDatabase.GUIDToAssetPath).Where(p => Path.GetFileName(p) == name + ".mat").ToArray();
            if (paths.Length != 1) throw new InvalidOperationException("Expected one Ward material for " + name);
            return AssetDatabase.LoadAssetAtPath<Material>(paths[0]);
        }

        static void FitSpot(GameObject prefab, string name, Vector3 position, Vector3 direction,
            float outerAngle, float innerAngle, float intensity, float range)
        {
            var lens = new GameObject(name);
            lens.transform.SetParent(prefab.transform, false);
            lens.transform.localPosition = position;
            lens.transform.localRotation = Quaternion.LookRotation(direction);
            var light = lens.AddComponent<Light>();
            light.type = LightType.Spot;
            light.color = new Color(1f, .91f, .79f);
            light.spotAngle = outerAngle;
            light.innerSpotAngle = innerAngle;
            light.intensity = intensity;
            light.range = range;
            light.shadows = LightShadows.None;
        }

        static void MakePrefab(string kit)
        {
            var model = AssetDatabase.LoadAssetAtPath<GameObject>(Art + kit + ".glb");
            if (!model) throw new InvalidOperationException("Missing Blender export " + kit);
            var prefab = new GameObject(kit);
            try
            {
                var levels = new List<LOD>();
                var nodes = model.GetComponentsInChildren<Transform>(true);
                foreach (var group in new[] { "Near", "Far", "Solid" })
                {
                    var renderers = new List<Renderer>();
                    string[] moving = kit switch
                    {
                        "WashTrumpet" => new[] { "Corolla" },
                        "GateWindSleeve" => new[] { "Sleeve" },
                        "AquiferWindpump" => new[] { "Wheel", "Link", "Slide" },
                        "FlyingRidgeBird" => new[] { "WingPort", "WingStarboard" },
                        "PerchedRidgeBird" => new[] { "Head" },
                        _ => Array.Empty<string>()
                    };
                    var groups = nodes.Where(t => t.name == group || moving.Any(prefix => t.name == prefix + group));
                    if (group == "Solid" && (kit == "PerchedRidgeBird" || kit == "FlyingRidgeBird")) continue;
                    foreach (var node in groups)
                    foreach (var filter in node.GetComponentsInChildren<MeshFilter>(true))
                    {
                        var go = new GameObject(node.name);
                        go.transform.SetParent(prefab.transform, false);
                        go.transform.localPosition = model.transform.InverseTransformPoint(filter.transform.position);
                        go.transform.localRotation = Quaternion.Inverse(model.transform.rotation) * filter.transform.rotation;
                        go.transform.localScale = filter.transform.lossyScale;
                        if (group == "Solid")
                        {
                            go.AddComponent<MeshCollider>().sharedMesh = filter.sharedMesh;
                            continue;
                        }
                        go.AddComponent<MeshFilter>().sharedMesh = filter.sharedMesh;
                        var renderer = go.AddComponent<MeshRenderer>();
                        renderer.sharedMaterials = filter.GetComponent<MeshRenderer>().sharedMaterials.Select(Surface).ToArray();
                        renderers.Add(renderer);
                    }
                    if (kit == "WashTrumpet" && group != "Solid")
                    {
                        var corolla = nodes.Single(t => t.name == "Corolla" + group);
                        foreach (var source in corolla.GetComponentsInChildren<SkinnedMeshRenderer>(true))
                        {
                            if (source.sharedMesh.blendShapeCount != 1 ||
                                source.sharedMesh.GetBlendShapeName(0) != "Daytime bud")
                                throw new InvalidOperationException("Missing folded bud in " + corolla.name);
                            // The source is open by default. A pre-folded basis also has a named shape
                            // but would leave the daytime and evening poses indistinguishable.
                            if (source.sharedMesh.bounds.size.x < .40f || source.sharedMesh.bounds.size.z < .40f)
                                throw new InvalidOperationException("Wash trumpet was exported with the bud folded");
                            var go = new GameObject(corolla.name);
                            go.transform.SetParent(prefab.transform, false);
                            go.transform.localPosition = model.transform.InverseTransformPoint(source.transform.position);
                            go.transform.localRotation = Quaternion.Inverse(model.transform.rotation) * source.transform.rotation;
                            go.transform.localScale = source.transform.lossyScale;
                            var skin = go.AddComponent<SkinnedMeshRenderer>();
                            skin.sharedMesh = source.sharedMesh;
                            skin.sharedMaterials = source.sharedMaterials.Select(Surface).ToArray();
                            var bounds = source.sharedMesh.bounds;
                            bounds.Expand(.5f);
                            skin.localBounds = bounds;
                            skin.SetBlendShapeWeight(0, skin.sharedMesh.GetBlendShapeFrameWeight(0, 0));
                            renderers.Add(skin);
                        }
                    }
                    if (group != "Solid")
                        levels.Add(new LOD(group == "Near" ? .14f : .008f, renderers.ToArray()));
                }
                if (kit == "FieldLamp" || kit == "SurveyOffice")
                {
                    var lens = new GameObject("Lamp light");
                    lens.transform.SetParent(prefab.transform, false);
                    lens.transform.localPosition = Vector3.up * 1.62f;
                    var light = lens.AddComponent<Light>();
                    light.type = LightType.Point;
                    light.color = new Color(1, .74f, .48f);
                    light.intensity = 3.5f;
                    light.range = 8.5f;
                    light.shadows = LightShadows.None;
                    if (kit == "SurveyOffice")
                    {
                        lens.name = "Chart reading light";
                        lens.transform.localPosition = new Vector3(.93f, 2.59f, -1.13f);
                        lens.transform.localRotation = Quaternion.LookRotation(new Vector3(0f, -.76f, -.93f));
                        light.type = LightType.Spot;
                        light.color = new Color(1f, .91f, .79f);
                        light.spotAngle = 125f;
                        light.innerSpotAngle = 105f;
                        light.intensity = 1.4f;
                        light.range = 3.5f;
                    }
                }
                if (kit == "CanvasTreadle")
                {
                    var direction = new Vector3(-.162f, -.38f, .108f).normalized;
                    FitSpot(prefab, "Sail needle light", new Vector3(.586f, 1.565f, -.181f) + direction * .12f,
                        direction, 97f, 76f, .66f, 1.75f);
                }
                if (kit == "BeamInspectionLamp")
                {
                    var direction = new Vector3(-1.41f, -1.10f, -3.25f).normalized;
                    FitSpot(prefab, "Sailer inspection light", Vector3.up * .135f + direction * .274f,
                        direction, 76f, 48f, 7f, 6.9f);
                }
                if (kit == "ReturnsCounter")
                {
                    var direction = new Vector3(-.29f, -.73f, -.21f).normalized;
                    var lens = new Vector3(.45f, 1.991f, .51f) + direction * .225f;
                    FitSpot(prefab, "Return counter lamp", lens, direction, 102f, 81f, .68f, 2.25f);
                }
                if (kit == "SpecimenCabinet")
                {
                    var lens = new Vector3(.405f, 1.706f, .264f);
                    var direction = new Vector3(0f, -.58f, -.27f);
                    FitSpot(prefab, "Folio reading lamp", lens, direction, 108f, 85f, .58f, 1.65f);
                }
                if (kit == "PillarFieldBoard")
                    FitSpot(prefab, "Pillar map light", new Vector3(0f, 1.511f, .158f),
                        new Vector3(0f, -.48f, -.135f), 115f, 98f, .52f, 1.4f);
                if (kit == "GalleyServingLamp")
                    FitSpot(prefab, "Galley counter lamp", new Vector3(0f, -.648f, 0f),
                        Vector3.down, 118f, 98f, 1.33f, 2.35f);
                if (kit == "NorthgateScaleHouse")
                {
                    var direction = new Vector3(.39f, -.98f, -.78f).normalized;
                    var lens = new Vector3(-.68f, 2.35f, 1.97f) + direction * .19f;
                    FitSpot(prefab, "Weigh office reading lamp", lens, direction, 112f, 93f, 2.1f, 4f);
                }
                if (kit == "RelayTestHouse")
                {
                    var direction = new Vector3(-.10f, -.483f, -.870f).normalized;
                    var lens = new Vector3(.18f, 2.59f, -1.34f) + direction * .18f;
                    FitSpot(prefab, "Relay bench lamp", lens, direction, 111f, 94f, 1.18f, 3.4f);
                }
                if (kit == "AquiferWindpump")
                {
                    var drive = prefab.AddComponent<AquiferWindDrive>();
                    drive.wheel = FitPivot("Wheel", new Vector3(0, 6.48f, -.635f));
                    drive.link = FitPivot("Link", new Vector3(0, 5.52f, -.635f));
                    drive.slide = FitPivot("Slide", drive.link.localPosition);
                }

                if (kit == "PerchedRidgeBird" || kit == "FlyingRidgeBird")
                {
                    var bird = prefab.AddComponent<RidgeBirdMotion>();
                    if (kit == "PerchedRidgeBird")
                        bird.head = FitPivot("Head", new Vector3(0, .080f, .030f));
                    else
                    {
                        bird.port = FitPivot("WingPort", new Vector3(-.019f, .079f, .014f));
                        bird.starboard = FitPivot("WingStarboard", new Vector3(.019f, .079f, .014f));
                    }
                }
                Transform FitPivot(string name, Vector3 position)
                {
                    var pivot = new GameObject(name).transform;
                    pivot.SetParent(prefab.transform, false);
                    pivot.localPosition = position;
                    var parts = levels.SelectMany(level => level.renderers)
                        .Where(r => r.name == name + "Near" || r.name == name + "Far").ToArray();
                    if (!parts.Any(r => r.name == name + "Near") || !parts.Any(r => r.name == name + "Far"))
                        throw new InvalidOperationException("Missing moving mesh at " + kit + "/" + name);
                    foreach (var part in parts) part.transform.SetParent(pivot, true);
                    return pivot;
                }
                if (kit == "GateWindSleeve") GateWindSleeveRig.Fit(prefab, levels, Art);
                if (kit == "WashTrumpet")
                    prefab.AddComponent<WashTrumpetBloom>().flowers = prefab.GetComponentsInChildren<SkinnedMeshRenderer>();
                var lod = prefab.AddComponent<LODGroup>();
                lod.SetLODs(levels.ToArray());
                lod.RecalculateBounds();
                if (!PrefabUtility.SaveAsPrefabAsset(prefab, Art + kit + ".prefab"))
                    throw new InvalidOperationException("Could not save prefab " + kit);
            }
            finally { Object.DestroyImmediate(prefab); }
        }

        static float Ground(IEnumerable<MeshCollider> ground, float x, float z)
        {
            var ray = new Ray(new Vector3(x, 150, z), Vector3.down);
            float best = float.NegativeInfinity;
            foreach (var c in ground)
                if (c.Raycast(ray, out var hit, 300)) best = Mathf.Max(best, hit.point.y);
            if (float.IsNegativeInfinity(best)) throw new InvalidOperationException($"Ground missing at {x}, {z}");
            return best;
        }

        static void Install(bool extend, string reposition = null, bool reframe = false)
        {
            var scene = EditorSceneManager.OpenScene(Scene);
            var berms = GameObject.Find("Outer Berms").transform;
            var root = berms.Find(Root);
            if (root && !extend) throw new InvalidOperationException("Outposts are already placed. Edit the saved instances.");
            foreach (var kit in Kits)
                if (!AssetDatabase.LoadAssetAtPath<GameObject>(Art + kit + ".prefab")) MakePrefab(kit);
            var ground = berms.Find("Berms expanse/Ground").GetComponentsInChildren<MeshCollider>()
                .Append(berms.Find("Berms ground").GetComponent<MeshCollider>())
                .Concat(berms.Find("Berms variety").GetComponentsInChildren<MeshCollider>()
                    .Where(c => c.sharedMesh && c.sharedMesh.name.EndsWith("_COL", StringComparison.Ordinal))).ToArray();
            Physics.SyncTransforms();
            if (!root)
            {
                root = new GameObject(Root).transform;
                root.SetParent(berms, false);
            }
            foreach (var row in Layout)
            {
                var existing = root.Find(row.name);
                var trackMovesWithWagon = reposition == "Northgate tipping wagon" &&
                    (row.kit == "NorthgateWeighDeck" || row.kit == "TramStop");
                if (existing && row.name != reposition && !trackMovesWithWagon) continue;
                var asset = AssetDatabase.LoadAssetAtPath<GameObject>(Art + row.kit + ".prefab");
                var inst = existing ? existing.gameObject : (GameObject)PrefabUtility.InstantiatePrefab(asset, root);
                inst.name = row.name;
                var rotation = Quaternion.Euler(0, row.yaw, 0);
                if (row.kit == "ScourGravel" || row.kit == "Saltbush")
                {
                    var dx = Ground(ground, row.x + 1, row.z) - Ground(ground, row.x - 1, row.z);
                    var dz = Ground(ground, row.x, row.z + 1) - Ground(ground, row.x, row.z - 1);
                    rotation = Quaternion.FromToRotation(Vector3.up, new Vector3(-dx, 2f, -dz).normalized) * rotation;
                }
                var support = ground;
                if (row.kit == "SightingTable")
                {
                    Physics.SyncTransforms();
                    support = root.Find("Mesa survey terrace").GetComponentsInChildren<MeshCollider>();
                }
                var position = new Vector3(row.x, Ground(support, row.x, row.z), row.z);
                if (row.kit == "TipperWagon" || row.kit == "TramStop")
                    position += Vector3.up * .115f;
                if (row.kit == "BlueCupParcel")
                {
                    var counter = root.Find("Post parcel return counter");
                    position = counter.TransformPoint(new Vector3(-.77f, 1.015f, .065f));
                    rotation = counter.rotation;
                }
                if (row.kit == "BeamInspectionLamp")
                {
                    var arch = root.Find("West Fans service arch");
                    position = arch.TransformPoint(new Vector3(-.54f, 2.55f - .57f, 4.5f));
                    rotation = arch.rotation;
                }
                (string parent, Vector3 local, float yaw) display = row.kit switch
                {
                    "WindCutWestBank" => ("North dunes eastern cut bank", Vector3.zero, 0f),
                    "WedgedChockstone" => ("North dunes eastern cut bank", Vector3.zero, 0f),
                    "TornMadderSail" => ("West Fans hoisting frame", Vector3.zero, 0f),
                    "CanvasTreadle" => ("West Fans sail loft", new Vector3(1.37f, .314f, -.58f), 0f),
                    "SailMendingJob" => ("West Fans canvas treadle", Vector3.zero, 0f),
                    "LoftingBattens" => ("West Fans sail loft", new Vector3(0f, .314f, 0f), 0f),
                    "CanvasBoltRack" => ("West Fans sail loft", new Vector3(1.24f, .314f, -1.99f), 0f),
                    "SlipwareJarPair" => ("Karaveen unpacking trestle", new Vector3(.75f, 1.012f, .015f), 0f),
                    "NestedSlipBowls" => ("Karaveen unpacking trestle", new Vector3(-.81f, 1.012f, -.018f), -12f),
                    "GypsumRosette" => ("Wash pillar alcove", new Vector3(1.518f, .403f, .805f), -61.5f),
                    "GalleyServingLamp" => ("Fans camp galley", new Vector3(-1.31f, 2.582f, .61f), 0f),
                    "GalleySeedLoaf" => ("Fans camp galley", new Vector3(-.84f, 1.1265f, .20f), 0f),
                    "NorthgateWeighDeck" => ("Northgate tipping wagon", new Vector3(6.52f, 0f, 0f), 0f),
                    "TramBeamScale" => ("Northgate weigh house", new Vector3(.37f, .276f, -.49f), 0f),
                    "WagonTicketPress" => ("Northgate weigh house", new Vector3(-.58f, 1.2815f, 1.54f), 0f),
                    "HopperDustHood" => ("North wash dust cyclone", Vector3.zero, 0f),
                    "CollectorSkip" => ("North wash dust cyclone", Vector3.zero, 0f),
                    "BridgeTestBench" => ("Relay Knoll line test house", new Vector3(.12f, .48f, -2.65f), 0f),
                    "RoundChartRecorder" => ("Knoll bridge bench", new Vector3(-.70f, 1.44f, -.20f), 0f),
                    "CableHeadFrame" => ("Relay Knoll line test house", new Vector3(2.16f, .48f, -.08f), -90f),
                    "MudNestColony" => ("South ridge wind window", new Vector3(1.8f, 2.60f, .10f), 0f),
                    "PerchedRidgeBird" => ("South ridge mud nests", new Vector3(.678f, .269f, .428f), 64f),
                    "FlyingRidgeBird" => ("South ridge wind window", new Vector3(-1.5f, 6.9f, 1.6f), 0f),
                    "DeliveryHead" => ("Aquifer header trough", new Vector3(1.56f, 0f, 0f), 0f),
                    "DrawPail" => ("Aquifer header trough", new Vector3(-.985f, .311f, -.92f), 180f),
                    "SpecimenCabinet" => ("Waystation chart room", new Vector3(-2.42f, .23f, .50f), 90f),
                    "RidgeFieldFolio" => ("Waystation specimen cabinet", new Vector3(.40f, .9565f, .015f), 0f),
                    "FanSpecimenTray" => ("Waystation specimen cabinet", new Vector3(-.55f, .9565f, -.008f), 0f),
                    "FoldingFieldLoupe" => ("Waystation fan specimen", new Vector3(-.075f, .134f, .017f), 0f),
                    _ => (null, Vector3.zero, 0f)
                };
                if (display.parent != null)
                {
                    var parent = root.Find(display.parent);
                    position = parent.TransformPoint(display.local);
                    rotation = parent.rotation * Quaternion.Euler(0, display.yaw, 0);
                }
                inst.transform.SetPositionAndRotation(position, rotation);
                PrefabUtility.RecordPrefabInstancePropertyModifications(inst);
                PrefabUtility.RecordPrefabInstancePropertyModifications(inst.transform);
            }
            void CameraAt(string name, float x, float z, string target, float height, float targetX = 0f, float targetZ = 0f)
            {
                var existing = root.Find("cam_bo_" + name);
                if (existing && !reframe && target != reposition) return;
                var go = existing ? existing.gameObject : new GameObject("cam_bo_" + name);
                if (!existing) go.transform.SetParent(root, false);
                go.transform.position = new Vector3(x, Ground(ground, x, z) + 1.72f, z);
                go.transform.LookAt(root.Find(target).position + new Vector3(targetX, height, targetZ));
                var cam = existing ? go.GetComponent<Camera>() : go.AddComponent<Camera>();
                cam.enabled = false;
                cam.fieldOfView = 60;
                cam.nearClipPlane = .05f;
                cam.farClipPlane = 1600;
            }
            CameraAt("gate_wind", -82.9f, -21.3f, "West Gate wind sleeve", 5.46f, .90f, .25f);
            CameraAt("gate_intake", -64.8f, -6.9f, "West Gate dust intake", 2.35f);
            CameraAt("water_stop", -263f, 61.4f, "Waystation water fly", 1.8f);
            CameraAt("fans_service", -486.4f, -26.3f, "West Fans service arch", 1.95f);
            CameraAt("sail_loft", -502.5f, -21.8f, "West Fans sail loft", 1.70f, -2f);
            CameraAt("sail_treadle", -505.76f, -13.12f, "West Fans canvas treadle", 1.13f, -.19f);
            CameraAt("sailer", -495.65f, -31.3f, "West Fans sailer in cradles", 1.13f);
            CameraAt("berths", -264.0f, 61.8f, "Waystation field berths", 1.35f);
            CameraAt("receiver", -487.7f, -46.8f, "West Fans damaged receiver", 3.0f);
            CameraAt("karaveen_ware", -219.81f, 91.21f, "Karaveen water jars", .27f, .31f);
            CameraAt("carriage", -210f, 78.5f, "Karaveen goods carriage", 1.55f);
            CameraAt("wheelwright", -205.4f, 78.7f, "Caravan wheel repair", 1.28f);
            CameraAt("scrappers", -211f, -44.5f, "Scrapper stator hoist", 1.6f);
            CameraAt("sorting_shade", -207.5f, -44.9f, "Scrapper sorting shade", 1.49f);
            CameraAt("dispatch", -432.6f, 31.7f, "Post dispatch shelves", 1.7f);
            CameraAt("post_returns", -431.47f, 31.43f, "Post parcel return counter", 1.22f, -.53f, .20f);
            CameraAt("flume", -253.5f, -136.5f, "South wash bypass", 1.15f);
            CameraAt("mineral_pools", -251.3f, -133.2f, "South wash mineral pools", .64f, -1.35f);
            CameraAt("windpump", -301.4f, 115.8f, "Derrick windpump", 3.75f);
            CameraAt("wash", -240.9f, 26.8f, "North wash snag", 1.36f);

            CameraAt("survey_plates", -477.27f, 154.82f, "North dunes contact prints", 1.32f);
            CameraAt("dune_cut", -480.02f, 121.24f, "North dunes eastern cut bank", 2.45f);
            CameraAt("wedged_stone", -488.82f, 125.68f, "North dunes wedged stone", 3.51f, -2.10f, 1.85f);
            CameraAt("survey_wreck", -472.7f, 136.6f, "North dunes survey wreck", 1.13f);
            CameraAt("tube_receiving", -435.2f, -105.85f, "Tube receiving shed", 1.53f);
            CameraAt("tube_coupling", -425f, -103f, "Ruptured Tube coupling", 1.62f);
            CameraAt("terrace", -344.7f, 92.9f, "Mesa survey terrace", 1.56f);
            CameraAt("collector", -371.5f, 89.5f, "Mesa folding collector", 2.08f);
            CameraAt("dust_line", -249.3f, 148.5f, "North wash dust cyclone", 3.20f, .95f, .67f);
            CameraAt("conveyor", -243.1f, 165.4f, "North wash conveyor line", 1.76f);
            CameraAt("knoll_test_house", -341.7f, 23.1f, "Relay Knoll line test house", 1.97f);
            CameraAt("knoll_bench", -336.78f, 32.25f, "Knoll chart recorder", .39f, -.33f);
            CameraAt("fossil_wash", -376.3f, -.62f, "Western wash fallen fossil tree", .55f, 1.9f, .6f);
            CameraAt("quartz_hollow", -375.74f, 2.63f, "Western wash quartz hollow", .56f);
            CameraAt("knoll_cooler", -328.7f, 21.4f, "Knoll oil cooler", 1.53f);
            CameraAt("waystation_folio", -256.82f, 65.32f, "Waystation field folio", .32f);
            CameraAt("ridge_colony", -343.32f, -193.89f, "South ridge nesting bird", .075f);
            CameraAt("ridge_shore", -345.25f, -197.35f, "South ridge frond bed", .63f);
            CameraAt("ridge_window", -339.5f, -182.4f, "South ridge wind window", 2.38f);
            CameraAt("camp_bakehouse", -482.23f, -129.10f, "Fans camp bread oven", 1.08f, 1.14f);
            CameraAt("camp_galley", -478.9f, -128.6f, "Fans camp galley", 1.44f);
            CameraAt("survey_office", -263.6f, 59.6f, "Waystation chart room", 1.94f);
            CameraAt("chart_wall", -259.02f, 65.61f, "Waystation chart room", 1.75f, .20f, 2.20f);
            CameraAt("aquifer_draw", -310.3f, 132.15f, "Aquifer header trough", .73f);
            CameraAt("core_archive", -304.5f, 115.8f, "Derrick core archive", 1.09f);
            CameraAt("south_wash_flowers", -259.63f, -130.39f, "South wash trumpet by the rack", .70f);
            CameraAt("pillar_alcove", -153.75f, 95.54f, "Wash pillar alcove", 1.18f);
            CameraAt("weigh_house", -130.75f, 73.42f, "Northgate weigh house", 1.64f, -.48f);
            CameraAt("northgate_tram", -133.6f, 66.5f, "Northgate tipping wagon", 1.16f);
            CameraAt("wash_screen", -279.4f, -117.0f, "Wash rotary screen", 1.57f);
            CameraAt("wash_palms", -289.7f, 41.1f, "North wash fan palms", 2.90f);
            CameraAt("wash_crossing", -276.7f, 46.2f, "North wash broken culvert", 1.28f);
            var circuit = Object.FindFirstObjectByType<CityLightCircuit>();
            var lights = root.GetComponentsInChildren<Light>();
            var fieldLights = lights.Where(l => l.name == "Lamp light").ToArray();
            var workLights = lights.Except(fieldLights).ToArray();
            circuit.practicalLights = circuit.practicalLights.Except(workLights).Concat(fieldLights).Distinct().ToArray();
            circuit.nightOnlyLights = circuit.nightOnlyLights.Except(workLights).Concat(fieldLights).Distinct().ToArray();
            EditorUtility.SetDirty(circuit);
            Check(root);
            EditorSceneManager.MarkSceneDirty(scene);
            if (!EditorSceneManager.SaveScene(scene)) throw new IOException("Could not save the outposts");
        }

        static void Check(Transform root)
        {
            if (!root || root.GetComponentsInChildren<Camera>(true).Length != 52)
                throw new InvalidOperationException("Review cameras missing");
            var berms = root.parent;
            var protectedPoints = berms.GetComponentsInChildren<WorldInteractable>(true).Select(w => w.transform)
                .Concat(berms.GetComponentsInChildren<DroidEncounter>(true).SelectMany(e => e.spawns).Select(s => s.point))
                .Concat(berms.GetComponentsInChildren<WardenWaystation>(true).Select(w => w.respawnPoint))
                .Concat(GameObject.Find("Landmarks").GetComponentsInChildren<Transform>(true))
                .Where(t => t).ToArray();
            Physics.SyncTransforms();
            foreach (var row in Layout)
            {
                var item = root.Find(row.name);
                if (!item || PrefabUtility.GetPrefabAssetPathOfNearestInstanceRoot(item.gameObject) != Art + row.kit + ".prefab")
                    throw new InvalidOperationException("Broken prefab link at " + row.name);
                var lod = item.GetComponent<LODGroup>().GetLODs();
                if (lod.Length != 2 || lod.Any(l => l.renderers.Length == 0 || l.renderers.Any(r =>
                    !r || !(r is SkinnedMeshRenderer skin ? skin.sharedMesh : r.GetComponent<MeshFilter>().sharedMesh) || r.sharedMaterials.Any(m =>
                        !m || !AssetDatabase.GetAssetPath(m).EndsWith(".mat", StringComparison.Ordinal)))))
                    throw new InvalidOperationException("Invalid LOD or surface at " + row.name);
                var colliders = item.GetComponentsInChildren<MeshCollider>();
                if ((item.GetComponent<RidgeBirdMotion>() ? colliders.Length != 0 : colliders.Length == 0) || colliders.Any(c => !c.sharedMesh))
                    throw new InvalidOperationException("Missing collision at " + row.name);
                foreach (var point in protectedPoints)
                    foreach (var col in colliders)
                    {
                        var bounds = col.bounds;
                        var pos = point.position;
                        var closest = bounds.ClosestPoint(new Vector3(pos.x, bounds.center.y, pos.z));
                        if (Vector2.Distance(new Vector2(pos.x,pos.z), new Vector2(closest.x,closest.z)) < 1.6f)
                            throw new InvalidOperationException(row.name + " too near " + point.name);
                    }
            }
            // The invisible playable boundary must clear both mouths and the entire winding passage.
            var cutBank = root.Find("North dunes eastern cut bank");
            var boundary = berms.Find("Berms expanse/Boundary").GetComponentsInChildren<BoxCollider>();
            for (int station = -28; station <= 28; station++)
            {
                float along = station * .5f;
                float across = 1.24f * Mathf.Sin(.407f * along) + .45f * Mathf.Sin(.79f * along + .45f);
                var passage = cutBank.TransformPoint(new Vector3(-across, 1f, -along));
                if (boundary.Any(edge => (edge.ClosestPoint(passage) - passage).sqrMagnitude < 1f))
                    throw new InvalidOperationException("World boundary crosses the North Dunes passage");
            }
            foreach (var flower in root.GetComponentsInChildren<WashTrumpetBloom>(true))
                if (flower.flowers.Length != 2 || flower.flowers.Any(f =>
                    !f || f.sharedMesh.blendShapeCount != 1 || f.sharedMesh.GetBlendShapeName(0) != "Daytime bud"))
                    throw new InvalidOperationException("Flower lost its daytime bud at " + flower.name);
            var wagon = root.Find("Northgate tipping wagon");
            var weighDeck = root.Find("Northgate rail weighbridge");
            var window = root.Find("Northgate weigh house");
            var ticket = root.Find("Northgate wagon ticket");
            if (Vector3.Distance(wagon.TransformPoint(new Vector3(2.42f, .024f, .665f)),
                    weighDeck.TransformPoint(new Vector3(-4.10f, .024f, .665f))) > .01f ||
                Vector3.Distance(ticket.position, window.TransformPoint(new Vector3(-.58f, 1.2815f, 1.54f))) > .01f)
                throw new InvalidOperationException("Northgate scale rail or ticket press is off its seat");
            var sleeve = root.Find("West Gate wind sleeve").GetComponent<GateWindSleeve>();
            var skins = sleeve.GetComponentsInChildren<SkinnedMeshRenderer>();
            if (!sleeve.spindle || sleeve.cloth.Length != 4 || skins.Length != 2 ||
                System.Array.Exists(skins, skin => skin.bones.Length != 5 || skin.sharedMesh.bindposes.Length != 5))
                throw new InvalidOperationException("Missing cloth rig at the checkpoint wind sleeve");
            var nests = root.Find("South ridge mud nests");
            var nesting = root.Find("South ridge nesting bird").GetComponent<RidgeBirdMotion>();
            var circling = root.Find("South ridge circling bird").GetComponent<RidgeBirdMotion>();
            if (!nesting || !nesting.head || !circling || !circling.port || !circling.starboard
                || Vector3.Distance(nests.TransformPoint(new Vector3(.678f, .269f, .428f)), nesting.transform.position) > .005f)
                throw new InvalidOperationException("Ridge bird or nest mouth is misplaced");
            var drive = root.Find("Derrick windpump").GetComponent<AquiferWindDrive>();
            if (!drive || !drive.wheel || !drive.slide || !drive.link
                || drive.link.localPosition != drive.slide.localPosition
                || Mathf.Abs(drive.wheel.localPosition.y - drive.link.localPosition.y - .96f) > .001f)
                throw new InvalidOperationException("Invalid windpump shaft or wrist placement");
            var header = root.Find("Aquifer header trough");
            var outlet = root.Find("Aquifer delivery riser").TransformPoint(new Vector3(-.66f, .605f, -.010f));
            if (Vector3.Distance(header.TransformPoint(new Vector3(.90f, .605f, -.010f)), outlet) > .015f
                || Vector3.Distance(header.TransformPoint(new Vector3(-.985f, .311f, -.92f)), root.Find("Aquifer graduation pail").position) > .012f)
                throw new InvalidOperationException("Aquifer outlet or pail is off its support");
            var extensions = root.GetComponentsInChildren<MeshCollider>();
            foreach (var cameraName in new[] { "cam_westgate_post", "cam_bx_waystation", "cam_bx_west_outpost" })
            {
                var view = GameObject.Find(cameraName).transform;
                var sightline = new Ray(view.position, view.forward);
                if (extensions.Any(c => c.Raycast(sightline, out _, 6f)))
                    throw new InvalidOperationException("New geometry obscures the approach at " + cameraName);
            }
            var houseCamera = root.Find("cam_bo_knoll_test_house");
            var cooler = root.Find("Knoll oil cooler");
            var houseView = root.Find("Relay Knoll line test house").position + Vector3.up * 1.97f - houseCamera.position;
            var houseRay = new Ray(houseCamera.position, houseView.normalized);
            if (cooler.GetComponentsInChildren<MeshCollider>().Any(c => c.Raycast(houseRay, out _, houseView.magnitude)))
                throw new InvalidOperationException("The transformer obscures the test house review camera");
            var galley = root.Find("Fans camp galley");
            var counter = galley.position + 1.44f * Vector3.up;
            var cameraEye = root.Find("cam_bo_camp_galley").position;
            var viewToCounter = counter - cameraEye;
            foreach (var hit in Physics.RaycastAll(cameraEye, viewToCounter.normalized, viewToCounter.magnitude,
                Physics.DefaultRaycastLayers, QueryTriggerInteraction.Ignore))
                if (!hit.transform.IsChildOf(galley))
                    throw new InvalidOperationException("Camp service counter is obscured by " + hit.collider.name);
            var lamps = root.GetComponentsInChildren<Light>();
            var circuit = Object.FindFirstObjectByType<CityLightCircuit>();
            var reading = lamps.Single(l => l.name == "Chart reading light");
            var inspection = lamps.Single(l => l.name == "Sailer inspection light");
            var hull = root.Find("West Fans sailer in cradles").position + Vector3.up * 1.12f;
            var returnLamp = lamps.Single(l => l.name == "Return counter lamp");
            var returnCounter = root.Find("Post parcel return counter");
            var page = returnCounter.TransformPoint(new Vector3(.14f, 1.28f, .32f));
            var parcelSocket = returnCounter.TransformPoint(new Vector3(-.77f, 1.015f, .065f));
            if (Vector3.Distance(parcelSocket, root.Find("Post parcel seventeen").position) > .012f
                || Vector3.Angle(returnLamp.transform.forward, page - returnLamp.transform.position) > returnLamp.innerSpotAngle * .5f)
                throw new InvalidOperationException("Post parcel or writing lamp is misplaced");
            var folioLamp = lamps.Single(l => l.name == "Folio reading lamp");
            var folio = root.Find("Waystation field folio");
            var folioCentre = folio.TransformPoint(new Vector3(0f, .31f, .07f));
            var sample = root.Find("Waystation fan specimen");
            var loupe = root.Find("Waystation field loupe");
            if (Vector3.Distance(sample.TransformPoint(new Vector3(-.075f, .134f, .017f)), loupe.position) > .012f
                || Vector3.Angle(folioLamp.transform.forward, folioCentre - folioLamp.transform.position) > folioLamp.innerSpotAngle * .5f)
                throw new InvalidOperationException("Folio or lens is misplaced at the waystation");
            var relayLamp = lamps.Single(l => l.name == "Relay bench lamp");
            var bridge = root.Find("Knoll bridge bench");
            var recorder = root.Find("Knoll chart recorder");
            var chart = recorder.TransformPoint(new Vector3(0f, .398f, .154f));
            if (!relayLamp.enabled || Vector3.Distance(bridge.TransformPoint(new Vector3(-.70f, 1.44f, -.20f)), recorder.position) > .005f
                || Vector3.Angle(relayLamp.transform.forward, chart - relayLamp.transform.position) > relayLamp.innerSpotAngle * .5f)
                throw new InvalidOperationException("Relay recorder has left its shelf or reading light");
            var treadle = root.Find("West Fans canvas treadle");
            var cloth = root.Find("West Fans mending job");
            var hoist = root.Find("West Fans hoisting frame");
            var sail = root.Find("West Fans torn sail");
            var needleLamp = lamps.Single(l => l.name == "Sail needle light");
            var needle = cloth.TransformPoint(new Vector3(.37f, .935f, -.024f));
            if (Vector3.Distance(cloth.position, treadle.position) > .004f || Quaternion.Angle(cloth.rotation, treadle.rotation) > .1f
                || Vector3.Distance(sail.position, hoist.position) > .005f || Quaternion.Angle(sail.rotation, hoist.rotation) > .1f
                || !needleLamp.enabled || Vector3.Angle(needleLamp.transform.forward, needle - needleLamp.transform.position) > needleLamp.innerSpotAngle * .5f)
                throw new InvalidOperationException("West Fans sail, cloth or lamp has left its seat");
            var mapLamp = lamps.Single(l => l.name == "Pillar map light");
            var mapCentre = root.Find("Northgate wash field card").TransformPoint(new Vector3(0f, 1.036f, 0f));
            if (!mapLamp.enabled || Vector3.Angle(mapLamp.transform.forward, mapCentre - mapLamp.transform.position) > mapLamp.innerSpotAngle * .5f)
                throw new InvalidOperationException("Northgate field card is outside its lamp beam");
            var counterLamp = lamps.Single(l => l.name == "Weigh office reading lamp");
            var slip = ticket.TransformPoint(new Vector3(-.167f, .097f, -.025f));
            var loaf = root.Find("Fans galley seed loaf");
            var galleyLamp = lamps.Single(l => l.name == "Galley counter lamp");
            if (!galleyLamp.enabled || Vector3.Angle(galleyLamp.transform.forward, loaf.position - galleyLamp.transform.position) > galleyLamp.innerSpotAngle * .5f)
                throw new InvalidOperationException("Galley chopping board is outside the serving light");
            if (!counterLamp.enabled || Vector3.Angle(counterLamp.transform.forward, slip - counterLamp.transform.position) > counterLamp.innerSpotAngle * .5f
                || Vector3.Distance(galley.TransformPoint(new Vector3(-.84f, 1.1265f, .20f)), loaf.position) > .005f)
                throw new InvalidOperationException("Weigh ticket lighting or galley board placement is incorrect");
            if (!circuit || !returnLamp.enabled || !folioLamp.enabled || lamps.Length != 12 || lamps.Any(l => circuit.nightOnlyLights.Contains(l) != (l.name == "Lamp light")
                || circuit.practicalLights.Contains(l) != (l.name == "Lamp light")) || !reading.enabled || !inspection.enabled
                || Vector3.Angle(inspection.transform.forward, hull - inspection.transform.position) > inspection.innerSpotAngle * .5f
                || Vector3.Distance(inspection.transform.position, hull) >= inspection.range)
                throw new InvalidOperationException("Outpost light circuit or inspection beam alignment is incorrect");
            Debug.Log($"[Outposts] Verified {Kits.Count()} Blender kits, {Layout.Length} placements, " +
                "night circuit, review cameras, prefab links, LODs, surfaces, collision and gameplay clearance.");
        }

        public static void RunBatch()
        {
            try
            {
                var args = Environment.GetCommandLineArgs();
                var i = Array.IndexOf(args, "--steps");
                foreach (var step in (i < 0 ? "verify" : args[i+1]).Split(','))
                {
                    switch (step)
                    {
                        case "prefabs": foreach (var kit in Kits) MakePrefab(kit); break;
                        case "install": Install(false); break;
                        case "extend": Install(true); break;
                        case "cameras": Install(true, reframe: true); break;
                        case "verify":
                            EditorSceneManager.OpenScene(Scene);
                            Check(GameObject.Find("Outer Berms/" + Root)?.transform);
                            break;
                        default:
                            if (step.StartsWith("prefab:", StringComparison.Ordinal) && Kits.Contains(step.Substring(7)))
                                MakePrefab(step.Substring(7));
                            else if (step.StartsWith("place:", StringComparison.Ordinal) && Layout.Any(r => r.name == step.Substring(6)))
                                Install(true, step.Substring(6));
                            else
                                throw new ArgumentException(step);
                            break;
                    }
                }
                EditorApplication.Exit(0);
            }
            catch (Exception e) { Debug.LogException(e); EditorApplication.Exit(1); }
        }
    }
}
