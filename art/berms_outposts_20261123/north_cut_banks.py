"""Sinuous paired sandstone banks above the dry floor outside the North Dunes photo camp."""
import math
import bpy
import author as kit
from author import part

rock="BO_WindCutBeds"
if rock not in kit.mats:
    kit.mats[rock]=bpy.data.materials.new(rock)
    kit.mats[rock].diffuse_color=(.58,.36,.23,1)


def spine(y):
    return 1.24*math.sin(.407*y)+.45*math.sin(.79*y+.45)


def sandstone_bank(side):
    # One closed section follows the river face upward, over the crest, then down the outer backslope.
    # Rock retreats into the bank as it weathers. The shoulders roll below the crest and meet the ground.
    kit.kit["collision_ratio"]=.18
    n=104;wall_steps=27;back_steps=18
    vs=[];uv=[];faces=[]
    profiles=[]
    for i in range(n+1):
        t=i/n;envelope=math.sin(math.pi*(.003+.994*t))**.67
        y=(t-.5)*(19.7 if side>0 else 17.9)+(.9 if side<0 else 0)
        shoulder=.61+.27*math.sin(y*.422+side)+.15*math.cos(.83*y+1.35*side)
        height=(.25+envelope*(4.58+2.33*shoulder+.46*math.sin(1.16*y+.7*side)))*(1 if side>0 else .79)
        back_ribs=math.pow(.5+.5*math.cos(1.12*y+.90*side),2.9)
        breadth=(.58+envelope*(3.80+1.10*math.cos(y*.51+side)+1.97*back_ribs))
        centre=spine(y)
        gap=1.16+.24*math.sin(.52*y+side*.62)+.76*(1-envelope)
        drift=.36*math.sin(y*.66+.6*side)+.15*math.cos(1.23*y-side)
        row=[]
        for j in range(wall_steps+1):
            h=j/wall_steps
            z=-.48+(height+.48)*h
            # Deep hollows alternate with steep standing ribs. The crest leans part-way over two coves.
            flute=.5+.5*math.cos(1.14*y+1.26*side+4.35*h+1.17*math.sin(3.06*h+.68*y))
            erosion=1.54*flute**1.5*math.sin(math.pi*h)**.75
            rib=.206*math.sin(.98*y+side+2.2*h)+.082*math.sin(1.84*y-5*h+.7*side)
            shelf=.073*math.sin(z*7.20+.45*math.sin(.51*y)+.3*side)+.026*math.cos(z*16+.28*y)
            retreat=.15+.38*h+.49*math.sin(math.pi*h)+erosion+h*.24*drift+rib+shelf
            x=centre+side*(gap+retreat)
            bend=y+.25*h*math.sin(.45*y+.8*side)
            row.append((x,bend,z))
        topx,topy,_=row[-1]
        for j in range(1,back_steps+1):
            h=j/back_steps
            x=topx+side*breadth*h
            z=-.49+(height+.49)*(1-h**1.56)**.84
            z+=math.sin(math.pi*h)*(.23*math.sin(.65*y+2.11*h+side)+.13*math.cos(y*.95+3*h)+.86*(back_ribs-.41))
            swing=.78*math.sin(math.pi*h)*math.sin(.67*y+side)
            row.append((x,topy+swing,z))
        profiles.append(row)
    stride=len(profiles[0]);vs=[v for row in profiles for v in row]
    for row in profiles:
        for j,(x,y,z) in enumerate(row):
            # UV follows the distance over the top so the beds flatten across its weathered outer face.
            u=.112*y+.037*x
            v=z*.304+.073*math.sin(.34*y+side*.73)+.014*y+.010*x
            uv.append((u,v))
    for i in range(n):
        for j in range(stride-1):
            q=i*stride+j
            face=(q,q+1,q+1+stride,q+stride)
            faces.append(face if side>0 else face[::-1])
        q=i*stride
        face=(q+stride-1,q,q+stride,q+stride*2-1)
        faces.append(face if side>0 else face[::-1])
    # The terminal beds run down into a cobbled apron; cap their small remaining cross sections.
    for i in (0,n):
        base=i*stride
        mid=tuple(sum(v[k] for v in profiles[i])/stride for k in range(3))
        tip=len(vs);vs.append((mid[0],mid[1]+(-.40 if i==0 else .40),mid[2]-.27))
        uv.append((.109*mid[1],.304*mid[2]))
        for j in range(stride):
            face=(base+(j+1)%stride,base+j,tip)
            faces.append(face if (i==0)==(side>0) else face[::-1])
    o=part("Undercut and cross-bedded face",vs,faces,rock,collision=True,smooth=True)
    for l in o.data.loops:o.data.uv_layers.active.data[l.index].uv=uv[l.vertex_index]


def east_bank():sandstone_bank(1)
def west_bank():sandstone_bank(-1)
