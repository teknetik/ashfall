"""Four exposed fossil wood specimens off the western relay road."""
import sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import author as kit
from fossil_wood import fallen_bole,standing_stump,broken_round,quartz_knot

if __name__=="__main__":
    kit.build_collection([("SilicifiedBole",fallen_bole),("ButtressedFossilStump",standing_stump),
                          ("RadialStoneRound",broken_round),("QuartzBranchHollow",quartz_knot)],
                         HERE/"WesternFossilWash.blend",Path(sys.argv[-1]) if "--" in sys.argv else kit.OUT)
