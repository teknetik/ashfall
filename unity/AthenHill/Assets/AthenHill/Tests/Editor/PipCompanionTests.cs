using System;
using System.Linq;
using NUnit.Framework;
using UnityEditor;
using UnityEngine;
using UnityEngine.InputSystem;
using Object = UnityEngine.Object;

namespace AthenHill.Tests
{
    public class PipCompanionTests
    {
        [TestCase(0, 1, 0)] [TestCase(1, .5f, 1)] [TestCase(1, -.5f, 2)]
        [TestCase(0, -1, 3)] [TestCase(-1, -.5f, 4)] [TestCase(-1, .5f, 5)] [TestCase(.01f, .02f, -1)]
        public void RadialHasSixStableDirectionsAndACancelCentre(float x, float y, int expected)
            => Assert.That(PipCompanionPolicy.Sector(new Vector2(x, y)), Is.EqualTo(expected));

        [Test]
        public void GuardLeashIsMeasuredFromTheGuardPoint()
        {
            var guard = Vector3.zero; var player = new Vector3(100, 0, 0);
            Assert.That(PipCompanionPolicy.CanPursue(player, guard, new Vector3(5,0,0), 8, PipOrder.Guard), Is.True);
            Assert.That(PipCompanionPolicy.CanPursue(player, guard, player, 8, PipOrder.Guard), Is.False);
            Assert.That(PipCompanionPolicy.CanPursue(player, guard, player, 8, PipOrder.Attack), Is.True);
        }
        [TestCase(false, true, false, false, false)] [TestCase(true, false, false, true, false)]
        [TestCase(true, true, true, false, false)] [TestCase(true, true, true, true, true)]
        public void HintsNeedAnActiveVisibleLeadAndRespectMemory(bool active, bool visible, bool noticed, bool asked, bool expected)
            => Assert.That(PipCompanionPolicy.CanHint(active, visible, noticed, asked), Is.EqualTo(expected));
        [Test]
        public void AnOldModelReplyCannotOverrideANewOrderOrClosedSession()
        {
            Assert.That(PipCompanionPolicy.CanApply(2,3,true,true,true), Is.False);
            Assert.That(PipCompanionPolicy.CanApply(2,2,false,true,true), Is.False);
            Assert.That(PipCompanionPolicy.CanApply(2,2,true,false,true), Is.False);
            Assert.That(PipCompanionPolicy.CanApply(2,2,true,true,false), Is.False);
            Assert.That(PipCompanionPolicy.CanApply(2,2,true,true,true), Is.True);
        }
        [Test]
        public void ModelCanOnlySelectAnOfferedObservation()
        {
            var choices = new[] { new PipObservation { id="rail", action="inspect", facts="Inspect the visible rail" } };
            Assert.That(PipCompanionPolicy.ValidAnswer(new PipBrainAnswer { choice_id="door",text="Turn a wheel" },choices,out _),Is.False);
            Assert.That(PipCompanionPolicy.ValidAnswer(new PipBrainAnswer { choice_id="rail",text="" },choices,out _),Is.False);
            Assert.That(PipCompanionPolicy.ValidAnswer(new PipBrainAnswer { choice_id="rail",text=new string('a',221) },choices,out _),Is.False);
            Assert.That(PipCompanionPolicy.ValidAnswer(new PipBrainAnswer { choice_id="rail",text="Check that rail." },choices,out var selected),Is.True);
            Assert.That(selected,Is.SameAs(choices[0]));
        }
        [Test]
        public void SaveKeepsTheOrderAnchorAndClueMemoryWithoutChangingVersionFour()
        {
            var data = new WardSaveData {version=4,pip=new PipCompanionState{order="Guard",anchor=new Vector3(1,2,3),noticed=new[]{"freight:rail"},chatter=0}};
            Assert.That(WardSaveFile.TryParse(WardSaveFile.Serialize(data),out var read,out _),Is.True);
            Assert.That(read.pip.order,Is.EqualTo("Guard")); Assert.That(read.pip.anchor,Is.EqualTo(new Vector3(1,2,3)));
            Assert.That(read.pip.noticed,Is.EqualTo(new[]{"freight:rail"}));
            Assert.That(WardSaveFile.TryParse("{\"version\":4}",out var old,out _),Is.True);
            // JsonUtility can materialize an empty nested record for an absent additive field.
            Assert.That(old.pip == null || old.pip.version != 1 || old.pip.order == "Assist" && old.pip.chatter == 1,
                Is.True, JsonUtility.ToJson(old.pip));
            Assert.That(PipCompanionPolicy.ValidOrder("EraseWorld",out _),Is.False);
            Assert.That(PipCompanionPolicy.ValidOrder("999",out _),Is.False);
        }
        [Test]
        public void StreamingPcmHandlesSplitSamplesAndSilenceOnUnderflow()
        {
            using var pcm=new PipSpeech.PcmStream();
            Assert.That(pcm.Push(new byte[]{0xff},1),Is.True);
            Assert.That(pcm.Buffered,Is.Zero);
            Assert.That(pcm.Push(new byte[]{0x7f,0,0x80},3),Is.True);
            var output=new float[4];pcm.Read(output);
            Assert.That(output[0],Is.EqualTo(32767f/32768).Within(.00001));
            Assert.That(output[1],Is.EqualTo(-1));Assert.That(output[2],Is.Zero);Assert.That(pcm.Buffered,Is.Zero);
        }
        [Test]
        public void LocalLibraryHasDistinctPlayableTakesForEveryCommandAndWarning()
        {
            var json=Resources.Load<TextAsset>("PipVoice/lines");Assert.That(json,Is.Not.Null);
            var library=JsonUtility.FromJson<PipLineLibrary>(json.text);
            foreach(string group in new[]{"follow","stay","guard","attack","recall","ideas","threat","blocked","clear","nothing","dock","inspect"})
            {
                var lines=library.lines.Where(l=>l.group==group).ToArray();Assert.That(lines.Length,Is.GreaterThanOrEqualTo(3),group);
                Assert.That(lines.Select(l=>l.text).Distinct().Count(),Is.EqualTo(lines.Length));
                foreach(var line in lines)Assert.That(Resources.Load<AudioClip>(line.resource)?.length,Is.GreaterThan(.1f),line.id);
            }
        }
        [Test]
        public void CommandBindingsDoNotStealAimOrTheEmpKey()
        {
            var controls=AssetDatabase.LoadAssetAtPath<InputActionAsset>("Assets/AthenHill/Data/Controls.inputactions");
            Assert.That(controls.FindAction("Aim").bindings.Any(b=>b.path=="<Mouse>/rightButton"),Is.True);
            Assert.That(controls.FindAction("NanoEmp").bindings.Any(b=>b.path=="<Keyboard>/q"),Is.True);
            Assert.That(controls.FindAction("CompanionMenu").bindings.Any(b=>b.path=="<Mouse>/middleButton"),Is.True);
            Assert.That(controls.FindAction("CompanionMenu").bindings.Any(b=>b.path=="<Gamepad>/leftShoulder"),Is.True);
        }
        [Test]
        public void CommandRaySkipsOurBodiesButStopsAtRealCover()
        {
            var player=GameObject.CreatePrimitive(PrimitiveType.Cube);
            var pip=GameObject.CreatePrimitive(PrimitiveType.Cube);
            var cover=GameObject.CreatePrimitive(PrimitiveType.Cube);
            var target=GameObject.CreatePrimitive(PrimitiveType.Cube);
            try
            {
                player.transform.position=new Vector3(0,100,1);pip.transform.position=new Vector3(0,100,2);
                cover.transform.position=new Vector3(0,100,3);target.transform.position=new Vector3(0,100,4);
                Physics.SyncTransforms();var ray=new Ray(new Vector3(0,100,0),Vector3.forward);
                Assert.That(PipRadialMenu.TryCommandHit(ray,10,player.transform,pip.transform,out var hit),Is.True);
                Assert.That(hit.transform,Is.EqualTo(cover.transform));
                Object.DestroyImmediate(cover);Physics.SyncTransforms();
                Assert.That(PipRadialMenu.TryCommandHit(ray,10,player.transform,pip.transform,out hit),Is.True);
                Assert.That(hit.transform,Is.EqualTo(target.transform));
            }
            finally{Object.DestroyImmediate(player);Object.DestroyImmediate(pip);if(cover)Object.DestroyImmediate(cover);Object.DestroyImmediate(target);}
        }
        [Test]
        public void GuardTargetRequiresAReachableFloorAtTheAimedHeight()
        {
            var floor=GameObject.CreatePrimitive(PrimitiveType.Cube);
            var roof=GameObject.CreatePrimitive(PrimitiveType.Cube);
            try
            {
                floor.layer=30;roof.layer=30;
                floor.transform.position=new Vector3(0,-.5f,0);floor.transform.localScale=new Vector3(20,1,20);
                roof.transform.position=new Vector3(3,1.55f,0);roof.transform.localScale=new Vector3(2,.1f,2);
                Physics.SyncTransforms();int mask=1<<30;var from=Vector3.zero;
                Assert.That(PipRadialMenu.TryGuardPoint(from,new Vector3(0,0,3),mask,14,out var point),Is.True);
                Assert.That(point,Is.EqualTo(new Vector3(0,0,3)));
                Assert.That(PipRadialMenu.TryGuardPoint(from,new Vector3(3,1.6f,0),mask,14,out point),Is.False);
                Assert.That(point,Is.EqualTo(from));
                Object.DestroyImmediate(floor);Physics.SyncTransforms();
                Assert.That(PipRadialMenu.TryGuardPoint(from,new Vector3(0,0,3),mask,14,out _),Is.False);
            }
            finally{if(floor)Object.DestroyImmediate(floor);Object.DestroyImmediate(roof);}
        }
        [Test]
        public void LocalNavigationRoutesAroundSolidCoverAndRejectsMissingFloor()
        {
            var floor=GameObject.CreatePrimitive(PrimitiveType.Cube);var wall=GameObject.CreatePrimitive(PrimitiveType.Cube);
            try
            {
                floor.layer=30;wall.layer=30;
                floor.transform.position=new Vector3(0,-.5f,0);floor.transform.localScale=new Vector3(20,1,20);
                wall.transform.position=new Vector3(0,1,0);wall.transform.localScale=new Vector3(.5f,2,3);
                Physics.SyncTransforms();int mask=1<<30;
                var from=new Vector3(-3,0,0);var to=new Vector3(3,0,0);
                Assert.That(PipNavigation.Segment(from,to,mask),Is.False);
                var path=PipNavigation.FindPath(from,to,mask);Assert.That(path,Is.Not.Null);Assert.That(path.Count,Is.GreaterThan(1));
                foreach(var point in path){Assert.That(PipNavigation.Segment(from,point,mask),Is.True);from=point;}
                Assert.That(Vector3.Distance(path.Last(),to),Is.LessThan(.8f));
                Object.DestroyImmediate(floor);Physics.SyncTransforms();
                Assert.That(PipNavigation.FindPath(new Vector3(-3,0,0),to,mask),Is.Null);
            }
            finally{if(floor)Object.DestroyImmediate(floor);Object.DestroyImmediate(wall);}
        }
    }
}
