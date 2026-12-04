"""Interchange imports driven the way Epic's own toolset does it (EditorToolsetHelpers.cpp ImportMeshFile):
copy the project's pipeline stack for the source file, adjust the generic assets pipeline, then call the
scripted UInterchangeManager::ImportAsset synchronously with the copies as override pipelines.

Editor only.
"""
import unreal

from . import paths, ue


def _generic(stack):
    for p in stack:
        if isinstance(p, unreal.InterchangeGenericAssetsPipeline):
            return p
    raise RuntimeError("project pipeline stack has no InterchangeGenericAssetsPipeline")


def configure_static(generic, build_nanite):
    """Geometry only, one static mesh, no collision, keep the exported normals and every submesh slot."""
    common = generic.get_editor_property("common_meshes_properties")
    common.set_editor_property("force_all_mesh_as_type", ue.enum_value("InterchangeForceMeshType", "IFMT_STATIC_MESH"))
    common.set_editor_property("import_lods", False)
    common.set_editor_property("bake_meshes", True)
    common.set_editor_property("keep_sections_separate", True)
    common.set_editor_property("recompute_normals", False)
    common.set_editor_property("recompute_tangents", True)
    ue.try_set(common, "use_mikk_t_space", True)  # default True; spelling of bUseMikkTSpace unconfirmed
    mesh = generic.get_editor_property("mesh_pipeline")
    mesh.set_editor_property("import_static_meshes", True)
    mesh.set_editor_property("import_skeletal_meshes", False)
    mesh.set_editor_property("collision", False)
    ue.try_set(mesh, "import_collision_according_to_mesh_name", False)
    mesh.set_editor_property("build_nanite", bool(build_nanite))
    ue.try_set(mesh, "generate_lightmap_u_vs", False)  # default False; spelling of bGenerateLightmapUVs unconfirmed
    _no_materials(generic)
    _no_animation(generic)


def configure_skeletal(generic):
    common = generic.get_editor_property("common_meshes_properties")
    common.set_editor_property("force_all_mesh_as_type", ue.enum_value("InterchangeForceMeshType", "IFMT_SKELETAL_MESH"))
    common.set_editor_property("import_lods", False)
    mesh = generic.get_editor_property("mesh_pipeline")
    mesh.set_editor_property("import_static_meshes", False)
    mesh.set_editor_property("import_skeletal_meshes", True)
    mesh.set_editor_property("create_physics_asset", True)
    anim = generic.get_editor_property("animation_pipeline")
    anim.set_editor_property("import_animations", True)
    # Characters keep their own glTF materials and textures (contract: characters import from their own GLBs).


def _no_materials(generic):
    mat = generic.get_editor_property("material_pipeline")
    mat.set_editor_property("import_materials", False)
    tex = mat.get_editor_property("texture_pipeline")
    if tex is not None:
        tex.set_editor_property("import_textures", False)


def _no_animation(generic):
    anim = generic.get_editor_property("animation_pipeline")
    if anim is not None:
        anim.set_editor_property("import_animations", False)


def import_file(src, dest_folder, dest_name, configure):
    """-> list of imported UObjects. `configure(generic_pipeline)` adjusts the copied generic pipeline."""
    paths.assert_writable(dest_folder + "/" + (dest_name or "x"))
    source = unreal.InterchangeManager.create_source_data(str(src))
    stack = list(unreal.InterchangeProjectSettingsScript.get_pipeline_stack_from_source_data(False, source))
    generic = _generic(stack)
    generic.set_editor_property("use_source_name_for_asset", False)
    # The project's glTF stack puts assets in <scene name>/<asset type>/ sub-folders (first live run); we want dest.
    generic.set_editor_property("scene_name_sub_folder", False)
    generic.set_editor_property("asset_type_sub_folders", False)
    if dest_name:
        generic.set_editor_property("asset_name", dest_name)
    configure(generic)
    override = unreal.InterchangePipelineStackOverride()
    for p in stack:
        override.add_pipeline(p)
    params = unreal.ImportAssetParameters()
    params.set_editor_property("is_automated", True)
    params.set_editor_property("replace_existing", True)
    if dest_name:
        params.set_editor_property("destination_name", dest_name)
    params.set_editor_property("override_pipelines", override.get_editor_property("override_pipelines"))
    manager = unreal.InterchangeManager.get_interchange_manager_scripted()
    ret = manager.import_asset(dest_folder, source, params)
    ok, objs = (ret[0], list(ret[1] or [])) if isinstance(ret, tuple) else (bool(ret), [])
    if not ok:
        raise RuntimeError("Interchange ImportAsset returned false for %s" % src)
    return objs
