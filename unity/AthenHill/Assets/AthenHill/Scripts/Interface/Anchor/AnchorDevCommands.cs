#if UNITY_EDITOR || DEBUG
using System;
using System.Collections.Generic;
using System.IO;
using Newtonsoft.Json.Linq;

namespace AthenHill
{
    /// Development-bridge operations for tuning the Anchor rig in a running player (24 Nov 2026):
    ///   dev.anchor.set {key, value}   any AnchorTuning field by name; value is a number, or an array of 2, 3 or 4
    ///                                 numbers for Vector2, Vector3 and Color fields (bools take 0 or 1)
    ///   dev.anchor.dump               writes the current tuning as anchor-tuning.json into the QA folder
    /// Development players only, like every dev.* command. Tuning is presentation, not game state: no Dev notice is
    /// posted, so captures stay clean.
    public static class AnchorDevCommands
    {
        public static DevBridgeCommands.Result Execute(string action, JObject command, GameSession session)
        {
            var anchor = AnchorController.Current;
            if (!anchor || anchor.Tuning == null) return DevBridgeCommands.Result.Fail("unavailable", "No Anchor rig in this scene.");
            switch (action)
            {
                case "dev.anchor.set":
                {
                    var key = command["key"]?.Type == JTokenType.String ? (string)command["key"] : null;
                    if (string.IsNullOrEmpty(key)) return DevBridgeCommands.Result.Fail("invalid_argument", "key must be the name of an AnchorTuning field.");
                    if (!ReadNumbers(command["value"], out var values))
                        return DevBridgeCommands.Result.Fail("invalid_argument", "value must be a number or an array of numbers.");
                    if (!anchor.Tuning.TrySet(key, values, out var error)) return DevBridgeCommands.Result.Fail("invalid_argument", error);
                    return DevBridgeCommands.Result.Ok();
                }
                case "dev.anchor.dump":
                {
                    if (string.IsNullOrEmpty(AnchorQa.Folder)) return DevBridgeCommands.Result.Fail("unavailable", "No QA folder.");
                    var path = Path.Combine(AnchorQa.Folder, "anchor-tuning.json");
                    File.WriteAllText(path + ".tmp", anchor.Tuning.ToJson());
                    if (File.Exists(path)) File.Replace(path + ".tmp", path, null); else File.Move(path + ".tmp", path);
                    return DevBridgeCommands.Result.Ok();
                }
            }
            return DevBridgeCommands.Result.Fail("unknown_action", "Unknown dev.anchor operation.");
        }

        static bool ReadNumbers(JToken token, out float[] values)
        {
            values = null;
            if (token == null) return false;
            var list = new List<float>();
            if (token.Type == JTokenType.Float || token.Type == JTokenType.Integer || token.Type == JTokenType.Boolean)
                list.Add(Number(token));
            else if (token is JArray array && array.Count >= 1 && array.Count <= 4)
            {
                foreach (var item in array)
                {
                    if (item.Type != JTokenType.Float && item.Type != JTokenType.Integer) return false;
                    list.Add(Number(item));
                }
            }
            else return false;
            values = list.ToArray();
            return true;
        }

        static float Number(JToken token)
        {
            try { return token.Type == JTokenType.Boolean ? ((bool)token ? 1 : 0) : (float)token; }
            catch (Exception e) when (e is OverflowException || e is ArgumentException) { return float.NaN; }
        }
    }
}
#endif
