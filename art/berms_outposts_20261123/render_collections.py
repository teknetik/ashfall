"""Render framed thumbnails for the Blender Asset Browser from a source file."""
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector


def render(blend,destination):
    bpy.ops.wm.open_mainfile(filepath=str(blend))
    scene=bpy.context.scene
    kits=[col for col in scene.collection.children if col.asset_data]
    scene.render.engine="CYCLES"
    scene.cycles.device="CPU"
    scene.cycles.samples=6
    scene.cycles.use_denoising=True
    scene.render.threads_mode="FIXED"
    scene.render.threads=4
    scene.render.resolution_x=800
    scene.render.resolution_y=500
    scene.render.resolution_percentage=100
    scene.render.image_settings.file_format="JPEG"
    scene.render.image_settings.quality=90
    world=bpy.data.worlds.new("Review sky")
    scene.world=world
    world.use_nodes=True
    sky=world.node_tree.nodes["Background"]
    sky.inputs[0].default_value=(.61,.76,1,1)
    sky.inputs[1].default_value=.72
    stage=bpy.data.collections.new("Review lighting")
    scene.collection.children.link(stage)
    bpy.context.view_layer.active_layer_collection=bpy.context.view_layer.layer_collection.children[stage.name]
    bpy.ops.object.light_add(type="SUN")
    sun=bpy.context.object
    sun.rotation_euler=(.54,-.63,-.21)
    sun.data.energy=3.6
    sun.data.angle=math.radians(4)
    bpy.ops.mesh.primitive_plane_add(size=800,location=(0,0,.015))
    sand=bpy.data.materials.new("Review ground")
    sand.use_nodes=True
    sand.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value=(.47,.34,.23,1)
    bpy.context.object.data.materials.append(sand)
    bpy.ops.object.camera_add()
    cam=bpy.context.object
    scene.camera=cam
    cam.data.lens=46
    eye=Vector((.57,-.86,.41)).normalized()
    rotation=(-eye).to_track_quat("-Z","Y")
    right=rotation@Vector((1,0,0));up=rotation@Vector((0,1,0))
    tan_x=cam.data.sensor_width/(2*cam.data.lens)
    tan_y=tan_x*scene.render.resolution_y/scene.render.resolution_x
    destination.mkdir(parents=True,exist_ok=True)
    for col in kits:
        for other in kits: other.hide_render=other!=col
        corners=[o.matrix_world@Vector(v) for o in col.all_objects
                 if o.type in {"MESH","FONT","CURVE"} for v in o.bound_box]
        for point in corners: point.z=max(point.z,.015)
        lo=Vector(tuple(min(p[i] for p in corners) for i in range(3)))
        hi=Vector(tuple(max(p[i] for p in corners) for i in range(3)))
        target=(lo+hi)*.5
        distance=max((p-target).dot(eye)+1.12*max(abs((p-target).dot(right))/tan_x,
            abs((p-target).dot(up))/tan_y) for p in corners)
        cam.location=target+eye*distance
        cam.rotation_euler=rotation.to_euler()
        scene.render.filepath=str(destination/(col.name+".jpg"))
        bpy.ops.render.render(write_still=True)


if __name__=="__main__":
    args=sys.argv[sys.argv.index("--")+1:]
    for name in args:
        blend=Path(name).resolve()
        render(blend,blend.parents[2]/"unity/evidence/berms-outposts/20261123/blender")
