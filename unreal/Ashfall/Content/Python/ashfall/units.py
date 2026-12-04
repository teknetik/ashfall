"""Every Unity -> Unreal unit constant and importer tuning number, in one place.

Engine-free. Values marked "first guess, tuned in the look pass" are starting points chosen from the
renderers' lighting models, not measurements; change them here and nowhere else.
"""
import math

# --- Space -------------------------------------------------------------------------------------------
METRES_TO_CM = 100.0                 # exact: Unity metres -> Unreal centimetres
CAMERA_ASPECT = 16.0 / 9.0           # exact per contract section 2: vertical -> horizontal FOV uses 16:9

# --- Lights ------------------------------------------------------------------------------------------
# URP (non-physical) shades diffuse as albedo * colour * intensity * falloff; Unreal shades diffuse as
# albedo / pi * illuminance. Matching both gives a factor of pi times a common exposure scale.
SCENE_LIGHT_SCALE = 0.7              # look pass: lamps x0.7 (Unity's light budget and distance fade dim far lamps; Lumen adds their bounce)
POINT_INTENSITY_UNITS = "Candelas"   # first guess, tuned in the look pass (ELightUnits entry name)
SPOT_INTENSITY_UNITS = "Candelas"    # first guess, tuned in the look pass
POINT_CANDELA_PER_UNITY = math.pi * SCENE_LIGHT_SCALE   # first guess, tuned in the look pass
SPOT_CANDELA_PER_UNITY = math.pi * SCENE_LIGHT_SCALE    # first guess, tuned in the look pass
DIRECTIONAL_LUX_PER_UNITY = math.pi * SCENE_LIGHT_SCALE  # first guess, tuned in the look pass
LIGHT_RANGE_TO_ATTENUATION_CM = METRES_TO_CM            # first guess, tuned in the look pass (URP range -> radius)
SPOT_UNITY_FULL_ANGLE_TO_HALF = 0.5  # exact: Unity spotAngle is the full cone, Unreal cone angles are half angles
PLACE_DIRECTIONAL_LIGHTS = False     # AAshfallDayCycle owns its own Sun and Moon; Unity directionals are reported, not placed
SHADOW_CASTING_LOCAL_LIGHTS = True   # first guess, tuned in the look pass (Unity "hard"/"soft" -> cast shadows)

# --- Emissive / lamps --------------------------------------------------------------------------------
EMISSIVE_SCALE = 1.0                 # first guess, tuned in the look pass (Unity HDR emissive -> Unreal emissive)

# --- Decals ------------------------------------------------------------------------------------------
DECAL_SIZE_TO_HALF_EXTENT_CM = 0.5 * METRES_TO_CM  # exact: UDecalComponent::DecalSize is a half extent (CalcBounds)
DECAL_FADE_SCREEN_SIZE = 0.01        # first guess, tuned in the look pass

# --- Reflection probes -------------------------------------------------------------------------------
REFLECTION_RADIUS_FROM_HALF_SIZE = 1.0  # first guess, tuned in the look pass (sphere radius = factor * max half size)
REFLECTION_BRIGHTNESS_PER_UNITY = 1.0   # first guess, tuned in the look pass

# --- Audio -------------------------------------------------------------------------------------------
AUDIO_DISTANCE_TO_CM = METRES_TO_CM  # exact: Unity min/max distance metres -> Unreal attenuation cm
AUDIO_VOLUME_PER_UNITY = 1.0         # first guess, tuned in the look pass

# --- Characters --------------------------------------------------------------------------------------
# Contract 5: APlayerStart sits at playerSpawn raised to the capsule centre; the game mode does not lift the pawn.
PLAYER_START_HALF_HEIGHT_CM = 92.0   # Unreal's APlayerStart capsule half height (contract value)
CHARACTER_DEFAULT_HEIGHT_M = 1.8     # used only when characters.json has neither a scale nor a file height
CHARACTER_MESH_YAW_DEG = -90.0       # contract: characters face Unreal +Y after import; the mesh component turns -90

# --- Placement grouping ------------------------------------------------------------------------------
ISM_CELL_SIZE_M = 64.0               # contract: instances grouped per 64 m cell (Unity X/Z ground plane)
SHEAR_TOLERANCE = 1e-4               # max |cos| between decomposed axes before a matrix is flagged sheared
MIRROR_DET_EPSILON = 0.0             # determinant below this counts as mirrored (contract: det < 0)

# --- Mesh import -------------------------------------------------------------------------------------
MESH_BATCH_SIZE = 100                # assets per batch before save + garbage collection
NANITE_MIN_TRIANGLES = 2000          # first guess: below this a mesh stays non-Nanite ("tiny")
NANITE_MIN_BOUNDS_M = 0.25           # first guess: meshes whose largest bounds side is below this stay non-Nanite
NANITE_LARGE_BOUNDS_M = 15.0         # look pass: opaque meshes at least this large get Nanite whatever their triangle count
NANITE_MANY_INSTANCES = 12           # world port: an opaque mesh used this often beyond the city edge gets Nanite
NANITE_MANY_MIN_TRIANGLES = 300      # ... when it has at least this many triangles
NANITE_EXCLUDED_MASTERS = ("foliage",)       # contract masters that never get Nanite
NANITE_EXCLUDED_ALPHA = ("mask", "blend")    # alpha modes that never get Nanite

# --- Calibration -------------------------------------------------------------------------------------
CALIBRATION_POSITION_TOLERANCE_CM = 0.5      # agreement threshold for marker / bounds checks
CALIBRATION_DIRECTION_TOLERANCE = 1e-3       # agreement threshold for unit direction checks (1 - dot)

# --- Verification ------------------------------------------------------------------------------------
# Instances outside these Unreal-space bounds (cm) are reported. The Berms bowl is ~500 m wide, the backdrop
# mountains reach ~1.6 km (camera far clip), so +-3 km horizontally and -0.5..1.5 km vertically.
WORLD_BOUNDS_MIN_CM = (-300000.0, -300000.0, -50000.0)
WORLD_BOUNDS_MAX_CM = (300000.0, 300000.0, 150000.0)

# --- Default textures (generated, 4x4 PNG) -----------------------------------------------------------
DEFAULT_TEXTURE_SIZE = 4
DEFAULT_WHITE_RGBA = (255, 255, 255, 255)
DEFAULT_FLAT_NORMAL_RGBA = (128, 128, 255, 255)
DEFAULT_BLACK_RGBA = (0, 0, 0, 255)
