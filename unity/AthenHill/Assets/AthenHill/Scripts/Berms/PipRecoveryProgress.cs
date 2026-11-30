using System;
using System.Collections.Generic;

namespace AthenHill
{
    // Receipts are monotonic city flags. In-hand movement only commits at the
    // animation's release frame. The freight job keeps its own cargo and payment.
    public static class PipRecoveryProgress
    {
        public const string Heard = "robot:pip:heard", Met = "robot:pip:met", Brush = "robot:pip:brush",
            Stable = "robot:pip:stable", Loaded = "robot:pip:loaded", Delivered = "robot:pip:delivered",
            Spindle = "robot:pip:spindle", Repaired = "robot:pip:repaired", Trusted = "robot:pip:trusted", Link = "pip_link";

        public static bool TryRecord(ISet<string> flags, string receipt, Action<string> record)
        {
            if (flags.Contains(receipt)) return false;
            bool ready = receipt switch
            {
                Heard => true,
                Met => flags.Contains(Heard),
                Brush => flags.Contains(Met),
                Stable => flags.Contains(Brush),
                Loaded => flags.Contains(Stable) && flags.Contains(KaraveenCargoProgress.PaidFlag),
                Delivered => flags.Contains(Loaded),
                Spindle => flags.Contains(Delivered),
                Repaired => flags.Contains(Spindle),
                Trusted => flags.Contains(Repaired),
                _ => false
            };
            if (ready) record(receipt);
            return ready;
        }
    }
}
