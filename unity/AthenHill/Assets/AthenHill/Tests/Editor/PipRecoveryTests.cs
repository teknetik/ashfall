using System.Collections.Generic;
using NUnit.Framework;
using static AthenHill.PipRecoveryProgress;

namespace AthenHill.Tests
{
    public class PipRecoveryTests
    {
        static bool Record(HashSet<string> flags, string id) =>
            TryRecord(flags, id, receipt => Assert.That(flags.Add(receipt), Is.True));

        [Test]
        public void AnOldSaveCanMeetAndStabilisePipBeforeFreight()
        {
            var flags = new HashSet<string> { "freight:first_water" };
            Assert.That(Record(flags, Spindle), Is.False);
            Assert.That(Record(flags, Met), Is.False);
            foreach (var receipt in new[] { Heard, Met, Brush, Stable })
                Assert.That(Record(flags, receipt), Is.True, receipt);
            Assert.That(Record(flags, Loaded), Is.False);
            Assert.That(Record(flags, Delivered), Is.False);
            Assert.That(flags.Contains("freight:first_water"), Is.True);
        }

        [Test]
        public void LoadingNeedsThePaidReceiptAndTheFieldRepairInEitherOrder()
        {
            var flags = new HashSet<string>();
            var freight = new KaraveenCargoProgress(flags);
            Assert.That(freight.TryAccept(), Is.True);
            for (int i = 0; i < 3; i++) { freight.TryLoad(i); freight.TryUnload(i); }
            Assert.That(freight.TryPay(() => true), Is.True);
            Assert.That(Record(flags, Loaded), Is.False);
            foreach (var receipt in new[] { Heard, Met, Brush, Stable, Loaded })
                Assert.That(Record(flags, receipt), Is.True);
            Assert.That(freight.LoadedCount, Is.Zero);
            Assert.That(freight.DeliveredCount, Is.EqualTo(3));
            Assert.That(freight.TryPay(() => throw new System.Exception("Repeat payment")), Is.False);
        }

        [Test]
        public void ContinueAtEveryReceiptCannotDuplicateTheLoadOrUnlockALinkEarly()
        {
            var flags = new HashSet<string> { KaraveenCargoProgress.PaidFlag };
            foreach (var receipt in new[] { Heard, Met, Brush, Stable, Loaded, Delivered, Spindle, Repaired, Trusted })
            {
                if (receipt != Trusted) Assert.That(Record(flags, Trusted), Is.False);
                Assert.That(Record(flags, receipt), Is.True, receipt);
                flags = new HashSet<string>(flags);
                Assert.That(Record(flags, receipt), Is.False, receipt);
            }
            Assert.That(Record(flags, "freight:first_caravan"), Is.False);
            Assert.That(flags.Count, Is.EqualTo(10));
        }
    }
}
