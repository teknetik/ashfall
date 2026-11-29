"""Reuse every checkpoint assertion with the current city-loop harness and explicit startup focus.

The September city_loop_check.py subprocess is retired by the Ashfall interface.
This scoped adapter changes only that test entry point, menu focus and private HOME;
range progression, dialogue, inventory deltas, movement and log assertions remain intact.
"""
import os
from pathlib import Path
from showcase_qa import qa

source=Path(__file__).with_name('check_checkpoint.py')
text=source.read_text()
old="ROOT/'tools/city_loop_check.py'"
assert text.count(old)==1,'Checkpoint harness changed; review the adapter'
text=text.replace(old,"ROOT/'tools/check_residential_city_loop.py'")
old="   await tap('Return')\n"
assert text.count(old)==1,'Checkpoint startup changed; review the adapter'
text=text.replace(old,"   qa.use(OUT);qa.release_all();qa.activate('start-game')\n")
folder=Path(os.environ['ATHEN_OUT'])/'home';folder.mkdir(parents=True,exist_ok=True)
os.environ['HOME']=str(folder)
exec(compile(text,str(source),'exec'),dict(__file__=str(source),__name__='__main__',qa=qa))
