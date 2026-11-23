import json,urllib.request,subprocess
from pathlib import Path
L=json.load(open('/home/teknetik/code/ao2-burnzones/meshy/character-feel-20260927/animation-library.json'))
D={a['action_id']:a for a in L}
H=Path(__file__).parent/'previews'
ids=[0,2,11,12,85,89,335,97,99,128,219,237,240,242,171,173,174,176,177,178,179,183,184,185,188,189,525,526,521,522,528,341,559,512]
strips=[]
for i in ids:
    if i not in D: continue
    f=H/f'{i}.gif'
    if not f.exists():
        try: f.write_bytes(urllib.request.urlopen(urllib.request.Request(D[i]['preview_url'],headers={'User-Agent':'Mozilla/5.0'}),timeout=40).read())
        except Exception as e: print(i,e);continue
    n=int(subprocess.check_output(['magick','identify','-format','%n\n',str(f)]).split()[0])
    sel=','.join(str(min(n-1,int(n*k/5))) for k in range(5))
    tmp=H/f's_{i}.png'
    subprocess.run(f"magick {f} -coalesce -delete 0--1 +delete 2>/dev/null; magick {f} -coalesce miff:- | magick 'miff:-[{sel}]' -resize 130x130 -background '#ddd' -alpha remove +append -gravity northwest -fill red -pointsize 13 -annotate +2+2 '{i} {D[i]['name']}' {tmp}",shell=True,check=True)
    strips.append(str(tmp))
subprocess.run(['magick','montage',*strips,'-tile','3x','-geometry','+3+3','/tmp/claude-1000/-home-teknetik--claude-spares-spare-LGMMeO/9e49eb8a-4337-4c5e-91cb-d4323e4ab608/scratchpad/ref.png'])
