using System.Collections.Generic;
using System.Linq;
using System.Reflection;
using NUnit.Framework;
using UnityEditor;
using UnityEngine;
namespace AthenHill.Tests
{
    /// Opening pacing phase 2 (23 Nov 2026): a shorter first build. On the player's first Steady Hands job (the recipe never
    /// finished at the bench) Brann does the steps in AssemblyRecipeData.firstBuild for them, on the bench and with a caption,
    /// and they count nothing in the quality; every later build plays all of them. Never a timer: the rest is by hand.
    public class SteadyHandsFirstBuildTests
    {
        const string PrefabPath = "Assets/AthenHill/Data/Assembly/SteadyHandsBench.prefab";
        const string Grip = "recipe_grip_stabilised_pistol";
        static AssemblyRecipeData Data() => AssetDatabase.LoadAssetAtPath<AssemblyRecipe>("Assets/AthenHill/Data/Assembly/assembly_grip_stabilised_pistol.asset").data;
        static string Sig(AssemblyActionDef a) => $"{a.verb}|{a.mode}|{a.tool}|{a.toolMode}";
        static IEnumerable<AssemblyStepDef> Required(AssemblyRecipeData d) => d.Steps.Where(s => !s.recovery && !s.optional);

        GameObject go; AssemblySession session; AssemblyBench bench;
        [SetUp] public void SetUp()
        {
            var prefab = AssetDatabase.LoadAssetAtPath<GameObject>(PrefabPath); Assert.That(prefab, Is.Not.Null);
            go = Object.Instantiate(prefab); session = go.GetComponent<AssemblySession>(); bench = go.GetComponent<AssemblyBench>();
            AssemblyCraftLink.ForgetDetached();
        }
        [TearDown] public void TearDown()
        {
            AssemblySession.FirstBuildOverride = null;
            if (session) session.Close(false); if (go) Object.DestroyImmediate(go);
            AssemblyCraftLink.ForgetDetached();
        }

        [Test] public void BrannsStepsAreRepetitionAndAboutAQuarterOfTheWork()
        {
            var d = Data();
            Assert.That(d.Validate(), Is.Empty);
            var help = d.firstBuild.Select(h => h.step).ToList();
            Assert.That(help, Is.Unique); Assert.That(d.firstBuild.All(h => h.caption.Length > 0), "every step Brann does has a caption");
            int all = Required(d).Sum(s => s.actions.Length), helped = Required(d).Where(s => help.Contains(s.id)).Sum(s => s.actions.Length);
            TestContext.WriteLine($"required actions: {all} (later builds), {all - helped} by hand on the first build ({helped} by Brann, {100f * helped / all:0.0} %)");
            Assert.That(all, Is.EqualTo(186)); Assert.That(helped, Is.EqualTo(47));
            Assert.That((float)helped / all, Is.InRange(.2f, .35f));
            // Brann never does the first of anything: every verb, tool and bit setting of his steps the player has met before
            var seen = new HashSet<string>();
            foreach (var step in Required(d))
            {
                if (help.Contains(step.id)) foreach (var a in step.actions) Assert.That(seen, Does.Contain(Sig(a)), $"{step.id}:{a.key} would be the player's first {Sig(a)}");
                else foreach (var a in step.actions) seen.Add(Sig(a));
            }
            // the core of the craft and its proof stay with the player
            foreach (var id in new[] { "s0.card_before", "s1.clamp", "s2.swap", "s2.screws", "s2.pry", "s3.strip", "s3.tin", "s3.loop", "s3.cut", "s3.drill", "s4.press", "s5.torque", "s5.seam", "s6.slide", "s7.card_after", "s7.leave" })
                Assert.That(help, Does.Not.Contain(id), id);
        }

        [Test] public void BrannsWorkIsNeitherCreditNorBlameAndIsSaved()
        {
            var d = Data(); var help = new HashSet<string>(d.firstBuild.Select(h => h.step));
            var plain = new AssemblyJob(d); var first = new AssemblyJob(d);
            foreach (var id in help) Assert.That(first.MarkHelped(id), id);
            foreach (var step in d.Steps.Where(s => !s.recovery))
            {
                plain.CompleteStep(step.id, .6f, true);
                first.CompleteStep(step.id, help.Contains(step.id) ? 1f : .6f, true);
            }
            Assert.That(plain.Complete && first.Complete);
            Assert.That(first.Score, Is.EqualTo(plain.Score).Within(1e-4), "a perfect hand from Brann does not lift the player's score");
            Assert.That(first.Quality, Is.EqualTo(plain.Quality));
            var copy = AssemblyJob.FromBlob(d, first.ToBlob());
            Assert.That(copy.HelpedSteps, Is.EquivalentTo(help)); Assert.That(copy.Score, Is.EqualTo(first.Score).Within(1e-4));
            Assert.That(AssemblyJob.FromBlob(d, plain.ToBlob()).HelpedSteps, Is.Empty);
        }

        // 23 Nov 2026 (Carl: "still work to do on the bench"): the whole first build, start to finish, played by the bot's
        // mouse on the installed bench art (its empties along +Y; the stand-in bench missed the vise), Brann's steps
        // included, the vise seats among them
        [Test] public void TheWholeFirstBuildPlaysThroughOnTheRealBench()
        {
            AssemblySession.FirstBuildOverride = true;
            Assert.That(session.Open(true), Is.True); Assert.That(session.FirstBuild);
            var byHand = new HashSet<string>(); session.ActionDone += (step, key) => byHand.Add(step);
            var bot = new AssemblyBot(session, false);
            Assert.That(bot.PlayJob(), Is.True, bot.Error);
            Assert.That(session.LastResult, Is.Not.Null, "the job finished");
            var help = Data().firstBuild.Select(h => h.step).ToList();
            Assert.That(session.HelpedThisSitting, Is.EquivalentTo(help), "Brann did each of his steps once");
            foreach (var id in help) Assert.That(byHand, Does.Not.Contain(id), id + " counted as the player's");
            foreach (var id in new[] { "s1.clamp", "s2.swap", "s3.strap", "s5.seam" }) Assert.That(byHand, Does.Contain(id), id + " by hand");
        }

        [Test] public void OnTheFirstBuildBrannDoesHisStepsAndTheHandsDoTheRest()
        {
            AssemblySession.FirstBuildOverride = true;
            Assert.That(session.Open(true), Is.True); Assert.That(session.FirstBuild);
            var byHand = new List<string>(); session.ActionDone += (step, key) => byHand.Add(step);
            var bot = new AssemblyBot(session, false);
            Assert.That(bot.PlayThrough(1), Is.True, bot.Error);
            Assert.That(session.Job.StageIndex, Is.EqualTo(2));
            // s1.scales and, as s2 opened, the tray: done by Brann, shown on the bench, captioned, never credited to the hands
            Assert.That(session.HelpedThisSitting, Is.EqualTo(new[] { "s1.scales", "s0.salvage" }));
            Assert.That(session.Job.IsDone("s1.scales") && session.Job.Helped("s1.scales"));
            Assert.That(bench.Part("pistol.scale_l").place, Is.Not.EqualTo("seat"), "the scales are off the frame");
            Assert.That(bench.Part("servo.case_body").place, Is.EqualTo("fixtures.tray/seat_servo"), "the servo is in the tray");
            Assert.That(byHand, Does.Not.Contain("s1.scales").And.Not.Contain("s0.salvage"));
            Assert.That(session.VoiceAsked, Does.Contain("caption:s1.scales").And.Contain("caption:s0.salvage"));
            Assert.That(session.VoiceAsked, Does.Not.Contain("step.done:s1.scales"));
            Assert.That(session.Next.Value.Id, Is.EqualTo("s2.swap:open"));
            // stepping back and coming back mid-build: what Brann did stays done and his
            session.Close(true);
            Assert.That(session.Open(true), Is.True);
            Assert.That(session.Job.Helped("s1.scales") && session.Job.Helped("s0.salvage"));
            Assert.That(session.Job.StageIndex, Is.EqualTo(2));
            // the score is the hands' own: the same job without Brann's steps scores the same
            var without = AssemblyJob.FromBlob(session.Job.Recipe, session.Job.ToBlob());
            Assert.That(without.Score, Is.EqualTo(session.Job.Score).Within(1e-4));
            Assert.That(session.DevFinish(.6f)); Assert.That(session.LastResult, Is.Not.Null);
        }

        [Test] public void LaterBuildsPlayEveryStepByHand()
        {
            AssemblySession.FirstBuildOverride = false;
            Assert.That(session.Open(true), Is.True); Assert.That(session.FirstBuild, Is.False);
            var bot = new AssemblyBot(session, false);
            var key = session.Job.Step("s1.scales").actions[0].key;
            Assert.That(bot.PlayUntil("s1.scales:" + key), Is.True, bot.Error);
            Assert.That(session.HelpedThisSitting, Is.Empty); Assert.That(session.Job.IsDone("s1.scales"), Is.False);
        }

        [Test] public void TheCraftingSystemSaysWhichBuildItIs()
        {
            var city = AssetDatabase.LoadAssetAtPath<CityCatalog>("Assets/AthenHill/Data/CityCatalog.asset");
            var data = AssetDatabase.LoadAssetAtPath<CraftingCatalog>("Assets/AthenHill/Data/Crafting/WardCrafting.asset");
            var rig = new GameObject("first build rig"); rig.SetActive(false);
            try
            {
                var crafting = rig.AddComponent<CraftingSession>(); crafting.data = data;
                var pack = new ShopModel(city.items); var model = new CraftingModel(data, city.items, pack, () => true); model.Unlock(Grip);
                crafting.GetType().GetProperty("Model", BindingFlags.Instance | BindingFlags.Public | BindingFlags.NonPublic).SetValue(crafting, model);
                session.session = null; session.craftOverride = crafting;
                void Parts() => Assert.That(pack.TryApply(new[] { new KeyValuePair<string, int>("scavenger_pistol_broken", 1), new KeyValuePair<string, int>("droid_servo_damaged", 1), new KeyValuePair<string, int>("scrap_alloy", 2), new KeyValuePair<string, int>("nanite_residue", 2) }, 0, out var r), r);
                Parts();
                Assert.That(session.Open(false), Is.True, session.LastNotice); Assert.That(session.Detached, Is.False);
                Assert.That(session.FirstBuild, "never finished at the bench: the first build");
                Assert.That(session.DevFinish(.8f)); Assert.That(model.FinishedAtBench(Grip));
                Parts(); AssemblyCraftLink.ForgetDetached();
                Assert.That(session.Open(false), Is.True, session.LastNotice);
                Assert.That(session.FirstBuild, Is.False, "the second build is the full job");
            }
            finally { Object.DestroyImmediate(rig); }
        }

        [Test] public void BrannsFirstBuildAndServoDialogueAreVoiced()
        {
            var brann = AssetDatabase.LoadAssetAtPath<NpcDefinition>("Assets/AthenHill/Data/npc_brann.asset");
            foreach (var n in brann.nodes) Assert.That(n.voice, Is.Not.Null, "npc_brann/" + n.id + " missing voice clip");
            var table = AssetDatabase.LoadAssetAtPath<AssemblyAudioTable>("Assets/AthenHill/Data/Assembly/AssemblyAudioTable.asset");
            Assert.That(table.FindLine("stage.wait:2")?.clip, Is.Not.Null, "stage.wait:2 voiced");
            Assert.That(table.FindLine("caption.burst:s2.trunnion")?.clip, Is.Not.Null, "caption.burst:s2.trunnion voiced");
            foreach (var h in Data().firstBuild)
            {
                var line = table.FindLine("caption:" + h.step);
                Assert.That(line, Is.Not.Null, "missing audio table line caption:" + h.step);
                Assert.That(line.clip, Is.Not.Null, "missing clip on caption:" + h.step);
            }
        }
    }
}
