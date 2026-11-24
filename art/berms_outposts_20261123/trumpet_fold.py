"""Fold a flared trumpet into its spiralled daytime bud in Blender."""
import math
from mathutils import Quaternion, Vector


def folded_bud(obj, origin, direction):
    origin=Vector(origin)
    axis=Vector(direction).normalized()
    obj.shape_key_add(name="Open flower")
    closed=obj.shape_key_add(name="Daytime bud")
    for vertex,target in zip(obj.data.vertices,closed.data):
        point=vertex.co-origin
        height=point.dot(axis)
        radial=point-axis*height
        t=min(1,max(0,(point.length-.025)/.20))
        t=t*t*(3-2*t)
        # Preserve the petal length as the lip draws up around the central anthers.
        narrow=1-.93*t
        lifted=math.sqrt(max(0,height*height+radial.length_squared*(1-narrow*narrow)))
        rolled=Quaternion(axis,math.radians(56)*t) @ radial
        target.co=origin+axis*lifted+narrow*rolled
    closed.value=0.0
    obj.active_shape_key_index=0
