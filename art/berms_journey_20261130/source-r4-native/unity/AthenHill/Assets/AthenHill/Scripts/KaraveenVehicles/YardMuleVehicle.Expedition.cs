using System;
using UnityEngine;

namespace AthenHill
{
    public enum MuleUpgradeKind { Handling, Range, Speed }

    [Serializable]
    public sealed class MuleUpgradeWorkOrder
    {
        public string id, title, recipe, part, donor, brief, reward;
        public MuleUpgradeKind kind;
        [Min(0)] public int fittingCredits = 10;
        public WorldInteractable post;
        public Transform salvage;
    }

    public static class MuleEnergy
    {
        public static float Restore(float saved, float capacity, bool hasEnergyRecord) =>
            !hasEnergyRecord ? capacity : !ClockMath.Finite(saved) ? 0 : Mathf.Clamp(saved, 0, capacity);
        public static float Spend(float remaining, float distance, float loadFactor = 1) =>
            !ClockMath.Finite(distance) || distance <= 0 ? remaining : Mathf.Max(0, remaining - distance * Mathf.Max(1, loadFactor));
    }

    public sealed partial class YardMuleVehicle
    {
        [Header("Mule expedition charge and upgrades")]
        [Min(10)] public float baseRangeMetres = 240, upgradedRangeMetres = 400, cellRangeMetres = 250;
        [Min(1)] public float upgradedForwardSpeed = 9;
        [SerializeField] float fuelMetres = 240;
        [SerializeField] bool handlingUpgraded, rangeUpgraded, speedUpgraded;
        public Bounds journeyEnvelope = new Bounds(new Vector3(-205, 1, 5), new Vector3(650, 28, 180));
        Vector3 fuelPosition;
        bool fuelPositionKnown;
        int lastFuelBand = -1;
        bool lowFuelAnnounced;
        public bool HandlingUpgraded => IsPrimary && handlingUpgraded;
        public bool RangeUpgraded => IsPrimary && rangeUpgraded;
        public bool SpeedUpgraded => IsPrimary && speedUpgraded;
        public bool ExpeditionReady => HandlingUpgraded && RangeUpgraded && SpeedUpgraded;
        public float FuelMetres => IsPrimary ? fuelMetres : float.PositiveInfinity;
        public float FuelCapacity => RangeUpgraded ? upgradedRangeMetres : baseRangeMetres;
        public float ForwardSpeedLimit => SpeedUpgraded ? upgradedForwardSpeed : maxForwardSpeed;
        public string FuelReadout => $"Mule fuel · {fuelMetres:0}/{FuelCapacity:0} m estimated range · {session?.Shop?.Quantity("nano_cell") ?? 0} nano cells";
        public bool HasUpgrade(MuleUpgradeKind kind) => kind switch {
            MuleUpgradeKind.Handling => HandlingUpgraded, MuleUpgradeKind.Range => RangeUpgraded,
            MuleUpgradeKind.Speed => SpeedUpgraded, _ => false
        };
        bool JourneyPose(YardMuleState state) => state != null && state.version == 1 && Finite(state.position)
            && ClockMath.Finite(state.yaw) && journeyEnvelope.Contains(state.position)
            && session && (session.HasFlag(KaraveenCargoProgress.AcceptedFlag)||session.HasFlag(KaraveenCargoProgress.PaidFlag));

        void RestoreExpedition(YardMuleState state)
        {
            handlingUpgraded = IsPrimary && state != null && state.handlingUpgraded;
            rangeUpgraded = IsPrimary && state != null && state.rangeUpgraded;
            speedUpgraded = IsPrimary && state != null && state.speedUpgraded;
            fuelMetres = MuleEnergy.Restore(state?.fuelMetres ?? 0, FuelCapacity, state != null && state.energyVersion > 0);
            fuelPositionKnown = false; lowFuelAnnounced = false; lastFuelBand = -1;
        }
        void ConsumeJourneyFuel()
        {
            var p = transform.position;
            float distance = fuelPositionKnown ? Vector3.ProjectOnPlane(p - fuelPosition, Vector3.up).magnitude : 0;
            fuelPosition = p; fuelPositionKnown = true;
            if (!IsPrimary || !IsOccupied || !PlayInput || distance <= 0 || distance > ForwardSpeedLimit * Time.fixedDeltaTime * 2 + .2f) return;
            if(Parked&&Mathf.Abs(appliedThrottle)<.02f)return;
            fuelMetres = MuleEnergy.Spend(fuelMetres, distance, 1 + (mission ? mission.LoadedMassKg / Mathf.Max(1, baseMass) * .4f : 0));
            int band = Mathf.FloorToInt(fuelMetres / 10);
            if (band != lastFuelBand) { lastFuelBand = band; Changed?.Invoke(); }
        }
        void ExpeditionUpdate()
        {
            if (!IsPrimary || !session || !session.HasStarted) return;
            if (entry && !IsOccupied) entry.prompt += $" · {fuelMetres:0} m fuel · H to recharge";
            bool nearby = player && Vector3.Distance(player.transform.position, transform.position) <= entryRange + 1;
            if (PlayInput && (IsOccupied || nearby) && input.Pressed("RechargeVehicle"))
            { TryRecharge(out string why); session.Notify(why, "Mule charge"); }
            if (IsOccupied && PlayInput && fuelMetres < 25 && !lowFuelAnnounced)
            {
                lowFuelAnnounced = true;
                session.Notify("Mule charge low. Stop and press H to use a nano cell. Hold R for recovery to dispatch.", "Mule charge");
            }
        }
        public bool TryRecharge(out string message)
        {
            if (!IsPrimary || !session || session.Shop == null) { message = "No Mule charge port is available."; return false; }
            if (!session.HasStarted || session.State != CityState.Play || PhotoMode.Active || !Parked || CargoBlocksEntry)
            { message = "Stop the Mule and finish handling cargo before recharging."; return false; }
            if (!player || !IsOccupied && Vector3.Distance(player.transform.position, transform.position) > entryRange + 1)
            { message = "Stand beside the Mule to recharge it."; return false; }
            if (fuelMetres >= FuelCapacity - .1f) { message = "The Mule is fully charged."; return false; }
            if (!session.Shop.Remove("nano_cell", 1, out _))
            { message = "Carry a Nano Recharge Cell from Tamsin at Field Supply. Recovery to dispatch is free."; return false; }
            float added = Mathf.Min(cellRangeMetres, FuelCapacity - fuelMetres);
            fuelMetres += added; lowFuelAnnounced = false;
            message = $"Nano cell fitted · +{added:0} m. Estimated range {fuelMetres:0} m.";
            Changed?.Invoke(); return true;
        }
        public bool TryFitExpeditionUpgrade(MuleUpgradeWorkOrder order, out string message)
        {
            if (!CanService(out message)) return false;
            if (!IsPrimary || order == null || !Enum.IsDefined(typeof(MuleUpgradeKind),order.kind)) { message = "This work order is for the Yard Mule."; return false; }
            if (!session.HasFlag(KaraveenCargoProgress.PaidFlag)) { message = "Finish A Load for Freight before fitting expedition parts."; return false; }
            if (HasUpgrade(order.kind)) { message = order.title + " is already fitted."; return false; }
            if(order.post&&Vector3.Distance(transform.position,order.post.transform.position)>25)
            {message="Bring the Mule back to the Karaveen workshop yard before fitting its expedition parts.";return false;}
            if (order.kind == MuleUpgradeKind.Range && !HandlingUpgraded || order.kind == MuleUpgradeKind.Speed && !RangeUpgraded)
            { message = "Fit the earlier workshop upgrade first."; return false; }
            var craft = session.GetComponent<CraftingSession>()?.Model;
            if (craft == null || !craft.FinishedAtBench(order.recipe))
            { message = "Build and test the part at Brann's bench before fitting it."; return false; }
            if (!craft.TrySpendGradedPart(order.part, order.donor, order.fittingCredits, out var why))
            { message = why == "insufficient_credits" ? $"Fitting costs {order.fittingCredits} credits. Your parts stay in your pack." : "Bring the built part and the donor component listed in the work order."; return false; }
            switch (order.kind)
            {
                case MuleUpgradeKind.Handling: handlingUpgraded = true; break;
                case MuleUpgradeKind.Range: rangeUpgraded = true; break;
                case MuleUpgradeKind.Speed: speedUpgraded = true; break;
            }
            message = order.reward; Changed?.Invoke(); return true;
        }
        public object ExpeditionSnapshot() => new { fuelMetres, capacityMetres = FuelCapacity, cellRangeMetres,
            handlingUpgraded = HandlingUpgraded, rangeUpgraded = RangeUpgraded, speedUpgraded = SpeedUpgraded,
            forwardSpeedLimit = ForwardSpeedLimit, ready = ExpeditionReady };
    }
}
