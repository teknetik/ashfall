using System;
using System.Collections.Generic;
using UnityEngine;

namespace AthenHill
{
    public enum PipOrder { Assist, Stay, Guard, Attack }
    [Serializable] public sealed class PipCompanionState
    {
        public int version = 1;
        public string order = "Assist";
        public Vector3 anchor;
        public string[] noticed = Array.Empty<string>();
        public int chatter = 1;
    }
    [Serializable] public sealed class PipObservation
    {
        public string id, action, facts;
        [NonSerialized] public Transform target;
        [NonSerialized] public string mission, objective;
    }
    [Serializable] public sealed class PipBrainRequest
    {
        public string order;
        public bool requested_help;
        public PipObservation[] choices;
    }
    [Serializable] public sealed class PipBrainAnswer
    {
        public string choice_id, text, model;
        public int decision_ms;
    }
    [Serializable] public sealed class PipLocalLine
    {
        public string id, group, text, resource;
    }
    [Serializable] public sealed class PipLineLibrary { public PipLocalLine[] lines; }

    /// Pure contracts shared by the controller, radial and tests. No model can issue unrestricted commands.
    public static class PipCompanionPolicy
    {
        public static int Sector(Vector2 direction, float deadzone = .25f)
        {
            if (direction.sqrMagnitude < deadzone * deadzone) return -1;
            float angle = Mathf.Repeat(Mathf.Atan2(direction.x, direction.y) * Mathf.Rad2Deg + 30, 360);
            return Mathf.FloorToInt(angle / 60) % 6;
        }
        public static bool ValidOrder(string order, out PipOrder result) => Enum.TryParse(order, out result) && Enum.IsDefined(typeof(PipOrder), result);
        public static bool ValidAnswer(PipBrainAnswer answer, IReadOnlyList<PipObservation> choices, out PipObservation selected)
        {
            selected = null;
            if (answer == null || string.IsNullOrWhiteSpace(answer.text) || answer.text.Length > 220) return false;
            foreach (char c in answer.text) if (char.IsControl(c)) return false;
            foreach (var choice in choices)
                if (choice.id == answer.choice_id && choice.action is "inspect" or "observe" or "watch" or "idle")
                { selected = choice; return true; }
            return false;
        }
        public static bool CanPursue(Vector3 player, Vector3 anchor, Vector3 target, float leash, PipOrder order)
            => Vector3.Distance(order == PipOrder.Guard ? anchor : player, target) <= leash;
        public static bool CanHint(bool active, bool visible, bool noticed, bool asked) => active && visible && (asked || !noticed);
        public static bool CanApply(int requestRevision, int currentRevision, bool working, bool available, bool fresh)
            => requestRevision == currentRevision && working && available && fresh;
    }
}
