using System;
using System.Linq;
using NUnit.Framework;
using UnityEditor;
using UnityEngine;
namespace AthenHill.Tests
{
    /// Crafting depth phases 2-3 (24 Nov 2026): many short jobs at Brann's bench. Each job is its own bench object laid over
    /// the Steady Hands bench (AssemblySession.covers), its parts shown only while it is open; Torr's two jobs keep their
    /// shared table. Needs the prefabs of BrannJobsPass20261124 (prefabs step) and the Steady Hands / vest stand-in prefabs.
    public class BrannJobsTests
    {
        static readonly (string recipe, string assembly, string prefab, string station)[] Jobs =
        {
            ("recipe_alloy_plate", "assembly_alloy_plate", "AlloyPlateBench", Brann),
            ("recipe_wound_coil", "assembly_wound_coil", "WoundCoilBench", Brann),
            ("recipe_charge_cell_core", "assembly_charge_cell_core", "ChargeCellCoreBench", Brann),
            ("recipe_barrel_bored_alloy", "assembly_barrel_bored_alloy", "FabricationBenchBarrel", Fab), // Carl, 24 Nov: on the new fabrication bench
            ("recipe_cell_salvaged_capacitor", "assembly_cell_salvaged_capacitor", "CapacitorCellBench", Brann),
            ("recipe_field_helmet", "assembly_field_helmet", "FieldHelmetBench", Torr), // 24 Nov: a combine-parts job at Torr's bench, like the vest
        };
        const string Dir = "Assets/AthenHill/Data/Assembly/", Brann = "station_field_fabricator", Fab = "station_fabrication_bench", Torr = "station_armour_bench";
        static CraftingCatalog Data() => AssetDatabase.LoadAssetAtPath<CraftingCatalog>("Assets/AthenHill/Data/Crafting/WardCrafting.asset");
        static CityCatalog City() => AssetDatabase.LoadAssetAtPath<CityCatalog>("Assets/AthenHill/Data/CityCatalog.asset");
        static GameObject Prefab(string path) { var p = AssetDatabase.LoadAssetAtPath<GameObject>(path); if (!p) Assert.Ignore(path + " is not built (BrannJobsPass20261124 prefabs)."); return p; }

        GameObject[] made = new GameObject[0];
        GameObject Make(string path) { var g = UnityEngine.Object.Instantiate(Prefab(path)); made = made.Append(g).ToArray(); return g; }
        [TearDown] public void TearDown()
        {
            foreach (var g in made) if (g) { var s = g.GetComponent<AssemblySession>(); if (s) s.Close(false); UnityEngine.Object.DestroyImmediate(g); }
            made = new GameObject[0]; AssemblyCraftLink.ForgetDetached();
        }

        [Test] public void EveryShortJobIsSoundDataAndItsRecipeIsMadeByHandAtBrannsBench()
        {
            var data = Data();
            foreach (var (recipe, assembly, _, station) in Jobs)
            {
                var job = AssetDatabase.LoadAssetAtPath<AssemblyRecipe>(Dir + assembly + ".asset");
                Assert.That(job, Is.Not.Null, assembly + " asset");
                Assert.That(job.data.Validate(), Is.Empty, assembly + " validates");
                Assert.That(job.data.craftRecipeId, Is.EqualTo(recipe));
                var r = data.recipes.Single(x => x.id == recipe);
                Assert.That(r.assembly, Is.EqualTo(assembly), recipe + ".assembly (jobs/apply_assembly.py)");
                Assert.That(r.stationId, Is.EqualTo(station), recipe + " is made at its bench");
                Assert.That(job.data.modItemId, Is.EqualTo(r.outputItemId));
            }
        }

        [Test] public void NoTimedCraftForAShortJobWhileItsBenchIsThere()
        {
            var pack = new ShopModel(City().items); var model = new CraftingModel(Data(), City().items, pack, () => true);
            model.HandsOnAvailable = _ => true;
            foreach (var (recipe, _, _, _) in Jobs)
            {
                Assert.That(model.HasAssembly(recipe), recipe);
                Assert.That(model.NeedsHandMade(recipe), Is.True, recipe + " is built by hand, every time");
                Assert.That(model.TryCraft(recipe, Jobs.First(x => x.recipe == recipe).station, out var why), Is.False, recipe);
            }
            // without the bench system the timer may make it, so the game is never stuck (unchanged rule)
            model.HandsOnAvailable = _ => false;
            foreach (var (recipe, _, _, _) in Jobs) Assert.That(model.NeedsHandMade(recipe), Is.False, recipe);
        }

        [Test] public void EachJobHasItsOwnBenchAtBrannsStation()
        {
            foreach (var (_, assembly, prefab, station) in Jobs)
            {
                var g = Prefab(Dir + "Jobs/" + prefab + ".prefab");
                var bench = g.GetComponent<AssemblyBench>();
                Assert.That(bench.recipe.Id, Is.EqualTo(assembly));
                Assert.That(bench.stationId, Is.EqualTo(station));
                Assert.That(bench.audioTable.lines.All(l => l.clip == null), "Brann's lines at a short job are captions only");
                bench.Index(true);
                if (station != Fab) Assert.That(bench.Part("fixtures.vise"), Is.Not.Null, assembly + " brings its own copy of the fixtures");
                else Assert.That(bench.Part("fab.drillpress") && bench.Part("fab.lathe") && !bench.Part("fixtures.vise"), assembly + " brings its own machines to a bench that starts blank");
            }
        }

        [Test] public void AJobOpenOverBrannsBenchHidesHisPartsAndClosedShowsThemAgain()
        {
            var brann = Make(Dir + "SteadyHandsBenchStandIns.prefab").GetComponent<AssemblySession>();
            var plate = Make(Dir + "Jobs/AlloyPlateBench.prefab").GetComponent<AssemblySession>();
            var coil = Make(Dir + "Jobs/WoundCoilBench.prefab").GetComponent<AssemblySession>();
            foreach (var j in new[] { plate, coil }) { j.secondary = true; j.partsOnlyWhenOpen = true; j.covers = brann; }
            void Tick(AssemblySession want) { foreach (var s in new[] { brann, plate, coil }) s.UpdateTable(s == want); }

            Tick(null);
            Assert.That(brann.PartsHidden, Is.False, "nothing open: Brann's bench as it was");
            Assert.That(plate.PartsHidden && coil.PartsHidden, "nothing open: the jobs' kits are not on the bench");
            Assert.That(brann.bench.Part("fixtures.vise").gameObject.activeInHierarchy, "Brann's own vise is drawn");

            Assert.That(plate.Open(true), "the plate job opens (detached)");
            Tick(plate);
            Assert.That(brann.PartsHidden, "the plate job's copy of the bench stands in for Brann's");
            Assert.That(plate.PartsHidden, Is.False);
            Assert.That(coil.PartsHidden, "another job's kit stays off the bench");
            Assert.That(plate.bench.Part("plate.scrap_1").gameObject.activeInHierarchy, "the plate job's scrap is on the bench");
            Assert.That(brann.bench.Part("fixtures.vise").gameObject.activeInHierarchy, Is.False, "Brann's vise is not drawn twice");

            plate.Close(true); Tick(null);
            Assert.That(brann.PartsHidden, Is.False, "closed: Brann's bench is back");
            Assert.That(plate.PartsHidden, "closed: the plate job's kit is off the bench again");
            Assert.That(brann.bench.Part("fixtures.vise").gameObject.activeInHierarchy, "Brann's vise is drawn again");
        }

        [Test] public void ABenchNobodyCoversIsLeftAlone()
        {
            var brann = Make(Dir + "SteadyHandsBenchStandIns.prefab").GetComponent<AssemblySession>();
            var vise = brann.bench.Part("fixtures.vise").gameObject;
            for (int i = 0; i < 3; i++) brann.UpdateTable(false);
            Assert.That(brann.PartsHidden, Is.False); Assert.That(vise.activeInHierarchy);
        }

        [Test] public void TorrsTwoJobsStillShareTheirTable()
        {
            var vest = Make(Dir + "VestBenchStandIns.prefab").GetComponent<AssemblySession>();
            var repair = Make(Dir + "VestServiceBenchStandIns.prefab").GetComponent<AssemblySession>();
            vest.secondary = repair.secondary = true; repair.partsOnlyWhenOpen = true; vest.sharesTable = repair; repair.sharesTable = vest;
            vest.UpdateTable(false); repair.UpdateTable(false);
            Assert.That(vest.PartsHidden, Is.False, "the vest job's table is shown between visits");
            Assert.That(repair.PartsHidden, "the repair's parts only while it is open");
            Assert.That(repair.Open(true), "the repair opens (detached)");
            vest.UpdateTable(false); repair.UpdateTable(true);
            Assert.That(vest.PartsHidden, "the vest job's table gives way to the open repair");
            Assert.That(repair.PartsHidden, Is.False);
            repair.Close(false); vest.UpdateTable(false); repair.UpdateTable(false);
            Assert.That(vest.PartsHidden, Is.False); Assert.That(repair.PartsHidden);
        }

        [Test] public void TheWoundCoilIsPlayedByHandToAFineCoil()
        {
            var coil = Make(Dir + "Jobs/WoundCoilBench.prefab").GetComponent<AssemblySession>();
            AssemblyCraftLink.ForgetDetached();
            Assert.That(coil.Open(true), "the coil job opens (detached)");
            var bot = new AssemblyBot(coil, false);
            Assert.That(bot.PlayJob(), bot.Error + "\n" + string.Join("\n", bot.Log.Skip(Math.Max(0, bot.Log.Count - 8))));
            Assert.That(coil.LastResult, Is.Not.Null);
            Assert.That(coil.LastResult.quality, Is.EqualTo(CraftQuality.Fine));
        }
    
        [Test] public void TheBoredBarrelIsFusedBoredTurnedAndFittedOnTheFabricationBench()
        {
            var fab = Make(Dir + "Jobs/FabricationBenchBarrel.prefab").GetComponent<AssemblySession>();
            Assert.That(fab.bench.recipe.data.stages.Select(s => s.id), Is.EqualTo(new[] { "f0", "f1", "f2", "f3" }));
            AssemblyCraftLink.ForgetDetached();
            Assert.That(fab.Open(true), "the barrel job opens (detached)");
            var bot = new AssemblyBot(fab, false);
            Assert.That(bot.PlayJob(), bot.Error + "\n" + string.Join("\n", bot.Log.Skip(Math.Max(0, bot.Log.Count - 8))));
            Assert.That(fab.LastResult.quality, Is.EqualTo(CraftQuality.Fine));
            Assert.That(fab.bench.Part("fab.barrel").place, Is.EqualTo("pistol.frame/seat_barrel_fab"), "the new barrel is in the pistol");
            Assert.That(fab.bench.Part("pistol.barrel").place, Is.EqualTo("fab.bin/seat"), "the old one is in the bin");
        }
    
        [Test] public void TheHelmetJobCoversTorrsVestBenchAndLeavesItsRepairAlone()
        {
            var vest = Make(Dir + "VestBenchStandIns.prefab").GetComponent<AssemblySession>();
            var repair = Make(Dir + "VestServiceBenchStandIns.prefab").GetComponent<AssemblySession>();
            var helm = Make(Dir + "Jobs/FieldHelmetBench.prefab").GetComponent<AssemblySession>();
            vest.secondary = repair.secondary = helm.secondary = true; repair.partsOnlyWhenOpen = helm.partsOnlyWhenOpen = true;
            vest.sharesTable = repair; repair.sharesTable = vest; helm.covers = vest;
            void Tick(AssemblySession want) { foreach (var s in new[] { vest, repair, helm }) s.UpdateTable(s == want); }
            Tick(null);
            Assert.That(vest.PartsHidden, Is.False); Assert.That(repair.PartsHidden && helm.PartsHidden);
            Assert.That(helm.Open(true), "the helmet job opens (detached)");
            Tick(helm);
            Assert.That(vest.PartsHidden && repair.PartsHidden, "Torr's own jobs are off the table while the helmet is on it");
            Assert.That(helm.PartsHidden, Is.False);
            var bot = new AssemblyBot(helm, false);
            Assert.That(bot.PlayJob(), bot.Error + "\n" + string.Join("\n", bot.Log.Skip(Math.Max(0, bot.Log.Count - 8))));
            Assert.That(helm.LastResult.quality, Is.EqualTo(CraftQuality.Fine));
            Tick(null);
            Assert.That(vest.PartsHidden, Is.False, "the vest bench is back once the helmet job is closed");
            Assert.That(helm.PartsHidden);
        }
    }
}
