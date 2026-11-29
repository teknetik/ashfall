"""Keep the existing city/range assertions, with explicit private quality and a readonly saved-population census."""
import os
from pathlib import Path
import interface_qa as I
qa=I.qa
source=Path(__file__).with_name('check_checkpoint.py')
text=source.read_text()
old="ROOT/'tools/city_loop_check.py'";assert text.count(old)==1
text=text.replace(old,"ROOT/'tools/check_residential_city_loop.py'")
old="   await tap('Return')\n";assert text.count(old)==1
text=text.replace(old,"   qa.use(OUT);qa.cmd('setActive',prefix='Texture streaming probe',active=False);qa.release_all();qa.activate('start-game')\n")
old=" video=json.loads((ROOT/'evidence/courtyard/20260908/after-native/settings.json').read_text())['video']\n";assert text.count(old)==1
text=text.replace(old,old+" video.update(textureLimit=int(os.environ.get('KGR_QA_TEXTURE_LIMIT','2')),renderPercent=int(os.environ.get('WARD_QA_RENDER_PERCENT','67')))\n")
old="   assert snap()['session']['state']=='Play'\n";assert text.count(old)==1
text=text.replace(old,old+"   await cmd(action='populationSnapshot')\n   population=json.loads((OUT/'population.json').read_text())\n   assert population['actual']==50 and population['activeAuthored']==29,population\n   shutil.copyfile(OUT/'population.json',OUT/'normal-population-start.json')\n")
old="   report['passed']=True\n";assert text.count(old)==1
text=text.replace(old,"   await cmd(action='populationSnapshot')\n   population=json.loads((OUT/'population.json').read_text())\n   assert population['actual']==50 and population['activeAuthored']==29,population\n   shutil.copyfile(OUT/'population.json',OUT/'normal-population-end.json')\n   report['checks'].append('Ordinary saved50-person population retained through range and city checks')\n"+old)
folder=Path(os.environ['ATHEN_OUT'])/'home';folder.mkdir(parents=True,exist_ok=True);os.environ['HOME']=str(folder)
exec(compile(text,str(source),'exec'),dict(__file__=str(source),__name__='__main__',qa=qa))
