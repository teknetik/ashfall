using System;
using System.Collections.Generic;
using System.Linq;
using UnityEngine;

namespace AthenHill
{
    public sealed class WardenRescue : MonoBehaviour
    {
        public const string MissionId = "journey:warden_rescue", Accepted = MissionId + ":accepted", Cleared = MissionId + ":cleared", Rifle = MissionId + ":rifle";
        public GameSession session;
        public DroidEncounter attackers;
        public WorldInteractable distressPost, fallenRifle;
        public WorldInteractable[] wardens = Array.Empty<WorldInteractable>();
        public ActorAnimation[] survivorActors = Array.Empty<ActorAnimation>();
        public GameObject rifleProp;
        public string[] requiredOrders = { "order_depot_foreman" };
        public int rewardCredits = 40, rewardRounds = 24;
        FieldOrders orders;
        bool boundEncounter;
        readonly Dictionary<WorldInteractable, Action> bindings = new Dictionary<WorldInteractable, Action>();
        public static string Aided(int i) => MissionId + ":aided:" + i;
        public static string Defeated(int i) => MissionId + ":enemy:" + i;
        public bool Complete => session && session.HasFlag(Rifle);
        public bool Available => session && orders && orders.Progress != null && requiredOrders.All(orders.Progress.Completed)
            && session.GetComponent<BermsJourney>() && session.GetComponent<BermsJourney>().PreRescueEquipmentReady;
        bool AllSafe => wardens.Length == 3 && Enumerable.Range(0, 3).All(i => session.HasFlag(Aided(i)));
        bool Working => session && session.HasStarted && session.State == CityState.Play && !PhotoMode.Active;
        bool CanUse(WorldInteractable p) => Working && p && p.isActiveAndEnabled && !YardMuleVehicle.Driven && session.player
            && Vector3.Distance(session.player.transform.position, p.transform.position) <= p.range;
        void Start()
        {
            orders = session.GetComponent<FieldOrders>();
            if (distressPost) distressPost.Used += Accept;
            if (fallenRifle) fallenRifle.Used += ClaimRifle;
            for (int i = 0; i < wardens.Length; i++)
            {
                int index = i; Action action = () => Aid(index);
                bindings.Add(wardens[i], action); wardens[i].Used += action;
            }
            attackers.Created += BindEncounter;
        }
        void OnDestroy()
        {
            if (distressPost) distressPost.Used -= Accept;
            if (fallenRifle) fallenRifle.Used -= ClaimRifle;
            foreach (var pair in bindings) if (pair.Key) pair.Key.Used -= pair.Value;
            if (attackers) attackers.Created -= BindEncounter;
        }
        public void Accept()
        {
            if (!CanUse(distressPost)) return;
            if (!Available && !session.HasFlag(Accepted)) { Tell("Finish Ossa's armour and field-pack preparation before taking the outpost call."); return; }
            if (!session.HasFlag(Accepted))
            {
                session.SetFlag(Accepted); session.Journal?.Track(MissionId);
                session.Radio("Three Wardens are pinned behind the old relay outpost. A fourth is down. Clear the machines, check each survivor, then recover the fallen Warden's rifle. Bring it back into service; we need it on the road.", "Warden Ossa");
            }
            else Tell(Complete ? "All three Wardens are safe. The recovered rifle is yours." : "The relay outpost is west of the waystation. Clear its attackers, then check all three Wardens.");
            attackers.Activate();
        }
        void BindEncounter(DroidEncounter encounter)
        {
            if (boundEncounter) return; boundEncounter = true;
            for (int i = 0; i < encounter.Droids.Count; i++)
            {
                int index = i; var d = encounter.Droids[i];
                if (session.HasFlag(Cleared) || session.HasFlag(Defeated(i))) d.RetireSilently();
                d.Killed += _ => { session.SetFlag(Defeated(index)); if (attackers.Cleared) session.SetFlag(Cleared); };
            }
        }
        void Update()
        {
            if (!session || !session.HasStarted) return;
            bool accepted = session.HasFlag(Accepted), clear = session.HasFlag(Cleared);
            if (accepted && !attackers.Spawned) attackers.Activate();
            // New Game/Continue replace flags while the scene stays loaded. Restore the
            // same combatants, including dead receipts, rather than minting another wave.
            if (attackers.Spawned)
            {
                for (int i = 0; i < attackers.Droids.Count; i++)
                {
                    var d = attackers.Droids[i];
                    if(!accepted){if(d.Health.Alive)d.gameObject.SetActive(false);continue;}
                    bool dead = clear || session.HasFlag(Defeated(i));
                    if (dead && d.Health.Alive) d.RetireSilently();
                    else if (!dead && !d.Health.Alive) { d.gameObject.SetActive(true); d.ResetToHome(true); }
                    else if(!dead&&!attackers.Parked&&!d.gameObject.activeSelf)d.gameObject.SetActive(true);
                }
                if (accepted && !clear && attackers.Cleared) session.SetFlag(Cleared);
            }
            if (distressPost) { distressPost.enabled = !Complete; distressPost.prompt = accepted ? "E · Review Warden distress call" : "E · Take Warden outpost rescue"; distressPost.priority = 9; }
            for (int i = 0; i < wardens.Length; i++) if (wardens[i])
            {
                wardens[i].enabled = accepted; wardens[i].priority = session.HasFlag(Aided(i)) ? 15 : 35;
                wardens[i].prompt = session.HasFlag(Aided(i)) ? "E · Warden safe" : clear ? "E · Check the surviving Warden" : "E · Warden pinned down · clear the machines";
                if (i < survivorActors.Length && survivorActors[i]) survivorActors[i].SetMotion(0, false, !clear);
            }
            if (fallenRifle) { fallenRifle.enabled = accepted && !Complete; fallenRifle.priority = AllSafe ? 40 : 32;
                fallenRifle.prompt = AllSafe ? "E · Recover the fallen Warden's rifle" : "E · Fallen Warden · check the survivors first"; }
            if (rifleProp) rifleProp.SetActive(!Complete);
        }
        public void Aid(int index)
        {
            if (index < 0 || index >= wardens.Length || !CanUse(wardens[index]) || !session.HasFlag(Accepted)) return;
            if (!session.HasFlag(Cleared)) { Tell("The Wardens are pinned down. Clear the outpost's attacking machines first."); return; }
            if (!session.HasFlag(Aided(index)))
            {
                session.SetFlag(Aided(index));
                Tell(AllSafe ? "All three are safe. Their fallen patrol mate's rifle is beside the low wall. Take it with their blessing." : $"Warden checked and safe · {Enumerable.Range(0, 3).Count(i => session.HasFlag(Aided(i)))}/3.");
            }
        }
        public void ClaimRifle()
        {
            if (!CanUse(fallenRifle) || Complete || !session.HasFlag(Accepted) || !session.HasFlag(Cleared) || !AllSafe) return;
            var craft = session.GetComponent<CraftingSession>()?.Model;
            bool owns = craft != null && craft.HasWeapon("weapon_field_rifle");
            var items = new List<KeyValuePair<string, int>> { new KeyValuePair<string, int>("ammo_rifle_standard", rewardRounds) };
            if (!owns) items.Add(new KeyValuePair<string, int>("field_rifle", 1));
            if (!session.Shop.TryApply(items, rewardCredits, out var why)) { Tell(why + " Make room for the rifle and ammunition, then return."); return; }
            craft?.Unlock("recipe_rifle_precision_barrel");
            session.SetFlag(Rifle);
            Tell(owns ? $"Patrol recovered. {rewardRounds} rounds and {rewardCredits} credits received; your field rifle is already in service."
                : $"The fallen Warden's rifle is yours. {rewardRounds} rounds and {rewardCredits} credits received. Brann can teach you to improve its barrel.");
        }
        public void AddMission(List<Mission> missions)
        {
            if (!Available && !session.HasFlag(Accepted)) return;
            bool accepted = session.HasFlag(Accepted), clear = session.HasFlag(Cleared);
            var m = new Mission { id = MissionId, title = "Three Still Answer", giver = "Warden Ossa", area = "Outer Berms · relay outpost",
                summary = "Three Wardens are pinned down at a relay outpost. Their fourth patrol mate has fallen. Clear the machines and check the survivors before recovering the rifle.",
                reward = $"Fallen Warden's field rifle · {rewardRounds} rounds · {rewardCredits} credits", status = Complete ? MissionStatus.Complete : MissionStatus.Active };
            void Step(bool done, string text, Transform target, string label)
            {
                bool current = !done && m.objective == null; m.steps.Add(new MissionStep { text = text, done = done, current = current });
                if (current) { m.objective = text; m.target = target; m.targetLabel = label; }
            }
            Step(accepted, "Read Ossa's distress post by the Warden checkpoint.", distressPost.transform, "OSSA'S DISTRESS POST");
            Step(clear, $"Clear the machines pinning down the outpost · {(attackers.Spawned ? attackers.Remaining : attackers.Total)} remaining.", attackers.transform, "WARDEN OUTPOST");
            for (int i = 0; i < wardens.Length; i++) Step(session.HasFlag(Aided(i)), $"Check surviving Warden {i + 1} of 3.", wardens[i].transform, "SURVIVING WARDEN");
            Step(Complete, "Recover the fallen Warden's rifle.", fallenRifle.transform, "FALLEN WARDEN");
            if (Complete) m.objective = "Three Wardens safe. Their fallen patrol mate's rifle is back in service.";
            missions.Add(m);
        }
        void Tell(string text) => session.Notify(text, "Warden outpost");
        public object NativeSnapshot() => new { available = Available, accepted = session.HasFlag(Accepted), cleared = session.HasFlag(Cleared),
            aided = Enumerable.Range(0, wardens.Length).Select(i => session.HasFlag(Aided(i))), rifleRecovered = Complete,
            remaining = attackers.Remaining, spawned = attackers.Spawned,
            wardens = wardens.Select(w => new { position = new[] { w.transform.position.x, w.transform.position.y, w.transform.position.z }, w.prompt }) };
    }
}
