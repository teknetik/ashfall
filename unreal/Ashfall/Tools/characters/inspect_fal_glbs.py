"""Inspect downloaded FAL GLB meshes in headless Blender and render front+side previews.

Outputs:
  - /tmp/fal_inspect/report.json (bounds, tri counts, materials, textures)
  - /tmp/fal_inspect/<name>_front.png & <name>_side.png (Workbench renders with axes)

Run under unity.lock + systemd-run memory cap!
"""

import json
from pathlib import Path

import bpy
from mathutils import Vector


REPO_ROOT = Path(__file__).resolve().parents[4]
RAW_DIR = REPO_ROOT / "unreal/Ashfall/SourceArt/Characters/RawFAL"
OUT_DIR = Path("/home/teknetik/.gemini/antigravity/brain/b2be0495-79f9-4a0a-b4a3-845919379245/scratch/fal_inspect")


def clear_scene():
    bpy.ops.wm.read_homefile(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_WORKBENCH"
    scene.display.shading.light = "STUDIO"
    scene.display.shading.color_type = "TEXTURE"
    scene.render.resolution_x = 384
    scene.render.resolution_y = 384
    scene.render.image_settings.file_format = "PNG"
    return scene


def world_bbox(objs):
    mins = Vector((1e9, 1e9, 1e9))
    maxs = Vector((-1e9, -1e9, -1e9))
    for obj in objs:
        if obj.type != "MESH":
            continue
        for corner in obj.bound_box:
            wc = obj.matrix_world @ Vector(corner)
            mins.x = min(mins.x, wc.x)
            mins.y = min(mins.y, wc.y)
            mins.z = min(mins.z, wc.z)
            maxs.x = max(maxs.x, wc.x)
            maxs.y = max(maxs.y, wc.y)
            maxs.z = max(maxs.z, wc.z)
    return mins, maxs


def point_camera(cam, eye: Vector, target: Vector):
    cam.location = eye
    direction = target - eye
    cam.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    report = []
    glbs = sorted(RAW_DIR.glob("*.glb"))
    for glb in glbs:
        scene = clear_scene()
        bpy.ops.import_scene.gltf(filepath=str(glb))
        meshes = [o for o in scene.objects if o.type == "MESH"]
        tris = sum(sum(max(1, len(p.vertices) - 2) for p in m.data.polygons) for m in meshes)
        mins, maxs = world_bbox(meshes)
        center = (mins + maxs) * 0.5
        size = maxs - mins
        dist = max(size.x, size.y, size.z, 0.2) * 2.1

        cam_data = bpy.data.cameras.new("Cam")
        cam_obj = bpy.data.objects.new("Cam", cam_data)
        scene.collection.objects.link(cam_obj)
        scene.camera = cam_obj

        # Render from -Y looking toward +Y (this is the FRONT of SK_Body_Male!)
        point_camera(cam_obj, center + Vector((0.0, -dist, size.z * 0.08)), center)
        scene.render.filepath = str(OUT_DIR / f"{glb.stem}_front_negY.png")
        bpy.ops.render.render(write_still=True)

        # Render from +X looking toward -X (left side view; front should point LEFT in image if facing -Y)
        point_camera(cam_obj, center + Vector((dist, 0.0, size.z * 0.08)), center)
        scene.render.filepath = str(OUT_DIR / f"{glb.stem}_side_posX.png")
        bpy.ops.render.render(write_still=True)

        imgs = [
            {"name": img.name, "size": list(img.size), "channels": img.channels}
            for img in bpy.data.images
            if img.size[0] > 0
        ]
        info = {
            "name": glb.stem,
            "meshCount": len(meshes),
            "tris": tris,
            "min": [round(mins.x, 4), round(mins.y, 4), round(mins.z, 4)],
            "max": [round(maxs.x, 4), round(maxs.y, 4), round(maxs.z, 4)],
            "size": [round(size.x, 4), round(size.y, 4), round(size.z, 4)],
            "images": imgs,
        }
        report.append(info)
        print(f"[inspect] {glb.stem}: tris={tris} size={info['size']} imgs={len(imgs)}")

    (OUT_DIR / "report.json").write_text(json.dumps(report, indent=2) + "\n")
    print(f"Wrote {OUT_DIR / 'report.json'}")


if __name__ == "__main__":
    main()
