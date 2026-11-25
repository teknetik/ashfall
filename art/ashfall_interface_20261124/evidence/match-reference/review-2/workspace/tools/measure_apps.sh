#!/bin/bash
# Lettering under 12 px and outline clipping for each application frame at 1080p (inv4b captures, then shot5's four).
T=$(dirname "$0")
INV=$(cd "$T/../../../inventory/captures" && pwd)
S5=/home/teknetik/.local/state/ward-programme/ashfall-interface-20261124/native/shot-check3/run
for a in equipment implants stats craft map journal diagnostics assistant; do
  echo "== app-$a (inv4b)"
  python3 "$T/measure.py" "$INV/1300-app-$a-layout.json" 1920 1080 "$INV/1300-app-$a-anchor.json" | grep -v "fs  1.0" | head -25
done
for n in 07-lattice 08-journal 09-map 10-slate; do
  echo "== s5 $n"
  python3 "$T/measure.py" "$S5/1300-$n-layout.json" 1920 1080 | grep -v "fs  1.0" | head -25
done
