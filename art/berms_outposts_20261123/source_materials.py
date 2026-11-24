"""Link the editable Blender scene to the same Ward texture files used in Unity."""
import os
from pathlib import Path
import re
import bpy

def link_surfaces(art, blend_dir, materials):
    textures = {}
    for meta in art.rglob("*.meta"):
        if meta.suffixes[-2:] not in ([".jpg",".meta"], [".png",".meta"], [".tga",".meta"]):
            continue
        with meta.open() as f:
            f.readline()
            textures[f.readline().strip().removeprefix("guid: ")] = meta.with_suffix("")
    for mat in materials:
        source = next(art.rglob(mat.name+".mat")).read_text()
        mat.use_nodes = True
        nodes = mat.node_tree.nodes
        link = mat.node_tree.links.new
        bsdf = nodes.get("Principled BSDF")
        tint = re.search(r"_BaseColor: \{r: ([^,]+), g: ([^,]+), b: ([^,]+)",source)
        rgba = (*map(float,tint.groups()),1)
        bsdf.inputs["Base Color"].default_value = rgba
        if re.search(r"^    - _Surface: 1$",source,re.M):
            alpha=re.search(r"_BaseColor: [^}]*a: ([^}]+)",source)
            smoothness=re.search(r"^    - _Smoothness: ([^\n]+)",source,re.M)
            if alpha:
                bsdf.inputs["Alpha"].default_value=float(alpha[1])
            if smoothness:
                bsdf.inputs["Roughness"].default_value=1-float(smoothness[1])
        uv = nodes.new("ShaderNodeTexCoord")
        tile = nodes.new("ShaderNodeVectorMath")
        tile.operation = "MULTIPLY"
        scale = re.search(r"_BaseMap:.*?m_Scale: \{x: ([^,]+), y: ([^}]+)",source,re.S)
        tile.inputs[1].default_value = (*map(float,scale.groups()),1)
        link(uv.outputs["UV"],tile.inputs[0])
        for slot in ["_BaseMap","_BumpMap","_MetallicGlossMap"]:
            ref = re.search(slot+r":\n\s+m_Texture: \{fileID: \d+, guid: (\w+)",source)
            if not ref: continue
            image = bpy.data.images.load(str(textures[ref[1]]),check_existing=True)
            image.filepath = "//"+os.path.relpath(textures[ref[1]],blend_dir)
            node = nodes.new("ShaderNodeTexImage")
            node.image = image
            link(tile.outputs[0],node.inputs["Vector"])
            if slot == "_BaseMap":
                mix = nodes.new("ShaderNodeMixRGB")
                mix.blend_type = "MULTIPLY"
                mix.inputs[0].default_value = 1
                mix.inputs[2].default_value = rgba
                link(node.outputs["Color"],mix.inputs[1])
                link(mix.outputs[0],bsdf.inputs["Base Color"])
            else:
                image.colorspace_settings.name = "Non-Color"
                if slot == "_BumpMap":
                    normal=nodes.new("ShaderNodeNormalMap")
                    link(node.outputs[0],normal.inputs["Color"])
                    link(normal.outputs[0],bsdf.inputs["Normal"])
                else:
                    channels=nodes.new("ShaderNodeSeparateColor")
                    link(node.outputs[0],channels.inputs[0])
                    link(channels.outputs["Red"],bsdf.inputs["Metallic"])
                    rough=nodes.new("ShaderNodeMath")
                    rough.operation="SUBTRACT"
                    rough.inputs[0].default_value=1
                    link(node.outputs["Alpha"],rough.inputs[1])
                    link(rough.outputs[0],bsdf.inputs["Roughness"])
