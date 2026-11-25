using UnityEngine;

namespace AthenHill
{
    /// Optional tuning asset for the Anchor rig. Put one at Resources/Interface/AnchorTuning (a Resources path, so it
    /// ships) to override the defaults written in <see cref="AnchorTuning"/>. Without it the code defaults apply.
    [CreateAssetMenu(menuName = "Ashfall/Anchor tuning", fileName = "AnchorTuning")]
    public class AnchorTuningAsset : ScriptableObject
    {
        public AnchorTuning tuning = new AnchorTuning();
    }
}
