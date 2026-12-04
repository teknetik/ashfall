"""Thin, defensive wrappers over the `unreal` module. Imported only inside the editor.

Each wrapper names the C++ entry point it relies on (checked against the UE 5.9 preview 2 headers, see
port/NOTES-unreal-importer.md). Where a Python name could not be confirmed from the headers alone, the wrapper tries
the plausible spellings in order and raises a clear error naming all of them.
"""
import unreal

from . import paths

IMPORTED_TAG = "ashfall.imported"


# --- generic -----------------------------------------------------------------------------------------------

def first_attr(obj, *names):
    for n in names:
        if hasattr(obj, n):
            return getattr(obj, n)
    raise AttributeError("%s has none of %s" % (getattr(obj, "__name__", type(obj).__name__), ", ".join(names)))


def call(obj, names, *args, **kwargs):
    return first_attr(obj, *names)(*args, **kwargs)


def enum_value(enum_name, *value_names):
    """unreal.<enum_name>.<first existing value>. UENUM entries are exported upper-cased (PyGenUtil::PythonizeName)."""
    enum = getattr(unreal, enum_name)
    for v in value_names:
        if hasattr(enum, v):
            return getattr(enum, v)
    raise AttributeError("unreal.%s has none of %s" % (enum_name, ", ".join(value_names)))


def set_props(obj, **props):
    for k, v in props.items():
        obj.set_editor_property(k, v)


def try_set(obj, name, value, ctx=None):
    try:
        obj.set_editor_property(name, value)
        return True
    except Exception as e:  # property missing or read-only in this build
        if ctx is not None:
            ctx.warn("could not set %s.%s: %s" % (type(obj).__name__, name, e))
        return False


def first_value(ret):
    """Out-parameter results come back as a tuple (return value, outs...) or as the single out value."""
    if isinstance(ret, tuple):
        return ret[0]
    return ret


def text_str(t):
    try:
        return str(t) if t is not None else ""
    except Exception:
        return repr(t)


# --- subsystems --------------------------------------------------------------------------------------------

def assets():
    return unreal.get_editor_subsystem(unreal.EditorAssetSubsystem)          # EditorAssetSubsystem.h


def actors():
    return unreal.get_editor_subsystem(unreal.EditorActorSubsystem)          # EditorActorSubsystem.h


def levels():
    return unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)          # LevelEditorSubsystem.h


def static_mesh_editor():
    return unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)     # StaticMeshEditorSubsystem.h


def asset_tools():
    return unreal.AssetToolsHelpers.get_asset_tools()                        # IAssetTools.h GetAssetTools


# --- assets ------------------------------------------------------------------------------------------------

def exists(path):
    return assets().does_asset_exist(path)


def load(path):
    return assets().load_asset(path) if exists(path) else None


def save(asset):
    paths.assert_writable(asset.get_path_name())
    return assets().save_loaded_asset(asset, False)


def save_many(asset_list):
    ok = True
    for a in asset_list:
        if a is not None:
            ok = save(a) and ok
    return ok


def unload(asset_list):
    """Unload saved packages so a long import does not keep every asset in memory (first live run: the editor grew
    by ~5 MB per imported mesh and GC freed nothing while the packages stayed loaded)."""
    pkgs = [a.get_outermost() for a in asset_list if a is not None]
    if not pkgs:
        return
    try:
        unreal.EditorLoadingAndSavingUtils.unload_packages(pkgs)
    except Exception as e:
        unreal.log_warning("[ashfall] unload_packages failed: %s" % e)


def delete(path):
    paths.assert_writable(path)
    if exists(path):
        return assets().delete_asset(path)
    return True


def make_dir(path):
    paths.assert_writable(path + "/")
    return assets().make_directory(path)


def list_assets(folder, recursive=True):
    return list(assets().list_assets(folder, recursive, False)) if assets().does_directory_exist(folder) else []


def rename(src, dst):
    paths.assert_writable(src)
    paths.assert_writable(dst)
    return assets().rename_asset(src, dst)


def gc():
    unreal.SystemLibrary.collect_garbage()                                   # KismetSystemLibrary CollectGarbage


def create_asset(package_path, asset_class, factory):
    """AssetTools.CreateAsset into an allowed folder; returns the existing asset when present."""
    paths.assert_writable(package_path)
    existing = load(package_path)
    if existing is not None:
        return existing
    folder, name = package_path.rsplit("/", 1)
    return asset_tools().create_asset(name, folder, asset_class, factory)


def import_file(src, dest_package_path, options=None):
    """Legacy-or-Interchange import through AssetImportTask (textures, sounds). Returns the imported objects."""
    paths.assert_writable(dest_package_path)
    folder, name = dest_package_path.rsplit("/", 1)
    task = unreal.AssetImportTask()
    set_props(task, filename=str(src), destination_path=folder, destination_name=name,
              replace_existing=True, replace_existing_settings=True, automated=True, save=False)
    if options is not None:
        task.set_editor_property("options", options)
    asset_tools().import_asset_tasks([task])
    objs = list(task.get_objects() or [])
    if not objs:
        loaded = load(dest_package_path)
        objs = [loaded] if loaded is not None else []
    return objs


# --- transforms --------------------------------------------------------------------------------------------

def vec(v):
    return unreal.Vector(float(v[0]), float(v[1]), float(v[2]))


def quat(q):
    return unreal.Quat(float(q[0]), float(q[1]), float(q[2]), float(q[3]))


def make_transform(location, rotation, scale=(1.0, 1.0, 1.0)):
    """FTransform with an exact quaternion (NoExportTypes.h: Rotation FQuat, Translation, Scale3D)."""
    t = unreal.Transform()
    try:
        t.set_editor_property("rotation", quat(rotation))
        t.set_editor_property("translation", vec(location))
        t.set_editor_property("scale3d", vec(scale))
        return t
    except Exception:
        return unreal.Transform(location=vec(location), rotation=quat(rotation).rotator(), scale=vec(scale))


def set_actor_transform(actor, location, rotation, scale=(1.0, 1.0, 1.0)):
    actor.set_actor_transform(make_transform(location, rotation, scale), False, True)   # K2_SetActorTransform


# --- levels and actors -------------------------------------------------------------------------------------

def open_or_create_level(path):
    """Load the map if it exists (dropping unsaved edits), otherwise create a non-partitioned one."""
    paths.assert_writable(path)
    if exists(path):
        policy = None
        try:
            policy = enum_value("LevelEditorUnsavedChangesPolicy", "DISCARD")    # 5.9: LoadLevel(Path, Policy)
        except AttributeError:
            pass
        ok = levels().load_level(path, policy) if policy is not None else levels().load_level(path)
    else:
        ok = levels().new_level(path, False)
    if not ok:
        raise RuntimeError("could not open or create level %s" % path)
    return unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()


def save_level():
    if not levels().save_current_level():
        raise RuntimeError("SaveCurrentLevel failed")


def all_actors():
    return list(actors().get_all_level_actors())


def imported_actors(extra_tag=None):
    out = []
    for a in all_actors():
        if a.actor_has_tag(IMPORTED_TAG) and (extra_tag is None or a.actor_has_tag(extra_tag)):
            out.append(a)
    return out


def remove_imported_actors():
    victims = imported_actors()
    if victims:
        actors().destroy_actors(victims)
    return len(victims)


def spawn(actor_class, label, tags=(), folder=None):
    a = actors().spawn_actor_from_class(actor_class, unreal.Vector(0, 0, 0), unreal.Rotator(roll=0.0, pitch=0.0, yaw=0.0), False)
    if a is None:
        raise RuntimeError("could not spawn %s" % actor_class)
    a.set_actor_label(label)
    a.set_editor_property("tags", [unreal.Name(IMPORTED_TAG)] + [unreal.Name(t) for t in tags])
    if folder:
        a.set_folder_path(unreal.Name(folder))
    return a


def load_project_class(name):
    """'/Script/Ashfall.AshfallLandmark' -> the Python wrapper type (usable for spawning and isinstance), or None
    when the C++ module is not built yet. unreal.load_class returns a UClass object, which isinstance rejects
    (first live run)."""
    py = getattr(unreal, name.rsplit(".", 1)[-1], None)
    if isinstance(py, type):
        return py
    try:
        return unreal.load_class(None, name)
    except Exception:
        return None


def component(actor, cls):
    return actor.get_component_by_class(cls)


# --- adding components to a level actor (SubobjectDataSubsystem.h, the editor's Details-panel path) ---------

class ComponentAdder:
    def __init__(self, actor):
        self.actor = actor
        self.sds = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem)
        self.lib = unreal.SubobjectDataBlueprintFunctionLibrary
        self.parent = self._root_handle()

    def _handles(self):
        h = self.sds.k2_gather_subobject_data_for_instance(self.actor)
        return list(h if not isinstance(h, tuple) else h[0])

    def _root_handle(self):
        actor_handle = None
        for h in self._handles():
            data = first_value(self.lib.get_data(h))
            if self.lib.is_root_component(data):
                return h
            if self.lib.is_actor(data):
                actor_handle = h
        if actor_handle is None:
            raise RuntimeError("no subobject handle for %s" % self.actor.get_name())
        # A bare AActor has no root: add a SceneComponent so instanced components hang off a stable root.
        root = self._add(actor_handle, unreal.SceneComponent, "Root")[0]
        return root

    def _add(self, parent, cls, name):
        params = unreal.AddNewSubobjectParams()
        params.set_editor_property("parent_handle", parent)
        params.set_editor_property("new_class", cls)
        params.set_editor_property("blueprint_context", None)
        ret = self.sds.add_new_subobject(params)
        handle, fail = (ret[0], ret[1]) if isinstance(ret, tuple) else (ret, None)
        if fail is not None and text_str(fail):
            raise RuntimeError("AddNewSubobject %s failed: %s" % (cls, text_str(fail)))
        self.sds.rename_subobject(handle, unreal.Text(name))
        data = first_value(self.lib.get_data(handle))
        comp = self.lib.get_object(data, False)
        if comp is None:
            raise RuntimeError("AddNewSubobject %s returned no component" % cls)
        return handle, comp

    def add(self, cls, name):
        return self._add(self.parent, cls, name)[1]


# --- materials and meshes ----------------------------------------------------------------------------------

def mel():
    return unreal.MaterialEditingLibrary                                     # MaterialEditingLibrary.h


def static_mesh_slot_index(mesh, submesh_index, slot_name_fmt):
    """Material slot for Unity submesh i: slot named by the exporter placeholder if present, else the index."""
    try:
        idx = mesh.get_material_index(unreal.Name(slot_name_fmt % submesh_index))
        if idx is not None and idx >= 0:
            return idx
    except Exception:
        pass
    return submesh_index


def static_mesh_slot_count(mesh):
    try:
        return len(mesh.get_editor_property("static_materials"))
    except Exception:
        return static_mesh_editor().get_number_materials(mesh)
