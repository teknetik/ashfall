using System;
using System.Collections;
using System.Collections.Generic;
using System.Linq;
using UnityEngine;

namespace AthenHill
{
    [DisallowMultipleComponent]
    public sealed class PipCompanion : MonoBehaviour
    {
        public PipWalker walker;
        public PipCompanionProfile profile;
        public PipSpeech speech;
        public PipRadialMenu radial;
        public PipOrder Order { get; private set; }
        public Vector3 Anchor { get; private set; }
        public int Chatter { get; private set; } = 1;
        public int Revision { get; private set; }
        public int Pulses { get; private set; }
        public int Decisions { get; private set; }
        public int LastDecisionMs { get; private set; }
        public string BrainStatus { get; private set; } = "Local companion";
        public string LastObservation { get; private set; }
        public FeralDroid Enemy { get; private set; }
        public Vector3? InspectPoint { get; private set; }
        public GameSession Session => walker && walker.rescue && walker.rescue.freight ? walker.rescue.freight.session : null;
        public bool Available => Session && Session.HasStarted && Session.player && Session.HasFlag(PipRecoveryProgress.Trusted)
            && Session.Device != null && Session.Device.Online(PipRecoveryProgress.Link);
        public bool Working => Available && Session.State == CityState.Play && !PhotoMode.Active;
        public bool CanCommand => Working && !YardMuleVehicle.Driven;
        public bool RidesWithPlayer => Order == PipOrder.Assist;
        public string Task => Enemy ? "Intercepting " + Enemy.displayName : InspectPoint.HasValue ? "Inspecting a clue" : Order switch
        { PipOrder.Stay => "Waiting here", PipOrder.Guard => "Watching this spot", PipOrder.Attack => "Returning to you", _ => "Alongside you" };
        readonly HashSet<string> noticed = new HashSet<string>();
        float nextSense, nextPulse, nextObservation, retryAt, inspectUntil, lingerAt;
        string lingerId;
        int requestRevision;
        Coroutine thinking;
        PipBrainClient brain;
        LineRenderer pulse;
        float pulseUntil;
        bool wasAvailable, wasRiding;
        FeralDroid lastThreat;
        float nextThreatVoice;

        void Awake()
        {
            if (!walker) walker = GetComponent<PipWalker>();
            brain = new PipBrainClient();
            Anchor = transform.position;
        }
        void OnDisable() { CancelThinking(); speech?.Stop(); radial?.Cancel(); }
        void OnDestroy() { brain?.Dispose(); }

        public void Command(PipOrder order, Vector3 point, FeralDroid enemy = null)
        {
            if (!CanCommand) return;
            if (order == PipOrder.Attack && !CanAttack(enemy)) return;
            Revision++; CancelThinking(); InspectPoint = null;
            Order = order; Anchor = point; Enemy = order == PipOrder.Attack ? enemy : null;
            nextObservation = Time.time + profile.observationInterval;
            SpeakLocal(order switch { PipOrder.Stay => "stay", PipOrder.Guard => "guard", PipOrder.Attack => "attack", _ => "follow" }, true);
            Save();
        }
        public void Recall()
        {
            if (!CanCommand) return;
            Revision++; CancelThinking(); Order = PipOrder.Assist; Enemy = null; InspectPoint = null;
            SpeakLocal("recall", true); Save();
        }
        public void SetChatter(int value)
        {
            Chatter = Mathf.Clamp(value, 0, 2); nextObservation = Time.time + profile.observationInterval; Save();
        }
        void Save() => Session?.GetComponent<WardSaveGame>()?.SaveNow("Pip command");
        public PipCompanionState Capture() => new PipCompanionState
        { order = Order.ToString(), anchor = Anchor, noticed = noticed.OrderBy(x => x).Take(128).ToArray(), chatter = Chatter };
        public void Restore(PipCompanionState state)
        {
            if (state != null && state.version != 1) state = null;
            Revision++; CancelThinking(); speech?.Stop(); radial?.Cancel(); Enemy = null; InspectPoint = null; noticed.Clear();
            Order = state != null && PipCompanionPolicy.ValidOrder(state.order, out var restored) ? restored : PipOrder.Assist;
            // A combat target is never revived by a save. Return to the player's side instead.
            if (Order == PipOrder.Attack) Order = PipOrder.Assist;
            Anchor = state != null && Finite(state.anchor) ? state.anchor : transform.position;
            Chatter = Mathf.Clamp(state?.chatter ?? 1, 0, 2);
            foreach (var id in state?.noticed ?? Array.Empty<string>()) if (!string.IsNullOrEmpty(id) && id.Length < 200 && noticed.Count < 128) noticed.Add(id);
            nextObservation = Time.time + 10;
        }
        static bool Finite(Vector3 p) => !float.IsNaN(p.x) && !float.IsNaN(p.y) && !float.IsNaN(p.z)
            && !float.IsInfinity(p.x) && !float.IsInfinity(p.y) && !float.IsInfinity(p.z);
        public bool CanAttack(FeralDroid enemy) => enemy && enemy.isActiveAndEnabled && enemy.Health && enemy.Health.Alive && !enemy.organic
            && Vector3.Distance(Session.player.transform.position, enemy.transform.position) <= profile.commandRange
            && CanSee(enemy.Health.AimPoint, enemy.transform);

        void Update()
        {
            if (!profile || !walker || !Session) return;
            if (pulse && Time.time >= pulseUntil) pulse.enabled = false;
            if (!Working)
            {
                if (wasAvailable) { Revision++; CancelThinking(); speech?.Stop(); radial?.Cancel(); }
                wasAvailable = false; return;
            }
            wasAvailable = true;
            PipBrainClient.EnsureLocalHelper();
            bool riding = YardMuleVehicle.Driven && RidesWithPlayer;
            if (riding != wasRiding)
            {
                Revision++; CancelThinking(); Enemy = null; InspectPoint = null;
                if (riding) SpeakLocal("dock", true);
                wasRiding = riding;
            }
            if (riding || !Application.isFocused && !Debug.isDebugBuild) return;
            if (InspectPoint.HasValue && Time.time >= inspectUntil) InspectPoint = null;
            if (Time.time < nextSense) return;
            nextSense = Time.time + .2f;
            SenseThreats();
            if (Enemy) Fight();
            if (thinking == null && Chatter > 0 && Time.time >= nextObservation && Time.time >= retryAt
                && !Enemy && !speech.Speaking && !Session.RadioLine.Showing && !radial.IsOpen) Consider(false);
        }
        void SenseThreats()
        {
            if (Enemy && (!CanAttack(Enemy) || !PipCompanionPolicy.CanPursue(Session.player.transform.position, Anchor, Enemy.transform.position,
                Order == PipOrder.Guard ? profile.guardRadius : profile.attackLeash, Order)))
            {
                bool dead = Enemy.Health && !Enemy.Health.Alive;
                Enemy = null;
                if (Order == PipOrder.Attack) { Order = PipOrder.Assist; Revision++; Save(); }
                if (dead && Chatter > 0) SpeakLocal("clear", false);
            }
            if (Order == PipOrder.Stay || Order == PipOrder.Attack || Enemy) return;
            var centre = Order == PipOrder.Guard ? Anchor : Session.player.transform.position;
            var found = FeralDroid.Active.Where(d => d && d.Health && d.Health.Alive && !d.organic
                && d.State is not (DroidState.Idle or DroidState.Returning or DroidState.Dead)
                && Vector3.Distance(centre, d.transform.position) <= (Order == PipOrder.Guard ? profile.guardRadius : 6)
                && CanSee(d.Health.AimPoint, d.transform)).OrderBy(d => (d.transform.position-centre).sqrMagnitude).FirstOrDefault();
            if (!found) return;
            Enemy = found; InspectPoint = null;
            // Threats interrupt any pending casual observation, without changing the player's standing order.
            Revision++; CancelThinking();
            if (Chatter > 0 && found != lastThreat && Time.time >= nextThreatVoice)
            { SpeakLocal("threat", true); lastThreat = found; nextThreatVoice = Time.time + 18; }
        }
        void Fight()
        {
            if (Time.time < nextPulse || Vector3.Distance(transform.position, Enemy.transform.position) > profile.pulseRange
                || !CanSee(Enemy.Health.AimPoint, Enemy.transform)) return;
            nextPulse = Time.time + profile.pulseCooldown; Pulses++;
            Enemy.ApplyEmp(profile.stunSeconds, .12f, 2);
            Enemy.Health.Damage(profile.pulseDamage, Enemy.Health.AimPoint);
            if (pulse)
            {
                pulse.SetPosition(0, transform.position + Vector3.up * .65f);
                pulse.SetPosition(1, Enemy.Health.AimPoint); pulse.enabled = true; pulseUntil = Time.time + .16f;
            }
            if (walker.rescue.call) walker.PlayCall(walker.rescue.call, Session);
        }
        void Start()
        {
            // This component is authored by the Editor installer, including this pulse renderer.
            pulse = GetComponent<LineRenderer>();
            if (pulse) pulse.enabled = false;
        }
        public Vector3 MovementTarget(Vector3 follow)
        {
            if (Enemy)
            {
                var offset = transform.position - Enemy.transform.position; offset.y = 0;
                if (offset.sqrMagnitude < .01f) offset = -Enemy.transform.forward;
                return Enemy.transform.position + offset.normalized * (profile.pulseRange * .72f);
            }
            if (Order is PipOrder.Stay or PipOrder.Guard) return Anchor;
            if (InspectPoint.HasValue) return InspectPoint.Value;
            return follow;
        }
        public bool CanSee(Vector3 point, Transform subject = null)
        {
            Vector3 from = transform.position + Vector3.up * .75f;
            Vector3 delta = point - from;
            var hits = Physics.RaycastAll(from, delta.normalized, delta.magnitude, ~0, QueryTriggerInteraction.Ignore);
            foreach (var hit in hits)
            {
                if (hit.transform.IsChildOf(transform) || hit.transform.GetComponentInParent<PlayerMotor>()) continue;
                if (subject && (hit.transform.IsChildOf(subject) || subject.IsChildOf(hit.transform))) continue;
                return false;
            }
            return true;
        }
        public void AskForIdeas()
        {
            if (!CanCommand) return;
            Revision++; CancelThinking(); speech.Stop();
            if (Time.time < retryAt) { LocalHint(); return; }
            Consider(true);
        }
        List<PipObservation> Observations(bool asked)
        {
            var choices = new List<PipObservation>();
            var missions = Session.Journal?.Missions;
            if (missions != null)
                foreach (var m in missions.Where(m => m.Active && m.target && !string.IsNullOrWhiteSpace(m.objective)))
                {
                    if (m.id.StartsWith("robot:pip:", StringComparison.Ordinal)) continue;
                    var id = m.id + ":" + m.objective;
                    bool visible = Vector3.Distance(transform.position, m.target.position) < profile.sightRange
                        && CanSee(m.target.position + Vector3.up * .4f, m.target);
                    if (!PipCompanionPolicy.CanHint(m.Active, visible, noticed.Contains(id), asked)) continue;
                    var interaction = m.target.GetComponent<WorldInteractable>();
                    string possible = interaction && interaction.isActiveAndEnabled ? " Available interaction: " + interaction.prompt + "." : " No direct interaction is confirmed.";
                    choices.Add(new PipObservation { id = "mission:" + m.id, action = "inspect", mission = m.id, objective = m.objective,
                        target = m.target, facts = "Visible nearby: " + (m.targetLabel ?? "the known mission target") + ". Known mission: " + m.title
                            + ". Current known objective ONLY: " + m.objective + "." + possible });
                    if (choices.Count == 5) break;
                }
            return choices;
        }
        bool Fresh(PipObservation observation)
        {
            if (!observation.target || Vector3.Distance(transform.position, observation.target.position) > profile.sightRange
                || !CanSee(observation.target.position + Vector3.up * .4f, observation.target)) return false;
            var m = Session.Journal?.Missions.FirstOrDefault(x => x.id == observation.mission);
            return m != null && m.Active && m.target == observation.target && m.objective == observation.objective;
        }
        void Consider(bool asked)
        {
            nextObservation = Time.time + profile.observationInterval * (Chatter == 2 ? .65f : 1);
            var choices = Observations(asked);
            if (choices.Count == 0) { if (asked) SpeakLocal("nothing", true); lingerId = null; return; }
            if (!asked)
            {
                if (lingerId != choices[0].id) { lingerId = choices[0].id; lingerAt = Time.time; nextObservation = Time.time + 2; return; }
                if (Time.time - lingerAt < profile.lingerSeconds) { nextObservation = Time.time + 2; return; }
            }
            requestRevision = Revision;
            thinking = StartCoroutine(Think(choices, asked, requestRevision));
        }
        IEnumerator Think(List<PipObservation> choices, bool asked, int revision)
        {
            PipBrainAnswer answer = null;
            yield return brain.Decide(new PipBrainRequest { order = Order.ToString(), requested_help = asked, choices = choices.ToArray() }, a => answer = a);
            thinking = null;
            if (!PipCompanionPolicy.CanApply(revision, Revision, Working, Available, true)) yield break;
            if (!PipCompanionPolicy.ValidAnswer(answer, choices, out var selected))
            {
                BrainStatus = "Local companion"; retryAt = Time.time + profile.onlineRetrySeconds;
                if (asked) LocalHint(); yield break;
            }
            if (!Fresh(selected) || Enemy || Session.RadioLine.Showing) yield break;
            Decisions++; LastDecisionMs = answer.decision_ms; BrainStatus = "Pip is thinking independently";
            LastObservation = answer.text;
            noticed.Add(selected.mission + ":" + selected.objective);
            if (Order == PipOrder.Assist)
            {
                // Inspect only from a nearby, collision-checked offset. Explicit Stay/Guard never move for a hint.
                var from = Session.player.transform.position;
                var p = Vector3.MoveTowards(from, selected.target.position, 2);
                if (ResidentNavigation.WalkableSegment(transform.position, p, transform, .19f, 1.1f))
                { InspectPoint = p; inspectUntil = Time.time + profile.inspectSeconds; }
            }
            speech.SayGenerated(answer.text, () => revision == Revision && Working && Fresh(selected)); Save();
        }
        void LocalHint()
        {
            var choices = Observations(true);
            if (choices.Count == 0) { SpeakLocal("nothing", true); return; }
            // Offline hints quote the actual current objective; no inferred mechanics.
            var choice = choices[0]; LastObservation = "Our next lead: " + choice.objective;
            speech.SayText(LastObservation);
        }
        public void ReportBlocked()
        {
            if (Enemy) { Enemy = null; if (Order == PipOrder.Attack) { Order = PipOrder.Assist; Revision++; Save(); } }
            InspectPoint = null;
            if (Chatter > 0) SpeakLocal("blocked", true);
        }
        public void SpeakLocal(string group, bool interrupt) => speech?.SayLocal(group, interrupt);
        void CancelThinking()
        {
            brain?.Cancel();
            if (thinking != null) StopCoroutine(thinking);
            thinking = null;
        }
        public static object Qa()
        {
            var p = FindAnyObjectByType<PipCompanion>();
            return !p ? null : new { available = p.Available, order = p.Order.ToString(), anchor = new[] { p.Anchor.x, p.Anchor.y, p.Anchor.z },
                position = new[] { p.transform.position.x, p.transform.position.y, p.transform.position.z }, task = p.Task,
                enemy = p.Enemy ? p.Enemy.displayName : null, p.Pulses, p.Decisions, p.LastDecisionMs, p.BrainStatus, p.LastObservation,
                chatter = p.Chatter, menu = p.radial ? p.radial.IsOpen : false, selection = p.radial ? p.radial.Selection : -1,
                speech = p.speech ? p.speech.LastText : null, speaking = p.speech && p.speech.Speaking,
                localVoice = p.speech ? p.speech.LocalCount : 0, generatedVoice = p.speech ? p.speech.GeneratedCount : 0 };
        }
    }
}
