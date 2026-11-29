"""Stable signed volumes for tiny parts authored 60–80 m from the Blender origin.

The shared audit's Vector.dot/cross uses single precision and cancelled the volume of
correctly wound cloth pegs. Retain every audit check; calculate the same signed volume
around each component's centroid in double precision. Negative volumes remain errors.
The shared skill file is not modified.
"""
import math
def install(audit):
    original=audit._islands
    def islands(bm,flip):
        parts=original(bm,flip)
        for part in parts:
            if not part['closed']:continue
            coords=part['coords'];center=[math.fsum(float(v[k]) for v in coords)/len(coords) for k in range(3)]
            relative=[[float(v[k])-center[k] for k in range(3)] for v in coords];terms=[]
            for ids in part['polys']:
                a=relative[ids[0]]
                for i in range(1,len(ids)-1):
                    b,c=relative[ids[i]],relative[ids[i+1]]
                    terms.append((a[0]*(b[1]*c[2]-b[2]*c[1])+a[1]*(b[2]*c[0]-b[0]*c[2])+a[2]*(b[0]*c[1]-b[1]*c[0]))/6)
            part['volume']=math.fsum(terms)*flip
        return parts
    audit._islands=islands
