"""A walk between the North Dunes sandstone banks, beneath the wedged chockstone."""
import sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import author as kit
from north_cut_banks import east_bank,west_bank
from cut_chock import suspended_slab,spill

if __name__=="__main__":
    kit.build_collection([("WindCutEastBank",east_bank),("WindCutWestBank",west_bank),
                          ("WedgedChockstone",suspended_slab),("CutBedfall",spill)],
                         HERE/"NorthDunesCut.blend",Path(sys.argv[-1]) if "--" in sys.argv else kit.OUT)
