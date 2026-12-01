using UnityEngine;

namespace AthenHill
{
    [CreateAssetMenu(menuName = "Athen Hill/Pip companion tuning")]
    public sealed class PipCompanionProfile : ScriptableObject
    {
        [Header("Movement and sensing")]
        [Min(.1f)] public float sightRange = 12, guardRadius = 8, attackLeash = 14;
        [Min(.1f)] public float commandRange = 24, inspectSeconds = 4;
        [Header("Maintenance pulse")]
        [Min(.1f)] public float pulseRange = 2.6f, pulseCooldown = 6, pulseDamage = 10, stunSeconds = .8f;
        [Header("Observations")]
        [Min(1)] public float observationInterval = 35, lingerSeconds = 14, onlineRetrySeconds = 45;
        [Header("Voice")]
        public TextAsset localLines;
        [Range(0,1)] public float speechVolume = .85f;
    }
}
