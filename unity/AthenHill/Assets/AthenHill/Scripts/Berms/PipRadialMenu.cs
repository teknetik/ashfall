using System;
using UnityEngine;
using UnityEngine.UIElements;

namespace AthenHill
{
    [DefaultExecutionOrder(-40)]
    public sealed class PipRadialMenu : MonoBehaviour
    {
        public PipCompanion companion;
        public bool IsOpen { get; private set; }
        public int Selection { get; private set; } = -1;
        static readonly string[] Names = { "Assist", "Stay", "Guard", "Attack", "Recall", "Any ideas?" };
        static readonly string[] Icons = { "forward", "pin", "shield", "hostile", "back", "search" };
        VisualElement layer, wheel;
        WheelSurface surface;
        readonly Label[] labels = new Label[6];
        readonly VisualElement[] sectors = new VisualElement[6];
        Label order, reason, hints, chatter, status;
        Vector2 offset;
        bool toggle, heldBefore;
        int selectedFrame;
        FeralDroid capturedEnemy;
        Vector3 capturedPoint;
        bool capturedGuardPoint;
        GameInput Input => companion.Session.input;

        void Bind()
        {
            var hud = FindAnyObjectByType<CityHud>();
            var root = hud ? hud.GetComponent<UIDocument>().rootVisualElement : null;
            if (root == null || root.panel == null) return;
            var asset = Resources.Load<VisualTreeAsset>("Interface/PipCompanion");
            if (!asset) return;
            asset.CloneTree(root);
            layer = root.Q("pip-companion-layer"); wheel = layer.Q("pip-wheel");
            surface = new WheelSurface { name = "pip-wheel-surface", pickingMode = PickingMode.Ignore };
            surface.style.position = Position.Absolute; surface.style.left = 0; surface.style.top = 0;
            surface.style.width = Length.Percent(100); surface.style.height = Length.Percent(100);
            wheel.Insert(0, surface);
            order = layer.Q<Label>("pip-current-order"); reason = layer.Q<Label>("pip-command-reason");
            hints = layer.Q<Label>("pip-wheel-hints"); chatter = layer.Q<Label>("pip-chatter");
            status = root.Q<Label>("pip-companion-status");
            // Share OcularHud's measured left stack; the radial overlay stays at the document root.
            var statusHost = root.Q("hud");
            if (status != null && statusHost != null)
            {
                status.style.top = 0;
                statusHost.Add(status);
            }
            for (int i = 0; i < 6; i++)
            {
                var element = new VisualElement { name = "pip-command-" + i, pickingMode = PickingMode.Ignore };
                element.AddToClassList("pip-command");
                element.Add(new AshfallIcon(Icons[i]) { Tone = "cyan", pickingMode = PickingMode.Ignore });
                var label = new Label(Names[i]); label.AddToClassList("pip-command-label"); element.Add(label);
                var key = new Label((i + 1).ToString()); key.AddToClassList("pip-command-key"); element.Add(key);
                labels[i] = label; sectors[i] = element; wheel.Add(element);
                float angle = i * Mathf.PI / 3;
                element.style.left = 240 + Mathf.Sin(angle) * 173 - 68;
                element.style.top = 240 - Mathf.Cos(angle) * 173 - 40;
            }
            layer.style.display = DisplayStyle.None;
        }
        void Update()
        {
            if (!companion || !companion.Session || !companion.Session.input) return;
            if (layer == null && companion.Available) Bind();
            if (status != null)
            {
                status.style.display = companion.Working && !IsOpen ? DisplayStyle.Flex : DisplayStyle.None;
                status.text = "Pip · " + companion.Task + "\nHold MMB / LB · B commands";
            }
            bool held = Input.CompanionHeld("CompanionMenu");
            if (IsOpen && (!companion.CanCommand || !Application.isFocused)) { Cancel(); heldBefore = held; return; }
            if (!IsOpen)
            {
                if (companion.CanCommand && (held && !heldBefore || Input.CompanionPressed("CompanionToggle")))
                { toggle = !held; Open(); }
                heldBefore = held; return;
            }
            if (Input.CompanionPressed("CompanionCancel") || toggle && Input.CompanionPressed("CompanionToggle"))
            { Cancel(); heldBefore = held; return; }
            offset = Vector2.ClampMagnitude(offset + Input.CompanionPointerDelta, 220);
            var stick = Input.CompanionDirection;
            if (stick.sqrMagnitude > .12f) offset = stick * 200;
            int selection = PipCompanionPolicy.Sector(offset, 48);
            if (Input.CompanionPressed("CompanionNext")) { selection = (Mathf.Max(-1, Selection) + 1) % 6; SetOffset(selection); }
            if (Input.CompanionPressed("CompanionPrevious")) { selection = (Selection + 5 + 6) % 6; SetOffset(selection); }
            for (int i = 0; i < 6; i++) if (Input.CompanionPressed("CompanionChoice" + (i + 1)))
            { Selection = i; Commit(); heldBefore = held; return; }
            Selection = selection;
            if (Input.CompanionPressed("CompanionChatter")) companion.SetChatter((companion.Chatter + 1) % 3);
            Refresh();
            if (Input.CompanionPressed("CompanionConfirm") || !toggle && heldBefore && !held)
            { Commit(); }
            heldBefore = held;
        }
        void SetOffset(int sector)
        {
            float angle = sector * Mathf.PI / 3; offset = new Vector2(Mathf.Sin(angle), Mathf.Cos(angle)) * 175;
        }
        void Open()
        {
            if (layer == null) Bind(); if (layer == null) return;
            IsOpen = true; Selection = -1; offset = Vector2.zero; selectedFrame = Time.frameCount;
            Input.SetCompanionMenu(true);
            capturedEnemy = null; capturedPoint = companion.transform.position; capturedGuardPoint = false;
            var cam = companion.Session.follow ? companion.Session.follow.GetComponent<Camera>() : Camera.main;
            if (cam)
            {
                var ray = cam.ViewportPointToRay(new Vector3(.5f, .5f));
                float cameraOffset = Vector3.Distance(cam.transform.position, companion.Session.player.transform.position);
                // Ignore our own bodies, then keep the first physical hit so cover remains authoritative.
                if (TryCommandHit(ray, companion.profile.commandRange + cameraOffset,
                    companion.Session.player.transform, companion.transform, out var hit))
                {
                    capturedEnemy = hit.collider.GetComponentInParent<FeralDroid>();
                    if (hit.normal.y > .6f && TryGuardPoint(companion.transform.position, hit.point,
                        companion.walker.rescue.freight.vehicle.groundMask, companion.profile.commandRange, out var ground))
                    { capturedPoint = ground; capturedGuardPoint = true; }
                }
            }
            layer.style.display = DisplayStyle.Flex; Refresh();
        }
        public static bool TryCommandHit(Ray ray, float distance, Transform player, Transform pip, out RaycastHit hit)
        {
            var hits = Physics.RaycastAll(ray, distance, ~0, QueryTriggerInteraction.Ignore);
            Array.Sort(hits, (a, b) => a.distance.CompareTo(b.distance));
            foreach (var candidate in hits)
            {
                if (player && candidate.transform.IsChildOf(player) || pip && candidate.transform.IsChildOf(pip)) continue;
                hit = candidate; return true;
            }
            hit = default; return false;
        }
        public static bool TryGuardPoint(Vector3 from, Vector3 aimed, int mask, float range, out Vector3 point)
        {
            point = from;
            var delta = aimed - from; delta.y = 0;
            if (delta.magnitude > range) return false;
            // Trace the floor from Pip's actual level. A horizontal tabletop or roof
            // under the reticle is not a place Pip can stand merely because it faces up.
            int steps = Mathf.Max(1, Mathf.CeilToInt(delta.magnitude / .25f));
            var previous = from;
            for (int i = 1; i <= steps; i++)
            {
                var next = Vector3.Lerp(from, aimed, (float)i / steps); next.y = previous.y;
                if (!PipNavigation.Floor(next, mask, out next) || Mathf.Abs(next.y - previous.y) > .29f
                    || PipNavigation.Occupied(next, mask) || !PipNavigation.Segment(previous, next, mask)) return false;
                previous = next;
            }
            if (Mathf.Abs(previous.y - aimed.y) > .2f) return false;
            point = previous; return true;
        }
        void Refresh()
        {
            if (layer == null) return;
            order.text = companion.Task;
            bool attack = companion.CanAttack(capturedEnemy);
            labels[2].text = capturedGuardPoint ? "Guard here" : "Guard nearby";
            for (int i = 0; i < 6; i++)
            {
                sectors[i].EnableInClassList("pip-command--selected", i == Selection);
                sectors[i].EnableInClassList("pip-command--disabled", i == 3 && !attack);
            }
            reason.text = Selection == 3 ? attack ? capturedEnemy.displayName + " · maintenance pulse" : "Aim at a visible hostile machine"
                : Selection == 2 ? (capturedGuardPoint ? "Watch this spot" : "Watch beside Pip") + " · " + companion.profile.guardRadius.ToString("0") + " m watch"
                : Selection == 1 ? "Wait here until recalled"
                : Selection == 5 ? "Ask about visible clues for your current missions"
                : Selection == 4 ? "Return to your side and resume assisting"
                : Selection == 0 ? "Follow, watch for threats and notice useful clues" : "Choose a command · centre cancels";
            hints.text = toggle ? "Mouse / stick · 1–6 choose · Enter command · Esc cancel" : "Mouse / stick · release to command · Esc / B cancel";
            chatter.text = "C / Y · Observations: " + (companion.Chatter == 0 ? "On request" : companion.Chatter == 2 ? "Frequent" : "Occasional");
            surface.Selected = Selection; surface.AttackAvailable = attack; surface.MarkDirtyRepaint();
        }
        void Commit()
        {
            int pick = Selection; bool attack = companion.CanAttack(capturedEnemy);
            Cancel();
            if (pick < 0 || pick == 3 && !attack) return;
            switch (pick)
            {
                case 0: companion.Command(PipOrder.Assist, companion.transform.position); break;
                case 1: companion.Command(PipOrder.Stay, companion.transform.position); break;
                case 2: companion.Command(PipOrder.Guard, capturedPoint); break;
                case 3: companion.Command(PipOrder.Attack, companion.transform.position, capturedEnemy); break;
                case 4: companion.Recall(); break;
                case 5: companion.AskForIdeas(); break;
            }
        }
        public void Cancel()
        {
            if (layer != null) layer.style.display = DisplayStyle.None;
            if (IsOpen && companion && companion.Session && companion.Session.input) Input.SetCompanionMenu(false);
            IsOpen = false; Selection = -1;
        }
        void OnDisable() => Cancel();
        void OnDestroy() { Cancel(); layer?.RemoveFromHierarchy(); status?.RemoveFromHierarchy(); }

        sealed class WheelSurface : VisualElement
        {
            public int Selected = -1;
            public bool AttackAvailable;
            public WheelSurface() { generateVisualContent += Draw; }
            void Draw(MeshGenerationContext context)
            {
                var painter = context.painter2D; painter.lineWidth = 1.3f;
                for (int sector = 0; sector < 6; sector++)
                {
                    bool selected = sector == Selected, disabled = sector == 3 && !AttackAvailable;
                    painter.fillColor = selected ? new Color(.07f, .30f, .34f, .98f) : new Color(.025f, .07f, .085f, .96f);
                    painter.strokeColor = disabled ? new Color(.35f,.43f,.44f,.6f) : selected ? new Color(.55f,.96f,.98f) : new Color(.18f,.48f,.51f,.8f);
                    painter.BeginPath();
                    for (int i = 0; i <= 16; i++)
                    {
                        float angle = (sector * 60 - 28 + i * 56f / 16) * Mathf.Deg2Rad;
                        var p = new Vector2(240 + Mathf.Sin(angle) * 233, 240 - Mathf.Cos(angle) * 233);
                        if (i == 0) painter.MoveTo(p); else painter.LineTo(p);
                    }
                    for (int i = 16; i >= 0; i--)
                    {
                        float angle = (sector * 60 - 28 + i * 56f / 16) * Mathf.Deg2Rad;
                        painter.LineTo(new Vector2(240 + Mathf.Sin(angle) * 108, 240 - Mathf.Cos(angle) * 108));
                    }
                    painter.ClosePath(); painter.Fill(); painter.Stroke();
                }
            }
        }
    }
}
