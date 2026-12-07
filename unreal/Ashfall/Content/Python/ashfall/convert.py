"""Unity -> Unreal space conversion (contract section 2). Engine-free; all importer maths lives here.

Conventions
- Matrices are 3x3 / 4x4 tuples of rows acting on column vectors (v' = M v). Unity's localToWorldMatrix arrives
  row-major as 16 floats, which is exactly this layout.
- Quaternions are (x, y, z, w), Hamilton product, rotating column vectors (v' = q v q*). Unreal's FQuat uses the
  same algebra (FQuat::RotateVector, FRotator::Quaternion), so a quaternion computed here can be handed to
  unreal.Quat(x, y, z, w) unchanged.
- Basis change P: Unreal (X, Y, Z) = (-Unity.x, Unity.z, Unity.y); det P = +1.
"""
import math

from . import units

P = ((-1.0, 0.0, 0.0),
     (0.0, 0.0, 1.0),
     (0.0, 1.0, 0.0))

# Facing-axis offsets (contract section 2). Unity faces local +Z (up +Y); after the basis change that is Unreal
# local +Y. Unreal cameras and lights face local +X, so the expected offset is a +90 degree yaw. The decal entry
# maps the decal's local X (its projection axis in UDecalComponent) onto Unity's +Z. Calibration confirms or
# corrects these three entries; nothing else in the importer hard-codes a facing.
_S45 = math.sqrt(0.5)
YAW_PLUS_90 = (0.0, 0.0, _S45, _S45)
FACING_OFFSETS = {
    "camera": YAW_PLUS_90,
    "light": YAW_PLUS_90,
    "decal": YAW_PLUS_90,
}
IDENTITY_QUAT = (0.0, 0.0, 0.0, 1.0)


# --- small linear algebra ------------------------------------------------------------------------------

def matmul3(a, b):
    return tuple(tuple(sum(a[i][k] * b[k][j] for k in range(3)) for j in range(3)) for i in range(3))


def transpose3(a):
    return tuple(tuple(a[j][i] for j in range(3)) for i in range(3))


def matvec3(a, v):
    return tuple(a[i][0] * v[0] + a[i][1] * v[1] + a[i][2] * v[2] for i in range(3))


def det3(a):
    return (a[0][0] * (a[1][1] * a[2][2] - a[1][2] * a[2][1])
            - a[0][1] * (a[1][0] * a[2][2] - a[1][2] * a[2][0])
            + a[0][2] * (a[1][0] * a[2][1] - a[1][1] * a[2][0]))


def dot(a, b):
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def norm(a):
    return math.sqrt(dot(a, a))


def scale_vec(a, s):
    return (a[0] * s, a[1] * s, a[2] * s)


def add(a, b):
    return (a[0] + b[0], a[1] + b[1], a[2] + b[2])


def sub(a, b):
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def mat4_from_row_major(m16):
    if m16 is None or len(m16) != 16:
        raise ValueError("matrix must have 16 floats, got %r" % (None if m16 is None else len(m16)))
    m = [float(x) for x in m16]
    return tuple(tuple(m[r * 4:(r + 1) * 4]) for r in range(4))


def split_mat4(m4):
    """(3x3 linear part, translation) of a 4x4 affine matrix."""
    if any(abs(m4[3][i] - (1.0 if i == 3 else 0.0)) > 1e-6 for i in range(4)):
        raise ValueError("matrix is not affine: bottom row %r" % (m4[3],))
    lin = tuple(tuple(m4[r][c] for c in range(3)) for r in range(3))
    return lin, (m4[0][3], m4[1][3], m4[2][3])


def mat4_point(m4, p):
    lin, t = split_mat4(m4)
    return add(matvec3(lin, p), t)


# --- quaternions ---------------------------------------------------------------------------------------

def quat_mul(a, b):
    ax, ay, az, aw = a
    bx, by, bz, bw = b
    return (aw * bx + ax * bw + ay * bz - az * by,
            aw * by - ax * bz + ay * bw + az * bx,
            aw * bz + ax * by - ay * bx + az * bw,
            aw * bw - ax * bx - ay * by - az * bz)


def quat_normalize(q):
    n = math.sqrt(sum(c * c for c in q))
    if n < 1e-12:
        raise ValueError("zero quaternion")
    return tuple(c / n for c in q)


def quat_conj(q):
    return (-q[0], -q[1], -q[2], q[3])


def quat_rotate(q, v):
    r = quat_mul(quat_mul(q, (v[0], v[1], v[2], 0.0)), quat_conj(q))
    return (r[0], r[1], r[2])


def quat_to_matrix(q):
    x, y, z, w = quat_normalize(q)
    return ((1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)),
            (2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)),
            (2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)))


def matrix_to_quat(r):
    """Proper rotation matrix (columns = rotated axes) -> unit quaternion with w >= 0."""
    tr = r[0][0] + r[1][1] + r[2][2]
    if tr > 0:
        s = math.sqrt(tr + 1.0) * 2
        q = ((r[2][1] - r[1][2]) / s, (r[0][2] - r[2][0]) / s, (r[1][0] - r[0][1]) / s, 0.25 * s)
    elif r[0][0] > r[1][1] and r[0][0] > r[2][2]:
        s = math.sqrt(1.0 + r[0][0] - r[1][1] - r[2][2]) * 2
        q = (0.25 * s, (r[0][1] + r[1][0]) / s, (r[0][2] + r[2][0]) / s, (r[2][1] - r[1][2]) / s)
    elif r[1][1] > r[2][2]:
        s = math.sqrt(1.0 + r[1][1] - r[0][0] - r[2][2]) * 2
        q = ((r[0][1] + r[1][0]) / s, 0.25 * s, (r[1][2] + r[2][1]) / s, (r[0][2] - r[2][0]) / s)
    else:
        s = math.sqrt(1.0 + r[2][2] - r[0][0] - r[1][1]) * 2
        q = ((r[0][2] + r[2][0]) / s, (r[1][2] + r[2][1]) / s, 0.25 * s, (r[1][0] - r[0][1]) / s)
    q = quat_normalize(q)
    return q if q[3] >= 0 else tuple(-c for c in q)


def quat_angle_between(a, b):
    """Rotation angle in degrees between two orientations (sign-insensitive)."""
    d = abs(sum(x * y for x, y in zip(quat_normalize(a), quat_normalize(b))))
    return math.degrees(2 * math.acos(min(1.0, d)))


def quat_to_rotator(q):
    """FQuat::Rotator (UnrealMath.cpp): returns (pitch, yaw, roll) in degrees."""
    x, y, z, w = q
    singularity = z * x - w * y
    yaw_y = 2.0 * (w * z + x * y)
    yaw_x = 1.0 - 2.0 * (y * y + z * z)
    threshold = 0.4999995
    yaw = math.degrees(math.atan2(yaw_y, yaw_x))
    if singularity < -threshold:
        return -90.0, yaw, _normalize_axis(-yaw - 2.0 * math.degrees(math.atan2(x, w)))
    if singularity > threshold:
        return 90.0, yaw, _normalize_axis(yaw - 2.0 * math.degrees(math.atan2(x, w)))
    pitch = math.degrees(math.asin(2.0 * singularity))
    roll = math.degrees(math.atan2(-2.0 * (w * x + y * z), 1.0 - 2.0 * (x * x + y * y)))
    return pitch, yaw, roll


def rotator_to_quat(pitch, yaw, roll):
    """FRotator::Quaternion (UnrealMath.cpp)."""
    sp, cp = math.sin(math.radians(pitch) / 2), math.cos(math.radians(pitch) / 2)
    sy, cy = math.sin(math.radians(yaw) / 2), math.cos(math.radians(yaw) / 2)
    sr, cr = math.sin(math.radians(roll) / 2), math.cos(math.radians(roll) / 2)
    return (cr * sp * sy - sr * cp * cy,
            -cr * sp * cy - sr * cp * sy,
            cr * cp * sy - sr * sp * cy,
            cr * cp * cy + sr * sp * sy)


def _normalize_axis(a):
    a = math.fmod(a, 360.0)
    if a > 180.0:
        a -= 360.0
    elif a <= -180.0:
        a += 360.0
    return a


# --- the basis change ----------------------------------------------------------------------------------

def unity_point_to_ue(p):
    """Unity position (m) -> Unreal location (cm): 100 * P * p."""
    s = units.METRES_TO_CM
    return (-p[0] * s, p[2] * s, p[1] * s)


def player_start_location(spawn_position):
    """Unity playerSpawn (feet, m) -> APlayerStart location (capsule centre, cm)."""
    x, y, z = unity_point_to_ue(spawn_position)
    return (x, y, z + units.PLAYER_START_HALF_HEIGHT_CM)


def unity_dir_to_ue(v):
    """Unity direction -> Unreal direction (no scaling): P * v."""
    return (-v[0], v[2], v[1])


def unity_linear_to_ue(lin):
    """Linear part (rotation, scale, shear): P * L * P^T."""
    return matmul3(matmul3(P, lin), transpose3(P))


def unity_quat_to_ue(q):
    """Pure rotation: (x, y, z, w) -> (-x, z, y, w)."""
    return (-q[0], q[2], q[1], q[3])


def decompose_linear(lin):
    """Split a 3x3 linear map into rotation * diag(scale).

    Returns dict(rotation=(x,y,z,w), scale=(sx,sy,sz), mirrored=bool, det=float, shear=float). A mirrored map gets
    its sign on the X scale, which reproduces the matrix exactly. `shear` is the largest |cos| between the scaled
    axes; above units.SHEAR_TOLERANCE the transform cannot be expressed exactly by an FTransform.
    """
    cols = [tuple(lin[r][c] for r in range(3)) for c in range(3)]
    d = det3(lin)
    lengths = [norm(c) for c in cols]
    if min(lengths) < 1e-12:
        raise ValueError("degenerate matrix (zero-length axis): %r" % (lin,))
    unit = [scale_vec(c, 1.0 / l) for c, l in zip(cols, lengths)]
    shear = max(abs(dot(unit[0], unit[1])), abs(dot(unit[0], unit[2])), abs(dot(unit[1], unit[2])))
    mirrored = d < units.MIRROR_DET_EPSILON
    sx, sy, sz = lengths
    if mirrored:
        sx = -sx
        unit[0] = scale_vec(unit[0], -1.0)
    # Gram-Schmidt so the rotation is orthonormal even with tiny numerical shear.
    e0 = unit[0]
    e1 = sub(unit[1], scale_vec(e0, dot(e0, unit[1])))
    e1 = scale_vec(e1, 1.0 / norm(e1))
    e2 = cross(e0, e1)
    if dot(e2, unit[2]) < 0:  # cannot happen for det > 0 after the flip, kept as a guard
        raise ValueError("decomposition produced a left-handed basis: %r" % (lin,))
    rot = tuple(tuple((e0, e1, e2)[c][r] for c in range(3)) for r in range(3))
    return {"rotation": matrix_to_quat(rot), "scale": (sx, sy, sz), "mirrored": mirrored, "det": d, "shear": shear}


def unity_matrix_to_ue(m16):
    """Unity localToWorldMatrix (row-major 16 floats) -> Unreal transform parts.

    Returns dict(location=(cm), rotation=(x,y,z,w), scale=(sx,sy,sz), mirrored, sheared, shear, det).
    """
    lin_u, t_u = split_mat4(mat4_from_row_major(m16))
    lin = unity_linear_to_ue(lin_u)
    dec = decompose_linear(lin)
    return {
        "location": unity_point_to_ue(t_u),
        "rotation": dec["rotation"],
        "scale": dec["scale"],
        "mirrored": dec["mirrored"],
        "sheared": dec["shear"] > units.SHEAR_TOLERANCE,
        "shear": dec["shear"],
        "det": dec["det"],
    }


def compose_ue(location, rotation, scale):
    """FTransform parts -> 4x4 (for tests and bounds maths): v' = R (S * v) + T."""
    r = quat_to_matrix(rotation)
    lin = tuple(tuple(r[i][j] * scale[j] for j in range(3)) for i in range(3))
    return (lin[0] + (location[0],), lin[1] + (location[1],), lin[2] + (location[2],), (0.0, 0.0, 0.0, 1.0))


# --- things with a facing axis -------------------------------------------------------------------------

def facing_rotation(q_converted, kind):
    """R_actor = R_converted * offset(kind)."""
    return quat_normalize(quat_mul(q_converted, FACING_OFFSETS[kind]))


def unity_rotation_to_ue_facing(q_unity, kind):
    return facing_rotation(unity_quat_to_ue(q_unity), kind)


def ue_forward(q):
    """Unreal actor forward (+X) for a rotation."""
    return quat_rotate(q, (1.0, 0.0, 0.0))


def vertical_to_horizontal_fov(vfov_deg, aspect=units.CAMERA_ASPECT):
    return math.degrees(2.0 * math.atan(math.tan(math.radians(vfov_deg) / 2.0) * aspect))


def horizontal_to_vertical_fov(hfov_deg, aspect=units.CAMERA_ASPECT):
    return math.degrees(2.0 * math.atan(math.tan(math.radians(hfov_deg) / 2.0) / aspect))


def spot_cone_half_angles(spot_angle, inner_spot_angle):
    """Unity full cone angles -> Unreal (inner, outer) half angles in degrees."""
    outer = spot_angle * units.SPOT_UNITY_FULL_ANGLE_TO_HALF
    inner = min(inner_spot_angle * units.SPOT_UNITY_FULL_ANGLE_TO_HALF, outer)
    return inner, outer


# --- UVs -----------------------------------------------------------------------------------------------

def uv_unity_to_ue(uv_scale, uv_offset):
    """Unity tiling/offset -> the same mapping on Unreal UVs.

    glTF (and Unreal) put V=0 at the top of the image, Unity at the bottom; glTFast writes v_gltf = 1 - v_unity and
    Interchange keeps glTF UVs. Unity samples at v_u * s + o; in Unreal UVs that is v_ue * s + (1 - s - o).
    """
    su, sv = uv_scale
    ou, ov = uv_offset
    return (su, sv), (ou, 1.0 - sv - ov)


# --- decals ----------------------------------------------------------------------------------------------

def decal_placement(position, rotation, size, pivot):
    """Unity DecalProjector -> (location cm, rotation quat, DecalSize half extents cm).

    The projector box is centred on `pivot` (local, unscaled; URP's default scale mode ignores the transform
    scale). With the decal facing offset, decal local X = Unity +Z (depth), Y = Unity +X (width), Z = Unity +Y
    (height).
    """
    q_conv = unity_quat_to_ue(rotation)
    centre_u = add(position, _unity_quat_rotate(rotation, pivot))
    h = units.DECAL_SIZE_TO_HALF_EXTENT_CM
    return unity_point_to_ue(centre_u), facing_rotation(q_conv, "decal"), (size[2] * h, size[0] * h, size[1] * h)


def _unity_quat_rotate(q_unity, v):
    # Unity's quaternion maths is the same algebra on Unity components.
    return quat_rotate(q_unity, v)


# --- colliders -------------------------------------------------------------------------------------------

# Unity local axis index -> Unreal local axis index under P (x -> X, y -> Z, z -> Y; signs are irrelevant here).
UNITY_AXIS_TO_UE_AXIS = (0, 2, 1)
# Rotation taking an Unreal capsule's +Z axis onto Unreal local axis 0 / 1 / 2.
_CAPSULE_AXIS_QUAT = {
    0: (0.0, _S45, 0.0, _S45),    # +90 about Y: Z -> X
    1: (-_S45, 0.0, 0.0, _S45),   # -90 about X: Z -> Y
    2: IDENTITY_QUAT,
}


def _collider_frame(m16, center):
    lin_u, _ = split_mat4(mat4_from_row_major(m16))
    centre_world_u = mat4_point(mat4_from_row_major(m16), center)
    dec = decompose_linear(unity_linear_to_ue(lin_u))
    return unity_point_to_ue(centre_world_u), dec


def box_collider(m16, center, size):
    """-> dict(location cm, rotation quat, extent half cm (scale baked in), sheared)."""
    loc, dec = _collider_frame(m16, center)
    s = [abs(c) for c in dec["scale"]]
    size_ue_local = (size[0], size[2], size[1])
    h = 0.5 * units.METRES_TO_CM
    return {"location": loc, "rotation": dec["rotation"],
            "extent": tuple(size_ue_local[i] * s[i] * h for i in range(3)),
            "sheared": dec["shear"] > units.SHEAR_TOLERANCE}


def capsule_collider(m16, center, radius, height, direction):
    """Unity CapsuleCollider (direction 0/1/2 = X/Y/Z) -> dict(location, rotation, radius cm, half_height cm)."""
    loc, dec = _collider_frame(m16, center)
    s = [abs(c) for c in dec["scale"]]
    axis = UNITY_AXIS_TO_UE_AXIS[int(direction)]
    others = [s[i] for i in range(3) if i != axis]
    r = radius * max(others) * units.METRES_TO_CM
    half = max(height * s[axis] * 0.5 * units.METRES_TO_CM, r)
    return {"location": loc, "rotation": quat_normalize(quat_mul(dec["rotation"], _CAPSULE_AXIS_QUAT[axis])),
            "radius": r, "half_height": half, "sheared": dec["shear"] > units.SHEAR_TOLERANCE}


def sphere_collider(m16, center, radius):
    loc, dec = _collider_frame(m16, center)
    return {"location": loc, "rotation": IDENTITY_QUAT,
            "radius": radius * max(abs(c) for c in dec["scale"]) * units.METRES_TO_CM,
            "sheared": dec["shear"] > units.SHEAR_TOLERANCE}


# --- bounds ----------------------------------------------------------------------------------------------

def aabb_corners(center, size):
    h = scale_vec(size, 0.5)
    return [(center[0] + sx * h[0], center[1] + sy * h[1], center[2] + sz * h[2])
            for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)]


def aabb_of(points):
    xs, ys, zs = zip(*points)
    return (min(xs), min(ys), min(zs)), (max(xs), max(ys), max(zs))


def unity_local_bounds_to_ue_local(center, size):
    """Mesh-local Unity AABB -> the AABB Interchange should produce in Unreal mesh-local space (cm)."""
    return aabb_of([unity_point_to_ue(c) for c in aabb_corners(center, size)])


def unity_world_point_to_ue(m16, local_point):
    return unity_point_to_ue(mat4_point(mat4_from_row_major(m16), local_point))


def yaw_quat(yaw_deg):
    h = math.radians(float(yaw_deg)) * 0.5
    return (0.0, 0.0, math.sin(h), math.cos(h))


def unity_yaw_to_ue_actor_yaw(unity_yaw_deg):
    """Unreal actor yaw whose +X looks along the Unity yaw (P maps Unity (x, y, z) to Unreal (-x, z, y))."""
    r = math.radians(unity_yaw_deg)
    return math.degrees(math.atan2(math.cos(r), -math.sin(r)))
