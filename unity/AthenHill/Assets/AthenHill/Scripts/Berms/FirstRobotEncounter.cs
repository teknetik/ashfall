using UnityEngine;
using static AthenHill.PipRecoveryProgress;

namespace AthenHill
{
    // The tray moves through the same hand and bed sockets as ordinary freight. Only
    // field, bed and shop seats are durable. Saving during a handoff keeps the last receipt.
    public sealed class FirstRobotEncounter : MonoBehaviour
    {
        public const string FieldMission = "robot:pip:field", RescueMission = "robot:pip:rescue";
        public const string BrushItem = "pip_contact_brush", SpindleItem = "pip_knee_spindle";
        public KaraveenCargoMission freight;
        public CargoCrateInteractable tray;
        public Transform fieldSeat, fieldBay, shopSeat, shopBay;
        public WorldInteractable brushRack, spindleRack, shop;
        public GameObject brushPart, spindlePart;
        public PipWalker walker;
        public BermsJourney journey;
        public Transform legacyFieldSeat, legacyFieldBay, feederReel, legacyFeederReel;
        Vector3 authoredField, authoredBay, authoredReel;
        bool locationsCaptured;
        bool? appliedLegacyLocation;
        public AudioClip call;
        [TextArea] public string distressCall, firstAnswer, fieldAnswer, linkRequest, linkedAnswer, waitingAnswer;
        [Min(3)] public float hearingRange = 12;
        [Min(2)] public float parkingRange = 5;
        public Bounds westRoad = new Bounds(new Vector3(-69, 0, -5), new Vector3(39, 7, 27));

        GameSession Session => freight ? freight.session : null;
        YardMuleVehicle Mule => freight.vehicle;
        Transform Bed => freight.cargoSockets[2];
        void Record(string receipt) => PipRecoveryProgress.TryRecord(Session.Flags, receipt, Session.SetFlag);
        bool Has(string id) => Session && Session.HasFlag(id);
        bool Paid => Has(KaraveenCargoProgress.PaidFlag);
        bool FarRoute => journey && !journey.LegacyRescue;
        public bool InHands { get; private set; }
        public bool OnBed => Has(Loaded) && !Has(Delivered);
        public float BedMass => OnBed && !(InHands && freight.playerAnimation.Attached) ? tray.kilograms : 0;
        bool Parked => freight.VehicleParked && !YardMuleVehicle.Driven;
        float nextCall;
        bool Working => Session && Session.HasStarted && Session.State == CityState.Play && !PhotoMode.Active;
        Transform DurableSeat => Has(Delivered) ? shopSeat : OnBed ? Bed : fieldSeat;
        public bool NeedsFieldRecovery => OnBed && !westRoad.Contains(Mule.transform.position);
        bool InsideBay => FlatDistance(Mule.transform.position, shopBay.position) <= parkingRange;
        bool AtField => FlatDistance(Mule.transform.position, fieldSeat.position) <= parkingRange;
        static float FlatDistance(Vector3 a, Vector3 b) => Vector2.Distance(new Vector2(a.x, a.z), new Vector2(b.x, b.z));
        bool CanUse(WorldInteractable point) => Working && point && point.isActiveAndEnabled && !YardMuleVehicle.Driven
            && !freight.HandlingCargo && Vector3.Distance(Session.player.transform.position, point.transform.position) <= point.range;
        bool CanReach(Transform seat) => Session.player.Grounded && FlatDistance(Session.player.transform.position, seat.position) <= freight.handoffReach;

        void Start()
        {
            authoredField=fieldSeat.position;authoredBay=fieldBay.position;
            if(feederReel)authoredReel=feederReel.position;locationsCaptured=true;
            tray.interaction.Used += UseTray;
            brushRack.Used += TakeBrush;
            spindleRack.Used += TakeSpindle;
            shop.Used += UseShop;
            freight.playerAnimation.ContactFailed += ContactFailed;
            Recover();
        }

        void OnDestroy()
        {
            if (tray && tray.interaction) tray.interaction.Used -= UseTray;
            if (brushRack) brushRack.Used -= TakeBrush;
            if (spindleRack) spindleRack.Used -= TakeSpindle;
            if (shop) shop.Used -= UseShop;
            if (freight && freight.playerAnimation) freight.playerAnimation.ContactFailed -= ContactFailed;
        }

        public void Recover()
        {
            if (!freight || !tray || !Session) return;
            if (InHands) freight.playerAnimation.Cancel();
            InHands = false;
            SeatTray();
            Refresh();
        }

        void SeatTray()
        {
            var t = tray.transform;
            t.SetParent(DurableSeat, false);
            t.SetLocalPositionAndRotation(Vector3.zero, Quaternion.identity);
            t.localScale = Vector3.one;
            tray.SetHandling(false, false);
        }

        void Update()
        {
            if (!Session || !Session.HasStarted) return;
            bool legacy=journey&&(journey.LegacyRescue||Has(Heard)&&!Has(BermsJourney.PipDispatched));
            if(locationsCaptured&&legacyFieldSeat&&legacyFieldBay&&appliedLegacyLocation!=legacy)
            {
                appliedLegacyLocation=legacy;
                fieldSeat.position=legacy?legacyFieldSeat.position:authoredField;
                fieldBay.position=legacy?legacyFieldBay.position:authoredBay;
                if(feederReel&&legacyFeederReel)feederReel.position=legacy?legacyFeederReel.position:authoredReel;
            }
            // Continue and New Game can replace the flags after Start has already run.
            if (!InHands && !freight.HandlingCargo && tray.transform.parent != DurableSeat) SeatTray();
            if (Working && (!journey||journey.PipAvailable) && !Has(Met) && Time.time >= nextCall && Vector3.Distance(Session.player.transform.position, fieldSeat.position) <= hearingRange)
            {
                nextCall = Time.time + 18;
                walker.PlayCall(call, Session);
                if (!Has(Heard))
                {
                    Record(Heard);
                    Session.Radio(distressCall, "Weak machine signal");
                }
            }
            Refresh();
        }

        void Refresh()
        {
            if (!Session) return;
            bool bench = Has(Delivered), fixedLink = Has(Trusted);
            bool brushAvailable = !Has(Stable) && AvailableAtRack(BrushItem);
            bool spindleAvailable = !Has(Repaired) && AvailableAtRack(SpindleItem);
            brushPart.SetActive(brushAvailable);
            spindlePart.SetActive(spindleAvailable);
            brushRack.enabled = Has(Met) && brushAvailable;
            spindleRack.enabled = bench && spindleAvailable;
            shop.priority = InHands && OnBed ? 65 : 7;
            shop.prompt = NeedsFieldRecovery && !InHands ? (FarRoute ? "E · Recover the laden Mule to the far feeder reel" : "E · Recover the laden Mule to the depot road") : bench ? (fixedLink ? "E · Check Pip's link" : Has(Repaired) ? "E · Answer Pip’s link request" : Has(Spindle) ? "E · Fit the knee spindle" : "E · Read the repair ticket")
                : OnBed && InHands ? "E · Lower Pip onto the shop stand" : Paid && !OnBed ? "E · Call the empty Mule to West Gate" : "E · Read the robot repair board";
            tray.interaction.priority = 45;
            tray.interaction.enabled = (!journey||journey.PipAvailable) && !InHands && !bench && (!OnBed || InsideBay && Parked);
            tray.interaction.prompt = OnBed ? "E · Lift Pip from the Mule" : !Has(Met) ? "E · Answer the maintenance walker"
                : !Has(Brush) ? "E · Inspect the burnt contact" : !Has(Stable) ? "E · Fit the contact brush" : "E · Lift Pip's recovery tray";
        }

        void UseTray()
        {
            if (!CanUse(tray.interaction) || InHands || journey&&!journey.PipAvailable) return;
            if (!Has(Met))
            {
                Record(Heard);
                Record(Met);
                Session.Radio(firstAnswer, "Pip · maintenance walker");
                return;
            }
            if (!Has(Brush)) { Tell("The loose copper braid runs into a charred brush holder. There's a match on the old feeder reel."); return; }
            if (!Has(Stable))
            {
                if (!FitPart(BrushItem)) return;
                Record(Stable);
                walker.PlayCall(call, Session);
                Session.Radio(fieldAnswer, "Pip");
                return;
            }
            if (!Paid) { Tell("Karaveen dispatch releases the Yard Mule for private loads after its provision run. Pip can wait here."); return; }
            if (!Parked || !(OnBed ? InsideBay : AtField)) { Tell(OnBed ? "Park at the West Gate robot shop and step out." : "Bring the Mule alongside the reel and step out."); return; }
            if (!Session.player.Grounded) { Tell("Stand on level ground beside Pip's tray."); return; }
            Session.player.GetComponent<PlayerCombat>()?.HolsterForBench();
            InHands = freight.playerAnimation.BeginPickup(tray, OnBed, null, () =>
                Tell(OnBed ? "Carry Pip to the low shop stand." : "Bring the tray around to the back of the Mule."));
        }

        public void LoadTray()
        {
            if (!InHands || OnBed || !CanUse(freight.loadingPoint) || !AtField || !Parked)
            { Tell("Bring the tray beside the open bed with the Mule parked near the reel, then press E."); return; }
            Place(Bed, true, Loaded, FarRoute ? "Tray latched. Return via Growers' western service opening and the northern lane to Second Shift. Keep reserve nano cells for the journey home." : "Tray latched. Drive Pip back through West Gate to the robot repair shop.");
        }

        void Place(Transform target, bool bed, string receipt, string text)
        {
            freight.playerAnimation.BeginPlacement(tray, target, bed, () =>
            {
                InHands = false;
                Record(receipt);
            }, () => Tell(text));
        }

        void ContactFailed()
        {
            if (!InHands) return;
            Recover();
            Tell("The handle slipped. Step closer and try the lift again.");
        }

        bool InPack(string id) => Session.Shop != null && Session.Shop.Quantity(id) > 0;
        bool InLocker(string id) => Session.Stash.Quantity(id) > 0;
        bool AvailableAtRack(string id) => !InPack(id) && !InLocker(id);

        bool TakePart(string id)
        {
            if (!AvailableAtRack(id) || Session.Shop == null) return false;
            if (Session.Shop.Grant(id, 1, 0, out string message)) return true;
            Tell(message);
            return false;
        }

        bool FitPart(string id)
        {
            if (Session.Shop != null && Session.Shop.Remove(id, 1, out _)) return true;
            Tell(InLocker(id) ? "The part is in your home locker." : "The part is missing. Pick up another at the marked rack.");
            return false;
        }

        void MissingPartStep(Mission mission, string id, Transform rack, string label)
        {
            if (InPack(id)) return;
            bool stashed = InLocker(id);
            var home = Session.Home;
            var target = stashed && home ? (home.locker ? home.locker.transform : home.lockerPoint) : rack;
            Step(mission, false, stashed ? "Retrieve the part from your home locker." : "Pick up a replacement from the marked rack.",
                target, stashed ? "HOME LOCKER" : label);
        }

        void TakeBrush()
        {
            if (!CanUse(brushRack) || !Has(Met) || Has(Stable) || !TakePart(BrushItem)) return;
            Record(Brush);
            Tell("The copper braid slides out of its spring clip. Take the contact brush back to Pip.");
        }

        void TakeSpindle()
        {
            if (!CanUse(spindleRack) || !Has(Delivered) || Has(Repaired) || !TakePart(SpindleItem)) return;
            Record(Spindle);
            Tell("The short spindle turns cleanly between your fingers. Its two blue witness marks match Pip's repair ticket.");
        }

        void UseShop()
        {
            if (!CanUse(shop)) return;
            if (OnBed && InHands)
            {
                if (Parked && InsideBay) Place(shopSeat, false, Delivered, "Pip's left knee binds on a bent spindle. The Tool Exchange has a matching return. Look for two blue marks.");
                else Tell("Keep the Mule in the shop bay and stand close to the low stand.");
                return;
            }
            if (!Has(Stable))
            {
                if(Paid&&Mule.TryStageForRobotRescue(this))Tell("The empty Mule is in Second Shift's lay-by. Check its charge and carry nano cells for the western trails.");
                else Tell(Paid?"Park the empty Mule and clear Second Shift's lay-by before calling it here.":"WEST GATE ROBOT REPAIR · Finish dispatch's provision run to call the Mule for expedition work.");
                return;
            }
            if (!Paid) { Tell("Dispatch can spare the Mule once its first provision delivery is signed for."); return; }
            if (!Has(Loaded))
            {
                if (Parked && FlatDistance(Mule.transform.position, shopBay.position) < 1.8f)
                { Tell(FarRoute ? "Your Mule is already in the lay-by. Reach Pip via the northern lane, Growers' western service opening and the far feeder trail." : "Your Mule is already in the lay-by. Take it through West Gate to Pip."); return; }
                if (Mule.TryStageForRobotRescue(this)) Tell(FarRoute ? "Dispatch brought the empty Mule around. Use Growers' western service opening to reach the far feeder reel. Carry reserve nano cells." : "Dispatch brought the empty Mule around. Take it through West Gate to the feeder reel.");
                else Tell("Clear the shop lay-by and park the empty Mule before calling dispatch.");
                return;
            }
            if (!Has(Delivered))
            {
                if (NeedsFieldRecovery)
                    Tell(Mule.TryStageForRobotRescue(this) ? (FarRoute ? "Dispatch returned the secured tray and Mule to the far feeder reel's lay-by. Drive Pip home via Growers' western service opening." : "Dispatch returned the secured tray and Mule to the depot road bend. Drive Pip back from there.")
                        : "The pickup lay-by is blocked. Clear it before dispatch can recover the Mule.");
                else Tell("Park beside the shop and lift Pip from the rear of the bed.");
                return;
            }
            if (!Has(Spindle)) { Tell("Pip's left spindle is bent. Pick a twin-marked spindle from the Tool Exchange returns rack."); return; }
            if (!Has(Repaired))
            {
                if (!FitPart(SpindleItem)) return;
                Record(Repaired);
                walker.PlayCall(call, Session);
                Session.Radio(linkRequest, "Pip");
                return;
            }
            if (!Has(Trusted))
            {
                if (Session.Device == null) return;
                Session.Device.Discover(Trusted);
                if (!Session.Device.Installed(Link) && !Session.Device.TryInstall(Link, out string reason)) { Tell(reason); return; }
                Record(Trusted);
                bool online = Session.Device.TrySetEnabled(Link, true, out _);
                walker.PlayCall(call, Session);
                Session.Radio(online ? linkedAnswer :
                    waitingAnswer, "Pip");
            }
            else Tell(Session.Device.Online(Link) ? "Pip answers with two clear notes. The companion link is steady." : "Pip is on the stand. Enable Pip's link in the Lattice to call it along.");
        }

        public void AddMissions(System.Collections.Generic.List<Mission> missions)
        {
            if (!Has(Heard)) return;
            var field = new Mission { id = FieldMission, title = "Two Notes in the Dust", giver = "Weak machine signal",
                area = "Outer Berms · western feeder trail", summary = "A low whistle breaks off beside the far feeder reel, beyond the Warden outpost. Something in the wire is trying to answer you.",
                reward = "A way to speak with the stranded machine" };
            Step(field, Has(Met), "Find the source of the two-note call beside the feeder reel.", fieldSeat, "WEAK SIGNAL");
            Step(field, Has(Brush), "Unclip the spare contact brush from the old feeder reel.", brushRack.transform, "FEEDER REEL");
            if (Has(Brush) && !Has(Stable)) MissingPartStep(field, BrushItem, brushRack.transform, "FEEDER REEL");
            Step(field, Has(Stable), "Return the brush to Pip and listen for an answer.", fieldSeat, "PIP");
            if (Has(Stable)) { field.status = MissionStatus.Complete; field.objective = "Pip can hold a signal again."; }
            missions.Add(field);
            if (!Has(Stable)) return;

            var haul = new Mission { id = RescueMission, title = "Room on the Bed", giver = "Pip",
                area = "Outer Berms → Ward · West Gate", summary = "Pip has asked for a lift home. The left knee needs a spindle and the service stand at Ward's robot repair shop.",
                reward = "Pip's trusted companion link · 1 capacity" };
            Step(haul, Paid, "Finish A Load for Freight at Karaveen dispatch to release the Yard Mule.", freight.dispatch.transform, "KARAVEEN DISPATCH");
            bool muleNearby = AtField || FlatDistance(Mule.transform.position, shopBay.position) < 12 || westRoad.Contains(Mule.transform.position);
            var pickup = !muleNearby ? shop.transform : AtField ? tray.transform : fieldSeat;
            Step(haul, Has(Loaded), InHands && !OnBed ? "Seat Pip's tray in the rear bed socket." :
                !muleNearby ? "Call the empty Mule to the West Gate robot shop, or drive it to Pip." :
                AtField ? "Park, step out and lift Pip by the tray handles." : FarRoute?"Reach Pip via Growers' western service opening and the far feeder trail. Carry reserve nano cells.":"Drive the Mule through West Gate to Pip's roadside tray.",
                InHands && !OnBed ? Bed : pickup, InHands && !OnBed ? "MULE BED" : !muleNearby ? "ROBOT REPAIR" : "PIP");
            if (NeedsFieldRecovery) Step(haul, false, FarRoute ? "Ask the shop to return the recovered Mule to the far feeder reel, then drive Pip home via Growers' western service opening." : "Ask the shop to return the recovered Mule to the depot road, then drive Pip home.", shop.transform, "ROBOT REPAIR");
            Step(haul, Has(Delivered), InHands && OnBed ? "Lower Pip onto the shop stand." : InsideBay ?
                "Park and lift Pip from the back of the Mule." : FarRoute ? "Drive the loaded Mule home via Growers' western service opening and the northern lane. Park at Second Shift by West Gate; stop and press H to recharge on the way." : "Drive the loaded Mule back through West Gate and park at the robot repair shop.",
                InHands && OnBed ? shopSeat : InsideBay ? tray.transform : shopBay, "ROBOT REPAIR");
            Step(haul, Has(Spindle), "Recover the twin-marked spindle from the Tool Exchange returns rack.", spindleRack.transform, "TOOL EXCHANGE RETURNS");
            if (Has(Spindle) && !Has(Repaired)) MissingPartStep(haul, SpindleItem, spindleRack.transform, "TOOL EXCHANGE RETURNS");
            Step(haul, Has(Repaired), "Fit the spindle at the service stand and let Pip take its first step.", shop.transform, "ROBOT REPAIR");
            Step(haul, Has(Trusted), "Answer Pip's request for a place on your Lattice.", shop.transform, "PIP");
            if (Has(Trusted)) { haul.status = MissionStatus.Complete; haul.objective = "Pip accepted your Lattice as a trusted node."; }
            missions.Add(haul);
        }

        static void Step(Mission m, bool done, string text, Transform target, string label)
        {
            bool current = !done && m.objective == null;
            m.steps.Add(new MissionStep { text = text, done = done, current = current });
            if (!current) return;
            m.objective = text;
            m.target = target;
            m.targetLabel = label;
        }

        // Development bridge snapshots are read-only. All mission verbs enter through E.
        public object NativeSnapshot()
        {
            float[] Position(Transform t) => new[] { t.position.x, t.position.y, t.position.z };
            return new {
                heard = Has(Heard), met = Has(Met), brush = Has(Brush), stable = Has(Stable), loaded = Has(Loaded),
                delivered = Has(Delivered), spindle = Has(Spindle), repaired = Has(Repaired), trusted = Has(Trusted),
                linked = Session.Device != null && Session.Device.Online(Link), inHands = InHands,
                brushInPack = InPack(BrushItem), spindleInPack = InPack(SpindleItem),
                field = Position(fieldSeat), fieldBay = Position(fieldBay), shopBay = Position(shopBay),
                brushRack = Position(brushRack.transform), returns = Position(spindleRack.transform),
                stand = Position(shopSeat), tray = Position(tray.transform), robot = Position(walker.transform),
                seatedInBed = tray.transform.parent == Bed, seatedAtShop = tray.transform.parent == shopSeat,
                robotInBed = walker.transform.IsChildOf(Bed), player = Position(Session.player.transform),
                walkingBesidePlayer = walker.transform.parent == transform,
                bedMass = BedMass, folded = walker.Folded, leftKneeDegrees = walker.LeftKneeAngle,
                rightKneeDegrees = walker.RightKneeAngle
            };
        }

        void Tell(string message) => Session.Notify(message, "Pip · robot recovery");
    }
}
