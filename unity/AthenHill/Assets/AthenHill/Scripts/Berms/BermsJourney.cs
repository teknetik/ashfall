using System;
using System.Collections.Generic;
using System.Linq;
using UnityEngine;

namespace AthenHill
{
    [Serializable]
    public sealed class JourneyEquipmentOrder
    {
        public string id,title,recipe,item,brief,reward;
        public bool requiresFitted,afterRescue;
        public int rewardCredits=10;
    }
    // Workshop, equipment orders and the holdout meet here. Story receipts use the
    // existing v4 flags; charge/vehicle upgrades have additive vehicle save fields.
    public sealed class BermsJourney : MonoBehaviour
    {
        public const string PipDispatched = "journey:pip:dispatched", LegacyPip = "journey:pip:legacy";
        public GameSession session;
        public YardMuleVehicle mule;
        public FirstRobotEncounter pip;
        public WardenRescue rescue;
        public WorldInteractable departureBoard;
        public WorldInteractable equipmentBoard;
        public Transform trailEntry;
        public MuleUpgradeWorkOrder[] upgrades = Array.Empty<MuleUpgradeWorkOrder>();
        public JourneyEquipmentOrder[] equipmentOrders = Array.Empty<JourneyEquipmentOrder>();
        public string[] preparationOrders = { "order_kit_helmet", "order_nothing_off_the_shelf", "order_kit_arms", "order_kit_hands", "order_kit_legs" };
        public int expeditionCells = 10;
        FieldOrders orders;
        CraftingSession crafting;
        readonly Dictionary<WorldInteractable, Action> bindings = new Dictionary<WorldInteractable, Action>();
        float nextRefresh;
        bool Working => session && session.HasStarted && session.State == CityState.Play && !PhotoMode.Active;
        public bool FreightPaid => session && session.HasFlag(KaraveenCargoProgress.PaidFlag);
        public bool EquipmentReady => orders && orders.Progress != null && preparationOrders.All(orders.Progress.Completed)
            && equipmentOrders.All(EquipmentDone);
        public bool PreRescueEquipmentReady => equipmentOrders.Where(o=>!o.afterRescue).All(EquipmentDone);
        bool EquipmentDone(JourneyEquipmentOrder o)=>session&&session.HasFlag(o.id+":complete");
        bool EquipmentMet(JourneyEquipmentOrder o)
        {
            var model=crafting?crafting.Model:null;if(model==null)return false;
            return o.requiresFitted?model.Loadouts.Any(l=>l.FittedMods.Any(m=>m.Value==o.item)):
                model.CraftCount(o.recipe)>0||session.Shop.Quantity(o.item)>0||session.Character!=null
                    &&(session.Character.EquippedItems.Values.Contains(o.item)||session.Character.InstalledModifications.Any(m=>m.itemId==o.item));
        }
        public bool CanDispatchPip => FreightPaid && mule && mule.ExpeditionReady && EquipmentReady
            && rescue && rescue.Complete && orders.Progress.FreePlay;
        public bool PipAvailable => session && (session.HasFlag(PipDispatched) || session.HasFlag(PipRecoveryProgress.Heard));
        public bool LegacyRescue => session && session.HasFlag(LegacyPip);

        void Start()
        {
            orders = session.GetComponent<FieldOrders>(); crafting = session.GetComponent<CraftingSession>();
            foreach (var order in upgrades)
            {
                if (order == null || !order.post) continue;
                var captured = order;
                Action use = () => UseUpgrade(captured);
                bindings.Add(order.post, use); order.post.Used += use;
            }
            if (departureBoard) departureBoard.Used += DispatchPip;
            if (equipmentBoard) equipmentBoard.Used += UseEquipmentBoard;
            session.Talked+=OnTalked;
        }
        void OnDestroy()
        {
            foreach (var pair in bindings) if (pair.Key) pair.Key.Used -= pair.Value;
            if (departureBoard) departureBoard.Used -= DispatchPip;
            if (equipmentBoard) equipmentBoard.Used -= UseEquipmentBoard;
            if(session)session.Talked-=OnTalked;
        }
        bool CanUse(WorldInteractable point) => Working && point && point.isActiveAndEnabled && !YardMuleVehicle.Driven
            && session.player && Vector3.Distance(session.player.transform.position, point.transform.position) <= point.range;
        void Update()
        {
            if (!session || !session.HasStarted) return;
            // A rescue already begun on the previous player keeps its original field location.
            if (session.HasFlag(PipRecoveryProgress.Heard) && !session.HasFlag(PipDispatched) && !session.HasFlag(LegacyPip))
                session.SetFlag(LegacyPip);
            if (Time.unscaledTime < nextRefresh) return;
            nextRefresh = Time.unscaledTime + .2f;
            if(trailEntry&&session.HasFlag(PipDispatched)&&!session.HasFlag("journey:western_trail_seen")&&session.player
                &&Vector3.Distance(session.player.transform.position,trailEntry.position)<12)session.SetFlag("journey:western_trail_seen");
            foreach(var gear in equipmentOrders)
            {
                if(!session.HasFlag(gear.id)||EquipmentDone(gear)||!EquipmentMet(gear))continue;
                if(!session.Shop.Grant(null,0,gear.rewardCredits,out _))continue;
                session.SetFlag(gear.id+":complete");
                session.Notify(gear.reward+" Return to the Field Supply equipment board for the next job.",gear.title);
            }
            foreach (var order in upgrades)
            {
                if (order == null || !order.post) continue;
                bool fitted = mule.HasUpgrade(order.kind);
                order.post.prompt = fitted ? $"E · Check {order.title}" : !session.HasFlag(order.id)
                    ? $"E · Take {order.title} work order" : $"E · Fit {order.title} · {order.fittingCredits} credits";
                order.post.priority = 12;
            }
            if (departureBoard) departureBoard.prompt = session.HasFlag(PipDispatched)
                ? "E · Review the far signal route" : CanDispatchPip ? "E · Take the final Berms recovery job" : "E · Check expedition preparation";
            if(equipmentBoard)equipmentBoard.prompt="E · Read field armour and pack work orders";
        }
        public void UseEquipmentBoard()
        {
            if(!CanUse(equipmentBoard)||crafting?.Model==null)return;
            if(!FreightPaid){Tell("Complete the provision run first, then take Field Supply's expedition equipment jobs.");return;}
            var gear=equipmentOrders.FirstOrDefault(o=>!EquipmentDone(o));
            if(gear==null){Tell("The armour, pack and recovered rifle are ready for the far trail.");return;}
            if(gear.afterRescue&&(!rescue||!rescue.Complete)){Tell("Help the three Wardens at Ossa's relay outpost and recover their fallen patrol mate's rifle first.");return;}
            crafting.Model.Unlock(gear.recipe);session.SetFlag(gear.id);session.Journal?.Track(gear.id);Tell(gear.brief);
        }
        void OnTalked(NpcAgent npc)
        {
            if(!npc||!npc.definition||npc.definition.id!="npc_tamsin"||!FreightPaid||crafting?.Model==null)return;
            var gear=equipmentOrders.FirstOrDefault(o=>!EquipmentDone(o));
            if(gear==null||session.HasFlag(gear.id)||gear.afterRescue&&(!rescue||!rescue.Complete))return;
            crafting.Model.Unlock(gear.recipe);session.SetFlag(gear.id);session.Journal?.Track(gear.id);Tell(gear.brief);
        }
        public void UseUpgrade(MuleUpgradeWorkOrder order)
        {
            if (order == null || !CanUse(order.post) || !mule || crafting?.Model == null) return;
            if (!FreightPaid) { Tell("Deliver the provision load first. Dispatch releases the Mule for expedition work after payment."); return; }
            int index = Array.IndexOf(upgrades, order);
            if (index < 0) return;
            if (upgrades.Take(index).Any(o => !mule.HasUpgrade(o.kind)))
            { Tell("Start with the earlier workshop job: handling, then range, then speed."); return; }
            if (mule.HasUpgrade(order.kind)) { Tell(order.reward); return; }
            if (!session.HasFlag(order.id))
            {
                crafting.Model.Unlock(order.recipe);
                session.SetFlag(order.id); session.Journal?.Track(order.id); Tell(order.brief); return;
            }
            bool fitted = mule.TryFitExpeditionUpgrade(order, out var reason);
            Tell(reason); if (fitted) session.Cue(CitySoundCue.Trade);
        }
        public void DispatchPip()
        {
            if (!CanUse(departureBoard)) return;
            if (session.HasFlag(PipDispatched))
            { Tell("Use the western service opening at Growers, then follow the trail beyond the outpost to the far feeder reel. Carry nano cells for both directions; recover Pip and return here."); return; }
            if (!CanDispatchPip) { Tell(ReadinessObjective()); return; }
            if (!session.Shop.Grant("nano_cell", expeditionCells, 0, out var why)) { Tell(why + " Make room for the expedition's nano cells."); return; }
            session.SetFlag(PipDispatched);
            session.Journal?.Track("journey:far_signal");
            session.Radio($"Last job before the outer road. A maintenance signal is answering from the far western feeder reel. Take the northern lane to Growers' western service opening; the range backstop is no vehicle route. Your Mule is ready. Take these {expeditionCells} nano cells, stop to recharge with H, and keep enough for the return. Bring the caller to Second Shift.", "Second Shift · recovery dispatch");
        }
        string ReadinessObjective()
        {
            if (!FreightPaid) return "Finish A Load for Freight, then visit the Mule workshop in the Karaveen yard.";
            var next = upgrades.FirstOrDefault(o => !mule.HasUpgrade(o.kind));
            if (next != null) return $"Complete {next.title} at the Mule workshop in the Karaveen yard. Handling, range and speed are required for the far recovery.";
            if (!PreRescueEquipmentReady) return "Take Tamsin's field boots, frame pack and reserve-pouch work orders at Field Supply before the outpost rescue.";
            if (!orders.Progress.Completed("order_depot_foreman")) return "Follow Ossa's field orders through the Depot Foreman, then take her outpost distress call.";
            if (!rescue || !rescue.Complete) return "Answer Ossa's outpost distress call. Check all three surviving Wardens and recover the fallen Warden's rifle.";
            if (!EquipmentReady) return "Finish Ossa's field armour and Tamsin's recovered-rifle upgrade work order before taking the far recovery.";
            if (!orders.Progress.FreePlay) return "Finish Ossa's remaining Outer Berms orders, then return to Second Shift for the final recovery job.";
            return $"Read the recovery board at Second Shift by West Gate. Make room for {expeditionCells} nano cells.";
        }
        public void AddMissions(List<Mission> missions)
        {
            if (!FreightPaid) return;
            foreach(var gear in equipmentOrders)
            {
                bool done=EquipmentDone(gear),accepted=session.HasFlag(gear.id);
                if(!done&&!accepted&&gear!=equipmentOrders.FirstOrDefault(o=>!EquipmentDone(o)))continue;
                if(gear.afterRescue&&(!rescue||!rescue.Complete)&&!accepted)continue;
                var m=new Mission{id=gear.id,title=gear.title,giver="Tamsin · Field Supply",area="Ward and the Outer Berms",summary=gear.brief,
                    reward=gear.reward,status=done?MissionStatus.Complete:MissionStatus.Active};
                AddStep(m,accepted||done,"Read the work order at Field Supply's equipment board.",equipmentBoard.transform,"FIELD SUPPLY EQUIPMENT BOARD");
                AddStep(m,done,gear.brief,orders?orders.GuidancePoint("fabricator",out _):null,"BRANN'S BENCH");
                if(done)m.objective=gear.reward;missions.Add(m);
            }
            for (int i = 0; i < upgrades.Length; i++)
            {
                var o = upgrades[i]; bool fitted = mule.HasUpgrade(o.kind);
                if (i > 0 && !mule.HasUpgrade(upgrades[i - 1].kind)) break;
                var model = crafting ? crafting.Model : null;
                bool accepted = session.HasFlag(o.id);
                bool built = fitted || model != null && model.FinishedAtBench(o.recipe) && session.Shop.Quantity(o.part) > 0;
                bool donor = fitted || session.Shop.Quantity(o.donor) > 0;
                var m = new Mission { id = o.id, title = o.title, giver = "Karaveen workshop", area = "Ward and the Outer Berms",
                    summary = o.brief, reward = o.reward, status = fitted ? MissionStatus.Complete : MissionStatus.Active };
                AddStep(m, accepted || fitted, "Take the work order at its Mule workshop post.", o.post.transform, "MULE WORKSHOP");
                AddStep(m, donor, "Recover a " + (session.Shop.Spec(o.donor)?.name ?? o.donor) + " from the marked salvage site.", o.salvage, "DONOR SALVAGE");
                AddStep(m, built, "Build and test a " + (session.Shop.Spec(o.part)?.name ?? o.part) + " at Brann's bench.",
                    orders ? orders.GuidancePoint("fabricator", out _) : null, "BRANN'S BENCH");
                AddStep(m, fitted, $"Bring both parts and {o.fittingCredits} credits to the workshop post for fitting.", o.post.transform, "MULE WORKSHOP");
                if (fitted) m.objective = o.reward;
                missions.Add(m);
            }
            if (session.HasFlag(LegacyPip)) return;
            bool dispatched = session.HasFlag(PipDispatched), heard = session.HasFlag(PipRecoveryProgress.Heard);
            var prep = new Mission { id = "journey:preparation", title = "Beyond the Yard", giver = "Second Shift",
                area = "Ward → Outer Berms", summary = "The far western service trail is a vehicle journey. Earn expedition equipment, help the Wardens and prepare the Mule before answering the last recovery call.",
                reward = $"The final Berms recovery job and {expeditionCells} nano cells", status = dispatched ? MissionStatus.Complete : MissionStatus.Active,
                objective = ReadinessObjective(), target = departureBoard.transform, targetLabel = "SECOND SHIFT" };
            foreach (var o in upgrades) prep.steps.Add(new MissionStep { text = "Fit " + o.title, done = mule.HasUpgrade(o.kind) });
            prep.steps.Add(new MissionStep { text = "Prepare field boots, a frame pack and reserve-cell pouches", done = PreRescueEquipmentReady });
            prep.steps.Add(new MissionStep { text = "Rescue all three Wardens and recover the fallen Warden's rifle", done = rescue && rescue.Complete });
            prep.steps.Add(new MissionStep { text = "Finish the armour and recovered-rifle upgrade missions", done = EquipmentReady });
            prep.steps.Add(new MissionStep { text = "Complete Ossa's Outer Berms orders", done = orders && orders.Progress?.FreePlay == true });
            prep.steps.Add(new MissionStep { text = "Read Second Shift's final recovery briefing", done = dispatched });
            var current = prep.steps.FirstOrDefault(s => !s.done); if (current != null) current.current = true;
            missions.Add(prep);
            if (dispatched && !heard)
            {
                bool atTrail=!trailEntry||session.HasFlag("journey:western_trail_seen");
                var lead = new Mission { id = "journey:far_signal", title = "The Far Signal", giver = "Second Shift", area = "Outer Berms · western service trail",
                    summary = "A maintenance signal is repeating beside the far feeder reel, beyond the Warden outpost. This is the last recovery before the outer road.",
                    objective = atTrail?"Follow the western service trail to the far feeder reel. Stop and press H to recharge; reserve cells for the return.":"Drive via the northern lane to Growers' western service opening. Carry nano cells for the outward and return drive.",
                    reward = "Find the caller", target = atTrail?pip.fieldSeat:trailEntry, targetLabel = atTrail?"FAR FEEDER REEL":"WESTERN SERVICE OPENING", status = MissionStatus.Active };
                missions.Add(lead);
            }
        }
        static void AddStep(Mission m, bool done, string text, Transform target, string label)
        {
            bool current = !done && m.objective == null;
            m.steps.Add(new MissionStep { text = text, done = done, current = current });
            if (current) { m.objective = text; m.target = target; m.targetLabel = label; }
        }
        void Tell(string text) => session.Notify(text, "Expedition workshop");
        public object NativeSnapshot() => new { freightPaid = FreightPaid, equipmentReady = EquipmentReady, canDispatch = CanDispatchPip,
            pipAvailable = PipAvailable, legacyRescue = LegacyRescue, upgrades = upgrades.Select(o => new { o.id, o.title,
                accepted = session.HasFlag(o.id), fitted = mule.HasUpgrade(o.kind), position = new[] { o.post.transform.position.x, o.post.transform.position.y, o.post.transform.position.z } }),
            rescue = rescue ? rescue.NativeSnapshot() : null };
    }
}
