using System;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.UIElements;

namespace AthenHill
{
    /// Personal apps share one instrument rail, one dock and the existing game modal.
    public sealed class LatticeShell : IDisposable
    {
        static readonly CityState[] Apps = { CityState.Lattice, CityState.Inventory, CityState.Journal, CityState.Map, CityState.Slate };
        static readonly string[] AppLabels = { "Lattice", "Loadout", "Journal", "Map", "Assistant" };
        static readonly string[] Keys = { "F1", "Tab", "J", "M", "L" };
        static readonly string[] BootLines = {
            "OPTICAL INTERFACE DETECTED", "NEURAL LINK: DEGRADED", "EXTERNAL PROCESSOR: SEARCHING",
            "LATTICE INTERFACE DETECTED", "LINKING...", "LATTICE ONLINE"
        };
        static readonly string[] CoreSlots = { "implant_wrist", "implant_head", "implant_eye" };
        readonly GameSession session;
        readonly VisualElement root, modal, rail, dock, home, moduleList, hotkeys, boot;
        readonly Label telemetry, capacity, bootLog, result, hudCapacity;
        readonly Button moduleTab, hardwareTab;
        readonly Button[] appButtons = new Button[Apps.Length];
        readonly Button[] coreButtons = new Button[CoreSlots.Length];
        readonly Dictionary<string, Button> moduleActions = new Dictionary<string, Button>();
        readonly Dictionary<string, Label> states = new Dictionary<string, Label>();
        readonly List<Button> slotButtons = new List<Button>();
        readonly Action<string> inspect;
        readonly CityTimeOfDay clock;
        LatticeModel device;
        string program, dragging;
        int minute = -1, bootCount = -1;
        CityState lastState;
        bool refreshing;

        public static CityState Adjacent(CityState current, int step)
        {
            int index = Array.IndexOf(Apps, current);
            return Apps[(index + step + Apps.Length) % Apps.Length];
        }

        public LatticeShell(VisualElement root, GameSession session, Action<string> inspect)
        {
            this.root = root;
            this.session = session;
            this.inspect = inspect;
            clock = UnityEngine.Object.FindFirstObjectByType<CityTimeOfDay>();
            var style = Resources.Load<StyleSheet>("LatticeShell");
            if (style) root.styleSheets.Add(style);
            modal = root.Q("modal");
            rail = Box("lattice-status");
            modal.Insert(0, rail);
            LabelOf(rail, "LATTICE OS").AddToClassList("lattice-signal");
            telemetry = LabelOf(rail, "");
            capacity = LabelOf(rail, "");
            capacity.AddToClassList("lattice-signal");
            dock = Box("lattice-dock");
            modal.Add(dock);
            for (int i = 0; i < Apps.Length; i++)
            {
                var app = Apps[i];
                appButtons[i] = ActionButton(dock, "lattice-app-" + app.ToString().ToLowerInvariant(), AppLabels[i], () => session.SwitchPersonalApp(app));
                appButtons[i].tooltip = Keys[i] + " · " + AppLabels[i] + "    Ctrl + arrows · Switch app";
            }

            home = Box("lattice-home");
            var scroll = root.Q<ScrollView>("modal-scroll");
            scroll.Add(home);
            var tabs = Box("lattice-home-tabs");
            home.Add(tabs);
            moduleTab = ActionButton(tabs, "lattice-tab-software", "Software", () => SetHardwareView(false));
            hardwareTab = ActionButton(tabs, "lattice-tab-hardware", "Hardware", () => SetHardwareView(true));
            SetHardwareView(false);
            var body = Box("lattice-home-body");
            home.Add(body);
            var hardware = Box("lattice-hardware");
            body.Add(hardware);
            LabelOf(hardware, "HARDWARE LINK").AddToClassList("lattice-signal");
            var scan = new Image { name = "lattice-scan", tintColor = new Color32(166,232,182,255), image = Resources.Load<Texture2D>("UI/ImplantBody"), scaleMode = ScaleMode.ScaleToFit, pickingMode = PickingMode.Position };
            hardware.Add(scan);
            scan.tooltip = "Inspect a linked implant";
            scan.RegisterCallback<PointerDownEvent>(e =>
            {
                if (e.button != 0) return;
                float closest = 16f * 16f;
                string slot = null;
                foreach (var port in CoreSlots)
                {
                    float distance = ((Vector2)e.localPosition - ScanPoint(scan.contentRect, port)).sqrMagnitude;
                    if (distance >= closest) continue;
                    closest = distance;
                    slot = port;
                }
                if (slot != null) inspect(slot);
            });
            var filament = Box("lattice-filament");
            filament.pickingMode = PickingMode.Ignore;
            scan.Add(filament);
            filament.generateVisualContent += DrawLink;
            for (int i = 0; i < CoreSlots.Length; i++)
            {
                string slot = CoreSlots[i];
                coreButtons[i] = ActionButton(hardware, "lattice-port-" + slot, "", () => inspect(slot));
            }
            var software = Box("lattice-software");
            body.Add(software);
            var headings = Box("lattice-module-headings");
            software.Add(headings);
            headings.AddToClassList("lattice-module-row");
            LabelOf(headings, "SOFTWARE").AddToClassList("lattice-module-title");
            LabelOf(headings, "NCU").AddToClassList("lattice-cost");
            LabelOf(headings, "STATE").AddToClassList("lattice-module-state");
            LabelOf(headings, "").AddToClassList("lattice-actions");
            moduleList = Box("lattice-module-list");
            software.Add(moduleList);
            result = LabelOf(software, "");
            result.name = "lattice-feedback";
            hotkeys = Box("lattice-program-slots");
            software.Add(hotkeys);
            for (int i = 3; i <= HotbarModel.Slots; i++)
            {
                int slot = i;
                var button = ActionButton(hotkeys, "lattice-hotbar-" + slot, HotbarModel.Key(slot), () => Assign(slot));
                slotButtons.Add(button);
            }
            var expansion = new Foldout { name = "lattice-capabilities", text = "Expansion ports", value = false };
            software.Add(expansion);
            foreach (string label in new[] { "Scanner", "Network", "Companions" })
            {
                var port = LabelOf(expansion, label + " · Module not installed");
                port.tooltip = "Module not installed";
            }
            root.RegisterCallback<PointerUpEvent>(DropProgram, TrickleDown.TrickleDown);
            root.RegisterCallback<PointerCancelEvent>(CancelProgramDrag, TrickleDown.TrickleDown);
            boot = Box("lattice-boot-overlay");
            root.Add(boot);
            bootLog = LabelOf(boot, "");
            LabelOf(boot, "Any key · Skip");
            hudCapacity = LabelOf(root.Q("identity"), "");
            hudCapacity.name = "lattice-field-ncu";
            hudCapacity.pickingMode = PickingMode.Ignore;
            Visibility(boot, false);
        }

        static VisualElement Box(string name) => new VisualElement { name = name };
        static Label LabelOf(VisualElement host, string text)
        {
            var label = new Label(text) { pickingMode = PickingMode.Ignore };
            host.Add(label);
            return label;
        }
        static Button ActionButton(VisualElement host, string name, string text, Action action)
        {
            var button = new Button(action) { name = name, text = text };
            host.Add(button);
            return button;
        }
        static void Visibility(VisualElement e, bool on) => e.style.display = on ? DisplayStyle.Flex : DisplayStyle.None;

        void SetHardwareView(bool hardware)
        {
            home.EnableInClassList("hardware-view", hardware);
            moduleTab.EnableInClassList("lattice-selected", !hardware);
            hardwareTab.EnableInClassList("lattice-selected", hardware);
        }

        static Vector2 ScanPoint(Rect bounds, string slot)
        {
            float width = Mathf.Min(bounds.width, bounds.height * AnatomyLayout.ImageAspect);
            var size = new Vector2(width, width / AnatomyLayout.ImageAspect);
            AnatomyLayout.TryAnchor(true, slot, out var anchor);
            return bounds.center - size * .5f + Vector2.Scale(anchor.uv, size);
        }

        void DrawLink(MeshGenerationContext context)
        {
            Rect bounds = context.visualElement.contentRect;
            if (bounds.height <= 0 || bounds.width <= 0) return;
            var pen = context.painter2D;
            pen.strokeColor = new Color(.55f,.93f,.69f);
            pen.fillColor = pen.strokeColor;
            pen.lineWidth = 1.5f;
            pen.BeginPath();
            pen.MoveTo(ScanPoint(bounds, CoreSlots[0]));
            for (int i = 1; i < CoreSlots.Length; i++) pen.LineTo(ScanPoint(bounds, CoreSlots[i]));
            pen.Stroke();
            foreach (var slot in CoreSlots)
            {
                pen.BeginPath();
                pen.Arc(ScanPoint(bounds, slot), 2.5f, Angle.Degrees(0), Angle.Degrees(360));
                pen.Fill();
            }
        }

        void Bind()
        {
            if (device == session.Device) return;
            if (device != null) device.Changed -= DeviceChanged;
            device = session.Device;
            if (device == null) return;
            device.Changed += DeviceChanged;
            moduleList.Clear();
            states.Clear();
            moduleActions.Clear();
            foreach (var module in device.Modules)
            {
                var row = Box("lattice-row-" + module.id);
                row.AddToClassList("lattice-module-row");
                moduleList.Add(row);
                var title = LabelOf(row, module.label);
                title.AddToClassList("lattice-module-title");
                title.tooltip = module.description;
                LabelOf(row, module.capacityCost.ToString()).AddToClassList("lattice-cost");
                var state = LabelOf(row, "");
                states.Add(module.id, state);
                state.AddToClassList("lattice-module-state");
                var actions = Box("lattice-actions-" + module.id);
                row.Add(actions);
                actions.AddToClassList("lattice-actions");
                moduleActions.Add(module.id, ActionButton(actions, "lattice-action-" + module.id, "", () => Toggle(module)));
                if (module.kind == LatticeModuleKind.Program)
                {
                    var bind = ActionButton(actions, "lattice-bind-" + module.id, "Bind", () => SelectProgram(module.id));
                    bind.tooltip = "Select a hotbar key below, or drag Bind onto a key";
                    bind.RegisterCallback<PointerDownEvent>(e =>
                    {
                        if (e.button == 0 && device.Online(module.id)) dragging = module.id;
                    }, TrickleDown.TrickleDown);

                }
            }
        }

        void DropProgram(PointerUpEvent e)
        {
            if (dragging == null) return;
            string id = dragging;
            dragging = null;
            for (int i = 0; i < slotButtons.Count; i++)
                if (slotButtons[i].worldBound.Contains((Vector2)e.position))
                {
                    program = id;
                    Assign(i + 3);
                    return;
                }
        }

        void CancelProgramDrag(PointerCancelEvent e) => dragging = null;

        void SelectProgram(string id)
        {
            program = id;
            result.text = device.Online(id) ? "Choose a hotbar key for " + device.Definition(id).label + "." : device.Status(id);
            RefreshPrograms();
        }
        void Assign(int slot)
        {
            if (device == null || program == null || !device.Online(program)) return;
            if (session.AssignProgram(slot, program))
                result.text = device.Definition(program).label + " assigned to " + HotbarModel.Key(slot) + ".";
        }
        void Toggle(LatticeModule module)
        {
            string reason;
            if (!device.Installed(module.id)) device.TryInstall(module.id, out reason);
            else device.TrySetEnabled(module.id, !device.Enabled(module.id), out reason);
            result.text = reason;
            if (module.kind == LatticeModuleKind.Program && device.Online(module.id)) SelectProgram(module.id);
        }
        void RefreshPrograms()
        {
            foreach (var b in slotButtons) b.SetEnabled(program != null && device != null && device.Online(program));
        }

        void DeviceChanged()
        {
            if (!refreshing) Refresh();
        }

        public void Refresh()
        {
            if (refreshing) return;
            refreshing = true;
            try
            {
                Bind();
                var state = session.State;
                bool personal = GameSession.IsPersonalApp(state);
                Visibility(rail, personal);
                Visibility(dock, personal);
                Visibility(home, state == CityState.Lattice);
                Visibility(boot, state == CityState.LatticeBoot);
                modal.EnableInClassList("lattice-personal",personal);
                modal.EnableInClassList("lattice-home-modal",state == CityState.Lattice);
                for (int i=0;i<Apps.Length;i++) appButtons[i].EnableInClassList("lattice-selected", Apps[i] == state);
                if (state != lastState) { result.text = ""; dragging = null; }
                lastState = state;
                if (device == null) return;
                string use = "NCU " + device.CapacityUsed + " / " + device.CapacityMax;
                hudCapacity.text = use;
                capacity.text = use;
                if (personal) UpdateHeader();
                if (state != CityState.Lattice) return;
                for (int i=0;i<CoreSlots.Length;i++)
                {
                    var spec = session.Shop.Spec(session.Character.Equipped(CoreSlots[i]) ?? "");
                    coreButtons[i].text = spec?.name ?? "Inspect " + CoreSlots[i].Substring(8);
                }
                foreach (var module in device.Modules)
                {
                    bool installed=device.Installed(module.id);
                    var action=moduleActions[module.id];
                    bool known=string.IsNullOrEmpty(module.requiredDiscovery)||installed||device.HasDiscovery(module.requiredDiscovery);
                    Visibility(action.parent.parent,known);
                    states[module.id].text = !installed ? "Not installed" : !device.Enabled(module.id) ? "Offline" : device.Online(module.id) ? "Online" : "Suspended";
                    states[module.id].tooltip=device.Status(module.id);
                    action.text = !installed ? "Install" : device.Enabled(module.id) ? "Unload" : "Load";
                    action.tooltip = installed ? device.Status(module.id) : module.description;
                    action.parent.Q<Button>("lattice-bind-" + module.id)?.SetEnabled(device.Online(module.id));
                }
                RefreshPrograms();
            }
            finally { refreshing = false; }
        }

        void UpdateHeader()
        {
            minute = clock ? Mathf.FloorToInt(Mathf.Repeat(clock.Hour,24)*60) : -1;
            string time = minute<0 ? "" : (minute/60).ToString("00")+":"+(minute%60).ToString("00");
            string status = device.Has(LatticeCapability.Minimap) ? "NOMINAL" : "DEGRADED";
            telemetry.text = status + "    " + (session.Expedition && session.Expedition.Outside ? "OUTER BERMS" : "WARD") + "    " + time + "    " + session.Shop.Credits + " cr";
        }

        public void Tick()
        {
            if (session.State == CityState.LatticeBoot)
            {
                int n = session.reducedMotion ? BootLines.Length : Mathf.Clamp(1+Mathf.FloorToInt(session.BootElapsed/.48f),1,BootLines.Length);
                if (n != bootCount)
                {
                    bootCount = n;
                    bootLog.text = string.Join("\n", BootLines, 0, n);
                    if (n == BootLines.Length) bootLog.text += "\n\nCARTOGRAPHY · MODULE NOT INSTALLED\nTHREAT ANALYSIS · MODULE NOT INSTALLED";
                }
            }
            else if (GameSession.IsPersonalApp(session.State) && device!=null && clock && Mathf.FloorToInt(Mathf.Repeat(clock.Hour,24)*60)!=minute) UpdateHeader();
        }

        public void Dispose()
        {
            root.UnregisterCallback<PointerUpEvent>(DropProgram, TrickleDown.TrickleDown);
            root.UnregisterCallback<PointerCancelEvent>(CancelProgramDrag, TrickleDown.TrickleDown);
            if (device != null) device.Changed -= DeviceChanged;
        }
    }
}
