#!/usr/bin/env python3
"""Armour phase 3 step 3: the runtime changes a second and third bench in one scene need (23 Nov 2026).

  python3 art/armour_crafting_20261122/phase3/step3/runtime.py [--root REPO_OR_COPY] [--check]

Until now the scene held one AssemblySession (Brann's). Torr's armour bench adds two more at one table (the vest job and
the plate repair), and four places assumed there is only one:

1. AssemblySession.Start set CraftingSession.AssemblyOpener and so replaced the opener of every bench started before it.
   Each session now keeps the opener it found and passes on what is not its own (station and recipe), so whichever bench
   starts last, every bench still opens.
2. AssemblySession.Update opened the job whenever the game was in Assembly at its station. Two jobs share
   station_armour_bench, so the job opens only for the recipe the game asked for (GameSession.ActiveAssemblyRecipe).
3. AssemblySession.Current (AssemblyQa snapshot and dev.assembly, BenchTutor) was whichever session was enabled last.
   A `secondary` session (the armour benches) takes it only when its job opens; Brann's keeps it otherwise, so the
   Steady Hands checks and dev.assembly.open still find Brann's bench first. Every session takes it on open.
4. BenchTutor (Brann's guided first job) drove whatever Current was, and BenchLook (the Steady Hands bench's look)
   took the first AssemblyBench it found. Both now name the station they belong to, defaulting to Brann's
   (station_field_fabricator), so the scene's existing components keep their behaviour without a scene change.

Also: two jobs laid out on one table. `sharesTable` hides the other job's parts while this one is open, and
`partsOnlyWhenOpen` shows a job's parts only while it is open (the plate repair). Brann's bench sets neither.

Idempotent; stops before writing anything if an anchor is not found exactly once.
"""
import argparse
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
A = 'unity/AthenHill/Assets/AthenHill/'

SESSION_FIELDS_OLD = '''        public AssemblyBench bench;
        [Tooltip("Found in the scene when empty.")] public GameSession session;
'''
SESSION_FIELDS_NEW = '''        public AssemblyBench bench;
        [Tooltip("Found in the scene when empty.")] public GameSession session;
        // armour phase 3 (23 Nov 2026): more than one bench in the scene
        [Tooltip("A second bench in the scene (Torr's armour bench). It becomes Current only when its job opens, so Brann's bench stays the one QA and the tutor find first.")] public bool secondary;
        [Tooltip("Another job laid out on the same table: its parts are hidden while this one is open.")] public AssemblySession sharesTable;
        [Tooltip("This job's parts are shown only while it is open (the second job on a shared table).")] public bool partsOnlyWhenOpen;
        bool partsHidden; readonly List<GameObject> hiddenParts = new List<GameObject>();
'''

ENABLE_OLD = '        void OnEnable() { Current = this; }\n'
ENABLE_NEW = '        void OnEnable() { if (!secondary || !Current) Current = this; }\n'

OPENER_OLD = '''            if (craft) craft.AssemblyOpener = (station, recipeId) =>
            {
                if (!station || station.stationId != bench.stationId || !bench.recipe || recipeId != Recipe.craftRecipeId) return false;
'''
OPENER_NEW = '''            if (!craft) return;
            // armour phase 3: other benches set their opener too; what is not this bench's goes on to the one before
            var previous = craft.AssemblyOpener;
            craft.AssemblyOpener = (station, recipeId) =>
            {
                if (!this || !bench || !station || station.stationId != bench.stationId || !bench.recipe || recipeId != Recipe.craftRecipeId)
                    return previous != null && previous(station, recipeId);
'''

WANT_OLD = '''            bool want = session.State == CityState.Assembly && session.ActiveStationId == bench.stationId;
            if (want && State == Phase.Closed) Open(AllowDetached);
'''
WANT_NEW = '''            // armour phase 3: two jobs share Torr's station, so the job opens only for the recipe the game asked for
            bool want = session.State == CityState.Assembly && session.ActiveStationId == bench.stationId
                && (!bench.recipe || string.IsNullOrEmpty(session.ActiveAssemblyRecipe) || session.ActiveAssemblyRecipe == Recipe.craftRecipeId);
            if (partsOnlyWhenOpen || sharesTable) ShowParts((!partsOnlyWhenOpen || want || State != Phase.Closed) && !(sharesTable && sharesTable.State != Phase.Closed));
            if (want && State == Phase.Closed) Open(AllowDetached);
'''

SHOW_ANCHOR = '''        // ------------------------------------------------------------------ opening and closing
'''
SHOW_NEW = '''        /// A second job on a shared table: hides or shows the bench's children (not its cameras or its surface point).
        /// Only what this hid is shown again, so a child the prefab keeps inactive stays inactive.
        void ShowParts(bool on)
        {
            if (!bench || on != partsHidden) return;
            if (!on)
            {
                foreach (Transform c in bench.transform)
                    if (c != bench.cameraRoot && c != bench.surface && c.gameObject.activeSelf) { c.gameObject.SetActive(false); hiddenParts.Add(c.gameObject); }
            }
            else
            {
                foreach (var g in hiddenParts) if (g) g.SetActive(true);
                hiddenParts.Clear();
            }
            partsHidden = !on;
        }

        // ------------------------------------------------------------------ opening and closing
'''

CURRENT_OLD = '            AllowDetached = false;\n            string blob = Link.Blob;'
CURRENT_NEW = '            AllowDetached = false; Current = this;   // armour phase 3: the open job is the one QA and the tutor see\n            string blob = Link.Blob;'

TUTOR_OLD = '        void Update() => Drive(AssemblySession.Current, Time.deltaTime);\n'
TUTOR_NEW = '''        [Tooltip("The station whose first job this tutor guides (Brann's workbench). Another bench's job, such as Torr's armour bench, is not his to talk through.")]
        public string stationId = "station_field_fabricator";
        void Update()
        {
            var s = AssemblySession.Current;
            Drive(s && s.bench && (string.IsNullOrEmpty(stationId) || s.bench.stationId == stationId) ? s : null, Time.deltaTime);
        }
'''

LOOK_OLD = '            bench = FindAnyObjectByType<AssemblyBench>(FindObjectsInactive.Include);\n'
LOOK_NEW = ('            // armour phase 3: the scene has more than one bench; this look belongs to Brann\'s\n'
            '            bench = string.IsNullOrEmpty(stationId) ? FindAnyObjectByType<AssemblyBench>(FindObjectsInactive.Include)\n'
            '                : Array.Find(FindObjectsByType<AssemblyBench>(FindObjectsInactive.Include, FindObjectsSortMode.None), b => b && b.stationId == stationId);\n')
LOOK_FIELD_OLD = '        void Start()\n        {\n            block = new MaterialPropertyBlock();\n'
LOOK_FIELD_NEW = ('        [Tooltip("The station of the bench this look belongs to (Brann\'s workbench).")]\n'
                  '        public string stationId = "station_field_fabricator";\n'
                  '        void Start()\n        {\n            block = new MaterialPropertyBlock();\n')

EDITS = {
    A + 'Scripts/Assembly/AssemblySession.cs': [
        (SESSION_FIELDS_OLD, SESSION_FIELDS_NEW),
        (ENABLE_OLD, ENABLE_NEW),
        (OPENER_OLD, OPENER_NEW),
        (WANT_OLD, WANT_NEW),
        (SHOW_ANCHOR, SHOW_NEW),
        (CURRENT_OLD, CURRENT_NEW),
    ],
    A + 'Scripts/Assembly/Tutor/BenchTutor.cs': [(TUTOR_OLD, TUTOR_NEW)],
    A + 'Scripts/BenchLook/BenchLook.cs': [(LOOK_FIELD_OLD, LOOK_FIELD_NEW), (LOOK_OLD, LOOK_NEW)],
}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--root', type=pathlib.Path, default=HERE.parents[3])
    ap.add_argument('--check', action='store_true')
    args = ap.parse_args()
    out, changed = {}, []
    for rel, pairs in EDITS.items():
        text = first = (args.root / rel).read_bytes().decode()
        for old, new in pairs:
            if text.count(new) == 1:
                continue
            if text.count(old) != 1:
                sys.exit('%s: expected text not found once: %r' % (rel, old[:100]))
            text = text.replace(old, new)
        if text != first:
            out[rel] = text
            changed.append(rel)
    for rel in changed:
        print(('would change ' if args.check else 'changed ') + rel)
    if args.check:
        sys.exit(1 if changed else 0)
    for rel in changed:
        (args.root / rel).write_bytes(out[rel].encode())
    print('%d file(s) changed' % len(changed))


if __name__ == '__main__':
    main()
