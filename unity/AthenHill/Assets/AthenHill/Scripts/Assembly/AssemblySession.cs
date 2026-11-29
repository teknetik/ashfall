using System;
using System.Collections.Generic;
using System.Linq;
using UnityEngine;
using UnityEngine.UIElements;
using UnityEngine.InputSystem;
namespace AthenHill
{
    /// One sitting at the bench (DESIGN.md section 9). While the game is in CityState.Assembly at this bench's station it
    /// owns the bench camera, the hand (what is held, what the pointer or focus ring is on, the verb in progress), the
    /// idle hints, the sound events, Brann's lines and the hand-off to the crafting system.
    ///
    ///   Closed -> Working -> Closed                 (Esc steps back: the job is kept, a step in progress resets)
    ///             Working -> Completing -> Closed   (the last step: the crafting system grants and fits the grip)
    ///   Working: Idle -> Hover -> Carry(part) -> Seating -> Idle
    ///            Idle -> Hover -> ToolInHand -> Engaged(verb) -> ToolInHand, with Fault -> recovery step
    ///
    /// All of it runs through Step(dt, frame), which needs no camera and no player loop, so Edit Mode tests play the
    /// job with made-up frames exactly as the mouse or the keyboard would.
    [DisallowMultipleComponent]
    public class AssemblySession : MonoBehaviour
    {
        public enum Phase { Closed, Working, Completing }
        public static AssemblySession Current { get; private set; }
        /// QA: the next sitting may run without a crafting ticket (nothing reserved, nothing granted).
        public static bool AllowDetached;
        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.SubsystemRegistration)] static void ResetStatics() { Current = null; AllowDetached = false; Live.Clear(); }

        public AssemblyBench bench;
        [Tooltip("Found in the scene when empty.")] public GameSession session;
        /// Tests: the crafting system to work with when there is no GameSession (the job is then reserved and granted for
        /// real instead of running detached). Null in the game: the GameSession's CraftingSession.
        [NonSerialized] public CraftingSession craftOverride;
        CraftingSession Craft => craftOverride ? craftOverride : session ? session.GetComponent<CraftingSession>() : null;
        // armour phase 3 (23 Nov 2026): more than one bench in the scene
        [Tooltip("A second bench in the scene (Torr's armour bench). It becomes Current only when its job opens, so Brann's bench stays the one QA and the tutor find first.")] public bool secondary;
        [Tooltip("Another job laid out on the same table: its parts are hidden while this one is open.")] public AssemblySession sharesTable;
        [Tooltip("This job's parts are shown only while it is open (the second job on a shared table).")] public bool partsOnlyWhenOpen;
        bool partsHidden; readonly List<GameObject> hiddenParts = new List<GameObject>();
        // crafting depth (24 Nov 2026): many short jobs at Brann's station, each its own bench object laid over his
        [Tooltip("The bench this job is laid out over (Brann's Steady Hands bench): while this job is open, that bench's own parts are hidden (this job brings its own copies of the fixtures and tools). Leave empty for a bench of its own.")] public AssemblySession covers;
        static readonly List<AssemblySession> Live = new List<AssemblySession>();
        /// A job laid out over this bench (its `covers` names this one) is open: this bench's own parts are hidden meanwhile.
        public bool Covered { get { foreach (var s in Live) if (s && s != this && s.covers == this && s.State != Phase.Closed) return true; return false; } }
        /// This bench's own parts are hidden (by a shared table, a covering job, or because it shows them only while open).
        public bool PartsHidden => partsHidden;

        public Phase State { get; private set; }
        public AssemblyJob Job { get; private set; }
        public AssemblyCraftLink Link { get; private set; }
        public AssemblyAudio Audio { get; private set; }
        public AssemblyFeedback Fx { get; private set; }
        public BenchVoice Voice { get; private set; }
        public AssemblyCameraRig Rig { get; private set; }
        public AssemblyHud Hud { get; private set; }
        AssemblyInput input; AssemblyInputFrame last;
        AssemblySettings S => bench.settings;
        AssemblyRecipeData Recipe => bench.recipe.data;

        // ---- the hand
        public AssemblyPart HeldPart { get; private set; }
        public AssemblyPart HeldTool { get; private set; }
        SeatVerb carry; AssemblyActionRef carryRef; bool carryHasRef;
        AssemblyVerb verb; AssemblyActionRef verbRef; Vector3 verbWork;
        AssemblyViseSwivel vise; bool swivelling, squaring; float revealFaced, squareWait; string revealId = "";
        public AssemblyViseSwivel Vise => vise;
        /// The vise is being turned by hand or by V, outside any verb.
        public bool Swivelling => swivelling;
        /// The vise is easing back square and has the input until it is there.
        public bool Squaring => squaring;
        FlickVerb flick; AssemblyActionRef flickRef; PointVerb aim; AssemblyActionRef aimRef; bool aiming; float aimPose;
        AssemblyActionRef inspectRef; bool inspecting; float inspectFrom;
        public AssemblyHit Focus { get; private set; }
        public AssemblyVerb Verb => verb;
        public AssemblyVerbStatus VerbStatus { get; private set; }
        readonly Dictionary<string, float> partial = new Dictionary<string, float>();
        readonly Dictionary<string, List<float>> marks = new Dictionary<string, List<float>>();
        readonly Dictionary<string, HashSet<string>> marksHit = new Dictionary<string, HashSet<string>>();
        float clock, idle, pressTime, abandonHeld, toolSpin; Vector2 pressScreen; bool pressPicked, keyTapPending, resumed; int hintLevel, hintVoice;
        Vector3 toolTip; string shotNow = "";
        public float Idle => idle; public int HintLevel => hintLevel;
        /// Every sound event and every voice trigger asked for in this sitting (QA and tests; the logs keep only the last few).
        public HashSet<string> AudioHeard => Audio != null ? Audio.Heard : new HashSet<string>();
        public HashSet<string> VoiceAsked => Voice != null ? Voice.Asked : new HashSet<string>();
        public bool Detached => Link != null && Link.Detached;
        public string LastNotice { get; private set; } = "";
        /// Raised with (step id, action key) when an action is done, and with (step id, fault kind) on a mistake.
        public event Action<string, string> ActionDone, Faulted;

        void OnEnable() { if (!secondary || !Current) Current = this; if (!Live.Contains(this)) Live.Add(this); }
        void OnDisable() { if (State != Phase.Closed) Shut(false); if (Current == this) Current = null; Live.Remove(this); }
        void Awake() { if (!bench) bench = GetComponent<AssemblyBench>(); if (!session) session = FindAnyObjectByType<GameSession>(); }
        /// The crafting system opens the bench job through this (E at the bench, Brann's "Use the bench", Build by hand).
        void Start()
        {
            var craft = session ? session.GetComponent<CraftingSession>() : null;
            if (!craft) return;
            // armour phase 3: other benches set their opener too; what is not this bench's goes on to the one before
            var previous = craft.AssemblyOpener;
            craft.AssemblyOpener = (station, recipeId) =>
            {
                if (!this || !bench || !station || station.stationId != bench.stationId || !bench.recipe || recipeId != Recipe.craftRecipeId)
                    return previous != null && previous(station, recipeId);
                session.OpenAssembly(station, recipeId);
                return session.State == CityState.Assembly;
            };
        }

        // ------------------------------------------------------------------ the player loop
        void Update()
        {
            if (!session || !bench) return;
            // Brann finishes what he was saying (and the line queued behind it) after the player has stepped back
            if (State == Phase.Closed && Voice != null) Voice.Tick(Time.deltaTime);
            // armour phase 3: two jobs share Torr's station, so the job opens only for the recipe the game asked for
            bool want = session.State == CityState.Assembly && session.ActiveStationId == bench.stationId
                && (!bench.recipe || string.IsNullOrEmpty(session.ActiveAssemblyRecipe) || session.ActiveAssemblyRecipe == Recipe.craftRecipeId);
            UpdateTable(want);
            // between visits the bench shows only what is on it: parts of inputs not brought yet stay hidden
            if (State == Phase.Closed && (waitPoll -= Time.deltaTime) <= 0) { waitPoll = .25f; RefreshWaitingParts(); }
            if (want && State == Phase.Closed) Open(AllowDetached);
            else if (!want && State != Phase.Closed) Shut(State == Phase.Working);
            if (State != Phase.Working) return;
            if (Keyboard.current?.kKey.wasPressedThisFrame == true) TogglePin();
            var camera = Rig != null && Rig.Lens ? Rig.Lens : Camera.main;
            last = input != null ? input.Read(camera, S.tapSeconds, S.tapPixels) : default;
            if (Hud != null && last.primaryDown && last.pointer && Hud.PointerOnBitButton(last.screen)) { last.flip = true; last.primaryDown = false; last.primaryHeld = false; }
            else if (Hud != null && last.primaryDown && last.pointer && Hud.PointerOnControl(last.screen)) { last.primaryDown = false; last.primaryHeld = false; }
            last.abandonHeld |= Hud != null && Hud.AbandonPressed;
            Step(Time.deltaTime, last, camera ? camera.transform.position : (Vector3?)null);
        }
        void LateUpdate()
        {
            if (State == Phase.Closed || Rig == null) return;
            if (FocusOfWork(out var work)) Rig.Focus(work); else Rig.ClearFocus();
            Rig.Tick(Time.deltaTime, last, HeldPart == null && HeldTool == null && verb == null && !swivelling, session && session.reducedMotion);
            ShowTarget();
            Hud?.Tick(Time.deltaTime);
        }

        /// What of this bench is on the table this frame: a job shown only while open, a shared table, or a bench covered by an
        /// open job laid out over it (crafting depth, 24 Nov 2026). `want`: the game asks for this bench's job now. A bench
        /// with none of these is left alone, as before.
        public void UpdateTable(bool want)
        {
            bool covered = Covered;
            if (partsOnlyWhenOpen || sharesTable || covered || partsHidden)
                ShowParts((!partsOnlyWhenOpen || want || State != Phase.Closed) && !(sharesTable && sharesTable.State != Phase.Closed) && !covered);
        }

        /// A second job on a shared table: hides or shows the bench's children (not its cameras or its surface point).
        /// Only what this hid is shown again, so a child the prefab keeps inactive stays inactive.
        void ShowParts(bool on)
        {
            if (!bench || on != partsHidden) return;
            if (!on)
            {
                foreach (Transform c in bench.transform)
                    if (c != bench.cameraRoot && c != bench.surface && c.gameObject.activeSelf) { c.gameObject.SetActive(false); hiddenParts.Add(c.gameObject); }
            }
            else
            {
                foreach (var g in hiddenParts) if (g) g.SetActive(true);
                hiddenParts.Clear();
            }
            partsHidden = !on;
        }

        // ------------------------------------------------------------------ opening and closing
        /// Starts a sitting. With a GameSession this is driven by CityState.Assembly; tests call it directly.
        public bool Open(bool allowDetached)
        {
            if (State != Phase.Closed || !bench || !bench.recipe || !bench.settings) return false;
            bench.Index(true);
            Link = new AssemblyCraftLink(session, craftOverride) { DefaultWeaponId = bench && bench.recipe && bench.recipe.data != null && !string.IsNullOrEmpty(bench.recipe.data.weaponId) ? bench.recipe.data.weaponId : null };
            var ticket = Link.Begin(Recipe.craftRecipeId, allowDetached || !session, out string reason);
            if (ticket == null)
            {
                Note("You cannot start that here. " + Link.ReasonText(Recipe.craftRecipeId, reason));
                if (session) { session.Cue(CitySoundCue.Unavailable); session.Close(); }
                return false;
            }
            AllowDetached = false; Current = this;   // armour phase 3: the open job is the one QA and the tutor see
            string blob = Link.Blob; resumed = !string.IsNullOrEmpty(blob);
            Job = AssemblyJob.FromBlob(Recipe, blob);
            // a job paused for parts a later stage needs: they are reserved now when the pack (or locker) has them; when it
            // does not, the bench says what it is waiting for and the player stays where they are
            PausedForParts = false; WaitingNotice = null;
            if (!PartsReady(out string waitingFor))
            {
                bench.Rebuild(Job);
                Note(WaitingNotice = WaitingLine(waitingFor) + WhereFrom());
                if (session) session.Close();
                return false;
            }
            Audio = new AssemblyAudio(bench, S) { Clock = () => clock, effectsLevel = session && session.Settings ? session.Settings.Sound.effects : 1 };
            Voice?.Stop();
            Fx = new AssemblyFeedback(bench); Voice = new BenchVoice(bench, session); Rig = new AssemblyCameraRig(bench, S);
            partial.Clear(); marks.Clear(); marksHit.Clear(); waitDisturbed.Clear(); waitSpoiled.Clear(); HeldPart = HeldTool = null; carry = null; verb = null; flick = null; aim = null; aiming = false; aimPose = 0;
            idle = 0; hintLevel = 0; abandonHeld = 0; Focus = default; shotNow = "";
            bench.Rebuild(Job); RestoreCards(); UpdateSchematic(); bitFittedUntil = -1;
            vise = new AssemblyViseSwivel(bench); swivelling = squaring = false; revealFaced = 0; revealId = "";
            State = Phase.Working; if (!Live.Contains(this)) Live.Add(this);   // (OnEnable does not run in Edit Mode tests)
            if (session)
            {
                input = new AssemblyInput(session.input); session.input.SetBench(true);
                var lens = session.follow ? session.follow.GetComponent<Camera>() : Camera.main;
                if (lens && Application.isPlaying) Rig.Enter(lens, session.reducedMotion, WantedShot());
                var doc = FindAnyObjectByType<CityHud>() is CityHud hud ? hud.GetComponent<UIDocument>() : null;
                if (doc && doc.rootVisualElement != null)
                {
                    Hud = new AssemblyHud(doc.rootVisualElement, bench.hudStyle, TogglePin);
                    RefreshPin();
                    bool first = PlayerPrefs.GetInt(AssemblyHud.SeenKey, 0) == 0;
                    Hud.Show(true, first); if (first) { PlayerPrefs.SetInt(AssemblyHud.SeenKey, 1); PlayerPrefs.Save(); }
                }
            }
            Audio.Loop("amb", "asm.amb.bed", bench.SurfacePoint, true);
            Voice.Say(resumed ? "session.enter.resume" : "session.enter.first");
            FirstBuild = DecideFirstBuild(); HelpedThisSitting.Clear(); LastHelpCaption = null;
            ReportStage(); RefreshWatchers();
            BrannTakes();
            return true;
        }

        void RefreshPin()
        {
            var craft = Craft;
            var model = craft ? craft.Model : null;
            string id = Recipe.craftRecipeId;
            Hud?.SetPin(!Detached && model?.Knows(id) == true, model?.PinnedRecipeId == id);
        }

        void TogglePin()
        {
            var craft = Craft;
            var model = craft ? craft.Model : null;
            string id = Recipe.craftRecipeId;
            if (Detached || model?.Knows(id) != true) return;
            if (!model.SetPinnedRecipe(model.PinnedRecipeId == id ? null : id)) return;
            RefreshPin();
        }

        // ------------------------------------------------------------------ inputs a later stage needs (23 Nov 2026)
        /// The visit ended because the stage reached needs inputs that are not on the bench and could not be reserved: the
        /// job stays open (saved) and carries on from that stage once they are brought.
        public bool PausedForParts { get; private set; }
        /// What the bench said it is waiting for ("Waiting for: Any servo 0/1, …"), or null.
        public string WaitingNotice { get; private set; }
        float waitPoll;
        static string WaitingLine(string waitingFor) => $"Waiting for: {waitingFor}. The job stays on the bench: bring them and carry on.";
        /// Where the missing parts come from, and a salvage cache left lying with one in it (23 Nov 2026: with the loot
        /// pop-up a servo can be left in a cache, and the bench only counts the pack and the locker).
        string WhereFrom()
        {
            var craft = Craft; var model = craft ? craft.Model : null; if (model == null) return "";
            var missing = model.AssemblyWaitingFor.Where(i => i != null && model.Available(i) < i.quantity).ToList(); if (missing.Count == 0) return "";
            var lines = new List<string>();
            foreach (var i in missing)
                foreach (var row in S.partSources ?? Array.Empty<string>())
                {
                    int bar = row.IndexOf('|'); if (bar > 0 && row.Substring(0, bar) == i.id) { lines.Add(row.Substring(bar + 1) + "."); break; }
                }
            bool Fits(CraftIngredient i, string id) => i.kind == "item" ? i.id == id : model.Item(id) is ItemSpec spec && spec.HasTag(i.id);
            var player = session && session.player ? session.player.transform.position : bench.transform.position;
            SalvageCache nearest = null; float best = float.MaxValue;
            foreach (var cache in FindObjectsByType<SalvageCache>(FindObjectsInactive.Exclude, FindObjectsSortMode.None))
            {
                if (!cache || cache.Contents == null || cache.Contents.Empty) continue;
                if (!cache.Contents.Stacks.Any(st => st.quantity > 0 && missing.Any(i => Fits(i, st.itemId)))) continue;
                float d = Vector3.Distance(player, cache.transform.position); if (d < best) { best = d; nearest = cache; }
            }
            if (nearest) lines.Add($"One is still in a salvage cache you left, {Mathf.RoundToInt(best)} m away: take it with E.");
            return lines.Count > 0 ? " " + string.Join(" ", lines) : "";
        }
        /// A stage the job has reached (an input naming a stage the job does not have is due from the start).
        bool StageDue(string stageId) { int i = Array.FindIndex(Recipe.stages, x => x.id == stageId); return i < 0 || Job == null || i <= Job.StageIndex; }
        /// The inputs of the stages reached so far are on the bench: reserved now from the pack (then the locker) when they
        /// were not. False with what is still missing when they cannot be. Detached jobs never wait.
        bool PartsReady(out string waitingFor, bool all = false)
        {
            waitingFor = null; bool ok = true;
            if (Link != null && Job != null)
            {
                ok = Link.TopUp(all ? (Func<string, bool>)(_ => true) : StageDue, out waitingFor, out var reserved);
                if (reserved.Count > 0) Note("Onto the bench from your pack: " + string.Join(", ", reserved) + ".");
            }
            bench.SetWaiting(WaitingParts());
            return ok;
        }
        /// The parts that stand for inputs not on the bench (AssemblyRecipeData.waits). A stage's parts come onto the bench
        /// when the job reaches that stage with its inputs reserved: before that stage they are hidden (also in a detached
        /// QA job), and so are they while the crafting system still waits for them; every one is hidden while no job for
        /// this recipe is open.
        IEnumerable<string> WaitingParts()
        {
            var waits = bench && bench.recipe ? Recipe.waits : null;
            if (waits == null || waits.Length == 0) return Enumerable.Empty<string>();
            var craft = Craft; bool attached = craft && craft.Model != null && !(State != Phase.Closed && Detached);
            var t = attached ? craft.OpenTicket : null; bool mine = t != null && t.recipeId == Recipe.craftRecipeId;
            int reached = Job != null ? Job.StageIndex : mine ? Array.FindIndex(Recipe.stages, x => x.id == craft.Model.AssemblyStageId) : -1;
            return waits.Where(w =>
            {
                int i = Array.FindIndex(Recipe.stages, x => x.id == w.stage);
                if (i >= 0 && reached < i) return true;
                if (!attached) return false;
                return !mine || t.waiting != null && Array.IndexOf(t.waiting, w.stage) >= 0;
            }).SelectMany(w => w.parts);
        }
        /// Hides the parts of inputs not on the bench and shows the rest (the bench does this by itself between visits).
        public void RefreshWaitingParts() { if (bench) bench.SetWaiting(WaitingParts()); }
        /// The stage just reached needs parts that are not there: the bench says so and the player steps back, job kept.
        void PauseForParts(string waitingFor)
        {
            PausedForParts = true; WaitingNotice = WaitingLine(waitingFor) + WhereFrom();
            Note(WaitingNotice);
            int waitStage = Job != null ? Job.StageIndex : -1;
            Shut(true);
            if (waitStage >= 0) Voice?.Say("stage.wait:" + waitStage, true);
            if (session) session.Close();
        }

        /// Ends the sitting. keep = the job is unfinished and stays on the bench (saved through the crafting system).
        void Shut(bool keep)
        {
            DropEverything();
            // holster and step back: when leaving is all that is left, leaving finishes the job
            var leave = keep && Job != null ? Job.LeaveStep : null;
            if (leave != null)
            {
                Job.CompleteStep(leave.id, 1); Link.Blob = Job.ToBlob();
                Voice?.Say("step.done:" + leave.id, true);
                keep = false; State = Phase.Completing; HandOver();
            }
            if (keep && Job != null && Link != null)
            {
                Job.Leave(); Link.Blob = Job.ToBlob(); bench.Rebuild(Job); RestoreCards();
                Voice?.Say("session.leave.unfinished", true);
            }
            if (session && session.input) session.input.SetBench(false);
            Rig?.Exit(session && session.reducedMotion); Audio?.Dispose(); Fx?.Clear(); Hud?.Dispose(); Hud = null;
            // Brann finishes the line he has begun; nothing queued follows it
            State = Phase.Closed; input = null;
        }
        /// Tests and the editor: closes a sitting that was opened without a GameSession.
        public void Close(bool keep = true) { if (State != Phase.Closed) Shut(keep && State == Phase.Working); Voice?.Stop(); }

        void Note(string text) { LastNotice = text; if (session) session.Notify(text, "Workbench"); }

        void ReportStage()
        {
            var stage = Job.Stage; if (stage == null) return;
            Link.ReportStage(stage.id, stage.label);
            Hud?.SetStage(Detached ? $"{stage.label.ToUpperInvariant()}  ·  {Job.StageIndex + 1} / {Recipe.stages.Length}" : "");
            UpdateSchematic();
        }
        /// The schematic on the backboard: the region of the stage in hand is lit, finished ones carry Brann's tick.
        void UpdateSchematic()
        {
            int now = Job.StageIndex;
            for (int i = 0; i < Recipe.stages.Length; i++) { var m = bench.Param(bench.roles.schematic + "_" + Recipe.stages[i].id); if (!m) m = bench.Param(bench.roles.schematic + "." + Recipe.stages[i].id); if (m) m.Set(i < now ? 1 : i == now ? .5f : 0); }
        }

        // ------------------------------------------------------------------ one frame of work
        /// The live cue under the action line (23 Nov 2026, Carl: "more on-screen guidance", "highlight wrong objects in red"):
        /// what the part in the hand or the work under way needs now, with a gauge for turns and holds.
        public string CueText { get; private set; } = "";
        void UpdateCue()
        {
            string text = "", tone = ""; float gauge = -1, lo = 0, hi = 0;
            if (carry != null && HeldPart && carry.HasTarget && !carry.Leaving)
            {
                if (carry.Keyed && carry.Flipped && carry.Near > .3f) { text = "Upside down: press R or the middle button to turn it over"; tone = "wrong"; Fx.Mark(HeldPart, AssemblyFeedback.WrongColor); }
                else if (carry.Near > .5f && !carry.Square) { text = "Nearly: turn it with the wheel (or Q / Shift+Q) to line it up"; tone = "warn"; }
                else if (carry.Near > .5f) { text = "Lined up: let go and it goes in"; tone = "good"; Fx.Mark(HeldPart, AssemblyFeedback.RightColor); }
            }
            else if (verb is TurnVerb turn && verbRef.action != null && verbRef.action.mode != "reveal")
            {
                float need = turn.NeedTurns, over = verbRef.action.mode == "stop" ? verbRef.action.hi : 0, span = need + Mathf.Max(over, need * .15f);
                gauge = Mathf.Abs(turn.Turned) / span;
                if (verbRef.action.mode == "stop") { lo = need / span; hi = (need + over) / span; }
                text = gauge >= lo && hi > lo && gauge <= hi ? "Snug: let go" : gauge > hi && hi > lo ? "Too tight: let go" : "Hold the button and circle the mouse";
                tone = gauge >= lo && gauge <= hi && hi > lo ? "good" : gauge > hi && hi > lo ? "wrong" : "";
            }
            else if (verb is WindowVerb window && verbRef.action != null && verbRef.action.mode != "aim")
            {
                gauge = window.Value; lo = verbRef.action.lo; hi = verbRef.action.hi;
                string of = window.Needed > 1 ? $" ({Mathf.Min(window.Done + 1, window.Needed)} of {window.Needed})" : "";
                bool strike = verbRef.action.mode == "strike", sustain = verbRef.action.mode == "sustain";
                if (window.MustRelease) { text = "Past the green: let go, then hold again" + of; tone = "wrong"; }
                else if (gauge >= lo && gauge <= hi) { text = strike ? "Let go now" + of : sustain ? "Keep it in the green" : "In the green: let go now" + of; tone = "good"; }
                else if (gauge > 0.01f && gauge < lo) { text = (strike ? "Draw back… let go in the green" : sustain ? "Bring it up into the green and hold it there" : "Keep holding… let go when the bar is in the green") + of; tone = "warn"; }
                else { text = (strike ? "Hold the left button to draw back, let go in the green" : "Hold the left button; let go when the bar reaches the green") + of; tone = ""; }
            }
            else if (verb is PathVerb path && verbRef.action != null)
            {
                gauge = path.Along; lo = hi = 0;
                if (verbRef.action.mode == "drag") text = "Hold the left button and keep the mouse moving";
                else if (!path.Tracing) { text = "Hold the left button on the glowing start and follow the line"; tone = ""; }
                else if (!path.OnLine) { text = "Off the line: bring the pointer back onto it"; tone = "warn"; }
                else { text = "On the line: keep a steady pace to the end"; tone = "good"; }
            }
            CueText = text;
            Hud?.SetCue(text, tone); Hud?.SetGauge(gauge, lo, hi);
        }

        public void Step(float dt, AssemblyInputFrame f, Vector3? eye = null)
        {
            if (State != Phase.Working) return;
            clock += dt; Job.Seconds += dt; idle += dt; pulsed = false;
            Vector3 eyePoint = eye ?? f.ray.origin;
            Fx.reducedMotion = session && session.reducedMotion;
            Voice.Tick(dt);
            if (Abandoning(dt, f)) return;
            UpdateFocus(f);
            bool turningVise = TurnVise(dt, f);
            if (!turningVise && verb != null) TickVerb(dt, f, eyePoint);
            if (State == Phase.Working) TickWaits(dt);
            if (!turningVise && verb == null && State == Phase.Working)
            {
                if (carry != null) TickCarry(dt, f, eyePoint);
                else if (HeldTool) TickTool(dt, f);
                if (State == Phase.Working) { HandlePrimary(f, eyePoint); HandleOther(f); }
            }
            if (State != Phase.Working) return;
            WatchReveal(dt, f, eyePoint);
            if (State != Phase.Working) return;
            var usable = Focus.part && Usable(Focus) ? Focus.part : Focus.marker && Usable(Focus) ? bench.Part(Focus.marker.ownerPart) : null;
            Fx.Hover(usable); UpdateCue(); Fx.Tick(dt);
            Hints(dt, f);
            // (without a live camera, in tests and the selftest, the shot is still tracked: the bot looks through it)
            string shot = pinnedShot ?? WantedShot(); if (shot != shotNow) { float blendFor = aim != null && shot == aimRef.action.shot ? S.shotSeconds * 1.5f : -1; if (Rig == null || !Rig.Active || Rig.SetShot(shot, session && session.reducedMotion, blendFor)) shotNow = shot; }
            if (aimDot) aimDot.gameObject.SetActive(aiming);
            ClearViewToCard(); UpdateActionLine(); ShowBitButton(); ShowCardPrints();
        }

        // ------------------------------------------------------------------ the vise on its swivel (22 Nov 2026)
        /// V turns the vise whatever is in the hand; a press on the vise that has no other work drags it round. True while it
        /// has the input.
        bool TurnVise(float dt, in AssemblyInputFrame f)
        {
            if (vise == null) return false;
            if (vise.Grabbed && !f.primaryHeld) vise.Release();
            if (f.resetView && Mathf.Abs(vise.Yaw) > .5f) { squaring = true; squareWait = 0; }
            if (f.swivelHeld) squaring = false;   // the hand has it again
            if (squaring) vise.Release();
            bool now = f.swivelHeld || vise.Grabbed || squaring;
            if (now && !swivelling && (f.swivelHeld || squaring)) EndVerb();   // what it had got to is kept (partial)
            if (!now && swivelling) carry?.Rekey();
            swivelling = now;
            if (!now) return false;
            idle = 0;
            if (f.swivelHeld) vise.TurnByKey(dt, f);
            else if (!squaring) vise.Drag(f);
            // back square (G, or the crack found): it has the input for that half second, so nothing is pressed on as it moves
            else if ((squareWait -= dt) <= 0) squaring = !vise.StepSquare(dt);
            return true;
        }
        bool GrabVise(in AssemblyInputFrame f)
        {
            if (vise == null || !f.pointer || f.keyboard) return false;
            var under = bench.Pick(f.ray, h => h.part && vise.Carries(h.part));
            if (!under.Valid) return false;
            vise.Grab(f.ray); return true;
        }

        /// The crack is found when its face is to the eye after the vise or the view has been moved, however that was done,
        /// or at once when it is clicked. (22 Nov: the test read the mark's +Z, which points up the pistol.)
        void WatchReveal(float dt, in AssemblyInputFrame f, Vector3 eye)
        {
            var open = FindOpen(a => a.verb == AssemblyVerbKind.Turn && a.mode == "reveal");
            if (!open.HasValue || vise == null) { revealId = ""; return; }
            var r = open.Value;
            if (revealId != r.Id) { revealId = r.Id; revealFaced = 0; vise.ResetTravel(); }
            var mark = bench.Marker(r.action.target); if (!mark) return;
            var at = mark.transform.position;
            bool facing = Vector3.Dot(bench.Out(mark.transform), (eye - at).normalized) >= S.revealFacing;
            if (facing && Rig != null && Rig.Active && Rig.Lens)
            {
                var view = Rig.Lens.WorldToViewportPoint(at);
                facing = view.z > 0 && view.x > .02f && view.x < .98f && view.y > .02f && view.y < .98f;
            }
            float looked = vise.Travel + (Rig != null && Rig.Active ? Rig.LookedRound : 0);
            revealFaced = facing && looked >= S.revealTravel ? revealFaced + dt : 0;
            bool clicked = facing && !HeldPart && f.primaryDown && f.pointer && !f.keyboard && AssemblyVerb.DistanceToRay(f.ray, at, out _) <= S.revealClickRadius;
            if (revealFaced < S.revealSeconds && !clicked) return;
            revealFaced = 0;
            if (verb != null && verbRef.Id == r.Id) EndVerb();
            Fx.Glint(bench.Part(mark.ownerPart)); Audio.Play("asm.ui.glint", at);
            // shown for a moment, then back square: the steps after it are worked from shots that expect that
            if (Mathf.Abs(vise.Yaw) > .5f) { squaring = true; squareWait = .35f; }
            Complete(r, 1);
        }

        /// Work that goes on by itself once it is set up (the seam curing under the lamp): time passes while the action is
        /// open and nobody lifts the part. Lifting it early is the action's fault, and the wait starts again.
        readonly HashSet<string> waitDisturbed = new HashSet<string>(), waitSpoiled = new HashSet<string>();
        void TickWaits(float dt)
        {
            foreach (var r in Open().ToList())
            {
                var a = r.action; if (a.verb != AssemblyVerbKind.Window || a.mode != "wait") continue;
                var p = bench.Part(a.part); float need = Mathf.Max(.1f, a.seconds); partial.TryGetValue(r.Id, out float t);
                if (p && HeldPart == p)
                {
                    if (t > 0 && waitDisturbed.Add(r.Id)) { waitSpoiled.Add(r.Id); Audio.StopLoop("wait:" + r.Id); RaiseFault(r, a.faults.Length > 0 ? a.faults[0].kind : "disturbed"); }
                    partial[r.Id] = 0; continue;
                }
                waitDisturbed.Remove(r.Id);
                if (t <= 0 && !string.IsNullOrEmpty(a.loop)) Audio.Loop("wait:" + r.Id, a.loop, p ? p.GrabPoint : bench.SurfacePoint);
                t += dt; partial[r.Id] = t;
                if (t >= need) { Audio.StopLoop("wait:" + r.Id); bool spoiled = waitSpoiled.Remove(r.Id); Complete(r, spoiled ? .6f : 1); return; }
            }
        }
        /// Seconds an open wait has run (QA, the bot).
        public bool Waiting(out AssemblyActionRef wait) { foreach (var r in Open()) if (r.action.verb == AssemblyVerbKind.Window && r.action.mode == "wait") { wait = r; return true; } wait = default; return false; }
        public bool CarryFlipped => carry != null && carry.Flipped;

        Transform aimDot => bench.transform.Find("Aim dot");

        // ------------------------------------------------------------------ the test card made readable (21 Nov)
        readonly List<Renderer> clearedForCard = new List<Renderer>();
        /// While the pistol is held for the test card, anything standing between the card shot's eye and the card is not drawn
        /// (a jar or the bin in front of the board); everything comes back when the pulses are done or the pistol is put down.
        void ClearViewToCard()
        {
            bool want = aim != null && aim.c.marker && State == Phase.Working;
            if (!want) { if (clearedForCard.Count > 0) { foreach (var r in clearedForCard) if (r) r.forceRenderingOff = false; clearedForCard.Clear(); } return; }
            if (clearedForCard.Count > 0) return;
            var cam = ShotCamera(string.IsNullOrEmpty(aimRef.action.shot) ? shotNow : aimRef.action.shot); if (!cam) return;
            var card = aim.c.marker.transform; var eye = cam.transform.position; var to = card.position - eye; float far = to.magnitude; if (far < .05f) return;
            var ray = new Ray(eye, to / far); var cardPart = bench.Part(aim.c.marker.ownerPart);
            var planes = GeometryUtility.CalculateFrustumPlanes(Matrix4x4.Perspective(cam.fieldOfView, 16f / 9f, .05f, far - .06f) * Matrix4x4.Scale(new Vector3(1, 1, -1)) * cam.transform.worldToLocalMatrix);
            foreach (var p in bench.Parts)
            {
                if (!p || p == HeldPart || p == cardPart || p.Gone || !p.gameObject.activeInHierarchy || HeldPart && p.transform.IsChildOf(HeldPart.transform)) continue;
                if (cardPart && (cardPart.transform.IsChildOf(p.transform) || p.transform.IsChildOf(cardPart.transform))) continue;   // the board the card is clipped to
                foreach (var r in p.renderers)
                {
                    if (!r || !r.enabled || r.forceRenderingOff) continue;
                    var b = r.bounds; b.Expand(.04f);
                    // on the line to the card, or anywhere in the picture between the eye and the card (21 Nov: the stand-in jar and
                    // bin stood low in front of the shot, off the line)
                    bool onLine = b.IntersectRay(ray, out float t) && t < far - .04f;
                    // (not the worktop and the mats, which are under everything: big and flat)
                    bool flatBig = r.bounds.size.y < .03f && Mathf.Max(r.bounds.size.x, r.bounds.size.z) > .3f;
                    bool before = !flatBig && Vector3.Dot(b.center - eye, to / far) < far - .08f && GeometryUtility.TestPlanesAABB(planes, b);
                    if (onLine || before) { r.forceRenderingOff = true; clearedForCard.Add(r); }
                }
            }
        }
        List<(AssemblyPart card, Renderer[] prints)> cardPrints;
        /// The rings printed on a test card show only once it is clipped to the board (21 Nov: they floated over the bench in
        /// other shots).
        void ShowCardPrints()
        {
            cardPrints ??= bench.Parts.Select(p => (p, p.GetComponentsInChildren<Renderer>(true).Where(r => r.name.StartsWith("print_ring_")).ToArray())).Where(x => x.Item2.Length > 0).ToList();
            foreach (var (card, prints) in cardPrints)
            {
                bool on = card && !card.Gone && card.gameObject.activeInHierarchy && card.place != null && card.place.StartsWith(bench.roles.testBoard);
                foreach (var r in prints) if (r && r.enabled != on) r.enabled = on;
            }
        }
        string actionLine = "";
        /// The action line for an action that names one, with what is left of a counted one (the three test pulses).
        void UpdateActionLine()
        {
            string text = "";
            var next = aim != null ? aimRef : NextAction();
            string bit = BitWanted();
            if (bit != null) text = $"Wrong bit for this screw: press R or click the middle mouse button to fit the {BitName(bit)} bit";
            else if (next.HasValue && (!string.IsNullOrEmpty(next.Value.action.line) || LineFor != null))
            {
                text = !string.IsNullOrEmpty(next.Value.action.line) ? next.Value.action.line : LineFor?.Invoke(next.Value) ?? "";
                if (text != "" && next.Value.action.count > 1)
                {
                    int done = aim != null && aimRef.Id == next.Value.Id ? aim.Hits.Count + Mathf.RoundToInt(aim.c.carried) : partial.TryGetValue(next.Value.Id, out var pc) ? Mathf.RoundToInt(pc) : 0;
                    int left = Mathf.Max(0, next.Value.action.count - done);
                    text += left == 1 ? "  ·  1 left" : $"  ·  {left} left";
                }
            }
            if (text != actionLine) { actionLine = text; Hud?.SetAction(text); }
        }
        /// The action line as it stands (QA).
        public string ActionLine => actionLine;
        bool pulsed;

        // ------------------------------------------------------------------ the driver's bit, and small targets (22 Nov 2026)
        float bitFittedUntil = -1;
        static string BitName(string kind) => kind == "slot" ? "slotted" : kind;
        /// The bit to change to for the screw under the pointer, else for the next one; null when the one fitted is right.
        public string BitWanted()
        {
            var tool = HeldTool;
            if (!tool || HeldPart || Job == null || verb != null && !VerbStatus.waiting) return null;
            var focus = Focus;
            bool Needs(AssemblyActionDef a) => !string.IsNullOrEmpty(a.toolMode) && ToolFits(a.tool, tool);
            var work = focus.Valid ? FindOpen(a => Needs(a) && Matches(a, focus)) : null;
            if (!work.HasValue)
            {
                var next = NextAction();
                work = next.HasValue && !string.IsNullOrEmpty(next.Value.action.tool) && ToolFits(next.Value.action.tool, tool) ? next : FindOpen(Needs);
            }
            if (!work.HasValue) return null;
            string need = work.Value.action.toolMode;
            return !string.IsNullOrEmpty(need) && need != tool.Mode ? need : null;
        }
        void ShowBitButton()
        {
            if (Hud == null) return;
            string want = BitWanted();
            if (want != null) Hud.SetBit($"{BitName(HeldTool.Mode).ToUpperInvariant()} BIT FITTED", $"Fit the {BitName(want).ToUpperInvariant()} bit  ·  R, middle button, or click here");
            else if (HeldTool && clock < bitFittedUntil) Hud.SetBit($"{BitName(HeldTool.Mode).ToUpperInvariant()} BIT FITTED", null);
            else Hud.SetBit(null, null);
        }
        void SwapBit()
        {
            var tool = HeldTool; if (!tool) return;
            var bit = tool.SeatedBit; AssemblyPart other = null;
            // the quick swap: the bit in the tool changes places with the one in the block (or the tool's own modes cycle)
            if (bit) foreach (var p in bench.Parts) if (p.IsBit && p != bit && p.gameObject.activeInHierarchy && p.BitKind != bit.BitKind) { other = p; break; }
            if (bit && other) { bench.Swap(bit, other); Fx.Flash(other, .5f); }
            else if (tool.modes.Length > 1) tool.modeIndex++;
            else return;
            Audio.Play("asm.kit.tool", tool.GrabPoint, .7f);
            idle = 0; bitFittedUntil = clock + 2;
        }
        static AssemblyPart BitIn(AssemblyPart p) => !p || p.IsTool ? null : p.IsBit ? p : p.SeatedBit;
        /// The driver a press on a spare bit (or its block) fits it to; null for the bit already in a driver.
        AssemblyPart DriverFor(AssemblyPart pressed)
        {
            var bit = BitIn(pressed); if (!bit) return null;
            var on = bit.transform.parent ? bit.transform.parent.GetComponent<AssemblyPart>() : null;
            if (on && on.IsTool) return null;
            var driver = HeldTool ? HeldTool : bench.Tool("tool:screwdriver");
            return driver && driver.gameObject.activeInHierarchy && driver.SeatedBit ? driver : null;
        }
        bool FitBit(AssemblyPart pressed)
        {
            var driver = DriverFor(pressed); if (!driver) return false;
            if (HeldTool != driver) TakeTool(driver);
            SwapBit(); return true;
        }

        /// What to ring while the work is on a part too small to find: the tool to take for it, then where that goes.
        public bool SmallTarget(out Vector3 at, out string label) => SmallTarget(out at, out label, out _);
        public bool SmallTarget(out Vector3 at, out string label, out bool cyanCircle)
        {
            at = default; label = ""; cyanCircle = false;
            if (State != Phase.Working || HeldPart || verb != null && !VerbStatus.waiting) return false;
            var next = NextAction(); if (!next.HasValue) return false;
            var r = next.Value; var a = r.action;
            string markId = a.target;
            if (a.targets.Length > 0) { marksHit.TryGetValue(r.Id, out var set); markId = a.targets.FirstOrDefault(t => set == null || !set.Contains(t)) ?? a.targets[0]; }
            var place = bench.Marker(markId);
            bool punchMark = a.verb == AssemblyVerbKind.Point && !string.IsNullOrEmpty(markId) && markId.Contains("/punch_");
            string small = Array.IndexOf(S.ringedParts, a.part) >= 0 ? a.part : place && Array.IndexOf(S.ringedParts, place.ownerPart) >= 0 ? place.ownerPart : punchMark && place ? place.ownerPart : null;
            var target = bench.Part(small); if (!target) return false;
            var part = bench.Part(a.part);
            var take = !string.IsNullOrEmpty(a.tool) && a.tool != "*" ? (ToolFits(a.tool, HeldTool) ? null : bench.Tool(a.tool)) : part && part.IsTool && part != HeldTool ? part : null;
            if (take)
            {
                at = take.GrabPoint; label = "TAKE THE " + take.label.ToUpperInvariant();
                // in its pocket only the end away from the tip shows
                if (take.parentId == bench.roles.toolStore && take.OnParent) at += (take.GrabPoint - take.TipPoint) * .5f;
                return true;
            }
            at = ActPointFor(r, HeldTool, HeldPart);
            var struck = a.mode == "strike" ? bench.Marker(a.target + "/strike") : null;
            if (struck) at = struck.transform.position;
            cyanCircle = small == "pistol.cell_latch";
            if (part && part == HeldTool) label = "HOUSING PIN  ·  click to set the punch";
            else if (a.mode == "strike") label = "STRIKE HERE";
            else if (punchMark)
            {
                marksHit.TryGetValue(r.Id, out var hitSet); int doneCount = hitSet?.Count ?? 0;
                label = a.targets.Length > 1 ? $"PUNCH MARK  ·  {doneCount + 1} OF {a.targets.Length}" : "PUNCH MARK";
            }
            else if (small == "pistol.lead_plug") label = "TRIGGER LEAD TAB";
            else label = target.label.ToUpperInvariant();
            return true;
        }
        void ShowTarget()
        {
            if (Hud == null) return;
            if (Rig.Lens && SmallTarget(out var at, out var label, out bool cyanCircle))
            {
                var screen = Rig.Lens.WorldToScreenPoint(at);
                if (screen.z > 0 && screen.x >= 0 && screen.y >= 0 && screen.x <= Screen.width && screen.y <= Screen.height)
                {
                    Hud.SetTarget(new Vector2(screen.x, screen.y), label, session && session.reducedMotion, cyanCircle);
                    return;
                }
            }
            Hud.ClearTarget();
        }

        bool Abandoning(float dt, in AssemblyInputFrame f)
        {
            abandonHeld = f.abandonHeld ? abandonHeld + dt : 0;
            Hud?.SetAbandon(abandonHeld / Mathf.Max(.1f, S.abandonHoldSeconds));
            if (abandonHeld < S.abandonHoldSeconds) return false;
            Abandon(); return true;
        }

        /// Packs the job in: the weapon and what was not spent go back to the pack; what was cut or fused is lost.
        public void Abandon()
        {
            if (State != Phase.Working) return;
            DropEverything();
            if (!Link.Abandon(Job.SpentInputs(), out string reason))
            {
                // the pack cannot take the parts back: say why, and the job stays as it is
                Note("You cannot pack the job in yet. " + Link.ReasonText(Recipe.craftRecipeId, reason));
                if (session) session.Cue(CitySoundCue.Unavailable);
                abandonHeld = -1.5f; return;
            }
            Link.Blob = null; Voice.Say("session.abandon", true);
            Note("You pack the job in. Your pistol and what you had not used are back in your pack.");
            Job = new AssemblyJob(Recipe); bench.ResetAsFound();
            State = Phase.Completing;
            if (session) session.Close(); else Shut(false);
        }

        // ------------------------------------------------------------------ what is open, what matches
        IEnumerable<AssemblyActionRef> Open() => Job.OpenActions;
        static bool ToolFits(string wanted, AssemblyPart tool) => wanted == "*" || (string.IsNullOrEmpty(wanted) ? !tool : tool && tool.HasTag(wanted));
        bool Matches(AssemblyActionDef a, AssemblyHit hit)
        {
            if (hit.part)
            {
                if (a.part == hit.part.id || a.target == hit.part.id || WrongFor(a, hit.part) != null) return true;
                if (a.verb == AssemblyVerbKind.Turn && a.mode == "reveal") { var root = bench.Part(a.part); return root && hit.part.transform.IsChildOf(root.transform); }
                if (a.verb == AssemblyVerbKind.Seat && (a.target == "seat" || a.target == "start")) { var p = bench.Part(a.part); return p && p.parentId == hit.part.id; }
                return false;
            }
            if (!hit.marker) return false;
            if (a.target == hit.marker.id || Array.IndexOf(a.targets, hit.marker.id) >= 0) return true;
            // a mark sits on its part: turning or striking the part can start from the mark (the oil point on the screw head)
            return (a.verb == AssemblyVerbKind.Turn || a.verb == AssemblyVerbKind.Window) && a.mode != "reveal" && a.mode != "wait" && !string.IsNullOrEmpty(a.part) && a.part == hit.marker.ownerPart;
        }
        /// The fault an action has for being done by the wrong thing (the lead pulled by its wire): "wrong:PART".
        static AssemblyFaultDef WrongFor(AssemblyActionDef a, AssemblyPart p) => p ? Array.Find(a.faults, fd => fd.when == "wrong:" + p.id) : null;
        AssemblyActionRef? FindOpen(Func<AssemblyActionDef, bool> test)
        {
            foreach (var r in Open()) if (test(r.action)) return r;
            return null;
        }
        /// An action of an open step that is waiting for earlier actions of the same step.
        AssemblyActionRef? FindWaiting(Func<AssemblyActionDef, bool> test)
        {
            foreach (var step in Job.OpenSteps) foreach (var a in step.actions) { var why = Job.Blocked(step.id, a.key); if (why != null && why.StartsWith("after:") && test(a)) return new AssemblyActionRef { step = step, action = a }; }
            return null;
        }
        AssemblyActionRef? OpenSeatFor(AssemblyPart p, AssemblyPart tool) => p ? FindOpen(a => a.verb == AssemblyVerbKind.Seat && a.mode != "inspect" && a.part == p.id && ToolFits(a.tool, tool)) : null;

        /// What a part is on: the part it is seated on, or the part that owns the place it has been put (the gimbal pressed into
        /// the core, a screw started in a plate, a sheet stacked on the other). Null when it lies free or on a fixture.
        AssemblyPart Carrier(AssemblyPart p)
        {
            if (!p) return null;
            if (p.place == "seat") return bench.Part(p.parentId);
            var at = bench.Marker(p.place); var owner = at && at.kind == AssemblyMarkerKind.Place ? bench.Part(at.ownerPart) : null;
            return owner && !owner.IsFixture ? owner : null;
        }
        /// Fitted to something else, so it is handled with it unless the job has work for the part itself.
        bool Installed(AssemblyPart p) => p && (p.place == "seat" || Carrier(p));

        /// The stage in hand still has a step that handles this part (it is not its turn yet).
        bool DueThisStage(AssemblyPart p)
        {
            var stage = Job.Stage; if (stage == null) return false;
            foreach (var step in stage.steps) { if (Job.IsDone(step.id) || step.recovery && Job.State(step.id) == AssemblyStepState.Dormant) continue; foreach (var a in step.actions) if (a.part == p.id && !Job.ActionDone(step.id, a.key)) return true; }
            return false;
        }

        /// Can the thing under the pointer be used now? Decides what may be picked and what gets the affordance rim.
        bool Usable(AssemblyHit hit)
        {
            if (hit.marker)
            {
                var m = hit.marker; if (!m.gameObject.activeInHierarchy) return false;
                if (m.kind == AssemblyMarkerKind.Place)
                {
                    if (HeldTool && !HeldPart) return IsPocket(m, HeldTool) || FindOpen(a => a.verb == AssemblyVerbKind.Seat && a.part == HeldTool.id && a.target == m.id) != null;
                    var held = HeldPart ? HeldPart : null; if (!held) return false;
                    return m.Accepts(held.id) || carryHasRef && carryRef.action.target == m.id || aim != null && aimRef.action.target == m.id;
                }
                // one mark of several is used up once it has been hit
                foreach (var r in Open()) if (Matches(r.action, hit) && !(marksHit.TryGetValue(r.Id, out var hitAlready) && hitAlready.Contains(m.id))) return true;
                // work that is not ready yet answers only a tool brought to it too soon (the seized screw); a bare hand passes
                // through to the part the mark is on
                return HeldTool && FindWaiting(a => ToolFits(a.tool, HeldTool) && Matches(a, hit)) != null;
            }
            var p = hit.part; if (!p || p.Gone || p == HeldPart || p == HeldTool) return false;
            if (HeldPart) return carryHasRef && Matches(carryRef.action, hit) || aim != null && Matches(aimRef.action, hit);
            if (BitIn(p)) return DriverFor(p);   // bits are fitted, never carried off
            if (FindOpen(a => a.verb != AssemblyVerbKind.Flick && ToolFits(a.tool, HeldTool) && Matches(a, hit)) != null) return true;
            if (p.IsTool) return p.gameObject.activeInHierarchy;   // a tool can always be taken, also in exchange for the one in hand
            if (HeldTool) return FindWaiting(a => ToolFits(a.tool, HeldTool) && Matches(a, hit)) != null || FindOpen(a => Matches(a, hit) && a.verb != AssemblyVerbKind.Flick) != null;
            if (!p.IsConsumable && CarrierWantedNow(p)) return true;
            if (p.IsFixture || p.IsConsumable) return false;
            // a loose part can always be picked up, unless it is clamped; a seated one answers only when this stage has work
            // for it (it comes off, or it refuses and shows what holds it). Otherwise the press goes through to what it is part of.
            if (!Installed(p)) return !bench.ClampOn(p) || FindOpen(a => a.part == p.id) != null || FindWaiting(a => a.part == p.id) != null;
            return FindOpen(a => a.part == p.id) != null || FindWaiting(a => a.part == p.id) != null || DueThisStage(p);
        }

        bool CarrierWantedNow(AssemblyPart p)
        {
            for (int guard = 0; guard < 4 && p && p.OnParent; guard++)
            {
                var up = bench.Part(p.parentId); if (!up) break;
                if (FindOpen(a => a.part == up.id && a.verb == AssemblyVerbKind.Seat && ToolFits(a.tool, HeldTool)) != null || (HeldTool == null && HasUnclampedActiveSeat(up))) return true;
                p = up;
            }
            return false;
        }

        bool HasUnclampedActiveSeat(AssemblyPart whole) =>
            whole && !whole.IsFixture && !Installed(whole) && !bench.ClampOn(whole)
            && !string.IsNullOrEmpty(whole.place) && whole.place != "seat" && whole.place != "loose" && whole.place != "held" && whole.place != "gone"
            && Job != null && Job.CanReopenSeat(whole.id, whole.place);

        /// A part fitted in the one under the pointer that the job wants now, and the job has nothing for the carrier itself (the
        /// rotor to be lifted out of the cradle lying on the mat): where the pointer passes over both, within 3 cm of depth, the
        /// hand goes for the fitted part. The rim of what it is fitted in stands proud of it, so from most shots the carrier's
        /// surface is met first.
        AssemblyHit FittedChildUnder(Ray ray, AssemblyHit hit)
        {
            var carrier = hit.part; if (!carrier || HeldPart || Job == null) return hit;
            // the other way round: a part fitted on what the job wants handled now, with nothing of its own open yet (the servo's lid
            // still clipped on while the servo is to be turned round in the vise): the hand takes what it is fitted to
            if (FindOpen(a => a.part == carrier.id && ToolFits(a.tool, HeldTool)) == null)
            {
                var up = bench.Part(carrier.parentId);
                for (int guard = 0; guard < 4 && up && carrier.OnParent; guard++)
                {
                    if (FindOpen(a => a.part == up.id && a.verb == AssemblyVerbKind.Seat && ToolFits(a.tool, HeldTool)) != null || (HeldTool == null && HasUnclampedActiveSeat(up)))
                    { var h = new AssemblyHit { part = up, distance = hit.distance, point = hit.point }; if (Usable(h)) return h; break; }
                    if (!up.OnParent) break; up = bench.Part(up.parentId);
                }
            }
            if (FindOpen(a => a.part == carrier.id && ToolFits(a.tool, HeldTool)) != null) return hit;
            var best = hit; float bestT = float.MaxValue;
            foreach (var c in bench.Parts)
            {
                if (!c || c == carrier || c.place != "seat" || c.parentId != carrier.id || c.Gone || !c.gameObject.activeInHierarchy) continue;
                if (FindOpen(a => a.part == c.id && a.verb != AssemblyVerbKind.Flick && ToolFits(a.tool, HeldTool)) == null) continue;
                float t = c.Raycast(ray, .006f); if (t < 0 || t - hit.distance > .03f || t >= bestT) continue;
                var h = new AssemblyHit { part = c, distance = t, point = ray.GetPoint(t) };
                if (!Usable(h)) continue;
                best = h; bestT = t;
            }
            if (best.part != carrier) return best;
            // two loose parts lying together (the strip and its spare side by side on the mat): of what the pointer is on within
            // 8 mm of depth, the hand goes for the one the job wants now (21 Nov, sh-real1: the press for the strap took the spare)
            foreach (var c in bench.Parts)
            {
                if (!c || c == carrier || c.Gone || !c.gameObject.activeInHierarchy || c.IsFixture || c.IsTool) continue;
                if (FindOpen(a => a.part == c.id && a.verb != AssemblyVerbKind.Flick && ToolFits(a.tool, HeldTool)) == null) continue;
                float t = c.Raycast(ray, .006f); if (t < 0 || Mathf.Abs(t - hit.distance) > .008f || t >= bestT) continue;
                var h = new AssemblyHit { part = c, distance = t, point = ray.GetPoint(t) };
                if (!Usable(h)) continue;
                best = h; bestT = t;
            }
            return best;
        }

        // ------------------------------------------------------------------ focus: the pointer, or the keyboard ring
        void UpdateFocus(in AssemblyInputFrame f)
        {
            if (verb != null && !(VerbStatus.waiting)) return;
            if (f.pointer) { Focus = FittedChildUnder(f.ray, bench.Pick(f.ray, Usable)); return; }
            if (Focus.Valid && !(Focus.part ? Focus.part.gameObject.activeInHierarchy : Focus.marker.gameObject.activeInHierarchy)) Focus = default;
            if (f.next || f.previous || !Focus.Valid && (f.navStep != Vector2Int.zero || f.primaryDown)) { CycleFocus(f.previous ? -1 : 1); return; }
            if (f.navStep == Vector2Int.zero || f.lookKey) return;
            var frame = bench.surface ? bench.surface : bench.transform;
            var dir = (-frame.right * f.navStep.x - frame.forward * f.navStep.y).normalized; var from = Focus.Position;   // the player's right is the surface's -X
            AssemblyHit best = default; float bestScore = float.MaxValue;
            foreach (var hit in Candidates())
            {
                var d = Vector3.ProjectOnPlane(hit.Position - from, bench.Up); float len = d.magnitude; if (len < .004f) continue;
                float along = Vector3.Dot(d / len, dir); if (along < .35f) continue;
                float score = len * (2.2f - along);
                if (score < bestScore) { bestScore = score; best = hit; }
            }
            if (best.Valid) Focus = best;
        }
        IEnumerable<AssemblyHit> Candidates()
        {
            foreach (var p in bench.Parts) if (p && p.gameObject.activeInHierarchy) { var hit = AssemblyHit.Of(p); if (Usable(hit)) yield return hit; }
            foreach (var m in bench.Markers) if (m && m.gameObject.activeInHierarchy) { var hit = AssemblyHit.Of(m); if (Usable(hit)) yield return hit; }
        }
        /// The things the open actions involve, in table order: the tool to take, the part to handle, where it goes.
        public List<AssemblyHit> UsefulObjects()
        {
            var list = new List<AssemblyHit>(); var seen = new HashSet<string>();
            void Add(AssemblyHit h) { if (h.Valid && seen.Add(h.Id)) list.Add(h); }
            foreach (var r in Open())
            {
                var a = r.action;
                if (!string.IsNullOrEmpty(a.tool) && !ToolFits(a.tool, HeldTool)) { var t = bench.Tool(a.tool); if (t) Add(AssemblyHit.Of(t)); }
                var p = bench.Part(a.part);
                if (p && p != HeldPart && p != HeldTool && !p.Gone && p.gameObject.activeInHierarchy) Add(AssemblyHit.Of(p));
                marksHit.TryGetValue(r.Id, out var hitAlready);
                foreach (var id in a.targets.Length > 0 ? a.targets : new[] { a.target })
                {
                    var m = bench.Marker(id);
                    if (m) { if (m.gameObject.activeInHierarchy && (hitAlready == null || !hitAlready.Contains(id))) Add(AssemblyHit.Of(m)); continue; }
                    var tp = bench.Part(id); if (tp) { Add(AssemblyHit.Of(tp)); continue; }
                    if ((id == "seat" || id == "start") && p) { var parent = bench.Part(p.parentId); if (parent) Add(AssemblyHit.Of(parent)); }
                }
            }
            return list;
        }
        void CycleFocus(int step)
        {
            var list = UsefulObjects().Where(Usable).ToList(); if (list.Count == 0) { Focus = default; return; }
            int i = list.FindIndex(h => h.Id == Focus.Id);
            Focus = list[((i < 0 ? (step > 0 ? 0 : list.Count - 1) : i + step) % list.Count + list.Count) % list.Count];
        }
        /// Where the hand should be for the thing in focus: the socket's approach for the part in hand, else the thing.
        Vector3 FocusPoint()
        {
            if (!Focus.Valid) return HeldPart ? HeldPart.GrabPoint : HeldTool ? HeldTool.TipPoint : bench.SurfacePoint;
            if (HeldPart && carryHasRef && Matches(carryRef.action, Focus) && bench.TargetPose(HeldPart, carryRef.action.target, out _, out _, out var approach, out _)) return approach.position + HeldPart.GrabOffsetAt(approach.rotation);
            return Focus.Position;
        }

        // ------------------------------------------------------------------ the hand
        AssemblyVerbContext Context(AssemblyActionRef? r, AssemblyPart part, AssemblyPart tool, AssemblyMarker marker)
        {
            var c = new AssemblyVerbContext { bench = bench, settings = S, audio = Audio, fx = Fx, camera = Rig, part = part, tool = tool, marker = marker };
            if (r.HasValue) { c.step = r.Value.step; c.action = r.Value.action; partial.TryGetValue(r.Value.Id, out c.carried); }
            return c;
        }
        void Feed(AssemblyVerbContext c, in AssemblyInputFrame f, Vector3 eye)
        {
            c.clock = clock; c.eye = eye; c.reducedMotion = session && session.reducedMotion;
            c.hasFocusPoint = !f.pointer; c.focusPoint = FocusPoint();
        }

        void StartCarry(AssemblyPart p, AssemblyActionRef? seat)
        {
            carry = new SeatVerb { c = Context(seat, p, HeldTool, null) }; carryHasRef = seat.HasValue; if (seat.HasValue) carryRef = seat.Value;
            HeldPart = p; carry.Begin(); idle = Mathf.Min(idle, S.hintGlint * .5f);
            RefreshWatchers();
        }
        void StopCarry() { carry = null; HeldPart = null; carryHasRef = false; flick = null; aim = null; aiming = false; aimPose = 0; inspecting = false; }

        /// Watchers ride along with a carry: a shake of the thing in hand, or its test pulses at the card.
        void RefreshWatchers()
        {
            flick = null; aim = null; bool wasInspecting = inspecting; inspecting = false;
            if (!HeldPart || Job == null) return;
            // looking a part over: turning it round in the hand
            var look = FindOpen(a => a.verb == AssemblyVerbKind.Seat && a.mode == "inspect" && a.part == HeldPart.id);
            if (look.HasValue && carry != null) { if (!wasInspecting || inspectRef.Id != look.Value.Id) inspectFrom = carry.Turned; inspectRef = look.Value; inspecting = true; }
            if (carry != null)
            {
                var seat = OpenSeatFor(HeldPart, HeldTool);
                if (seat.HasValue && (!carryHasRef || carryRef.Id != seat.Value.Id)) { carryRef = seat.Value; carryHasRef = true; carry.c.step = seat.Value.step; carry.c.action = seat.Value.action; }
                else if (!seat.HasValue && carryHasRef) { carryHasRef = false; carry.c.step = null; carry.c.action = null; }
            }
            var fl = FindOpen(a => a.verb == AssemblyVerbKind.Flick && a.part == HeldPart.id);
            if (fl.HasValue) { flickRef = fl.Value; flick = new FlickVerb { c = Context(fl, HeldPart, null, null) }; flick.Begin(); }
            var am = FindOpen(a => a.verb == AssemblyVerbKind.Point && a.mode == "aim" && a.part == HeldPart.id);
            if (am.HasValue)
            {
                aimRef = am.Value; aim = new PointVerb { c = Context(am, HeldPart, null, bench.Marker(am.Value.action.target)) };
                bool after = Job.StageIndex >= Recipe.stages.Length - 1;
                aim.c.handling = Link.Handling(Recipe.modItemId, Job.Quality, after); aim.Begin();
            }
        }

        void TickCarry(float dt, in AssemblyInputFrame f, Vector3 eye)
        {
            Feed(carry.c, f, eye);
            var part = HeldPart;
            var st = carry.Tick(dt, f);
            if (HeldTool && part) AssemblyToolPose.Place(bench, HeldTool, part.GrabPoint, -bench.Up);
            if (st.done)
            {
                // seated: the action counts first, then a fumble on the way in (the vial rolls off the tray after it was set down)
                var done = carryRef; bool had = carryHasRef;
                StopCarry();
                if (had) Complete(done, st.precision);
                if (had && st.fault != null && State == Phase.Working) RaiseFault(done, st.fault);
                return;
            }
            if (st.fault != null && carryHasRef) RaiseFault(carryRef, st.fault);
            if (inspecting && carry.Turned - inspectFrom >= Mathf.Max(90, inspectRef.action.turns * 360)) { var r = inspectRef; inspecting = false; Complete(r, 1); if (carry == null) return; }
            if (st.ended) { StopCarry(); return; }
            if (flick != null) { Feed(flick.c, f, eye); var fs = flick.Tick(dt, f); if (fs.done) { var r = flickRef; flick = null; Complete(r, 1); } }
            aiming = false;
            if (aim != null && aim.c.marker)
            {
                // (21 Nov, Carl at sh-real2b: picking the pistol up moved to the card and nothing showed until the pointer happened to
                // be within a few cm of its middle; now anywhere within 30 cm of the card's middle raises the pistol and shows the dot)
                var card = aim.c.marker; float reach = Mathf.Max(.30f, Mathf.Max(.03f, card.size.x) * 1.8f);
                aiming = f.pointer ? AssemblyVerb.DistanceToRay(f.ray, card.transform.position, out _) < reach : Focus.marker == card;
                if (aiming)
                {
                    pulsed |= f.primaryDown;   // this press is a test pulse, whatever it finishes
                    Feed(aim.c, f, eye); int before = aim.Hits.Count;
                    var ast = aim.Tick(dt, f);
                    PoseAtCard(dt, part, eye);
                    // on the face the eye sees
                    var dot = aimDot; float toEye = Vector3.Dot(card.transform.forward, eye - card.transform.position) >= 0 ? 1 : -1;
                    if (dot) dot.SetPositionAndRotation(aim.AimPoint + card.transform.forward * (.0012f * toEye), card.transform.rotation);
                    for (int i = before; i < aim.Hits.Count; i++) AddHole(aimRef, aim.Hits[i]);
                    partial[aimRef.Id] = ast.carry;
                    if (ast.done) { var r = aimRef; aim = null; aiming = false; Complete(r, 1); }
                }
            }
            if (!aiming && aimPose > 0 && carry != null) PoseAtCard(dt, part, eye);
        }

        /// The pistol at the card. While the hand is on the card the pistol comes up in front of the eye, low in the picture
        /// and seen from behind, its muzzle on the wandering aim point (so what sways is the handling numbers); off the card it
        /// goes back to the carry.
        void PoseAtCard(float dt, AssemblyPart part, Vector3 eye)
        {
            bool cut = session && session.reducedMotion;
            aimPose = cut ? (aiming ? 1 : 0) : Mathf.MoveTowards(aimPose, aiming ? 1 : 0, dt / Mathf.Max(.01f, S.aimRaiseSeconds));
            if (aimPose <= 0 || !part) return;
            var live = Rig != null && Rig.Active && Rig.Lens ? Rig.Lens : ShotCamera(shotNow);
            if (!live) return;
            if (aiming && aim != null) aimAt = aim.AimPoint;
            var pose = AimPose(part, live.transform.position, live.transform.rotation, live.fieldOfView, aimAt, S, Recipe);
            float k = aimPose * aimPose * (3 - 2 * aimPose);
            part.transform.SetPositionAndRotation(Vector3.Lerp(part.transform.position, pose.position, k), Quaternion.Slerp(part.transform.rotation, pose.rotation, k));
        }
        Vector3 aimAt;
        /// Where a held pistol is while it is aimed from an eye: its grip low in the picture under the point it aims at, top
        /// up, muzzle on the aim point. (The muzzle is the part's tip: +Z out of the bore, +Y the top of the pistol.)
        public static Pose AimPose(AssemblyPart part, Vector3 eye, Quaternion view, float fov, Vector3 aimPoint, AssemblySettings s, AssemblyRecipeData job = null)
        {
            Vector3 forward = view * Vector3.forward, up = view * Vector3.up, right = view * Vector3.right;
            float reach = job != null && job.testReach > 0 ? job.testReach : s ? s.aimReach : .42f, low = job != null && job.testLow > 0 ? job.testLow : s ? s.aimLow : .42f;
            float half = Mathf.Tan(fov * .5f * Mathf.Deg2Rad) * reach;
            var seen = Quaternion.Inverse(view) * (aimPoint - eye);
            float across = seen.z > .05f ? Mathf.Clamp(seen.x / seen.z * reach, -half, half) * .55f : 0;
            // (21 Nov: low in the picture it was seen from above and read as pointing up; now nearer eye height and a little to the
            // right, so the eye looks along the barrel at the card)
            Vector3 hold = eye + forward * reach - up * (half * low) + right * (across + half * (job != null && job.testSide > 0 ? job.testSide : s ? s.aimSide : .32f));
            var t = part.transform;
            var tipTurn = part.tip ? Quaternion.Inverse(t.rotation) * part.tip.rotation : Quaternion.LookRotation(Vector3.right, Vector3.up);
            var tipAt = part.tip ? Vector3.Scale(t.InverseTransformPoint(part.tip.position), t.lossyScale) : Vector3.Scale(part.localBounds.center, t.lossyScale);
            var rotation = t.rotation; Vector3 muzzle = hold;
            for (int i = 0; i < 3; i++)
            {
                var along = aimPoint - muzzle; if (along.sqrMagnitude < 1e-8f) break;
                rotation = Quaternion.LookRotation(along.normalized, up) * Quaternion.Inverse(tipTurn);
                muzzle = hold - part.GrabOffsetAt(rotation) + rotation * tipAt;
            }
            return new Pose(hold - part.GrabOffsetAt(rotation), rotation);
        }

        void TickTool(float dt, in AssemblyInputFrame f)
        {
            var tool = HeldTool; var into = -bench.Up; var along = Vector3.zero;
            Vector3 want = !f.pointer ? FocusPoint() : Focus.Valid && Usable(Focus) ? Focus.Position : bench.OnSurface(f.ray, .03f);
            if (Focus.Valid)
            {
                // over its work the tool is already held as it will be worked
                var focus = Focus;
                var next = FindOpen(a => a.verb != AssemblyVerbKind.Flick && a.verb != AssemblyVerbKind.Seat && ToolFits(a.tool, tool) && Matches(a, focus));
                if (next.HasValue)
                {
                    var a = next.Value.action;
                    var mark = focus.marker && Array.IndexOf(a.targets, focus.marker.id) >= 0 ? focus.marker : bench.Marker(a.targets.Length > 0 ? a.targets[0] : a.target);
                    var work = AssemblyToolPose.Work(bench, a, bench.Part(a.part), mark, tool);
                    want = work.at; into = work.into; along = work.along;
                }
            }
            toolTip = Vector3.Lerp(toolTip, want - into.normalized * .015f, 1 - Mathf.Exp(-S.Spring(tool.mass) * dt));
            AssemblyToolPose.Place(bench, tool, toolTip, into, along);
        }

        /// Where a tool lives: its home place, or the pocket on what it is kept in (a place there that takes only it).
        static bool IsPocket(AssemblyMarker m, AssemblyPart tool) =>
            m && tool && m.kind == AssemblyMarkerKind.Place && (m.id == tool.homePlace || !string.IsNullOrEmpty(tool.parentId) && m.ownerPart == tool.parentId && m.accepts.Length == 1 && m.accepts[0] == tool.id);

        void TakeTool(AssemblyPart tool)
        {
            if (HeldTool) PutToolBack();
            HeldTool = tool; tool.place = "held"; Fx.Settle(tool);
            tool.transform.SetParent(bench.loose ? bench.loose : bench.transform, true); toolTip = tool.TipPoint;
            Audio.Play("asm.kit.tool", tool.GrabPoint);
        }
        void PutToolBack()
        {
            var tool = HeldTool; if (!tool) return;
            HeldTool = null;
            if (!string.IsNullOrEmpty(tool.homePlace)) bench.Put(tool, tool.homePlace); else bench.Put(tool, "seat");
            Audio.Play("asm.kit.tool", tool.GrabPoint, .8f);
        }

        void DropEverything()
        {
            if (verb != null) { verb.End(); verb = null; }
            if (carry != null) { carry.Return(); StopCarry(); }
            if (HeldTool) PutToolBack();
            aiming = false; var dot = aimDot; if (dot) dot.gameObject.SetActive(false); foreach (var cr in clearedForCard) if (cr) cr.forceRenderingOff = false; clearedForCard.Clear();
        }

        // ------------------------------------------------------------------ presses
        void HandlePrimary(in AssemblyInputFrame f, Vector3 eye)
        {
            if (f.primaryDown)
            {
                pressTime = clock; pressScreen = f.screen; pressPicked = false; keyTapPending = false;
                if (carry != null)
                {
                    if (aiming || pulsed) return;                                   // the click is a test pulse (also the last one)
                    if (flick != null && f.keyboard) { keyTapPending = true; return; } // a held key shakes; a tap puts down
                    PutDownOrRefuse(f);
                }
                else if (HeldTool) UseTool(f, eye);
                else PickOrEngage(f, eye);
                return;
            }
            if (!f.primaryUp || carry == null) return;
            bool tap = clock - pressTime < S.tapSeconds && (f.keyboard || (f.screen - pressScreen).magnitude < S.tapPixels);
            if (keyTapPending) { keyTapPending = false; if (tap) PutDownOrRefuse(f); return; }
            if (pressPicked) { pressPicked = false; if (!tap && !carry.Leaving && !carry.LiftedFromTarget) PutDownOrRefuse(f); }
        }

        void PutDownOrRefuse(in AssemblyInputFrame f)
        {
            if (carry == null || carry.Seating) return;   // it is already going in: letting go does not stop it
            if (carryHasRef && carry.CaptureOnRelease(f)) return;
            // onto a place that takes this kind of part but is not where this one goes: swapped plates, the wrong outline
            if (Focus.marker && Focus.marker.kind == AssemblyMarkerKind.Place && !(carryHasRef && carryRef.action.target == Focus.marker.id) && !Focus.marker.Accepts(HeldPart.id))
            { Refuse(HeldPart, null, null, "wrong_place"); return; }
            carry.PutDown(f); StopCarry();
        }

        void PickOrEngage(in AssemblyInputFrame f, Vector3 eye)
        {
            var hit = Focus; if (!hit.Valid) { GrabVise(f); return; }
            // the wrong thing to pull on: it does the job, badly (the trigger lead pulled by its wire comes off frayed)
            var wrong = hit.part ? FindOpen(a => WrongFor(a, hit.part) != null) : null;
            if (wrong.HasValue)
            {
                var fd = WrongFor(wrong.Value.action, hit.part);
                Fx.Shudder(hit.part, S.shudderMm * .0008f, S.shudderSeconds); Complete(wrong.Value, .4f); RaiseFault(wrong.Value, fd.kind); return;
            }
            var act = FindOpen(a => string.IsNullOrEmpty(a.tool) && a.verb != AssemblyVerbKind.Seat && a.verb != AssemblyVerbKind.Flick && a.mode != "aim" && a.mode != "wait" && Matches(a, hit));
            if (act.HasValue) { Engage(act.Value, hit, null, f, eye); return; }
            if (hit.marker)
            {
                // a mark that wants a tool: show which
                var needs = FindOpen(a => Matches(a, hit) && !string.IsNullOrEmpty(a.tool));
                if (needs.HasValue) { Fx.Glint(bench.Tool(needs.Value.action.tool)); Audio.Play("asm.ui.glint", hit.Position, .6f); }
                else GrabVise(f);
                return;
            }
            var p = hit.part;
            if (FitBit(p)) return;
            if (p.IsTool) { TakeTool(p); return; }
            if (p.IsFixture || p.IsConsumable) { GrabVise(f); return; }
            var clamp = bench.ClampOn(p);
            if (clamp) { GrabVise(f); Refuse(p, clamp.target ? clamp.target.GetComponentInParent<AssemblyPart>() : null, null, "blocked"); return; }
            var seat = OpenSeatFor(p, null);
            if (!seat.HasValue && FindOpen(a => a.verb == AssemblyVerbKind.Seat && a.mode != "inspect" && a.part == p.id) == null
                && !Installed(p) && !string.IsNullOrEmpty(p.place) && p.place != "seat" && p.place != "loose" && p.place != "held" && p.place != "gone"
                && Job.ReopenSeat(p.id, p.place))
            {
                if (Link != null) Link.Blob = Job.ToBlob();
                seat = OpenSeatFor(p, null);
            }
            if (!seat.HasValue)
            {
                // it is this part's turn, but not for a bare hand (the core fresh from the press is lifted with pliers)
                var toolOnly = FindOpen(a => a.verb == AssemblyVerbKind.Seat && a.mode != "inspect" && a.part == p.id && !string.IsNullOrEmpty(a.tool) && a.tool != "*");
                if (toolOnly.HasValue) { Fx.Glint(bench.Tool(toolOnly.Value.action.tool)); Refuse(p, null, null, "needs_tool", bench.Tool(toolOnly.Value.action.tool)); return; }
            }
            if (Installed(p) && !seat.HasValue && FindWaiting(a => a.part == p.id) == null)
            {
                // not this part's turn: when the job wants the thing it belongs to handled, the press takes that (the pistol
                // is picked up by wherever it is grasped); otherwise the part refuses below and shows what holds it
                var whole = p;
                for (int guard = 0; guard < 8 && Carrier(whole); guard++) whole = Carrier(whole);
                if (whole && whole != p && !whole.IsFixture && !Installed(whole) && !bench.ClampOn(whole))
                {
                    if (HasUnclampedActiveSeat(whole) && Job.ReopenSeat(whole.id, whole.place) && Link != null) Link.Blob = Job.ToBlob();
                    var wholeSeat = OpenSeatFor(whole, null);
                    if (wholeSeat.HasValue || FindOpen(a => a.part == whole.id && (a.verb == AssemblyVerbKind.Flick || a.mode == "aim" || a.mode == "inspect")) != null) { StartCarry(whole, wholeSeat); pressPicked = true; return; }
                }
            }
            if (p.place == "seat")
            {
                if (bench.HeldInPlace(p, out var blocker, out var latch)) { Refuse(p, blocker, latch); return; }
                if (!seat.HasValue)
                {
                    var needsTool = FindOpen(a => a.part == p.id && !string.IsNullOrEmpty(a.tool));
                    if (needsTool.HasValue) { Fx.Glint(bench.Tool(needsTool.Value.action.tool)); Refuse(p, null, null, "needs_tool", bench.Tool(needsTool.Value.action.tool)); return; }
                    if (p.parentId != "" && bench.Part(p.parentId)) { Refuse(p, null, null, "not_yet"); return; }   // not its turn: it stays where it is
                }
            }
            else if (Installed(p) && !seat.HasValue && FindOpen(a => a.part == p.id) == null) { Refuse(p, null, null, "not_yet"); return; }   // fitted to something and not its turn
            StartCarry(p, seat); pressPicked = true;
        }

        /// A part that will not move: it shudders, and what holds it glints.
        /// A press the bench turned down, for the tutor's captions (21 Nov): kind is blocked (other = what holds it), not_yet,
        /// needs_tool (other = the tool to take), wrong_tool (other = the tool in the hand) or wrong_place.
        public event Action<string, AssemblyPart, AssemblyPart> Refused;
        /// The tutor's plain instruction for an action that has no `line` of its own (null or empty: no line).
        public Func<AssemblyActionRef, string> LineFor;
        void Refuse(AssemblyPart p, AssemblyPart blocker, AssemblyParam latch = null, string kind = null, AssemblyPart other = null)
        {
            var latchOwner = latch ? (latch.target ? latch.target.GetComponentInParent<AssemblyPart>() : bench.Part(latch.id)) : null;
            try { Refused?.Invoke(blocker || latch ? "blocked" : kind ?? "not_yet", p, blocker ? blocker : latchOwner ? latchOwner : other); } catch (Exception e) { Debug.LogException(e); }
            Fx.Shudder(p, S.shudderMm * .001f, S.shudderSeconds);
            if (blocker) Fx.Glint(blocker);
            if (latch) { Audio.Play("asm.latch.stuck", p.GrabPoint); var owner = latch.target ? latch.target.GetComponentInParent<AssemblyPart>() : bench.Part(latch.id); if (owner) Fx.Glint(owner); }
            else Audio.Play("asm.seat.blocked", p.GrabPoint, .7f);
            Refusals++;
        }
        public int Refusals { get; private set; }

        void UseTool(in AssemblyInputFrame f, Vector3 eye)
        {
            var hit = Focus; var tool = HeldTool; if (!hit.Valid) { GrabVise(f); return; }
            if (hit.marker && IsPocket(hit.marker, tool)) { PutToolBack(); return; }
            if (hit.part && FitBit(hit.part)) return;
            // the tool itself is stood on the work (the punch on the pin)
            var stand = FindOpen(a => a.verb == AssemblyVerbKind.Seat && a.part == tool.id && Matches(a, hit));
            if (stand.HasValue) { HeldTool = null; StartCarry(tool, stand); pressPicked = false; carry.SeatNow(); return; }
            var act = FindOpen(a => ToolFits(a.tool, tool) && a.verb != AssemblyVerbKind.Flick && a.mode != "wait" && a.mode != "aim" && WrongFor(a, hit.part) == null && Matches(a, hit));
            if (!act.HasValue)
            {
                // the vise's handle, a latch: bare-hand turns put the tool down by themselves, they do not spin the vise
                var bare = FindOpen(x => string.IsNullOrEmpty(x.tool) && x.verb == AssemblyVerbKind.Turn && x.mode != "reveal" && Matches(x, hit));
                if (bare.HasValue) { PutToolBack(); Engage(bare.Value, hit, null, f, eye); return; }
                // forcing something that is not ready (the seized screw before oil and taps)
                var waiting = FindWaiting(a => ToolFits(a.tool, tool) && Matches(a, hit) && Array.Exists(a.faults, x => x.when == "blocked")) ?? FindWaiting(a => ToolFits(a.tool, tool) && Matches(a, hit));
                if (waiting.HasValue)
                {
                    var fd = Array.Find(waiting.Value.action.faults, x => x.when == "blocked");
                    if (hit.part) Fx.Shudder(hit.part, S.shudderMm * .0006f, S.shudderSeconds);
                    if (fd != null) RaiseFault(waiting.Value, fd.kind); else Audio.Play("asm.seat.blocked", hit.Position, .7f);
                    return;
                }
                var other = FindOpen(a => Matches(a, hit) && !string.IsNullOrEmpty(a.tool));
                if (other.HasValue) { Fx.Glint(bench.Tool(other.Value.action.tool)); Audio.Play("asm.seat.blocked", hit.Position, .5f); try { Refused?.Invoke("wrong_tool", hit.part, HeldTool); } catch (Exception e) { Debug.LogException(e); } }
                else if (hit.part && hit.part.IsTool) TakeTool(hit.part);
                else GrabVise(f);
                return;
            }
            var a = act.Value.action;
            if (!string.IsNullOrEmpty(a.toolMode) && tool.Mode != a.toolMode)
            {
                var fd = Array.Find(a.faults, x => x.when == "mode");
                var work = AssemblyToolPose.Work(bench, a, bench.Part(a.part), bench.Marker(a.target), tool);
                AssemblyToolPose.Place(bench, tool, work.at, work.into);
                if (hit.part) Fx.Shudder(hit.part, S.shudderMm * .0005f, S.shudderSeconds);
                RaiseFault(act.Value, fd != null ? fd.kind : "camout");
                return;
            }
            if (a.verb == AssemblyVerbKind.Seat)
            {
                var p = bench.Part(a.part); if (!p) return;
                if (hit.part != p) return;
                if (bench.HeldInPlace(p, out var blocker, out var latch)) { Refuse(p, blocker, latch); return; }
                StartCarry(p, act); pressPicked = true; return;
            }
            Engage(act.Value, hit, tool, f, eye);
        }

        void HandleOther(in AssemblyInputFrame f)
        {
            if (f.putBack)
            {
                if (carry != null) { carry.Return(); StopCarry(); bench.Support.Uncover(); }
                else if (HeldTool) PutToolBack();
            }
            if (f.flip && carry == null && HeldTool) SwapBit();
        }

        // ------------------------------------------------------------------ engaged verbs
        void Engage(AssemblyActionRef r, AssemblyHit hit, AssemblyPart tool, in AssemblyInputFrame f, Vector3 eye)
        {
            var a = r.action;
            var marker = hit.marker && (a.target == hit.marker.id || Array.IndexOf(a.targets, hit.marker.id) >= 0) ? hit.marker : bench.Marker(a.target);
            if (a.verb == AssemblyVerbKind.Point && a.targets.Length > 0 && marksHit.TryGetValue(r.Id, out var hitSet) && marker && hitSet.Contains(marker.id)) return;
            verb = AssemblyVerb.Create(a.verb); verbRef = r;
            verb.c = Context(r, bench.Part(a.part), tool, marker);
            verb.c.vise = vise;
            Feed(verb.c, f, eye); verb.Begin(); verbWork = verb.ActPoint; idle = Mathf.Min(idle, S.hintGlint * .5f);
            TickVerb(0, f, eye);
        }

        void TickVerb(float dt, in AssemblyInputFrame f, Vector3 eye)
        {
            Feed(verb.c, f, eye);
            var st = verb.Tick(dt, f); VerbStatus = st;
            var r = verbRef; var a = r.action;
            if (st.carry > 0) partial[r.Id] = st.carry;
            if (st.fault != null) RaiseFault(r, st.fault);
            if (verb == null) return;
            if (st.done)
            {
                var done = verb; EndVerb();
                if (a.verb == AssemblyVerbKind.Point && a.targets.Length > 1 && done.c.marker)
                {
                    // one mark of several: the action is done when each has been hit
                    if (!marksHit.TryGetValue(r.Id, out var set)) { marksHit[r.Id] = set = new HashSet<string>(); marks[r.Id] = new List<float>(); }
                    if (set.Add(done.c.marker.id)) marks[r.Id].Add(st.precision);
                    foreach (var e in a.effects) if (e.StartsWith("@" + done.c.marker.id + ":") || e.StartsWith(done.c.marker.ownerPart + ">")) bench.ApplyEffect(e);
                    idle = 0; hintLevel = 0;
                    if (set.Count < a.targets.Length) return;
                    Complete(r, marks[r.Id].Average()); return;
                }
                bool rides = a.verb == AssemblyVerbKind.Turn && a.turns < 0 && done.c.part && done.c.part.IsFastener;
                Complete(r, st.precision);
                // a screw that has come out rides the bit to wherever it is put
                if (rides && State == Phase.Working && HeldTool) { var seat = OpenSeatFor(done.c.part, HeldTool); if (seat.HasValue) { StartCarry(done.c.part, seat); pressPicked = false; } }
                return;
            }
            if (st.ended) { EndVerb(); return; }
            if (st.waiting && (f.putBack || f.primaryDown && !(Focus.Valid && Matches(a, Focus)))) EndVerb();
        }
        void EndVerb() { if (verb == null) return; verb.End(); verb = null; VerbStatus = default; }

        // ------------------------------------------------------------------ progress, faults, the end
        void Complete(AssemblyActionRef r, float precision)
        {
            int stageBefore = Job.StageIndex;
            if (Job.Blocked(r.step.id, r.action.key) != null) return;
            // work that shows what an earlier step left undone: it fails here instead of finishing (the rotor grinds, the
            // tester's lamp stays dark, the damper keeps swinging), and its recovery puts it right
            foreach (var fd in r.action.faults)
            {
                // Brann's own work on a first build never shows up a fault of the player's
                if (helping || fd.when == null || !fd.when.StartsWith("poor:")) continue;
                bool mended = !string.IsNullOrEmpty(fd.recovery) ? Job.IsDone(fd.recovery) : Job.FaultsOn(r.step.id, fd.kind) > 0;
                if (mended || Job.StepPrecision(fd.when.Substring(5)) >= S.poorPrecision) continue;
                partial.Remove(r.Id); marks.Remove(r.Id); marksHit.Remove(r.Id);
                RaiseFault(r, fd.kind); return;
            }
            var prog = Job.CompleteAction(r.step.id, r.action.key, precision);
            bool brann = helping;
            if (!prog.ok) return;
            bench.ApplyAction(r.action); bench.Support.Uncover();
            partial.Remove(r.Id); marks.Remove(r.Id); marksHit.Remove(r.Id); idle = 0; hintLevel = 0; pinnedShot = null; Hud?.HideLegend();
            if (r.action.verb != AssemblyVerbKind.Seat && !string.IsNullOrEmpty(r.action.done)) Audio.Play(r.action.done, bench.Part(r.action.part) ? bench.Part(r.action.part).GrabPoint : bench.SurfacePoint);
            Link.Blob = Job.ToBlob();
            // (the tutor counts only what the player's hands did: Brann's work teaches nothing)
            if (!brann) ActionDone?.Invoke(r.step.id, r.action.key);
            if (prog.stepDone)
            {
                foreach (var e in r.step.effects) bench.ApplyEffect(e);
                if (!brann && !Voice.Say($"step.done:{r.step.id}:{Job.Quality}")) Voice.Say("step.done:" + r.step.id);
            }
            if (prog.stageDone)
            {
                Audio.Play("asm.ui.stage", bench.SurfacePoint);
                if (!prog.jobDone)
                {
                    ReportStage();
                    if (!PartsReady(out string waitingFor)) { PauseForParts(waitingFor); return; }
                    Voice.Say("stage.start:" + Job.StageIndex);
                }
            }
            foreach (var id in prog.unlocked) if (!WillHelp(id)) Voice.Say("step.start:" + id);
            if (prog.jobDone) { Finish(); return; }
            RefreshWatchers();
            if (!brann) BrannTakes();
        }

        // ------------------------------------------------------------------ the first build (opening pacing phase 2, 23 Nov 2026)
        /// QA and tests: force the first-build help on (true) or off (false) for the next sittings; null = the crafting
        /// system decides (the recipe has never been finished at the bench). Detached jobs play every step unless forced.
        public static bool? FirstBuildOverride;
        /// This sitting is the player's first build of the job: Brann does the steps in AssemblyRecipeData.firstBuild for them,
        /// shown on the bench with a caption, and they count nothing in the quality. Every later build plays all of them.
        public bool FirstBuild { get; private set; }
        /// The step ids Brann has done in this sitting, in order (QA, tests).
        public readonly List<string> HelpedThisSitting = new List<string>();
        public string LastHelpCaption { get; private set; }
        bool helping;
        bool WillHelp(string stepId) => FirstBuild && Recipe.firstBuild.Any(h => h.step == stepId);
        bool DecideFirstBuild()
        {
            if (Recipe.firstBuild == null || Recipe.firstBuild.Length == 0) return false;
            if (FirstBuildOverride.HasValue) return FirstBuildOverride.Value;
            var model = Link != null && !Link.Detached && Link.Craft ? Link.Craft.Model : null;
            return model != null && !model.FinishedAtBench(Recipe.craftRecipeId);
        }
        /// Brann's steps that have come up (their requirements met, their stage reached) are done now, one after the other,
        /// through the same completion as the player's hands (parts move, effects apply, the save is kept), with Brann's
        /// first-build voice/caption and without tutor credit or quality. Stops when the job finishes or pauses for parts.
        void BrannTakes()
        {
            if (!FirstBuild || helping || State != Phase.Working || Job == null) return;
            helping = true; bool any = false;
            var burst = new List<(string id, string caption)>();
            try
            {
                for (int guard = 0; guard < 64 && State == Phase.Working; guard++)
                {
                    AssemblyHelpDef next = null;
                    foreach (var h in Recipe.firstBuild)
                    {
                        var st = Job.State(h.step);
                        if (st == AssemblyStepState.Available || st == AssemblyStepState.Active) { next = h; break; }
                    }
                    if (next == null) break;
                    var step = Job.Step(next.step);
                    if (HeldPart && step.actions.Any(a => a.part == HeldPart.id)) DropEverything();
                    Job.MarkHelped(step.id); HelpedThisSitting.Add(step.id); LastHelpCaption = next.caption; any = true;
                    burst.Add((step.id, next.caption));
                    for (int k = 0; k <= step.actions.Length && State == Phase.Working && !Job.IsDone(step.id); k++)
                    {
                        var a = step.actions.FirstOrDefault(x => !Job.ActionDone(step.id, x.key) && Job.Blocked(step.id, x.key) == null);
                        if (a == null) break;
                        Complete(new AssemblyActionRef { step = step, action = a }, 1);
                    }
                    if (State == Phase.Working && !Job.IsDone(step.id)) { Debug.LogWarning($"Steady Hands bench: Brann could not finish {step.id} ({Job.Blocked(step.id, step.actions[0].key)}); it is left to the player."); break; }
                }
                if (burst.Count >= 3)
                {
                    string burstTrigger = "caption.burst:" + burst[burst.Count - 1].id;
                    var summary = bench && bench.audioTable ? bench.audioTable.FindLine(burstTrigger) : null;
                    if (summary != null)
                    {
                        foreach (var (id, cap) in burst) Voice?.SayCaption(id, cap, recordOnly: true);
                        Voice?.Say(burstTrigger);
                        if (!BarkDirector.CaptionsEnabled && !string.IsNullOrEmpty(summary.text)) Note("Brann: " + summary.text);
                        burst.Clear();
                    }
                }
                foreach (var (id, cap) in burst)
                {
                    Voice?.SayCaption(id, cap);
                    if (!BarkDirector.CaptionsEnabled && !string.IsNullOrEmpty(cap)) Note("Brann: " + cap);
                }
            }
            finally { helping = false; }
            if (any && State == Phase.Working) { Link.Blob = Job.ToBlob(); RefreshWatchers(); }
        }

        static readonly Dictionary<string, string> FaultSounds = new Dictionary<string, string>
        {
            { "camout", "asm.screw.camout" }, { "slip", "asm.screw.camout" }, { "stripped", "asm.screw.strip" }, { "rounded", "asm.screw.strip" }, { "overtight", "asm.vise.creak" },
            { "miss", "asm.tap.miss" }, { "flew_off", "asm.part.spring_jump" }, { "rolled_off", "asm.part.floor" }, { "tear", "asm.peel.tear" }, { "frayed", "asm.part.connector" },
            { "cold_joint", "asm.solder.cold" }, { "short_lead", "asm.cut.snip" }, { "over_bend", "asm.bend.crack" },
            { "grind", "asm.spin.grind" }, { "pinched", "asm.damper.tick" }, { "snapped", "asm.pry.break" }, { "wire_snapped", "asm.wind.snap" }, { "scorched", "asm.solder.scorch" },
            { "nicked", "asm.strip.squeeze" }, { "past_line", "asm.file.stroke" }, { "over_pour", "asm.press.pour" }, { "void", "asm.press.hiss" }, { "loose_pocket", "asm.file.round" },
            { "cracked_lug", "asm.pry.break" }, { "soft_seam", "asm.cure.switch" }, { "bind", "asm.drill.bind" }, { "short_leg", "asm.cut.snip" }, { "spill", "asm.oil.wipe" },
            { "off_centre", "asm.punch.dimple" }, { "upside_down", "asm.seat.blocked" }, { "proud", "asm.tap.miss" }, { "bent_pin", "asm.tap.miss" },
        };
        void RaiseFault(AssemblyActionRef r, string kind)
        {
            var result = Job.Fault(r.step.id, r.action.key, kind);
            if (!result.ok) return;
            idle = 0; hintLevel = 0;
            var p = bench.Part(r.action.part);
            Audio.Play(FaultSounds.TryGetValue(kind, out var sound) ? sound : "asm.seat.blocked", p ? p.GrabPoint : bench.SurfacePoint);
            if (result.recoveryStarted != null && result.def != null)
            {
                // Release a held workpiece before a recovery effect puts it on the bench.
                if (p && carry != null && HeldPart == p && result.def.effects.Any(e => AssemblyBench.EffectBody(e)?.StartsWith(p.id + ">", StringComparison.Ordinal) == true))
                {
                    carry.Return();
                    StopCarry();
                }
                foreach (var e in result.def.effects) bench.ApplyEffect(e);
            }
            bool said = result.count == 1 && Voice.Say("step.fault_first:" + r.step.id);
            if (!said && result.first) said = Voice.Say("fault.first:" + kind);
            if (!said) Voice.Say("step.fault:" + r.step.id);
            Link.Blob = Job.ToBlob();
            Faulted?.Invoke(r.step.id, kind);
        }

        void Finish()
        {
            State = Phase.Completing;
            DropEverything();
            HandOver();
            if (session) session.Close(); else Shut(false);
        }
        /// The job is complete: the crafting system consumes the inputs, grants and fits the grip at its quality.
        void HandOver()
        {
            var result = new AssemblyResult { recipeId = Recipe.craftRecipeId, quality = Job.Quality, score = Job.Score, faults = Job.Faults, seconds = Job.Seconds, byproducts = Recipe.byproducts.Select(b => new ItemStack(b.itemId, b.quantity)).ToArray() };
            LastResult = result;
            Audio.Play("asm.ui.job", bench.SurfacePoint);
            bool ok = Link.Complete(result, out string reason);
            if (!ok) Note(Detached ? $"Bench job finished ({result.quality}, score {result.score:0.00}). Detached QA job: nothing was granted." : "The bench job is finished, but the grip could not be handed over: " + reason);
            Link.Blob = null;
        }
        public AssemblyResult LastResult { get; private set; }

        // ------------------------------------------------------------------ hints (DESIGN.md section 8)
        AssemblyActionRef? NextAction()
        {
            // what is in the hand says what comes next (the sheet that was picked up, not the one the table lists first)
            if (HeldPart) { var mine = FindOpen(a => a.part == HeldPart.id && (a.verb == AssemblyVerbKind.Seat || a.verb == AssemblyVerbKind.Flick || a.mode == "aim") && ToolFits(a.tool, HeldTool)); if (mine.HasValue) return mine; }
            AssemblyActionRef? first = null;
            foreach (var r in Open())
            {
                if (Job.State(r.step.id) == AssemblyStepState.Active && !r.step.optional) return r;
                if (!first.HasValue && !r.step.optional) first = r;
            }
            return first ?? Open().Cast<AssemblyActionRef?>().FirstOrDefault();
        }
        /// What a hint points at: the next thing the job needs. Steps that may be skipped (a shake, a look over) are never
        /// hinted, so with the pistol in the hand the glint is where it has to go, not what else could be done with it.
        public AssemblyActionRef? HintAction()
        {
            if (Job == null) return null;
            if (HeldPart)
            {
                var mine = FindOpenRef(r => !r.step.optional && r.action.part == HeldPart.id && (r.action.verb == AssemblyVerbKind.Seat || r.action.verb == AssemblyVerbKind.Flick || r.action.mode == "aim") && ToolFits(r.action.tool, HeldTool));
                if (mine.HasValue) return mine;
            }
            AssemblyActionRef? first = null;
            foreach (var r in Open())
            {
                if (r.step.optional) continue;
                if (Job.State(r.step.id) == AssemblyStepState.Active) return r;
                if (!first.HasValue) first = r;
            }
            return first;
        }
        AssemblyActionRef? FindOpenRef(Func<AssemblyActionRef, bool> test) { foreach (var r in Open()) if (test(r)) return r; return null; }
        void Hints(float dt, in AssemblyInputFrame f)
        {
            if (verb != null && !VerbStatus.waiting) { idle = 0; return; }
            if (f.hint) { Hint(3); Hud?.ShowLegend(6); return; }
            if (hintLevel < 1 && idle >= S.hintGlint) Hint(1);
            else if (hintLevel < 2 && idle >= S.hintVoice) Hint(2);
            else if (hintLevel < 3 && idle >= S.hintGhost) { Hint(3); idle = 0; hintLevel = 0; }
        }
        /// 1: the next useful thing glints. 2: Brann says a short line. 3: a ghost of the part at its socket, or the path.
        public void Hint(int level)
        {
            var next = HintAction(); if (!next.HasValue) return;
            var a = next.Value.action; var part = bench.Part(a.part); var tool = string.IsNullOrEmpty(a.tool) ? null : bench.Tool(a.tool);
            hintLevel = Mathf.Max(hintLevel, level);
            if (level == 1)
            {
                Fx.Glint(tool && tool != HeldTool ? tool : part && part != HeldPart && part != HeldTool ? part : bench.Part(bench.Marker(a.target) ? bench.Marker(a.target).ownerPart : a.part));
                Audio.Play("asm.ui.glint", part ? part.GrabPoint : bench.SurfacePoint, .6f);
            }
            else if (level == 2) { Voice.Say("hint.idle25:" + "abc"[hintVoice++ % 3]); }
            else
            {
                if (a.verb == AssemblyVerbKind.Seat && part && bench.TargetPose(part, a.target, out _, out var seated, out _, out _)) Fx.Ghost(part, seated, S.ghostSeconds);
                else
                {
                    var marker = bench.Marker(a.targets.Length > 0 ? a.targets[0] : a.target); var points = new List<Vector3>();
                    if (marker && marker.kind == AssemblyMarkerKind.Path) { foreach (var t in marker.points) if (t) points.Add(t.position); }
                    else
                    {
                        var from = tool ? tool.GrabPoint : part ? part.GrabPoint + bench.Up * .08f : bench.SurfacePoint; var to = marker ? marker.transform.position : part ? part.GrabPoint : from;
                        for (int i = 0; i <= 8; i++) points.Add(Vector3.Lerp(from, to, i / 8f) + bench.Up * (Mathf.Sin(i / 8f * Mathf.PI) * .04f));
                    }
                    Fx.Path(points, S.ghostSeconds, a.part + ">" + a.target);
                    if (tool && tool != HeldTool) Fx.Glint(tool);
                }
            }
        }

        // ------------------------------------------------------------------ camera and cards
        /// The shot the work in hand wants (the camera goes there; the bot looks from there).
        public string WantedShotName => Job != null ? WantedShot() : "work";
        string WantedShot()
        {
            // work in progress keeps the shot it began in
            if (verb != null || swivelling) return !string.IsNullOrEmpty(shotNow) ? shotNow : "work";
            if (aiming && !string.IsNullOrEmpty(aimRef.action.shot)) return aimRef.action.shot;
            var next = NextAction();
            if (!next.HasValue) { var stage = Job != null ? Job.Stage : null; return stage != null && !string.IsNullOrEmpty(stage.shot) ? stage.shot : "work"; }
            return ShotFor(next.Value, HeldTool, HeldPart);
        }
        /// The shot an action is worked from with a given hand: its own, its step's or its stage's, unless that does not show
        /// what the hand needs next (the tool still to be taken, the part still to be picked up, where the work is done); then
        /// the work surface, then the whole bench. The camera and the sight check (AssemblySightCheck) ask the same question.
        public string ShotFor(AssemblyActionRef r, AssemblyPart heldTool, AssemblyPart heldPart)
        {
            var stage = Job != null ? Job.Stage : null; string fallback = stage != null && !string.IsNullOrEmpty(stage.shot) ? stage.shot : "work";
            var a = r.action; string preferred = !string.IsNullOrEmpty(a.shot) ? a.shot : !string.IsNullOrEmpty(r.step.shot) ? r.step.shot : fallback;
            see.Clear();
            if (!string.IsNullOrEmpty(a.tool) && a.tool != "*" && !ToolFits(a.tool, heldTool))
            {
                var tool = bench.Tool(a.tool);
                // (21 Nov) a tool to be taken from the open toolkit: the hand goes to it in the shot over the roll, whatever the work
                // shot shows (a tool tucked in its pocket can sit behind the canvas from the side); back to the work once it is in hand
                if (tool && tool.gameObject.activeInHierarchy && tool.parentId == bench.roles.toolStore && (tool.OnParent || (tool.place ?? "").StartsWith("place.rest.")) && ShotCamera("roll") && Sees(ShotCamera("roll"), tool.GrabPoint)) return "roll";
                if (tool && tool.gameObject.activeInHierarchy) see.Add(tool.GrabPoint);
            }
            var p = bench.Part(a.part);
            // the same for a tool that is itself set somewhere (the punch stood on the pin): taken from the roll in the roll shot
            if (p && p.IsTool && p != heldTool && p != heldPart && p.parentId == bench.roles.toolStore && (p.OnParent || (p.place ?? "").StartsWith("place.rest.")) && ShotCamera("roll") && Sees(ShotCamera("roll"), p.GrabPoint)) return "roll";
            if (p && !p.Gone && p != heldPart && p != heldTool && p.gameObject.activeInHierarchy && (a.verb == AssemblyVerbKind.Seat || a.verb == AssemblyVerbKind.Flick || a.mode == "aim")) see.Add(p.GrabPoint);
            see.Add(ActPointFor(r, heldTool, heldPart));
            foreach (var name in new[] { preferred, "work", "wide" }) { var cam = ShotCamera(name); if (cam && see.TrueForAll(point => Sees(cam, point))) return name; }
            return ShotCamera("wide") ? "wide" : preferred;
        }
        readonly List<Vector3> see = new List<Vector3>();
        public Camera ShotCamera(string name) { var t = bench.cameraRoot ? bench.cameraRoot.Find("cam_bench_" + name) : null; return t ? t.GetComponent<Camera>() : null; }
        /// Is a point inside a shot's picture, with a little to spare, and clear of the bench's own interface (16:9 unless
        /// the live lens says otherwise)?
        bool Sees(Camera cam, Vector3 world)
        {
            var l = cam.transform.InverseTransformPoint(world); if (l.z < .05f) return false;
            float tv = Mathf.Tan(cam.fieldOfView * .5f * Mathf.Deg2Rad), aspect = Rig != null && Rig.Lens ? Rig.Lens.aspect : 16f / 9f;
            if (Mathf.Abs(l.x) > l.z * tv * aspect * .93f || Mathf.Abs(l.y) > l.z * tv * .9f) return false;
            return AssemblyHud.CoveredBy(new Vector2((l.x / (l.z * tv * aspect) * .5f + .5f) * AssemblyHud.Reference.x, (.5f - l.y / (l.z * tv) * .5f) * AssemblyHud.Reference.y)) == null;
        }
        /// What the camera keeps in the picture: where the work is, never where the hand is. (22 Nov: it followed the held
        /// part, which follows the pointer, which follows the camera, and ran off the bench.)
        bool FocusOfWork(out Vector3 point)
        {
            point = bench.SurfacePoint;
            if (verb != null) { point = verbWork; return true; }   // held still while working: the lamp swung by a circle took the eye, and the circle, with it
            var next = NextAction(); if (!next.HasValue) return false;
            var a = next.Value.action; var p = bench.Part(a.part);
            if (!string.IsNullOrEmpty(a.tool) && a.tool != "*" && !ToolFits(a.tool, HeldTool))
            {
                var tool = bench.Tool(a.tool);
                if (tool && tool.gameObject.activeInHierarchy) { point = tool.GrabPoint; return true; }
            }
            if (p && p == HeldPart)
            {
                bool toAPlace = a.verb == AssemblyVerbKind.Seat && a.mode != "inspect", atCard = a.verb == AssemblyVerbKind.Point && a.mode == "aim";
                if (atCard && !aiming || !toAPlace && !atCard) return false;
                if (toAPlace && !bench.TargetPose(p, a.target, out _, out _, out _, out _)) return false;
            }
            if (p && p == HeldTool && a.verb != AssemblyVerbKind.Seat) return false;
            point = ActPointFor(next.Value, HeldTool, HeldPart); return true;
        }

        /// A pulse through the card: one of the decals on the card's centre mark moves to the hole, and the job remembers where
        /// (in the mark's own plane, so the holes stay with the card wherever it goes).
        void AddHole(AssemblyActionRef r, Vector3 world)
        {
            var card = bench.Marker(r.action.target); if (!card) return;
            var local = card.transform.InverseTransformPoint(world);
            string key = "card:" + r.step.id; Job.Notes.TryGetValue(key, out var text);
            Job.Notes[key] = (string.IsNullOrEmpty(text) ? "" : text + ";") + FormattableString.Invariant($"{local.x:0.####},{local.y:0.####}");
            RestoreCards();
        }
        /// Shows the holes of every card the job has shot at (cards are the parts lying on the notes' target places).
        void RestoreCards()
        {
            foreach (var step in Recipe.Steps) foreach (var a in step.actions)
            {
                if (a.mode != "aim") continue;
                var target = bench.Marker(a.target); if (!target) continue;
                Job.Notes.TryGetValue("card:" + step.id, out var text); var holes = string.IsNullOrEmpty(text) ? new string[0] : text.Split(';');
                // the decals are on the card's centre mark; a bench built before 20 Nov 18:00 has them on the card named by the action's effect
                var holder = target.transform;
                if (!holder.Find("decal_0")) foreach (var e in a.effects) { int at = e.IndexOf('>'); var cp = at > 0 ? bench.Part(e.Substring(0, at)) : null; if (cp && cp.transform.Find("decal_0")) { holder = cp.transform; break; } }
                for (int i = 0; ; i++)
                {
                    var decal = holder.Find("decal_" + i); if (!decal) break;
                    bool on = i < holes.Length; decal.gameObject.SetActive(on); if (!on) continue;
                    var xy = holes[i].Split(',');
                    if (xy.Length == 2 && float.TryParse(xy[0], System.Globalization.NumberStyles.Float, System.Globalization.CultureInfo.InvariantCulture, out float x) && float.TryParse(xy[1], System.Globalization.NumberStyles.Float, System.Globalization.CultureInfo.InvariantCulture, out float y))
                        decal.localPosition = new Vector3(x, y, decal.localPosition.z);
                }
            }
        }

        // ------------------------------------------------------------------ QA and tests
        /// Completes an open action as if it had been done by hand (QA): effects, sounds, lines and the save all follow.
        public bool DevComplete(string stepId, string key, float precision)
        {
            if (State != Phase.Working || Job == null) return false;
            var step = Job.Step(stepId); if (step == null) return false;
            bool any = false;
            foreach (var a in step.actions)
            {
                if (!string.IsNullOrEmpty(key) && a.key != key) continue;
                if (State != Phase.Working || Job.Blocked(stepId, a.key) != null) continue;
                DropEverything(); Complete(new AssemblyActionRef { step = step, action = a }, precision); any = true;
            }
            return any;
        }
        public bool DevFault(string stepId, string kind)
        {
            if (State != Phase.Working || Job == null) return false;
            var step = Job.Step(stepId); if (step == null || step.actions.Length == 0) return false;
            var action = step.actions.FirstOrDefault(a => a.faults.Any(x => x.kind == kind)) ?? step.actions[0];
            RaiseFault(new AssemblyActionRef { step = step, action = action }, kind); return true;
        }
        /// The slice: every step of the named stages done at one precision, as if the grip had been made.
        public int DevGrant(IEnumerable<string> stageIds, float precision)
        {
            if (State != Phase.Working || Job == null) return 0;
            DropEverything();
            int before = Job.StageIndex;
            var granted = Job.Grant(stageIds, precision);
            bench.Rebuild(Job); RestoreCards(); Link.Blob = Job.ToBlob();
            if (!Job.Complete && Job.StageIndex != before)
            {
                ReportStage();
                if (!PartsReady(out string waitingFor)) { PauseForParts(waitingFor); return granted.Count; }
            }
            if (Job.Complete)
            {
                if (!PartsReady(out string missing, true)) { PauseForParts(missing); return granted.Count; }
                Finish(); return granted.Count;
            }
            if (Job.StageIndex != before) Voice.Say("stage.start:" + Job.StageIndex);
            BrannTakes();
            RefreshWatchers();
            return granted.Count;
        }
        /// Finishes the whole job at a score (every remaining step done at that precision).
        public bool DevFinish(float score)
        {
            if (State != Phase.Working || Job == null) return false;
            DropEverything();
            // every stage's inputs must be on the bench before the part can be handed over
            if (!PartsReady(out string waitingFor, true)) { PauseForParts(waitingFor); return false; }
            foreach (var step in Recipe.Steps) if (!step.recovery && !Job.IsDone(step.id)) Job.CompleteStep(step.id, score, true);
            bench.Rebuild(Job);
            if (Job.Complete) Finish();
            return State != Phase.Working;
        }
        /// QA: holds a shot by name until an action is finished or it is released with "auto" (a look at every shot per run).
        public bool DevShot(string shot)
        {
            if (Rig == null || !Rig.Active) return false;
            if (string.IsNullOrEmpty(shot) || shot == "auto") { pinnedShot = null; return true; }
            bool ok = Rig.SetShot(shot, true); if (ok) { shotNow = shot; pinnedShot = shot; } return ok;
        }
        string pinnedShot;
        public string PinnedShot => pinnedShot;
        public IEnumerable<string> ShotNames { get { if (bench.cameraRoot) foreach (Transform t in bench.cameraRoot) if (t.name.StartsWith("cam_bench_")) yield return t.name.Substring(10); } }
        public string ShotNow => shotNow;
        public bool Aiming => aiming;
        public bool CarryLeaving => carry != null && carry.Leaving;
        public float CarryDistanceMm => carry != null ? carry.DistanceMm : -1;
        public float CarryYawError => carry != null ? carry.YawError : 0;
        public AssemblyActionRef? CarryAction => carryHasRef ? carryRef : (AssemblyActionRef?)null;
        public AssemblyActionRef? VerbAction => verb != null ? verbRef : (AssemblyActionRef?)null;
        public AssemblyActionRef? Next => State == Phase.Working ? NextAction() : null;
        public float Partial(string actionId) => partial.TryGetValue(actionId, out float v) ? v : 0;
        public Vector3 ActPoint(AssemblyActionRef r) => ActPointFor(r, HeldTool, HeldPart);
        /// Where the hand works for an action, given what it holds.
        public Vector3 ActPointFor(AssemblyActionRef r, AssemblyPart heldTool, AssemblyPart heldPart)
        {
            var a = r.action; var p = bench.Part(a.part);
            // a carried part: where the hand must be for it to go in (its grab point at the way in); a tool to stand: the place
            if (a.verb == AssemblyVerbKind.Seat && a.mode != "inspect" && p && heldPart == p && bench.TargetPose(p, a.target, out _, out _, out var approach, out _)) return approach.position + p.GrabOffsetAt(approach.rotation);
            if (a.verb == AssemblyVerbKind.Seat && p && a.part == (heldTool ? heldTool.id : "") && bench.TargetPose(p, a.target, out _, out var stood, out _, out var standsOn)) return standsOn ? standsOn.transform.position : stood.position;
            if (a.verb == AssemblyVerbKind.Seat || a.verb == AssemblyVerbKind.Flick || a.verb == AssemblyVerbKind.Turn) return p ? p.GrabPoint : bench.SurfacePoint;
            if (a.verb == AssemblyVerbKind.Point && a.mode == "aim" && heldPart != p) return p ? p.GrabPoint : bench.SurfacePoint;
            string id = a.target;
            if (a.targets.Length > 0) { marksHit.TryGetValue(r.Id, out var set); id = a.targets.FirstOrDefault(t => set == null || !set.Contains(t)) ?? a.targets[0]; }
            var m = bench.Marker(id); if (m) return m.kind == AssemblyMarkerKind.Path && m.points.Length > 0 && m.points[0] ? m.points[0].position : m.transform.position;
            var tp = bench.Part(id); return tp ? tp.GrabPoint : p ? p.GrabPoint : bench.SurfacePoint;
        }
    }
}
