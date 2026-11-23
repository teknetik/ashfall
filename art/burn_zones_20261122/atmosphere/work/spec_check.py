"""Run the builder's own spec classes and its value conversions over effects.json, without Unity.

Compiles the Spec classes cut out of Editor/BurnFxBuilder20261122.cs against the Editor's .NET runtime and the
project's Newtonsoft, so an unknown key, a wrong type or a missing reference fails here and not in the Editor.
"""
import glob
import os
import re
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4] / 'unity/AthenHill'
EDITOR = Path.home() / 'Unity/Hub/Editor/6000.6.0f1/Editor/Data'
builder = (ROOT / 'Assets/AthenHill/Editor/BurnFxBuilder20261122.cs').read_text()
classes = re.search(r'#pragma warning disable 0649.*?\n(.*?)#pragma warning restore 0649', builder, re.S).group(1)
main = '''
using System; using System.IO; using System.Linq; using System.Globalization; using System.Collections.Generic; using Newtonsoft.Json;
class Program {
''' + classes + '''
static int Main(string[] a) {
  var root = a[0];
  var s = JsonConvert.DeserializeObject<Spec>(File.ReadAllText(root + "/Art/BurnZones/Atmosphere/effects.json"),
      new JsonSerializerSettings { MissingMemberHandling = MissingMemberHandling.Error });
  int bad = 0, layers = 0; Action<string> fail = m => { bad++; Console.WriteLine("  " + m); };
  foreach (var m in s.materials) {
    string shader = root + "/Shaders/BurnZones/" + m.Value.shader + ".shader";
    if (!File.Exists(shader)) { fail(m.Key + ": no shader"); continue; }
    string source = File.ReadAllText(shader) + File.ReadAllText(root + "/Shaders/BurnZones/BurnCommon.hlsl");
    var names = (m.Value.colors?.Keys.ToList() ?? new List<string>()).Concat(m.Value.floats?.Keys.ToList() ?? new List<string>());
    foreach (var p in names) if (!source.Contains(p + "(")) fail(m.Key + ": shader has no " + p);
    if (!File.Exists(root + "/Art/BurnZones/Atmosphere/Textures/Burn_" + m.Value.texture + ".png")) fail(m.Key + ": no texture");
  }
  foreach (var e in s.effects) foreach (var l in e.Value.layers) {
    layers++; string at = e.Key + "/" + l.name;
    if (!s.materials.ContainsKey(l.mat)) fail(at + ": no material");
    if (l.max <= 0 || l.life == null || l.speed == null || l.size == null || l.shape == null) fail(at + ": incomplete");
    if (l.vel != null && l.vel.Length != 6) fail(at + ": vel needs six values");
    if (l.fade != null) {
      if (l.fade.Length > 8) fail(at + ": gradient keys");
      foreach (var k in l.fade) {
        Convert.ToSingle(k[0], CultureInfo.InvariantCulture); Convert.ToSingle(k[2], CultureInfo.InvariantCulture);
        if (!Convert.ToString(k[1]).StartsWith("#")) fail(at + ": colour");
      }
    }
    if (l.bursts != null) foreach (var b in l.bursts) if (b.Length != 2 || b[0] > (e.Value.duration > 0 ? e.Value.duration : 5)) fail(at + ": burst outside the duration");
  }
  foreach (var n in new[] { NAMES }) if (!File.Exists(root + "/Audio/BurnZones/" + n + ".wav")) fail("no sound " + n);
  if (!new[] { EFFECTS }.OrderBy(x => x).SequenceEqual(s.effects.Keys.OrderBy(x => x))) fail("effect names differ from the builder");
  Console.WriteLine("spec: {0} materials, {1} effects, {2} layers, {3} problems", s.materials.Count, s.effects.Count, layers, bad);
  return bad == 0 ? 0 : 1;
} }
'''
for token, field in (('NAMES', 'SoundNames'), ('EFFECTS', 'EffectNames')):
    main = main.replace(token, re.search(field + r' =\s*\{(.*?)\};', builder, re.S).group(1))
dotnet = EDITOR / 'NetCoreRuntime/dotnet'
shared = sorted((EDITOR / 'NetCoreRuntime/shared/Microsoft.NETCore.App').iterdir())[-1]
csc = glob.glob(str(EDITOR / 'DotNetSdk/sdk/*/Roslyn/bincore/csc.dll'))[0]
newtonsoft = glob.glob(str(ROOT / 'Library/PackageCache/com.unity.nuget.newtonsoft-json@*/Runtime/Newtonsoft.Json.dll'))[0]
with tempfile.TemporaryDirectory(prefix='burn-spec-') as tmp:
    src, out = os.path.join(tmp, 'check.cs'), os.path.join(tmp, 'check.dll')
    Path(src).write_text(main)
    refs = []
    for dll in glob.glob(str(shared / '*.dll')):
        if os.path.basename(dll).startswith(('System.', 'netstandard', 'mscorlib')) and not dll.endswith('.Native.dll'):
            refs.append('-r:' + dll)
    r = subprocess.run([str(dotnet), csc, '-nologo', '-nowarn:0649,1701,1702', '-out:' + out, '-r:' + newtonsoft, src] + refs, capture_output=True, text=True)
    if r.returncode:
        raise SystemExit(r.stdout[-3000:] + r.stderr[-1000:])
    Path(out[:-3] + 'runtimeconfig.json').write_text('{"runtimeOptions":{"framework":{"name":"Microsoft.NETCore.App","version":"%s"}}}' % shared.name)
    Path(tmp, 'Newtonsoft.Json.dll').write_bytes(Path(newtonsoft).read_bytes())
    raise SystemExit(subprocess.run([str(dotnet), out, str(ROOT / 'Assets/AthenHill')]).returncode)
