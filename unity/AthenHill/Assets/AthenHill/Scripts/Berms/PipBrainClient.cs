using System;
using System.Collections;
using System.IO;
using System.Text;
using UnityEngine;
using UnityEngine.Networking;

namespace AthenHill
{
    /// Talks only to the user's private loopback helper. Provider credentials never enter the player.
    public sealed class PipBrainClient : IDisposable
    {
        [Serializable] sealed class Link { public string endpoint, token; }
        UnityWebRequest pending;
        static bool launchAttempted;
        public static void EnsureLocalHelper()
        {
            if (launchAttempted) return;
            launchAttempted = true;
            if (Array.IndexOf(Environment.GetCommandLineArgs(), "--athen-qa") >= 0) return;
            string helper = Path.Combine(Application.streamingAssetsPath, "PipCompanion", "pip_companion_bridge.py");
            if (!File.Exists(helper) || !File.Exists("/usr/bin/systemd-run") || !File.Exists("/usr/bin/op")) return;
            try
            {
                // Fixed local helper only. No model output, game text or credential is part of this command.
                var info = new System.Diagnostics.ProcessStartInfo("/usr/bin/systemd-run")
                {
                    Arguments = "--user --unit=ward-pip-companion --collect -p MemoryMax=256M -p MemorySwapMax=128M /usr/bin/python3 \""
                        + helper.Replace("\\", "\\\\").Replace("\"", "\\\"") + "\" serve",
                    UseShellExecute = false, CreateNoWindow = true, RedirectStandardOutput = true, RedirectStandardError = true
                };
                using var process = System.Diagnostics.Process.Start(info);
            }
            catch (Exception e) when (e is System.ComponentModel.Win32Exception || e is InvalidOperationException) { }
        }
        public static bool TryRequest(string route, string json, out UnityWebRequest request)
        {
            request = null;
            try
            {
                string path = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.UserProfile),
                    ".local/state/ward-programme/pip-companion-20261130/bridge.json");
                if (!File.Exists(path)) return false;
                var link = JsonUtility.FromJson<Link>(File.ReadAllText(path));
                if (link == null || link.endpoint != "http://127.0.0.1:18094" || string.IsNullOrEmpty(link.token)) return false;
                request = new UnityWebRequest(link.endpoint + route, "POST")
                { uploadHandler = new UploadHandlerRaw(Encoding.UTF8.GetBytes(json)), downloadHandler = new DownloadHandlerBuffer(), timeout = 8 };
                request.SetRequestHeader("Content-Type", "application/json");
                request.SetRequestHeader("Authorization", "Bearer " + link.token);
                return true;
            }
            catch (Exception e) when (e is IOException || e is UnauthorizedAccessException || e is ArgumentException)
            { request?.Dispose(); request = null; return false; }
        }
        public IEnumerator Decide(PipBrainRequest body, Action<PipBrainAnswer> completed)
        {
            if (!TryRequest("/decide", JsonUtility.ToJson(body), out pending)) { completed(null); yield break; }
            var request = pending;
            yield return request.SendWebRequest();
            PipBrainAnswer answer = null;
            if (request.result == UnityWebRequest.Result.Success && request.downloadHandler.data.Length <= 4000)
                try { answer = JsonUtility.FromJson<PipBrainAnswer>(request.downloadHandler.text); }
                catch (ArgumentException) { }
            if (pending == request) pending = null;
            request.Dispose(); completed(answer);
        }
        public void Cancel() { if (pending != null) { pending.Abort(); pending.Dispose(); pending = null; } }
        public void Dispose() => Cancel();
    }
}
