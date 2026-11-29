"""Population trial adapter: retain every city/range assertion with explicit private texture setting.

The September city_loop_check.py subprocess is retired by the Ashfall interface.
This scoped adapter changes only that test entry point, menu focus and private HOME;
range progression, dialogue, inventory deltas, movement and log assertions remain intact.
"""
import os
from pathlib import Path
from showcase_qa import qa

source=Path(__file__).with_name('check_checkpoint.py')
text=source.read_text()
# The checkpoint uses direct Popen rather than qa.launch, so its private video
# preferences need the same explicit texture limit as the child city-loop run.
old=" video=json.loads((ROOT/'evidence/courtyard/20260908/after-native/settings.json').read_text())['video']"
assert text.count(old)==1,'Checkpoint private video setup changed'
text=text.replace(old,old+"\n video['textureLimit']=int(os.environ.get('POPULATION_TEXTURE_LIMIT','0'))")
old="   assert (snap()['width'],snap()['height'])==(1920,1080),snap()"
assert text.count(old)==1,'Checkpoint resolution assertion changed'
text=text.replace(old,old+"\n   await cmd(action='settingsSnapshot')\n   assert json.loads((OUT/'settings.json').read_text())['textureLimit']==int(os.environ.get('POPULATION_TEXTURE_LIMIT','0'))")
old="ROOT/'tools/city_loop_check.py'"
assert text.count(old)==1,'Checkpoint harness changed; review the adapter'
text=text.replace(old,"ROOT/'tools/check_residential_city_loop.py'")
old="   await tap('Return')\n"
assert text.count(old)==1,'Checkpoint startup changed; review the adapter'
text=text.replace(old,"   qa.use(OUT);qa.release_all();qa.activate('start-game')\n")
# Run the inherited assertions with the tested crowd actually present.
# Separate IPC fixture establishes the population; gameplay assertions/input remain unchanged.
old="   assert snap()['session']['state']=='Play'"
assert text.count(old)==1,'Checkpoint Play assertion changed'
text=text.replace(old,old+"\n   from check_ward_population import population\n   crowd=population('set',total=100)\n   assert crowd['actual']==100 and crowd['added']==79,crowd\n   (OUT/'population-regression-start.json').write_text(json.dumps(crowd,indent=2))")
old="   report['passed']=True"
assert text.count(old)==1,'Checkpoint completion changed'
text=text.replace(old,"   crowd=population('snapshot')\n   assert crowd['actual']==100 and crowd['activeRoutines']==79,crowd\n   (OUT/'population-regression-end.json').write_text(json.dumps(crowd,indent=2))\n"+old)
folder=Path(os.environ['ATHEN_OUT'])/'home';folder.mkdir(parents=True,exist_ok=True)
os.environ['HOME']=str(folder)
exec(compile(text,str(source),'exec'),dict(__file__=str(source),__name__='__main__',qa=qa))
