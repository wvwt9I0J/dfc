r"""
DFC v4.0 — Blender 5.3 IK Martial Arts & Paired Grappling Animation Library
===========================================================================
Generates 48+ snappy, physically grounded MMA animations on the IK-rigged
single-piece stylized fighter:
  - Locomotion & Stance (6): IdleGuard, StepForward, StepBack, CircleLeft,
    CircleRight, WalkoutIntro
  - Striking (15): Jab, Cross, LeadHook, RearHook, LiverHook, Uppercut,
    Overhand, LowKick, BodyKick, HighKick, QuestionMarkKick,
    SpinningWheelKick, TeepPush, ElbowSlash, SpinningElbow
  - Defense & Reactions (11): HighGuardBlock, SlipLeft, SlipRight,
    LegKickCheck, HitHead, HitBody, HitLeg, HitStagger, KnockdownKO,
    GetUpCanvas, Victory
  - Paired Grappling & Wrestling (16 = 8 synchronized 2-fighter pairs authored
    in shared arena world space so hands, legs & torsos genuinely connect!):
    ClinchEnter_Atk/Def, ClinchKnee_Atk/Def, DoubleLeg_Atk/Def,
    SprawlDefend_Atk/Def, BodyLockSlam_Atk/Def, GroundTopIdle/GroundBottomGuard,
    GroundPound_Atk/Def, Armbar_Atk/Def, GuillotineChoke_Atk/Def

Uses Spider-Verse / BREKEKEKEX snappy keyframe spacing (crisp anticipation ->
2-3 frame explosive snap -> impact hold -> recoil) plus automatic secondary
headband-tail whip physics and clean deform-bone baking into NLA strips.
"""

import json
import math
import os
import sys
import bpy
from mathutils import Vector, Matrix, Euler

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_rig_and_weights

FPS = 30  # Smooth 30fps martial-arts kinetic-chain rhythm (66 clips!)

DEFORM_BONES = [
    "Root",
    "Pelvis",
    "Spine",
    "Chest",
    "Neck",
    "Head",
    "Headband_L1",
    "Headband_L2",
    "Headband_L3",
    "Headband_R1",
    "Headband_R2",
    "Headband_R3",
    "Clavicle.L",
    "UpperArm.L",
    "Forearm.L",
    "Hand.L",
    "Clavicle.R",
    "UpperArm.R",
    "Forearm.R",
    "Hand.R",
    "Thigh.L",
    "Shin.L",
    "Foot.L",
    "Toe.L",
    "Thigh.R",
    "Shin.R",
    "Foot.R",
    "Toe.R",
]


# ---------------------------------------------------------------------------
# Coordinate-Safe Pose Authoring Helpers (Armature Space: +Z Up, -Y Front, +X Left)
# ---------------------------------------------------------------------------
def world_rot_to_bone_euler(pb: bpy.types.PoseBone, pitch_fwd_deg: float, roll_left_deg: float, yaw_left_deg: float):
    """
    Converts intuitive armature-space Euler rotations:
      +pitch_fwd_deg = lean/tilt FORWARD (-Y)
      +roll_left_deg = lean/tilt LEFT (+X)
      +yaw_left_deg  = twist/turn LEFT (+Z) (drives Right side forward!)
    into exact bone-local Euler rotation, cancelling out any bone rest roll.
    """
    r_world = Euler(
        (math.radians(pitch_fwd_deg), math.radians(roll_left_deg), math.radians(yaw_left_deg)),
        "XYZ",
    ).to_matrix()
    r_rest = pb.bone.matrix_local.to_3x3()
    r_local = r_rest.transposed() @ r_world @ r_rest
    return r_local.to_euler("XYZ")


def set_ctrl_pos(arm_obj, bone_name: str, target_pos, extra_rot_deg=(0.0, 0.0, 0.0)):
    """Places an IK control bone (child of Root) at exact armature-space position."""
    pb = arm_obj.pose.bones[bone_name]
    rest_head = pb.bone.head_local
    rest_rot = pb.bone.matrix_local.to_3x3()
    # Since IK_* parent is Root (and Root stays at identity unless we explicitly move Root):
    # pb.location is in bone rest space!
    delta_arm = Vector(target_pos) - rest_head
    pb.location = rest_rot.transposed() @ delta_arm
    if any(abs(a) > 1e-4 for a in extra_rot_deg):
        pb.rotation_euler = world_rot_to_bone_euler(pb, extra_rot_deg[0], extra_rot_deg[1], extra_rot_deg[2])
    else:
        pb.rotation_euler = (0.0, 0.0, 0.0)


def set_pelvis_pose(arm_obj, target_pos, rot_deg=(0.0, 0.0, 0.0)):
    pb = arm_obj.pose.bones["Pelvis"]
    rest_head = pb.bone.head_local
    rest_rot = pb.bone.matrix_local.to_3x3()
    delta = Vector(target_pos) - rest_head
    pb.location = rest_rot.transposed() @ delta
    pb.rotation_euler = world_rot_to_bone_euler(pb, rot_deg[0], rot_deg[1], rot_deg[2])


def set_torso_rot(arm_obj, bone_name: str, rot_deg=(0.0, 0.0, 0.0)):
    pb = arm_obj.pose.bones[bone_name]
    pb.location = (0.0, 0.0, 0.0)
    pb.rotation_euler = world_rot_to_bone_euler(pb, rot_deg[0], rot_deg[1], rot_deg[2])


def reset_pose(arm_obj):
    for pb in arm_obj.pose.bones:
        pb.location = (0.0, 0.0, 0.0)
        pb.rotation_euler = (0.0, 0.0, 0.0)
        pb.scale = (1.0, 1.0, 1.0)


def apply_pose_dict(arm_obj, pose: dict):
    """
    Applies a complete intuitive MMA pose specification dictionary to the IK rig:
      pelvis_pos: (x, y, z)         default athletic guard (0.0, 0.02, 0.86)
      pelvis_rot: (p, r, y) deg     default (4, 0, -24) [orthodox bladed stance!]
      spine_rot:  (p, r, y) deg
      chest_rot:  (p, r, y) deg
      head_rot:   (p, r, y) deg
      hand_l:     (x, y, z)
      hand_r:     (x, y, z)
      elbow_l:    (x, y, z)
      elbow_r:    (x, y, z)
      foot_l:     (x, y, z)
      foot_r:     (x, y, z)
      foot_l_rot: (p, r, y) deg
      foot_r_rot: (p, r, y) deg
      knee_l:     (x, y, z)
      knee_r:     (x, y, z)
      clav_l:     (p, r, y) deg
      clav_r:     (p, r, y) deg
      hand_l_rot: (p, r, y) deg
      hand_r_rot: (p, r, y) deg
    """
    # Base Orthodox MMA Guard defaults (hands high by cheekbones, chin tucked, bladed stance!)
    base = {
        "pelvis_pos": (0.0, 0.02, 0.855),
        "pelvis_rot": (5.0, 0.0, -24.0),
        "spine_rot": (8.0, 0.0, -6.0),
        "chest_rot": (7.0, 0.0, -6.0),
        "neck_rot": (-6.0, 0.0, 14.0),
        "head_rot": (-8.0, 0.0, 22.0),  # Eyes locked dead-ahead (-Y) toward opponent!
        "clav_l": (0.0, 0.0, 0.0),
        "clav_r": (0.0, 0.0, 0.0),
        "hand_l": (0.15, -0.38, 1.44),   # Lead jab hand high & forward
        "hand_r": (-0.14, -0.26, 1.46),  # Rear power hand glued by right cheek!
        "elbow_l": (0.24, -0.18, 1.14),  # Tight tucked boxing elbows protecting ribs
        "elbow_r": (-0.24, -0.06, 1.14),
        "foot_l": (0.16, -0.25, 0.095),  # Lead left foot forward
        "foot_r": (-0.20, 0.24, 0.095),  # Rear right foot anchored back
        "foot_l_rot": (0.0, 0.0, -14.0),
        "foot_r_rot": (0.0, 0.0, -36.0),
        "knee_l": (0.22, -0.70, 0.48),
        "knee_r": (-0.34, -0.22, 0.48),
        "hand_l_rot": (0.0, 0.0, 0.0),
        "hand_r_rot": (0.0, 0.0, 0.0),
    }
    p = {**base, **pose}

    reset_pose(arm_obj)
    set_pelvis_pose(arm_obj, p["pelvis_pos"], p["pelvis_rot"])
    set_torso_rot(arm_obj, "Spine", p["spine_rot"])
    set_torso_rot(arm_obj, "Chest", p["chest_rot"])
    set_torso_rot(arm_obj, "Neck", p["neck_rot"])
    set_torso_rot(arm_obj, "Head", p["head_rot"])
    set_torso_rot(arm_obj, "Clavicle.L", p["clav_l"])
    set_torso_rot(arm_obj, "Clavicle.R", p["clav_r"])

    set_ctrl_pos(arm_obj, "IK_Hand.L", p["hand_l"])
    set_ctrl_pos(arm_obj, "IK_Hand.R", p["hand_r"])
    set_ctrl_pos(arm_obj, "Pole_Elbow.L", p["elbow_l"])
    set_ctrl_pos(arm_obj, "Pole_Elbow.R", p["elbow_r"])
    set_ctrl_pos(arm_obj, "IK_Foot.L", p["foot_l"], p["foot_l_rot"])
    set_ctrl_pos(arm_obj, "IK_Foot.R", p["foot_r"], p["foot_r_rot"])
    set_ctrl_pos(arm_obj, "Pole_Knee.L", p["knee_l"])
    set_ctrl_pos(arm_obj, "Pole_Knee.R", p["knee_r"])
    set_torso_rot(arm_obj, "Hand.L", p["hand_l_rot"])
    set_torso_rot(arm_obj, "Hand.R", p["hand_r_rot"])


def world_to_defender_pos(w_pos, pair_dist: float):
    """Transforms Shared Arena World coords (from Attacker origin, -Y forward) into Defender local space."""
    return (-w_pos[0], -(w_pos[1] + pair_dist), w_pos[2])


def world_to_defender_pose(w_pose: dict, pair_dist: float) -> dict:
    """
    Converts a defender pose specified in Shared Arena World coordinates
    (same coordinate frame as Attacker: -Y toward Defender's side, +X Attacker's Left)
    into Defender's own local armature coordinates!
    Note: Rotations (pitch, roll, yaw) in w_pose are written in Defender's OWN forward sense
    (so +pitch = Defender leans toward Attacker, +yaw = Defender twists left), while ALL
    3D target positions (pelvis_pos, hand_l/r, elbow_l/r, foot_l/r, knee_l/r) are converted
    directly from shared arena world points!
    """
    out = dict(w_pose)
    for k in ("pelvis_pos", "hand_l", "hand_r", "elbow_l", "elbow_r", "foot_l", "foot_r", "knee_l", "knee_r"):
        if k in out:
            out[k] = world_to_defender_pos(out[k], pair_dist)
    return out


# ---------------------------------------------------------------------------
# Baking Pipeline: IK Control Keyframes -> Clean Deform Bone Actions + Headband Whip
# ---------------------------------------------------------------------------
def bake_clip_from_keyframes(arm_obj, clip_name: str, keyframes: list, end_frame: int, is_loop: bool = False):
    """
    Evaluates the IK rig across [1..end_frame], records exact evaluated local transforms
    of all DEFORM_BONES (zero IK constraints needed at runtime in Three.js or Unity!),
    and adds automatic inertial follow-through whip onto Headband_L1..3 / R1..3!
    """
    scene = bpy.context.scene
    scene.frame_start = 1
    scene.frame_end = end_frame

    # 1. Create temporary control action on IK + spine bones
    ctrl_act = bpy.data.actions.new(name=f"_tmp_ctrl_{clip_name}")
    if arm_obj.animation_data is None:
        arm_obj.animation_data_create()
    arm_obj.animation_data.action = ctrl_act

    ctrl_bones = [
        "Pelvis", "Spine", "Chest", "Neck", "Head",
        "Clavicle.L", "Clavicle.R", "Hand.L", "Hand.R",
        "IK_Hand.L", "IK_Hand.R", "Pole_Elbow.L", "Pole_Elbow.R",
        "IK_Foot.L", "IK_Foot.R", "Pole_Knee.L", "Pole_Knee.R",
    ]
    for frame, pose_dict in keyframes:
        scene.frame_set(frame)
        apply_pose_dict(arm_obj, pose_dict)
        for bn in ctrl_bones:
            pb = arm_obj.pose.bones[bn]
            pb.keyframe_insert(data_path="location", frame=frame)
            pb.keyframe_insert(data_path="rotation_euler", frame=frame)

    # Set interpolation curves to smooth snappy Bezier
    if ctrl_act.layers:
        pass  # Blender 5.3 Action slots handled cleanly by keyframe_insert

    # 2. Sample evaluated deform-bone matrices frame-by-frame
    sampled_loc = {bn: {} for bn in DEFORM_BONES}
    sampled_rot = {bn: {} for bn in DEFORM_BONES}
    head_positions = {}

    for f in range(1, end_frame + 1):
        scene.frame_set(f)
        bpy.context.view_layer.update()
        # Capture Head tail world pos for headband inertia whip
        pb_head = arm_obj.pose.bones["Head"]
        head_positions[f] = (arm_obj.matrix_world @ pb_head.tail).copy()

        for bn in DEFORM_BONES:
            if bn.startswith("Headband_"):
                continue
            pb = arm_obj.pose.bones[bn]
            # Convert evaluated pose matrix into exact bone-local basis matrix (parent-relative)!
            if pb.parent is not None:
                m_parent_inv = pb.parent.matrix.inverted()
                m_rest_rel = pb.parent.bone.matrix_local.inverted() @ pb.bone.matrix_local
                m_basis = m_rest_rel.inverted() @ m_parent_inv @ pb.matrix
            else:
                m_basis = pb.bone.matrix_local.inverted() @ pb.matrix
            loc, quat, _ = m_basis.decompose()
            sampled_loc[bn][f] = loc.copy()
            sampled_rot[bn][f] = quat.copy()

    # 3. Compute procedural headband-tail follow-through whip (Spider-Verse / BREKEKEKEX!)
    for side_tag, phase_off in (("L", 0.0), ("R", 1.1)):
        for seg_i in (1, 2, 3):
            bn = f"Headband_{side_tag}{seg_i}"
            pb = arm_obj.pose.bones[bn]
            amp = 0.65 + 0.35 * seg_i
            for f in range(1, end_frame + 1):
                f_prev = max(1, f - 2) if not is_loop else (((f - 3) % end_frame) + 1)
                vel = (head_positions[f] - head_positions[f_prev]) * (FPS * 0.5)
                t_norm = (f - 1) / max(1, end_frame - 1)
                # Ambient fighting flutter + sharp velocity drag opposite head motion
                flutter = math.sin(t_norm * 2.0 * math.pi + phase_off - seg_i * 0.85) * 9.0 * amp
                whip_pitch = max(-42.0, min(42.0, -vel.y * 16.0 * amp - vel.z * 10.0 * amp + flutter))
                whip_yaw = max(-45.0, min(45.0, -vel.x * 20.0 * amp + flutter * 0.5))
                eul = world_rot_to_bone_euler(pb, whip_pitch, 0.0, whip_yaw)
                sampled_loc[bn][f] = Vector((0.0, 0.0, 0.0))
                sampled_rot[bn][f] = eul.to_quaternion()

    # 4. Build final clean baked Deform Action (QUATERNION rotation for zero gimbal flip in glTF/FBX!)
    baked_act = bpy.data.actions.new(name=clip_name)
    baked_act.use_fake_user = True
    arm_obj.animation_data.action = baked_act

    # Temporarily mute IK constraints while writing baked keyframes
    for pb in arm_obj.pose.bones:
        for c in pb.constraints:
            c.mute = True
        if pb.name in DEFORM_BONES:
            pb.rotation_mode = "QUATERNION"

    # Keep quaternion hemisphere continuity frame-to-frame (prevents 360-deg slerp flips!)
    prev_q = {}
    for f in range(1, end_frame + 1):
        for bn in DEFORM_BONES:
            pb = arm_obj.pose.bones[bn]
            q = sampled_rot[bn][f].copy()
            if bn in prev_q and q.dot(prev_q[bn]) < 0.0:
                q.negate()
            prev_q[bn] = q.copy()
            pb.location = sampled_loc[bn][f]
            pb.rotation_quaternion = q
            if bn in ("Root", "Pelvis"):
                pb.keyframe_insert(data_path="location", frame=f)
            pb.keyframe_insert(data_path="rotation_quaternion", frame=f)

    # Restore IK constraints & Euler mode for next clip authoring
    for pb in arm_obj.pose.bones:
        for c in pb.constraints:
            c.mute = False
        pb.rotation_mode = "XYZ"

    # Push baked clip onto NLA track so glTF & FBX export EVERY clip automatically!
    track = arm_obj.animation_data.nla_tracks.new()
    track.name = clip_name
    strip = track.strips.new(clip_name, 1, baked_act)
    strip.name = clip_name
    track.mute = True

    bpy.data.actions.remove(ctrl_act)
    return baked_act


# ---------------------------------------------------------------------------
# Animation Catalog Definition (48 Clips: Locomotion, Striking, Defense, Paired Grappling!)
# ---------------------------------------------------------------------------
def build_clip_definitions():
    """
    Returns list of (name, end_frame, impact_frame, is_loop, category, pair_dist, paired_with, keyframes)
    """
    clips = []

    def add(name, end_f, impact_f, is_loop, cat, kfs, pair_dist=0.0, paired_with=None):
        clips.append({
            "name": name,
            "end_frame": end_f,
            "duration": round((end_f - 1) / FPS, 3),
            "impact_time": round((impact_f - 1) / FPS, 3),
            "is_loop": is_loop,
            "category": cat,
            "pair_distance": pair_dist,
            "paired_with": paired_with,
            "keyframes": kfs,
        })

    G = {}  # Default tight orthodox MMA guard!

    # =========================================================================
    # 1. LOCOMOTION & STANCE (6 Clips)
    # =========================================================================
    # IdleGuard: lively rhythmic Muay Thai / MMA bounce & breathing guard
    add("IdleGuard", 25, 13, True, "locomotion", [
        (1, G),
        (7, {"pelvis_pos": (0.01, 0.01, 0.825), "spine_rot": (11, 0, -8), "hand_l": (0.14, -0.40, 1.41), "hand_r": (-0.13, -0.25, 1.43)}),
        (13, {"pelvis_pos": (-0.01, 0.03, 0.870), "spine_rot": (6, 0, -5), "hand_l": (0.16, -0.37, 1.46), "hand_r": (-0.15, -0.23, 1.48)}),
        (19, {"pelvis_pos": (0.01, 0.02, 0.835), "spine_rot": (10, 0, -8), "hand_l": (0.15, -0.39, 1.42), "hand_r": (-0.14, -0.24, 1.44)}),
        (25, G),
    ])

    # ExhaustedIdle: heavy-breathing slumped guard when cardio/stamina drops under 25%
    add("ExhaustedIdle", 31, 15, True, "locomotion", [
        (1, {"pelvis_pos": (0.0, 0.02, 0.80), "pelvis_rot": (12, 0, -14), "spine_rot": (16, 0, -6), "chest_rot": (14, 0, -4), "head_rot": (14, 0, 12), "hand_l": (0.16, -0.34, 1.30), "hand_r": (-0.16, -0.22, 1.28)}),
        (15, {"pelvis_pos": (0.0, 0.03, 0.77), "pelvis_rot": (16, 0, -14), "spine_rot": (22, 0, -6), "chest_rot": (18, 0, -4), "head_rot": (18, 0, 12), "hand_l": (0.18, -0.32, 1.24), "hand_r": (-0.18, -0.20, 1.22)}),
        (31, {"pelvis_pos": (0.0, 0.02, 0.80), "pelvis_rot": (12, 0, -14), "spine_rot": (16, 0, -6), "chest_rot": (14, 0, -4), "head_rot": (14, 0, 12), "hand_l": (0.16, -0.34, 1.30), "hand_r": (-0.16, -0.22, 1.28)}),
    ])

    # StepForward: stalking pressure step (lead foot shoots forward, rear slides cleanly!)
    add("StepForward", 15, 8, True, "locomotion", [
        (1, G),
        (5, {"pelvis_pos": (0.0, -0.05, 0.83), "foot_l": (0.17, -0.38, 0.14), "foot_r": (-0.20, 0.24, 0.095), "hand_l": (0.15, -0.44, 1.45)}),
        (9, {"pelvis_pos": (0.0, -0.10, 0.85), "foot_l": (0.17, -0.38, 0.095), "foot_r": (-0.19, 0.14, 0.13), "hand_l": (0.14, -0.46, 1.44)}),
        (15, G),
    ])

    # StepBack: sharp tactical retreat
    add("StepBack", 15, 8, True, "locomotion", [
        (1, G),
        (5, {"pelvis_pos": (0.0, 0.08, 0.83), "foot_r": (-0.21, 0.36, 0.14), "foot_l": (0.16, -0.25, 0.095), "hand_l": (0.15, -0.35, 1.48)}),
        (9, {"pelvis_pos": (0.0, 0.12, 0.86), "foot_r": (-0.21, 0.36, 0.095), "foot_l": (0.15, -0.14, 0.13)}),
        (15, G),
    ])

    # CircleLeft: lateral cage-cutting footwork (+X)
    add("CircleLeft", 17, 9, True, "locomotion", [
        (1, G),
        (6, {"pelvis_pos": (0.08, 0.02, 0.83), "foot_l": (0.28, -0.26, 0.14), "foot_r": (-0.18, 0.24, 0.095), "spine_rot": (9, 6, -6)}),
        (11, {"pelvis_pos": (0.10, 0.02, 0.86), "foot_l": (0.26, -0.25, 0.095), "foot_r": (-0.10, 0.23, 0.13), "spine_rot": (7, -3, -6)}),
        (17, G),
    ])

    # CircleRight: circling away from opponent's power hand (-X)
    add("CircleRight", 17, 9, True, "locomotion", [
        (1, G),
        (6, {"pelvis_pos": (-0.08, 0.02, 0.83), "foot_r": (-0.32, 0.24, 0.14), "foot_l": (0.16, -0.25, 0.095), "spine_rot": (9, -6, -6)}),
        (11, {"pelvis_pos": (-0.10, 0.02, 0.86), "foot_r": (-0.30, 0.24, 0.095), "foot_l": (0.08, -0.24, 0.13), "spine_rot": (7, 3, -6)}),
        (17, G),
    ])

    # WalkoutIntro: dramatic glove-clap + combat stance drop (for Splash & VS screen!)
    add("WalkoutIntro", 37, 20, False, "locomotion", [
        (1, {"pelvis_pos": (0.0, 0.05, 0.90), "pelvis_rot": (0, 0, 0), "spine_rot": (2, 0, 0), "chest_rot": (0, 0, 0), "head_rot": (0, 0, 0), "hand_l": (0.34, -0.10, 1.02), "hand_r": (-0.34, -0.10, 1.02), "foot_l": (0.15, -0.02, 0.095), "foot_r": (-0.15, 0.02, 0.095)}),
        (10, {"pelvis_pos": (0.0, 0.03, 0.88), "pelvis_rot": (2, 0, -10), "hand_l": (0.24, -0.34, 1.32), "hand_r": (-0.24, -0.34, 1.32), "elbow_l": (0.40, 0.02, 1.12), "elbow_r": (-0.40, 0.02, 1.12)}),
        (18, {"pelvis_pos": (0.0, 0.01, 0.84), "pelvis_rot": (5, 0, -18), "hand_l": (0.04, -0.44, 1.36), "hand_r": (-0.04, -0.44, 1.36), "head_rot": (6, 0, 14)}),  # GLOVE SMASH!
        (24, {"pelvis_pos": (0.0, 0.01, 0.83), "pelvis_rot": (5, 0, -24), "hand_l": (0.20, -0.42, 1.46), "hand_r": (-0.18, -0.28, 1.46)}),
        (37, G),
    ])

    # =========================================================================
    # 2. STRIKING — BOXING, MUAY THAI, KICKBOXING (15 Snappy Clips)
    # =========================================================================
    # Jab: explosive lead snap, shoulder shields chin, rear glove glued to right cheek!
    add("Jab", 15, 6, False, "striking", [
        (1, G),
        (3, {"pelvis_pos": (0.0, -0.02, 0.835), "pelvis_rot": (7, 0, -20), "chest_rot": (9, 0, -14), "hand_l": (0.16, -0.32, 1.45), "hand_r": (-0.11, -0.22, 1.48)}),
        (6, {"pelvis_pos": (0.0, -0.10, 0.840), "pelvis_rot": (10, 0, -34), "spine_rot": (10, 0, -12), "chest_rot": (12, 0, -24), "head_rot": (-6, -4, 48), "hand_l": (0.02, -0.92, 1.50), "elbow_l": (0.24, -0.46, 1.44), "hand_r": (-0.10, -0.20, 1.50), "foot_l": (0.16, -0.32, 0.095)}),
        (9, {"pelvis_pos": (0.0, -0.09, 0.842), "pelvis_rot": (9, 0, -32), "chest_rot": (11, 0, -20), "head_rot": (-6, -4, 44), "hand_l": (0.02, -0.88, 1.50), "elbow_l": (0.24, -0.44, 1.44), "hand_r": (-0.10, -0.20, 1.50), "foot_l": (0.16, -0.30, 0.095)}),
        (15, G),
    ])

    # Cross: full rear hip pivot (+yaw drives RIGHT shoulder forward like a cannon!)
    add("Cross", 19, 8, False, "striking", [
        (1, G),
        (4, {"pelvis_pos": (-0.02, 0.04, 0.825), "pelvis_rot": (6, 0, -36), "chest_rot": (8, 0, -18), "hand_r": (-0.22, -0.14, 1.44), "hand_l": (0.16, -0.38, 1.44)}),
        (8, {"pelvis_pos": (0.02, -0.12, 0.835), "pelvis_rot": (12, 4, 24), "spine_rot": (10, 2, 14), "chest_rot": (14, 4, 24), "head_rot": (-8, 6, -44), "hand_r": (-0.02, -0.96, 1.50), "elbow_r": (-0.22, -0.48, 1.45), "hand_l": (0.14, -0.26, 1.48), "elbow_l": (0.24, -0.14, 1.18), "foot_r": (-0.18, 0.22, 0.115), "foot_r_rot": (-25, 0, 10)}),
        (12, {"pelvis_pos": (0.02, -0.11, 0.840), "pelvis_rot": (11, 4, 22), "chest_rot": (13, 3, 20), "head_rot": (-8, 5, -40), "hand_r": (-0.02, -0.92, 1.50), "elbow_r": (-0.22, -0.45, 1.45), "hand_l": (0.14, -0.26, 1.48), "elbow_l": (0.24, -0.14, 1.18)}),
        (19, G),
    ])

    # LeadHook: wicked horizontal torque left hook across chin
    add("LeadHook", 19, 8, False, "striking", [
        (1, G),
        (4, {"pelvis_pos": (0.04, -0.02, 0.81), "pelvis_rot": (8, 5, -4), "chest_rot": (10, 4, 14), "hand_l": (0.34, -0.34, 1.44), "elbow_l": (0.48, -0.08, 1.42), "hand_r": (-0.10, -0.24, 1.49)}),
        (8, {"pelvis_pos": (-0.02, -0.08, 0.84), "pelvis_rot": (8, -6, -48), "spine_rot": (8, -4, -18), "chest_rot": (10, -4, -26), "head_rot": (-6, 4, 62), "hand_l": (-0.18, -0.68, 1.50), "elbow_l": (0.28, -0.52, 1.49), "hand_r": (-0.12, -0.22, 1.49)}),
        (12, {"pelvis_pos": (-0.02, -0.07, 0.84), "pelvis_rot": (8, -5, -44), "chest_rot": (9, -3, -22), "hand_l": (-0.22, -0.62, 1.50), "elbow_l": (0.24, -0.48, 1.49)}),
        (19, G),
    ])

    # RearHook: heavy sweeping power hook from right side
    add("RearHook", 21, 9, False, "striking", [
        (1, G),
        (5, {"pelvis_pos": (-0.04, 0.04, 0.81), "pelvis_rot": (7, -6, -42), "chest_rot": (8, -5, -24), "hand_r": (-0.36, -0.18, 1.44), "elbow_r": (-0.52, 0.05, 1.42)}),
        (9, {"pelvis_pos": (0.03, -0.10, 0.84), "pelvis_rot": (10, 6, 36), "spine_rot": (10, 4, 18), "chest_rot": (12, 4, 26), "head_rot": (-6, -4, -56), "hand_r": (0.18, -0.70, 1.50), "elbow_r": (-0.26, -0.54, 1.49), "hand_l": (0.12, -0.24, 1.49)}),
        (13, {"pelvis_pos": (0.03, -0.09, 0.84), "pelvis_rot": (9, 5, 32), "chest_rot": (10, 3, 22), "hand_r": (0.22, -0.62, 1.50), "elbow_r": (-0.22, -0.50, 1.49)}),
        (21, G),
    ])

    # LiverHook: level-change dip + ripping lead body shovel-hook into liver!
    add("LiverHook", 21, 9, False, "striking", [
        (1, G),
        (5, {"pelvis_pos": (0.08, -0.06, 0.69), "pelvis_rot": (14, 10, 4), "spine_rot": (14, 8, 10), "chest_rot": (14, 8, 12), "hand_l": (0.36, -0.30, 1.06), "elbow_l": (0.44, -0.02, 0.96), "hand_r": (-0.10, -0.28, 1.36)}),
        (9, {"pelvis_pos": (0.02, -0.14, 0.78), "pelvis_rot": (12, -6, -42), "spine_rot": (12, -6, -16), "chest_rot": (12, -6, -24), "head_rot": (-10, 4, 56), "hand_l": (-0.08, -0.74, 1.18), "elbow_l": (0.28, -0.40, 1.04), "hand_r": (-0.12, -0.26, 1.44)}),
        (13, {"pelvis_pos": (0.01, -0.12, 0.80), "pelvis_rot": (10, -5, -38), "hand_l": (-0.10, -0.68, 1.22), "elbow_l": (0.26, -0.36, 1.08)}),
        (21, G),
    ])

    # Uppercut: deep knee bend -> explosive rising chin destroyer!
    add("Uppercut", 21, 9, False, "striking", [
        (1, G),
        (5, {"pelvis_pos": (-0.05, 0.00, 0.70), "pelvis_rot": (16, -10, -34), "spine_rot": (16, -8, -10), "hand_r": (-0.24, -0.24, 0.98), "elbow_r": (-0.36, 0.08, 0.92), "hand_l": (0.14, -0.34, 1.36)}),
        (9, {"pelvis_pos": (0.02, -0.10, 0.91), "pelvis_rot": (-4, 6, 26), "spine_rot": (-6, 4, 16), "chest_rot": (-8, 4, 22), "head_rot": (8, -4, -42), "hand_r": (-0.04, -0.64, 1.64), "elbow_r": (-0.16, -0.44, 1.26), "hand_l": (0.12, -0.24, 1.52)}),
        (13, {"pelvis_pos": (0.02, -0.09, 0.90), "pelvis_rot": (-3, 5, 22), "hand_r": (-0.04, -0.60, 1.66), "elbow_r": (-0.16, -0.40, 1.30)}),
        (21, G),
    ])

    # Overhand: looping MMA bomb dipping head off centerline!
    add("Overhand", 23, 10, False, "striking", [
        (1, G),
        (5, {"pelvis_pos": (-0.06, 0.05, 0.80), "pelvis_rot": (10, -8, -46), "chest_rot": (12, -8, -26), "hand_r": (-0.34, 0.04, 1.56), "elbow_r": (-0.48, 0.24, 1.48)}),
        (10, {"pelvis_pos": (0.08, -0.18, 0.76), "pelvis_rot": (22, 16, 44), "spine_rot": (18, 12, 20), "chest_rot": (16, 12, 26), "head_rot": (-14, -14, -64), "hand_r": (0.04, -0.88, 1.48), "elbow_r": (-0.18, -0.42, 1.62), "hand_l": (0.16, -0.22, 1.34), "foot_l": (0.20, -0.36, 0.095)}),
        (14, {"pelvis_pos": (0.07, -0.16, 0.78), "pelvis_rot": (20, 14, 40), "hand_r": (0.10, -0.82, 1.44), "elbow_r": (-0.14, -0.38, 1.58)}),
        (23, G),
    ])

    # LowKick: Muay Thai calf/thigh chopper — lead foot plants & turns, rear shin whips horizontally!
    add("LowKick", 23, 10, False, "striking", [
        (1, G),
        (5, {"pelvis_pos": (0.12, -0.06, 0.86), "pelvis_rot": (4, 8, -14), "foot_l": (0.24, -0.28, 0.095), "foot_l_rot": (0, 0, 22), "foot_r": (-0.28, 0.14, 0.36), "knee_r": (-0.52, -0.26, 0.56), "hand_r": (-0.24, -0.16, 1.42)}),
        (10, {"pelvis_pos": (0.14, -0.08, 0.88), "pelvis_rot": (2, 18, 52), "spine_rot": (2, 10, -14), "chest_rot": (4, 8, -22), "head_rot": (-4, -12, -16), "foot_l": (0.24, -0.28, 0.095), "foot_l_rot": (0, 0, 48), "foot_r": (0.16, -0.78, 0.44), "foot_r_rot": (40, -65, 65), "knee_r": (-0.12, -0.62, 0.62), "hand_r": (-0.36, 0.18, 1.22), "hand_l": (0.10, -0.26, 1.52)}),
        (14, {"pelvis_pos": (0.14, -0.08, 0.88), "pelvis_rot": (2, 16, 48), "foot_l": (0.24, -0.28, 0.095), "foot_r": (0.20, -0.74, 0.44), "knee_r": (-0.08, -0.58, 0.60), "hand_r": (-0.34, 0.16, 1.24)}),
        (23, G),
    ])

    # BodyKick: explosive full hip-turnover Muay Thai roundhouse to opponent's ribs!
    add("BodyKick", 25, 11, False, "striking", [
        (1, G),
        (5, {"pelvis_pos": (0.14, -0.06, 0.87), "pelvis_rot": (0, 12, 10), "foot_l": (0.24, -0.28, 0.095), "foot_l_rot": (0, 0, 35), "foot_r": (-0.36, 0.08, 0.54), "knee_r": (-0.56, -0.34, 0.84)}),
        (11, {"pelvis_pos": (0.18, -0.08, 0.89), "pelvis_rot": (-8, 32, 68), "spine_rot": (-4, 14, -18), "chest_rot": (-2, 10, -26), "head_rot": (4, -18, -24), "foot_l": (0.24, -0.28, 0.095), "foot_l_rot": (0, 0, 62), "foot_r": (0.10, -0.86, 1.06), "foot_r_rot": (55, -80, 70), "knee_r": (-0.14, -0.62, 1.04), "hand_r": (-0.38, 0.24, 1.12), "hand_l": (0.10, -0.24, 1.52)}),
        (15, {"pelvis_pos": (0.18, -0.08, 0.89), "pelvis_rot": (-8, 30, 64), "foot_l": (0.24, -0.28, 0.095), "foot_r": (0.16, -0.82, 1.04), "knee_r": (-0.10, -0.58, 1.02)}),
        (25, G),
    ])

    # HighKick: full lean-back head-hunting roundhouse kick!
    add("HighKick", 27, 12, False, "striking", [
        (1, G),
        (6, {"pelvis_pos": (0.16, -0.05, 0.88), "pelvis_rot": (-6, 18, 16), "foot_l": (0.24, -0.26, 0.095), "foot_l_rot": (0, 0, 40), "foot_r": (-0.38, 0.04, 0.68), "knee_r": (-0.56, -0.38, 1.04)}),
        (12, {"pelvis_pos": (0.20, -0.06, 0.90), "pelvis_rot": (-18, 44, 76), "spine_rot": (-8, 16, -18), "chest_rot": (-4, 14, -26), "head_rot": (6, -24, -28), "foot_l": (0.24, -0.26, 0.095), "foot_l_rot": (0, 0, 72), "foot_r": (0.04, -0.80, 1.56), "foot_r_rot": (65, -85, 75), "knee_r": (-0.12, -0.54, 1.32), "hand_r": (-0.38, 0.26, 1.05), "hand_l": (0.14, -0.22, 1.48)}),
        (16, {"pelvis_pos": (0.20, -0.06, 0.90), "pelvis_rot": (-16, 40, 72), "foot_l": (0.24, -0.26, 0.095), "foot_r": (0.12, -0.76, 1.52), "knee_r": (-0.08, -0.52, 1.28)}),
        (27, G),
    ])

    # QuestionMarkKick: low teep-fake chamber -> sudden vertical snap down to head!
    add("QuestionMarkKick", 27, 14, False, "striking", [
        (1, G),
        (6, {"pelvis_pos": (0.12, -0.04, 0.88), "pelvis_rot": (-6, 8, -10), "foot_l": (0.22, -0.26, 0.095), "foot_r": (-0.14, -0.34, 0.62), "knee_r": (-0.14, -0.68, 0.98)}),  # Low fake!
        (10, {"pelvis_pos": (0.18, -0.06, 0.90), "pelvis_rot": (-14, 34, 48), "foot_l": (0.22, -0.26, 0.095), "foot_r": (-0.28, -0.44, 1.18), "knee_r": (-0.34, -0.56, 1.24)}),
        (14, {"pelvis_pos": (0.20, -0.06, 0.90), "pelvis_rot": (-18, 44, 74), "spine_rot": (-6, 16, -20), "foot_l": (0.22, -0.26, 0.095), "foot_r": (0.06, -0.82, 1.54), "knee_r": (-0.10, -0.52, 1.32), "hand_r": (-0.36, 0.22, 1.08)}),
        (18, {"pelvis_pos": (0.18, -0.06, 0.89), "pelvis_rot": (-14, 36, 62), "foot_l": (0.22, -0.26, 0.095), "foot_r": (0.14, -0.76, 1.44)}),
        (27, G),
    ])

    # SpinningWheelKick: full 360-deg back-spin heel whip!
    add("SpinningWheelKick", 31, 15, False, "striking", [
        (1, G),
        (6, {"pelvis_pos": (0.08, -0.04, 0.84), "pelvis_rot": (12, 0, -95), "spine_rot": (8, 0, -25), "foot_l": (0.18, -0.24, 0.095), "foot_l_rot": (0, 0, -90), "foot_r": (-0.14, 0.20, 0.14)}),
        (10, {"pelvis_pos": (0.10, -0.06, 0.86), "pelvis_rot": (16, -12, -175), "spine_rot": (10, -8, -20), "foot_l": (0.18, -0.24, 0.095), "foot_l_rot": (0, 0, -170), "foot_r": (0.34, 0.24, 0.96), "knee_r": (0.44, 0.18, 1.10)}),
        (15, {"pelvis_pos": (0.10, -0.06, 0.88), "pelvis_rot": (-14, 38, -265), "spine_rot": (-6, 14, -15), "foot_l": (0.18, -0.24, 0.095), "foot_l_rot": (0, 0, -260), "foot_r": (-0.02, -0.84, 1.50), "knee_r": (0.16, -0.54, 1.30), "hand_l": (0.26, 0.24, 1.18), "hand_r": (-0.26, -0.22, 1.38)}),
        (20, {"pelvis_pos": (0.06, -0.04, 0.86), "pelvis_rot": (4, 12, -330), "foot_l": (0.18, -0.24, 0.095), "foot_r": (-0.36, -0.24, 0.62)}),
        (31, G),
    ])

    # TeepPush: sharp chambered Muay Thai front push-kick right to the midsection!
    add("TeepPush", 21, 9, False, "striking", [
        (1, G),
        (5, {"pelvis_pos": (-0.08, 0.06, 0.88), "pelvis_rot": (-8, -6, -16), "foot_r": (-0.16, 0.18, 0.095), "foot_l": (0.14, -0.26, 0.64), "knee_l": (0.16, -0.72, 1.06)}),
        (9, {"pelvis_pos": (-0.08, -0.04, 0.90), "pelvis_rot": (-18, -8, -10), "spine_rot": (-10, 0, -4), "chest_rot": (-8, 0, -4), "head_rot": (16, 0, 12), "foot_r": (-0.16, 0.18, 0.095), "foot_l": (0.04, -0.94, 1.10), "foot_l_rot": (-65, 0, 0), "knee_l": (0.08, -0.62, 1.08), "hand_l": (0.34, 0.14, 1.24), "hand_r": (-0.12, -0.22, 1.50)}),
        (13, {"pelvis_pos": (-0.08, -0.02, 0.89), "pelvis_rot": (-14, -6, -12), "foot_r": (-0.16, 0.18, 0.095), "foot_l": (0.06, -0.84, 1.06), "knee_l": (0.10, -0.58, 1.06)}),
        (21, G),
    ])

    # ElbowSlash: close-range slicing horizontal Muay Thai elbow!
    add("ElbowSlash", 19, 8, False, "striking", [
        (1, G),
        (4, {"pelvis_pos": (-0.02, -0.02, 0.83), "pelvis_rot": (8, -4, -38), "chest_rot": (8, -4, -22), "hand_r": (-0.28, -0.24, 1.50), "elbow_r": (-0.48, -0.04, 1.52)}),
        (8, {"pelvis_pos": (0.02, -0.14, 0.85), "pelvis_rot": (12, 6, 36), "spine_rot": (10, 4, 18), "chest_rot": (12, 4, 28), "head_rot": (-8, -4, -56), "hand_r": (0.14, -0.32, 1.54), "elbow_r": (-0.02, -0.74, 1.54), "hand_l": (0.14, -0.22, 1.50)}),
        (12, {"pelvis_pos": (0.02, -0.12, 0.85), "pelvis_rot": (10, 5, 32), "hand_r": (0.18, -0.28, 1.52), "elbow_r": (0.04, -0.70, 1.52)}),
        (19, G),
    ])

    # SpinningElbow: full explosive back-spin slicing elbow!
    add("SpinningElbow", 25, 12, False, "striking", [
        (1, G),
        (5, {"pelvis_pos": (0.04, -0.06, 0.84), "pelvis_rot": (8, 0, -100), "chest_rot": (8, 0, -24), "foot_l": (0.16, -0.30, 0.095), "foot_l_rot": (0, 0, -90)}),
        (12, {"pelvis_pos": (0.02, -0.16, 0.85), "pelvis_rot": (12, 4, -220), "spine_rot": (10, 2, -24), "chest_rot": (12, 2, -26), "foot_l": (0.16, -0.30, 0.095), "foot_r": (-0.12, -0.10, 0.095), "hand_r": (0.16, -0.28, 1.54), "elbow_r": (-0.04, -0.78, 1.54)}),
        (16, {"pelvis_pos": (0.02, -0.14, 0.85), "pelvis_rot": (10, 2, -290), "hand_r": (0.12, -0.26, 1.50)}),
        (25, G),
    ])

    # SlipCrossCounter: head slip outside lead punch -> rifle rear cross counter!
    add("SlipCrossCounter", 29, 13, False, "striking", [
        (1, G),
        (6, {"pelvis_pos": (-0.12, -0.02, 0.74), "pelvis_rot": (14, -14, -38), "spine_rot": (14, -12, -14), "chest_rot": (12, -10, -16), "head_rot": (-8, 12, 44), "hand_l": (0.04, -0.36, 1.40), "hand_r": (-0.28, -0.18, 1.38)}),
        (13, {"pelvis_pos": (0.04, -0.14, 0.85), "pelvis_rot": (10, 6, 30), "spine_rot": (8, 4, 16), "chest_rot": (12, 4, 24), "head_rot": (-8, 4, -46), "hand_r": (-0.02, -0.98, 1.52), "elbow_r": (-0.20, -0.48, 1.46), "hand_l": (0.14, -0.26, 1.48), "foot_r": (-0.18, 0.22, 0.12)}),
        (18, {"pelvis_pos": (0.03, -0.12, 0.85), "pelvis_rot": (9, 4, 22), "hand_r": (-0.04, -0.90, 1.50)}),
        (29, G),
    ])

    # DuckUppercut: bob-and-weave roll under hook -> rising rear chin uppercut!
    add("DuckUppercut", 31, 15, False, "striking", [
        (1, G),
        (7, {"pelvis_pos": (-0.06, -0.04, 0.62), "pelvis_rot": (24, -10, -28), "spine_rot": (22, -8, -8), "head_rot": (-12, 8, 22), "hand_l": (0.14, -0.34, 1.24), "hand_r": (-0.22, -0.22, 0.96)}),
        (15, {"pelvis_pos": (0.02, -0.12, 0.92), "pelvis_rot": (-6, 8, 26), "spine_rot": (-8, 4, 16), "chest_rot": (-8, 4, 22), "head_rot": (8, -4, -42), "hand_r": (-0.04, -0.68, 1.66), "elbow_r": (-0.16, -0.46, 1.28), "hand_l": (0.12, -0.24, 1.52)}),
        (20, {"pelvis_pos": (0.02, -0.10, 0.90), "hand_r": (-0.04, -0.60, 1.62)}),
        (31, G),
    ])

    # =========================================================================
    # 3. DEFENSE & HIT REACTIONS (11 Expressive Clips)
    # =========================================================================
    # HighGuardBlock: tight shell forearms locked against temples absorbing shock
    add("HighGuardBlock", 17, 6, False, "defense", [
        (1, G),
        (5, {"pelvis_pos": (0.0, 0.06, 0.81), "pelvis_rot": (12, 0, -18), "spine_rot": (14, 0, -4), "chest_rot": (12, 0, -4), "head_rot": (14, 0, 18), "hand_l": (0.10, -0.24, 1.56), "hand_r": (-0.10, -0.24, 1.56), "elbow_l": (0.14, -0.44, 1.36), "elbow_r": (-0.14, -0.44, 1.36)}),
        (11, {"pelvis_pos": (0.0, 0.05, 0.82), "pelvis_rot": (10, 0, -20), "hand_l": (0.11, -0.26, 1.55), "hand_r": (-0.11, -0.26, 1.55), "elbow_l": (0.16, -0.42, 1.35), "elbow_r": (-0.16, -0.42, 1.35)}),
        (17, G),
    ])

    # SlipLeft: sharp defensive boxing head-slip off centerline to the left (+X)
    add("SlipLeft", 17, 7, False, "defense", [
        (1, G),
        (6, {"pelvis_pos": (0.10, -0.04, 0.76), "pelvis_rot": (14, 14, -10), "spine_rot": (14, 14, 6), "chest_rot": (12, 10, 10), "head_rot": (-10, -12, 0), "hand_l": (0.28, -0.34, 1.38), "hand_r": (0.02, -0.28, 1.42)}),
        (11, {"pelvis_pos": (0.08, -0.03, 0.78), "pelvis_rot": (12, 12, -12), "spine_rot": (12, 12, 4), "hand_l": (0.26, -0.35, 1.40), "hand_r": (0.00, -0.27, 1.43)}),
        (17, G),
    ])

    # SlipRight: sharp defensive slip to the right (-X) loading rear cross!
    add("SlipRight", 17, 7, False, "defense", [
        (1, G),
        (6, {"pelvis_pos": (-0.10, -0.02, 0.76), "pelvis_rot": (14, -14, -36), "spine_rot": (14, -14, -12), "chest_rot": (12, -10, -14), "head_rot": (-10, 12, 42), "hand_l": (-0.02, -0.36, 1.40), "hand_r": (-0.28, -0.24, 1.40)}),
        (11, {"pelvis_pos": (-0.08, -0.01, 0.78), "pelvis_rot": (12, -12, -32)}),
        (17, G),
    ])

    # LegKickCheck: textbook Muay Thai raised lead shin-to-elbow defense!
    add("LegKickCheck", 19, 7, False, "defense", [
        (1, G),
        (6, {"pelvis_pos": (-0.08, 0.06, 0.87), "pelvis_rot": (4, -6, -12), "foot_r": (-0.16, 0.20, 0.095), "foot_l": (0.24, -0.22, 0.60), "foot_l_rot": (-25, 0, 28), "knee_l": (0.44, -0.58, 1.04), "hand_l": (0.14, -0.26, 1.50), "elbow_l": (0.26, -0.38, 1.18)}),
        (12, {"pelvis_pos": (-0.08, 0.06, 0.87), "foot_r": (-0.16, 0.20, 0.095), "foot_l": (0.24, -0.22, 0.58), "knee_l": (0.42, -0.56, 1.02)}),
        (19, G),
    ])

    # HitHead: violent head snap-back + guard flies open briefly!
    add("HitHead", 17, 5, False, "reaction", [
        (1, G),
        (4, {"pelvis_pos": (0.0, 0.14, 0.86), "pelvis_rot": (-12, 4, -12), "spine_rot": (-16, 6, 8), "chest_rot": (-18, 6, 14), "neck_rot": (-20, 8, 16), "head_rot": (-32, 10, 24), "hand_l": (0.34, -0.30, 1.42), "hand_r": (-0.34, -0.18, 1.40), "elbow_l": (0.44, 0.04, 1.18), "elbow_r": (-0.44, 0.16, 1.18)}),
        (9, {"pelvis_pos": (0.0, 0.12, 0.84), "pelvis_rot": (-8, 2, -16), "spine_rot": (-10, 4, 4), "head_rot": (-22, 6, 16), "hand_l": (0.28, -0.34, 1.42), "hand_r": (-0.28, -0.22, 1.42)}),
        (17, G),
    ])

    # HitBody: doubling over clutching liver/ribs!
    add("HitBody", 19, 6, False, "reaction", [
        (1, G),
        (5, {"pelvis_pos": (0.0, 0.12, 0.72), "pelvis_rot": (24, -8, -12), "spine_rot": (28, -10, -6), "chest_rot": (24, -8, -4), "head_rot": (16, 0, 12), "hand_l": (0.10, -0.30, 1.08), "hand_r": (-0.08, -0.28, 1.04), "elbow_l": (0.28, -0.02, 0.96), "elbow_r": (-0.26, 0.04, 0.96)}),
        (11, {"pelvis_pos": (0.0, 0.10, 0.75), "pelvis_rot": (18, -6, -16), "spine_rot": (20, -6, -6), "hand_l": (0.12, -0.32, 1.18), "hand_r": (-0.10, -0.26, 1.16)}),
        (19, G),
    ])

    # HitLeg: lead leg buckles inward from brutal calf kick!
    add("HitLeg", 17, 5, False, "reaction", [
        (1, G),
        (5, {"pelvis_pos": (0.08, 0.06, 0.74), "pelvis_rot": (12, 16, -6), "spine_rot": (10, -10, -8), "foot_l": (0.02, -0.22, 0.18), "knee_l": (-0.06, -0.62, 0.44), "hand_l": (0.30, -0.36, 1.32), "hand_r": (-0.24, -0.22, 1.38)}),
        (10, {"pelvis_pos": (0.05, 0.04, 0.79), "foot_l": (0.10, -0.24, 0.11), "knee_l": (0.10, -0.64, 0.46)}),
        (17, G),
    ])

    # HitStagger: rocked chicken-dance stagger backward on heels!
    add("HitStagger", 25, 8, False, "reaction", [
        (1, G),
        (6, {"pelvis_pos": (-0.08, 0.22, 0.80), "pelvis_rot": (-16, -12, -6), "spine_rot": (-14, -10, 12), "head_rot": (-24, -10, 18), "foot_r": (-0.24, 0.44, 0.10), "foot_l": (0.16, -0.06, 0.16), "hand_l": (0.42, -0.24, 1.32), "hand_r": (-0.42, -0.08, 1.36)}),
        (13, {"pelvis_pos": (0.08, 0.30, 0.78), "pelvis_rot": (-10, 12, -26), "spine_rot": (-8, 12, -10), "foot_r": (-0.24, 0.44, 0.10), "foot_l": (0.20, 0.02, 0.10), "hand_l": (0.32, -0.30, 1.34), "hand_r": (-0.30, -0.14, 1.36)}),
        (25, G),
    ])

    # KnockdownKO: dramatic KO collapse onto back on the canvas!
    add("KnockdownKO", 31, 16, False, "reaction", [
        (1, G),
        (6, {"pelvis_pos": (0.0, 0.18, 0.74), "pelvis_rot": (-24, 6, -8), "spine_rot": (-22, 6, 8), "head_rot": (-34, 8, 16), "hand_l": (0.46, -0.18, 1.38), "hand_r": (-0.46, -0.10, 1.36), "foot_l": (0.16, -0.18, 0.10), "foot_r": (-0.20, 0.30, 0.10)}),
        (13, {"pelvis_pos": (0.0, 0.42, 0.36), "pelvis_rot": (-62, 4, 0), "spine_rot": (-16, 0, 0), "chest_rot": (-12, 0, 0), "head_rot": (-18, 8, 12), "hand_l": (0.48, 0.30, 0.62), "hand_r": (-0.48, 0.28, 0.66), "foot_l": (0.18, -0.22, 0.26), "foot_r": (-0.20, -0.06, 0.18), "knee_l": (0.22, -0.20, 0.60), "knee_r": (-0.24, -0.04, 0.56)}),
        (19, {"pelvis_pos": (0.0, 0.52, 0.16), "pelvis_rot": (-88, 2, 0), "spine_rot": (-2, 0, 0), "chest_rot": (0, 0, 0), "head_rot": (8, 10, 18), "hand_l": (0.46, 0.88, 0.12), "hand_r": (-0.52, 0.78, 0.12), "elbow_l": (0.34, 0.78, 0.08), "elbow_r": (-0.38, 0.72, 0.08), "foot_l": (0.20, -0.24, 0.14), "foot_r": (-0.22, -0.20, 0.12), "knee_l": (0.22, 0.12, 0.34), "knee_r": (-0.24, 0.14, 0.26)}),
        (31, {"pelvis_pos": (0.0, 0.52, 0.15), "pelvis_rot": (-90, 0, 0), "spine_rot": (0, 0, 0), "chest_rot": (0, 0, 0), "head_rot": (4, 14, 22), "hand_l": (0.48, 0.92, 0.10), "hand_r": (-0.54, 0.82, 0.10), "elbow_l": (0.34, 0.80, 0.08), "elbow_r": (-0.38, 0.74, 0.08), "foot_l": (0.22, -0.26, 0.10), "foot_r": (-0.24, -0.22, 0.10), "knee_l": (0.22, 0.14, 0.24), "knee_r": (-0.24, 0.16, 0.20)}),
    ])

    # GetUpCanvas: technical MMA stand-up from back back into tight guard!
    add("GetUpCanvas", 29, 18, False, "reaction", [
        (1, {"pelvis_pos": (0.0, 0.42, 0.15), "pelvis_rot": (-88, 0, 0), "spine_rot": (0, 0, 0), "chest_rot": (0, 0, 0), "head_rot": (20, 0, 0), "hand_l": (0.34, 0.68, 0.12), "hand_r": (-0.36, 0.62, 0.12), "foot_l": (0.20, -0.10, 0.10), "foot_r": (-0.20, -0.02, 0.10), "knee_l": (0.24, 0.04, 0.44), "knee_r": (-0.24, 0.08, 0.44)}),
        (10, {"pelvis_pos": (0.0, 0.28, 0.28), "pelvis_rot": (-38, -10, -14), "spine_rot": (16, 0, 0), "chest_rot": (14, 0, 0), "hand_r": (-0.32, 0.46, 0.08), "hand_l": (0.14, -0.18, 0.86), "foot_l": (0.18, -0.18, 0.095), "foot_r": (-0.18, 0.12, 0.095), "knee_l": (0.22, -0.34, 0.56), "knee_r": (-0.24, -0.10, 0.44)}),
        (19, {"pelvis_pos": (0.0, 0.14, 0.62), "pelvis_rot": (18, 0, -20), "spine_rot": (18, 0, -6), "hand_r": (-0.26, 0.20, 0.72), "hand_l": (0.16, -0.34, 1.24), "foot_l": (0.16, -0.24, 0.095), "foot_r": (-0.20, 0.22, 0.095)}),
        (29, G),
    ])

    # Victory: arms raised skyward in championship roar!
    add("Victory", 31, 14, True, "reaction", [
        (1, {"pelvis_pos": (0.0, 0.0, 0.90), "pelvis_rot": (-6, 0, 0), "spine_rot": (-6, 0, 0), "chest_rot": (-8, 0, 0), "head_rot": (-12, 0, 0), "hand_l": (0.42, -0.14, 1.98), "hand_r": (-0.42, -0.14, 1.98), "elbow_l": (0.48, 0.08, 1.62), "elbow_r": (-0.48, 0.08, 1.62), "foot_l": (0.22, -0.06, 0.095), "foot_r": (-0.22, 0.06, 0.095)}),
        (15, {"pelvis_pos": (0.0, 0.0, 0.93), "pelvis_rot": (-10, 0, 0), "spine_rot": (-10, 0, 0), "chest_rot": (-12, 0, 0), "head_rot": (-20, 0, 0), "hand_l": (0.50, -0.12, 2.06), "hand_r": (-0.50, -0.12, 2.06), "elbow_l": (0.52, 0.10, 1.68), "elbow_r": (-0.52, 0.10, 1.68), "foot_l": (0.22, -0.06, 0.095), "foot_r": (-0.22, 0.06, 0.095)}),
        (31, {"pelvis_pos": (0.0, 0.0, 0.90), "pelvis_rot": (-6, 0, 0), "spine_rot": (-6, 0, 0), "chest_rot": (-8, 0, 0), "head_rot": (-12, 0, 0), "hand_l": (0.42, -0.14, 1.98), "hand_r": (-0.42, -0.14, 1.98), "elbow_l": (0.48, 0.08, 1.62), "elbow_r": (-0.48, 0.08, 1.62), "foot_l": (0.22, -0.06, 0.095), "foot_r": (-0.22, 0.06, 0.095)}),
    ])

    # =========================================================================
    # 4. PAIRED GRAPPLING & WRESTLING (18 Synchronized 2-Fighter Clips!)
    #    Authored in SHARED Arena World Space (Attacker at y=0, Defender at y=-D)
    # =========================================================================

    # --- PAIR 1: ClinchEnter_Atk / ClinchEnter_Def (Thai Plum Collar Tie, D = 0.64 m) ---
    D_CLINCH = 0.64
    add("ClinchEnter_Atk", 25, 12, True, "grapple_paired", [
        (1, {"pelvis_pos": (0.0, -0.02, 0.84), "pelvis_rot": (10, 0, -10), "spine_rot": (10, 0, 0), "chest_rot": (8, 0, 0), "head_rot": (6, 0, 8), "hand_l": (0.12, -0.58, 1.50), "hand_r": (-0.12, -0.58, 1.50), "elbow_l": (0.24, -0.32, 1.32), "elbow_r": (-0.24, -0.32, 1.32), "foot_l": (0.18, -0.22, 0.095), "foot_r": (-0.20, 0.20, 0.095)}),
        (12, {"pelvis_pos": (0.02, -0.04, 0.81), "pelvis_rot": (14, 6, 8), "spine_rot": (12, 4, 6), "chest_rot": (10, 2, 6), "head_rot": (8, -4, -6), "hand_l": (0.10, -0.60, 1.46), "hand_r": (-0.10, -0.60, 1.46), "elbow_l": (0.22, -0.34, 1.28), "elbow_r": (-0.22, -0.34, 1.28), "foot_l": (0.20, -0.24, 0.095), "foot_r": (-0.18, 0.18, 0.095)}),
        (25, {"pelvis_pos": (0.0, -0.02, 0.84), "pelvis_rot": (10, 0, -10), "spine_rot": (10, 0, 0), "chest_rot": (8, 0, 0), "head_rot": (6, 0, 8), "hand_l": (0.12, -0.58, 1.50), "hand_r": (-0.12, -0.58, 1.50), "elbow_l": (0.24, -0.32, 1.32), "elbow_r": (-0.24, -0.32, 1.32), "foot_l": (0.18, -0.22, 0.095), "foot_r": (-0.20, 0.20, 0.095)}),
    ], pair_dist=D_CLINCH, paired_with="ClinchEnter_Def")

    add("ClinchEnter_Def", 25, 12, True, "grapple_paired", [
        (1, world_to_defender_pose({"pelvis_pos": (0.0, -0.64, 0.83), "pelvis_rot": (14, 0, 8), "spine_rot": (14, 0, 0), "chest_rot": (10, 0, 0), "head_rot": (16, 0, 0), "hand_l": (-0.20, -0.24, 1.34), "hand_r": (0.20, -0.24, 1.34), "elbow_l": (-0.34, -0.44, 1.18), "elbow_r": (0.34, -0.44, 1.18), "foot_l": (-0.18, -0.46, 0.095), "foot_r": (0.20, -0.84, 0.095)}, D_CLINCH)),
        (12, world_to_defender_pose({"pelvis_pos": (0.02, -0.66, 0.79), "pelvis_rot": (18, -6, -8), "spine_rot": (16, -4, -4), "chest_rot": (12, -2, -4), "head_rot": (20, 4, 4), "hand_l": (-0.18, -0.26, 1.30), "hand_r": (0.18, -0.26, 1.30), "elbow_l": (-0.32, -0.46, 1.16), "elbow_r": (0.32, -0.46, 1.16), "foot_l": (-0.20, -0.46, 0.095), "foot_r": (0.18, -0.86, 0.095)}, D_CLINCH)),
        (25, world_to_defender_pose({"pelvis_pos": (0.0, -0.64, 0.83), "pelvis_rot": (14, 0, 8), "spine_rot": (14, 0, 0), "chest_rot": (10, 0, 0), "head_rot": (16, 0, 0), "hand_l": (-0.20, -0.24, 1.34), "hand_r": (0.20, -0.24, 1.34), "elbow_l": (-0.34, -0.44, 1.18), "elbow_r": (0.34, -0.44, 1.18), "foot_l": (-0.18, -0.46, 0.095), "foot_r": (0.20, -0.84, 0.095)}, D_CLINCH)),
    ], pair_dist=D_CLINCH, paired_with="ClinchEnter_Atk")

    # --- PAIR 2: ClinchKnee_Atk / ClinchKnee_Def (Thai Plum Snap-Down Knee to Ribs, D = 0.64 m) ---
    add("ClinchKnee_Atk", 23, 10, False, "grapple_paired", [
        (1, {"pelvis_pos": (0.0, -0.02, 0.84), "pelvis_rot": (10, 0, -10), "hand_l": (0.11, -0.58, 1.50), "hand_r": (-0.11, -0.58, 1.50), "elbow_l": (0.24, -0.32, 1.32), "elbow_r": (-0.24, -0.32, 1.32), "foot_l": (0.18, -0.22, 0.095), "foot_r": (-0.20, 0.20, 0.095)}),
        (6, {"pelvis_pos": (0.04, 0.00, 0.86), "pelvis_rot": (4, 4, -6), "hand_l": (0.10, -0.56, 1.46), "hand_r": (-0.10, -0.56, 1.46), "foot_l": (0.18, -0.22, 0.095), "foot_r": (-0.18, 0.14, 0.34), "knee_r": (-0.14, -0.24, 0.64)}),
        (10, {"pelvis_pos": (0.06, -0.06, 0.89), "pelvis_rot": (-12, 6, 12), "spine_rot": (-6, 0, 6), "chest_rot": (-4, 0, 4), "head_rot": (10, 0, -10), "hand_l": (0.10, -0.52, 1.38), "hand_r": (-0.10, -0.52, 1.38), "elbow_l": (0.26, -0.28, 1.24), "elbow_r": (-0.26, -0.28, 1.24), "foot_l": (0.18, -0.22, 0.095), "foot_r": (-0.10, -0.24, 0.62), "knee_r": (-0.02, -0.60, 0.98)}),
        (14, {"pelvis_pos": (0.05, -0.04, 0.88), "pelvis_rot": (-8, 4, 8), "hand_l": (0.10, -0.54, 1.42), "hand_r": (-0.10, -0.54, 1.42), "foot_l": (0.18, -0.22, 0.095), "foot_r": (-0.12, -0.20, 0.56), "knee_r": (-0.04, -0.54, 0.92)}),
        (23, {"pelvis_pos": (0.0, -0.02, 0.84), "pelvis_rot": (10, 0, -10), "hand_l": (0.11, -0.58, 1.50), "hand_r": (-0.11, -0.58, 1.50), "foot_l": (0.18, -0.22, 0.095), "foot_r": (-0.20, 0.20, 0.095)}),
    ], pair_dist=D_CLINCH, paired_with="ClinchKnee_Def")

    add("ClinchKnee_Def", 23, 10, False, "grapple_paired", [
        (1, world_to_defender_pose({"pelvis_pos": (0.0, -0.64, 0.83), "pelvis_rot": (14, 0, 8), "spine_rot": (14, 0, 0), "head_rot": (16, 0, 0), "hand_l": (-0.20, -0.24, 1.34), "hand_r": (0.20, -0.24, 1.34), "foot_l": (-0.18, -0.46, 0.095), "foot_r": (0.20, -0.84, 0.095)}, D_CLINCH)),
        (6, world_to_defender_pose({"pelvis_pos": (0.0, -0.66, 0.82), "pelvis_rot": (16, 0, 4), "spine_rot": (12, 0, 0), "head_rot": (18, 0, 0), "hand_l": (-0.18, -0.26, 1.32), "hand_r": (0.18, -0.26, 1.32), "foot_l": (-0.18, -0.46, 0.095), "foot_r": (0.20, -0.84, 0.095)}, D_CLINCH)),
        # Clean athletic crunch into the driving knee to ribs (ZERO clipping into head!)
        (10, world_to_defender_pose({"pelvis_pos": (0.0, -0.78, 0.78), "pelvis_rot": (18, 0, 0), "spine_rot": (18, 0, 0), "chest_rot": (12, 0, 0), "head_rot": (16, 0, 0), "hand_l": (-0.18, -0.44, 1.08), "hand_r": (0.18, -0.44, 1.08), "foot_l": (-0.18, -0.52, 0.095), "foot_r": (0.20, -0.92, 0.095)}, D_CLINCH)),
        (15, world_to_defender_pose({"pelvis_pos": (0.0, -0.72, 0.80), "pelvis_rot": (16, 0, 4), "spine_rot": (14, 0, 0), "hand_l": (-0.18, -0.36, 1.18), "hand_r": (0.18, -0.36, 1.18), "foot_l": (-0.18, -0.50, 0.095), "foot_r": (0.20, -0.88, 0.095)}, D_CLINCH)),
        (23, world_to_defender_pose({"pelvis_pos": (0.0, -0.64, 0.83), "pelvis_rot": (14, 0, 8), "spine_rot": (14, 0, 0), "head_rot": (16, 0, 0), "hand_l": (-0.20, -0.24, 1.34), "hand_r": (0.20, -0.24, 1.34), "foot_l": (-0.18, -0.46, 0.095), "foot_r": (0.20, -0.84, 0.095)}, D_CLINCH)),
    ], pair_dist=D_CLINCH, paired_with="ClinchKnee_Atk")

    # --- PAIR 3: DoubleLeg_Atk / DoubleLeg_Def (FULL WRESTLING SHOOT -> LIFT -> CANVAS DUMP! D = 1.10 m) ---
    D_DL = 1.10
    add("DoubleLeg_Atk", 35, 22, False, "grapple_paired", [
        (1, G),
        # Level change + deep penetration knee step!
        (8, {"pelvis_pos": (0.0, -0.38, 0.54), "pelvis_rot": (34, 0, -6), "spine_rot": (26, 0, 0), "chest_rot": (18, 0, 0), "head_rot": (-28, 0, 6), "hand_l": (0.26, -0.96, 0.76), "hand_r": (-0.26, -0.96, 0.76), "elbow_l": (0.34, -0.60, 0.78), "elbow_r": (-0.34, -0.60, 0.78), "foot_l": (0.18, -0.62, 0.095), "knee_l": (0.20, -0.92, 0.36), "foot_r": (-0.20, 0.08, 0.14), "knee_r": (-0.20, -0.20, 0.16)}),
        # Wrap behind BOTH thighs & drive shoulder into defender's hips!
        (14, {"pelvis_pos": (0.0, -0.68, 0.70), "pelvis_rot": (28, 0, 0), "spine_rot": (18, 0, 0), "chest_rot": (14, 0, 0), "head_rot": (-22, 8, -14), "hand_l": (0.18, -1.24, 0.80), "hand_r": (-0.18, -1.24, 0.80), "elbow_l": (0.28, -0.92, 0.82), "elbow_r": (-0.28, -0.92, 0.82), "foot_l": (0.20, -0.78, 0.095), "foot_r": (-0.22, -0.32, 0.095)}),
        # Explosive Dagestan lift off the floor!
        (19, {"pelvis_pos": (0.0, -0.82, 0.86), "pelvis_rot": (-6, 0, 10), "spine_rot": (-8, 0, 6), "chest_rot": (-6, 0, 6), "hand_l": (0.18, -1.20, 1.24), "hand_r": (-0.18, -1.20, 1.24), "elbow_l": (0.30, -0.92, 1.12), "elbow_r": (-0.30, -0.92, 1.12), "foot_l": (0.20, -0.92, 0.095), "foot_r": (-0.22, -0.52, 0.095)}),
        # SLAM Defender flat onto canvas & land directly in Top Control!
        (25, {"pelvis_pos": (0.0, -0.92, 0.44), "pelvis_rot": (44, 0, 0), "spine_rot": (24, 0, 0), "chest_rot": (14, 0, 0), "head_rot": (-24, 0, 0), "hand_l": (0.22, -1.36, 0.34), "hand_r": (-0.22, -1.36, 0.34), "elbow_l": (0.36, -1.16, 0.56), "elbow_r": (-0.36, -1.16, 0.56), "foot_l": (0.32, -0.56, 0.10), "foot_r": (-0.32, -0.56, 0.10), "knee_l": (0.34, -0.98, 0.14), "knee_r": (-0.34, -0.98, 0.14)}),
        (35, {"pelvis_pos": (0.0, -0.90, 0.46), "pelvis_rot": (38, 0, 0), "spine_rot": (20, 0, 0), "chest_rot": (12, 0, 0), "head_rot": (-20, 0, 0), "hand_l": (0.20, -1.32, 0.38), "hand_r": (-0.20, -1.32, 0.38), "elbow_l": (0.34, -1.14, 0.58), "elbow_r": (-0.34, -1.14, 0.58), "foot_l": (0.32, -0.54, 0.10), "foot_r": (-0.32, -0.54, 0.10), "knee_l": (0.34, -0.96, 0.14), "knee_r": (-0.34, -0.96, 0.14)}),
    ], pair_dist=D_DL, paired_with="DoubleLeg_Def")

    add("DoubleLeg_Def", 35, 22, False, "grapple_paired", [
        (1, world_to_defender_pose({"pelvis_pos": (0.0, -1.12, 0.855), "pelvis_rot": (5, 0, -24), "hand_l": (-0.15, -0.72, 1.44), "hand_r": (0.14, -0.86, 1.46), "foot_l": (-0.16, -0.85, 0.095), "foot_r": (0.20, -1.34, 0.095)}, D_DL)),
        (8, world_to_defender_pose({"pelvis_pos": (0.0, -1.12, 0.82), "pelvis_rot": (16, 0, -10), "hand_l": (-0.20, -0.78, 1.24), "hand_r": (0.20, -0.78, 1.24), "foot_l": (-0.18, -0.94, 0.095), "foot_r": (0.20, -1.32, 0.095)}, D_DL)),
        # Grabbed behind both knees -> knocked off balance!
        (14, world_to_defender_pose({"pelvis_pos": (0.0, -1.14, 0.86), "pelvis_rot": (-18, 0, 0), "spine_rot": (18, 0, 0), "hand_l": (-0.24, -0.82, 1.18), "hand_r": (0.24, -0.82, 1.18), "foot_l": (-0.18, -1.00, 0.18), "foot_r": (0.18, -1.24, 0.16)}, D_DL)),
        # HOISTED HIGH IN MID-AIR!
        (19, world_to_defender_pose({"pelvis_pos": (0.0, -1.16, 1.32), "pelvis_rot": (-64, 12, 0), "spine_rot": (12, 0, 0), "hand_l": (-0.36, -0.86, 1.54), "hand_r": (0.36, -1.02, 1.60), "foot_l": (-0.26, -0.74, 1.08), "foot_r": (0.26, -0.84, 1.02), "knee_l": (-0.24, -0.92, 1.36), "knee_r": (0.24, -0.98, 1.32)}, D_DL)),
        # SLAMMED FLAT ON BACK ON CANVAS!
        (25, world_to_defender_pose({"pelvis_pos": (0.0, -1.24, 0.16), "pelvis_rot": (-88, 0, 0), "spine_rot": (4, 0, 0), "chest_rot": (4, 0, 0), "head_rot": (18, 0, 0), "hand_l": (-0.32, -1.42, 0.34), "hand_r": (0.32, -1.42, 0.34), "foot_l": (-0.22, -0.72, 0.16), "foot_r": (0.22, -0.72, 0.16), "knee_l": (-0.28, -0.86, 0.56), "knee_r": (0.28, -0.86, 0.56)}, D_DL)),
        (35, world_to_defender_pose({"pelvis_pos": (0.0, -1.24, 0.16), "pelvis_rot": (-88, 0, 0), "spine_rot": (6, 0, 0), "head_rot": (22, 0, 0), "hand_l": (-0.18, -1.40, 0.42), "hand_r": (0.18, -1.40, 0.42), "foot_l": (-0.24, -0.74, 0.18), "foot_r": (0.24, -0.74, 0.18), "knee_l": (-0.30, -0.88, 0.54), "knee_r": (0.30, -0.88, 0.54)}, D_DL)),
    ], pair_dist=D_DL, paired_with="DoubleLeg_Atk")

    # --- PAIR 4: SprawlDefend_Atk / SprawlDefend_Def (Takedown Shot Stuffed by Heavy Sprawl! D = 1.10 m) ---
    add("SprawlDefend_Atk", 29, 13, False, "grapple_paired", [
        (1, G),
        (7, {"pelvis_pos": (0.0, -0.34, 0.50), "pelvis_rot": (40, 0, 0), "spine_rot": (28, 0, 0), "hand_l": (0.22, -0.94, 0.62), "hand_r": (-0.22, -0.94, 0.62), "foot_l": (0.18, -0.52, 0.095), "knee_l": (0.20, -0.82, 0.34), "foot_r": (-0.20, 0.10, 0.12), "knee_r": (-0.20, -0.18, 0.14)}),
        # STUFFED DOWN ONTO HANDS & KNEES!
        (13, {"pelvis_pos": (0.0, -0.38, 0.40), "pelvis_rot": (66, 0, 0), "spine_rot": (16, 0, 0), "head_rot": (-12, 0, 0), "hand_l": (0.22, -0.98, 0.12), "hand_r": (-0.22, -0.98, 0.12), "elbow_l": (0.30, -0.84, 0.34), "elbow_r": (-0.30, -0.84, 0.34), "foot_l": (0.20, 0.06, 0.10), "foot_r": (-0.20, 0.08, 0.10), "knee_l": (0.20, -0.36, 0.12), "knee_r": (-0.20, -0.36, 0.12)}),
        (20, {"pelvis_pos": (0.0, -0.26, 0.54), "pelvis_rot": (42, 0, 0), "hand_l": (0.20, -0.74, 0.52), "hand_r": (-0.20, -0.74, 0.52), "foot_l": (0.18, -0.24, 0.095), "foot_r": (-0.20, 0.22, 0.095)}),
        (29, G),
    ], pair_dist=D_DL, paired_with="SprawlDefend_Def")

    add("SprawlDefend_Def", 29, 13, False, "grapple_paired", [
        (1, world_to_defender_pose({"pelvis_pos": (0.0, -1.12, 0.855), "pelvis_rot": (5, 0, -24), "hand_l": (-0.15, -0.72, 1.44), "hand_r": (0.14, -0.86, 1.46), "foot_l": (-0.16, -0.85, 0.095), "foot_r": (0.20, -1.34, 0.095)}, D_DL)),
        (7, world_to_defender_pose({"pelvis_pos": (0.0, -1.24, 0.62), "pelvis_rot": (42, 0, 0), "spine_rot": (20, 0, 0), "hand_l": (-0.20, -0.84, 0.72), "hand_r": (0.20, -0.84, 0.72), "foot_l": (-0.26, -1.62, 0.14), "foot_r": (0.26, -1.62, 0.14)}, D_DL)),
        # FULL HEAVY MMA SPRAWL — hips dropped low, legs kicked WAY BACK, hands stuffing head/shoulders!
        (13, world_to_defender_pose({"pelvis_pos": (0.0, -1.28, 0.42), "pelvis_rot": (62, 0, 0), "spine_rot": (-14, 0, 0), "chest_rot": (-16, 0, 0), "head_rot": (-24, 0, 0), "hand_l": (-0.18, -0.76, 0.54), "hand_r": (0.18, -0.76, 0.54), "elbow_l": (-0.34, -0.96, 0.66), "elbow_r": (0.34, -0.96, 0.66), "foot_l": (-0.30, -2.02, 0.08), "foot_r": (0.30, -2.02, 0.08), "knee_l": (-0.28, -1.68, 0.16), "knee_r": (0.28, -1.68, 0.16)}, D_DL)),
        (20, world_to_defender_pose({"pelvis_pos": (0.0, -1.20, 0.68), "pelvis_rot": (24, 0, -10), "hand_l": (-0.18, -0.78, 1.18), "hand_r": (0.18, -0.78, 1.18), "foot_l": (-0.20, -1.04, 0.095), "foot_r": (0.22, -1.44, 0.095)}, D_DL)),
        (29, world_to_defender_pose({"pelvis_pos": (0.0, -1.12, 0.855), "pelvis_rot": (5, 0, -24), "hand_l": (-0.15, -0.72, 1.44), "hand_r": (0.14, -0.86, 1.46), "foot_l": (-0.16, -0.85, 0.095), "foot_r": (0.20, -1.34, 0.095)}, D_DL)),
    ], pair_dist=D_DL, paired_with="SprawlDefend_Atk")

    # --- PAIR 5: BodyLockSlam_Atk / BodyLockSlam_Def (Sambo / Judo Suplex Throw! D = 0.72 m) ---
    D_SLAM = 0.72
    add("BodyLockSlam_Atk", 35, 22, False, "grapple_paired", [
        (1, {"pelvis_pos": (0.0, -0.10, 0.80), "pelvis_rot": (16, 0, 0), "hand_l": (0.14, -0.76, 1.00), "hand_r": (-0.14, -0.76, 1.00), "elbow_l": (0.30, -0.46, 1.02), "elbow_r": (-0.30, -0.46, 1.02), "foot_l": (0.22, -0.26, 0.095), "foot_r": (-0.22, 0.14, 0.095)}),
        # Deep squat loading hips under defender's center of gravity
        (8, {"pelvis_pos": (0.0, -0.26, 0.66), "pelvis_rot": (20, 0, 8), "spine_rot": (14, 0, 0), "hand_l": (0.12, -0.82, 0.94), "hand_r": (-0.12, -0.82, 0.94), "foot_l": (0.24, -0.44, 0.095), "foot_r": (-0.24, -0.14, 0.095)}),
        # HIGH EXPLOSIVE SUPLEX ARCH!
        (16, {"pelvis_pos": (0.0, -0.28, 0.98), "pelvis_rot": (-32, 14, 24), "spine_rot": (-22, 10, 12), "chest_rot": (-18, 8, 10), "hand_l": (0.20, -0.58, 1.38), "hand_r": (-0.12, -0.66, 1.34), "foot_l": (0.24, -0.44, 0.095), "foot_r": (-0.22, -0.14, 0.095)}),
        # MAT RETURN SLAM TO THE SIDE!
        (23, {"pelvis_pos": (0.14, -0.48, 0.46), "pelvis_rot": (42, 26, -34), "spine_rot": (26, 14, -18), "hand_l": (0.26, -0.86, 0.34), "hand_r": (-0.06, -0.86, 0.42), "foot_l": (0.34, -0.22, 0.10), "foot_r": (-0.26, -0.12, 0.10), "knee_l": (0.38, -0.56, 0.18), "knee_r": (-0.14, -0.48, 0.24)}),
        (35, {"pelvis_pos": (0.12, -0.46, 0.48), "pelvis_rot": (38, 22, -30), "hand_l": (0.24, -0.84, 0.38), "hand_r": (-0.06, -0.84, 0.44), "foot_l": (0.34, -0.22, 0.10), "foot_r": (-0.26, -0.12, 0.10), "knee_l": (0.38, -0.56, 0.18), "knee_r": (-0.14, -0.48, 0.24)}),
    ], pair_dist=D_SLAM, paired_with="BodyLockSlam_Def")

    add("BodyLockSlam_Def", 35, 22, False, "grapple_paired", [
        (1, world_to_defender_pose({"pelvis_pos": (0.0, -0.72, 0.84), "pelvis_rot": (12, 0, 0), "hand_l": (-0.24, -0.34, 1.26), "hand_r": (0.24, -0.34, 1.26), "foot_l": (-0.20, -0.56, 0.095), "foot_r": (0.20, -0.92, 0.095)}, D_SLAM)),
        (8, world_to_defender_pose({"pelvis_pos": (0.0, -0.68, 0.90), "pelvis_rot": (-6, 0, 0), "hand_l": (-0.26, -0.38, 1.32), "hand_r": (0.26, -0.38, 1.32), "foot_l": (-0.20, -0.56, 0.14), "foot_r": (0.20, -0.88, 0.12)}, D_SLAM)),
        # LAUNCHED AIRBORNE IN HIGH ARC!
        (16, world_to_defender_pose({"pelvis_pos": (0.08, -0.62, 1.44), "pelvis_rot": (-78, -28, 24), "spine_rot": (-12, 0, 0), "hand_l": (-0.36, -0.44, 1.72), "hand_r": (0.42, -0.52, 1.62), "foot_l": (-0.26, -0.18, 1.24), "foot_r": (0.24, -0.26, 1.12), "knee_l": (-0.20, -0.38, 1.48), "knee_r": (0.22, -0.42, 1.42)}, D_SLAM)),
        # CRASHING SIDEWAYS ONTO CANVAS!
        (23, world_to_defender_pose({"pelvis_pos": (0.14, -0.96, 0.18), "pelvis_rot": (-88, -16, 14), "spine_rot": (6, 0, 0), "head_rot": (20, -10, 0), "hand_l": (-0.24, -1.24, 0.24), "hand_r": (0.46, -1.16, 0.22), "foot_l": (-0.12, -0.42, 0.16), "foot_r": (0.34, -0.48, 0.14), "knee_l": (-0.12, -0.58, 0.46), "knee_r": (0.32, -0.64, 0.42)}, D_SLAM)),
        (35, world_to_defender_pose({"pelvis_pos": (0.14, -0.96, 0.16), "pelvis_rot": (-88, -12, 12), "spine_rot": (8, 0, 0), "hand_l": (-0.18, -1.20, 0.34), "hand_r": (0.40, -1.16, 0.34), "foot_l": (-0.14, -0.44, 0.16), "foot_r": (0.32, -0.50, 0.14), "knee_l": (-0.14, -0.60, 0.48), "knee_r": (0.30, -0.66, 0.44)}, D_SLAM)),
    ], pair_dist=D_SLAM, paired_with="BodyLockSlam_Atk")

    # --- PAIR 6: GroundTopIdle / GroundBottomGuard (Mounted Ground Control Loop, D = 0.78 m) ---
    D_GND = 0.78
    gnd_top_1 = {"pelvis_pos": (0.0, -0.24, 0.48), "pelvis_rot": (24, 0, 0), "spine_rot": (16, 0, 0), "chest_rot": (12, 0, 0), "head_rot": (-22, 0, 0), "hand_l": (0.22, -0.78, 0.52), "hand_r": (-0.22, -0.78, 0.52), "elbow_l": (0.34, -0.56, 0.72), "elbow_r": (-0.34, -0.56, 0.72), "foot_l": (0.34, 0.16, 0.10), "foot_r": (-0.34, 0.16, 0.10), "knee_l": (0.36, -0.34, 0.14), "knee_r": (-0.36, -0.34, 0.14)}
    gnd_top_2 = {**gnd_top_1, "pelvis_pos": (0.0, -0.24, 0.52), "hand_l": (0.20, -0.76, 0.58), "hand_r": (-0.20, -0.76, 0.58)}
    add("GroundTopIdle", 25, 13, True, "grapple_paired", [(1, gnd_top_1), (13, gnd_top_2), (25, gnd_top_1)], pair_dist=D_GND, paired_with="GroundBottomGuard")

    gnd_bot_1 = world_to_defender_pose({"pelvis_pos": (0.0, -0.78, 0.16), "pelvis_rot": (-88, 0, 0), "spine_rot": (8, 0, 0), "chest_rot": (8, 0, 0), "head_rot": (26, 0, 0), "hand_l": (-0.14, -1.06, 0.44), "hand_r": (0.14, -1.06, 0.44), "elbow_l": (-0.28, -1.02, 0.24), "elbow_r": (0.28, -1.02, 0.24), "foot_l": (-0.26, -0.30, 0.18), "foot_r": (0.26, -0.30, 0.18), "knee_l": (-0.36, -0.44, 0.54), "knee_r": (0.36, -0.44, 0.54)}, D_GND)
    gnd_bot_2 = world_to_defender_pose({"pelvis_pos": (0.0, -0.78, 0.16), "pelvis_rot": (-88, 0, 0), "spine_rot": (12, 0, 0), "chest_rot": (10, 0, 0), "head_rot": (30, 0, 0), "hand_l": (-0.16, -1.02, 0.48), "hand_r": (0.16, -1.02, 0.48), "elbow_l": (-0.28, -1.00, 0.26), "elbow_r": (0.28, -1.00, 0.26), "foot_l": (-0.26, -0.28, 0.22), "foot_r": (0.26, -0.28, 0.22), "knee_l": (-0.38, -0.42, 0.58), "knee_r": (0.38, -0.42, 0.58)}, D_GND)
    add("GroundBottomGuard", 25, 13, True, "grapple_paired", [(1, gnd_bot_1), (13, gnd_bot_2), (25, gnd_bot_1)], pair_dist=D_GND, paired_with="GroundTopIdle")

    # --- PAIR 7: GroundPound_Atk / GroundPound_Def (Brutal Top-Mount Alternating GnP! D = 0.78 m) ---
    add("GroundPound_Atk", 29, 10, False, "grapple_paired", [
        (1, gnd_top_1),
        # Posture UP high & cock RIGHT hammerfist!
        (6, {**gnd_top_1, "pelvis_pos": (0.0, -0.26, 0.58), "pelvis_rot": (12, 0, -24), "spine_rot": (8, 0, -14), "chest_rot": (6, 0, -18), "hand_r": (-0.30, -0.34, 1.24), "elbow_r": (-0.44, -0.18, 1.06), "hand_l": (0.18, -0.92, 0.34)}),
        # SMASH RIGHT FIST STRAIGHT DOWN ONTO FACE!
        (10, {**gnd_top_1, "pelvis_pos": (0.0, -0.32, 0.50), "pelvis_rot": (32, 8, 22), "spine_rot": (24, 6, 16), "chest_rot": (20, 6, 20), "hand_r": (0.02, -1.16, 0.28), "elbow_r": (-0.18, -0.78, 0.62), "hand_l": (0.24, -0.84, 0.42)}),
        # Cock LEFT power punch!
        (16, {**gnd_top_1, "pelvis_pos": (0.0, -0.26, 0.58), "pelvis_rot": (12, 0, 24), "spine_rot": (8, 0, 14), "chest_rot": (6, 0, 18), "hand_l": (0.30, -0.34, 1.24), "elbow_l": (0.44, -0.18, 1.06), "hand_r": (-0.18, -0.92, 0.34)}),
        # SMASH LEFT FIST STRAIGHT DOWN!
        (20, {**gnd_top_1, "pelvis_pos": (0.0, -0.32, 0.50), "pelvis_rot": (32, -8, -22), "spine_rot": (24, -6, -16), "chest_rot": (20, -6, -20), "hand_l": (-0.02, -1.16, 0.28), "elbow_l": (0.18, -0.78, 0.62), "hand_r": (-0.24, -0.84, 0.42)}),
        (29, gnd_top_1),
    ], pair_dist=D_GND, paired_with="GroundPound_Def")

    add("GroundPound_Def", 29, 10, False, "grapple_paired", [
        (1, gnd_bot_1),
        (6, world_to_defender_pose({"pelvis_pos": (0.0, -0.78, 0.16), "pelvis_rot": (-88, 0, 0), "spine_rot": (8, 0, 0), "head_rot": (24, 0, 0), "hand_l": (-0.12, -1.14, 0.44), "hand_r": (0.12, -1.14, 0.44), "foot_l": (-0.26, -0.30, 0.18), "foot_r": (0.26, -0.30, 0.18), "knee_l": (-0.36, -0.44, 0.54), "knee_r": (0.36, -0.44, 0.54)}, D_GND)),
        # Head jolts sideways from Right hammerfist!
        (10, world_to_defender_pose({"pelvis_pos": (0.0, -0.78, 0.16), "pelvis_rot": (-88, -6, 0), "spine_rot": (4, -8, 0), "head_rot": (10, -28, -24), "hand_l": (-0.28, -1.16, 0.36), "hand_r": (0.20, -1.10, 0.40), "foot_l": (-0.28, -0.28, 0.24), "foot_r": (0.28, -0.28, 0.16), "knee_l": (-0.38, -0.44, 0.58), "knee_r": (0.36, -0.44, 0.50)}, D_GND)),
        (16, gnd_bot_1),
        # Head jolts opposite side from Left hammerfist!
        (20, world_to_defender_pose({"pelvis_pos": (0.0, -0.78, 0.16), "pelvis_rot": (-88, 6, 0), "spine_rot": (4, 8, 0), "head_rot": (10, 28, 24), "hand_l": (-0.20, -1.10, 0.40), "hand_r": (0.28, -1.16, 0.36), "foot_l": (-0.28, -0.28, 0.16), "foot_r": (0.28, -0.28, 0.24), "knee_l": (-0.36, -0.44, 0.50), "knee_r": (0.38, -0.44, 0.58)}, D_GND)),
        (29, gnd_bot_1),
    ], pair_dist=D_GND, paired_with="GroundPound_Atk")

    # --- PAIR 8: Armbar_Atk / Armbar_Def (BJJ Perpendicular Armbar + Frantic Tap-Out! D = 0.85 m) ---
    D_SUB = 0.85
    armbar_atk_lock = {
        "pelvis_pos": (0.36, -0.82, 0.18), "pelvis_rot": (-82, 0, -90), "spine_rot": (-10, 0, 0), "chest_rot": (12, 0, 0), "head_rot": (24, 0, 0),
        "hand_l": (0.26, -0.82, 0.52), "hand_r": (0.28, -0.88, 0.52),
        "elbow_l": (0.50, -0.72, 0.36), "elbow_r": (0.50, -0.94, 0.36),
        "foot_l": (-0.22, -1.08, 0.16), "foot_r": (-0.22, -0.64, 0.16),  # Legs thrown cleanly across Defender's neck & chest!
        "knee_l": (0.04, -1.04, 0.52), "knee_r": (0.04, -0.66, 0.50),
    }
    armbar_atk_bridge = {**armbar_atk_lock, "pelvis_pos": (0.34, -0.82, 0.28), "pelvis_rot": (-74, 0, -90), "hand_l": (0.36, -0.82, 0.48), "hand_r": (0.38, -0.88, 0.48)}
    add("Armbar_Atk", 33, 18, False, "grapple_paired", [
        (1, gnd_top_1),
        (10, armbar_atk_lock),
        (18, armbar_atk_bridge),
        (25, armbar_atk_bridge),
        (33, armbar_atk_lock),
    ], pair_dist=D_SUB, paired_with="Armbar_Def")

    armbar_def_trapped = world_to_defender_pose({
        "pelvis_pos": (-0.04, -0.86, 0.16), "pelvis_rot": (-88, 0, 0), "spine_rot": (4, 0, 0), "head_rot": (16, -24, -16),
        "hand_r": (0.32, -0.85, 0.50),  # Right arm hyper-extended straight across Attacker's hips!
        "elbow_r": (0.14, -0.96, 0.38),
        "hand_l": (0.06, -0.70, 0.50),  # Free hand hovering to TAP!
        "elbow_l": (-0.26, -0.94, 0.24),
        "foot_l": (-0.24, -0.26, 0.14), "foot_r": (0.20, -0.24, 0.14),
        "knee_l": (-0.26, -0.50, 0.42), "knee_r": (0.22, -0.50, 0.44),
    }, D_SUB)
    armbar_def_tap_down = world_to_defender_pose({
        "pelvis_pos": (-0.04, -0.86, 0.16), "pelvis_rot": (-88, 0, 0), "spine_rot": (4, 0, 0), "head_rot": (12, -32, -20),
        "hand_r": (0.36, -0.85, 0.48), "elbow_r": (0.16, -0.96, 0.38),
        "hand_l": (0.04, -0.66, 0.38),  # TAPPING ATTACKER'S LEG!
        "elbow_l": (-0.26, -0.94, 0.24),
        "foot_l": (-0.24, -0.26, 0.14), "foot_r": (0.20, -0.24, 0.14),
        "knee_l": (-0.26, -0.50, 0.42), "knee_r": (0.22, -0.50, 0.44),
    }, D_SUB)
    add("Armbar_Def", 33, 18, False, "grapple_paired", [
        (1, gnd_bot_1),
        (10, armbar_def_trapped),
        (16, armbar_def_tap_down),
        (20, armbar_def_trapped),
        (24, armbar_def_tap_down),
        (28, armbar_def_trapped),
        (33, armbar_def_tap_down),
    ], pair_dist=D_SUB, paired_with="Armbar_Atk")

    # --- PAIR 9: GuillotineChoke_Atk / GuillotineChoke_Def (Standing Front-Headlock Choke + Tap! D = 0.66 m) ---
    D_CH = 0.66
    choke_atk_1 = {"pelvis_pos": (0.0, 0.00, 0.80), "pelvis_rot": (-10, 6, 8), "spine_rot": (-12, 8, 6), "chest_rot": (-8, 6, 6), "head_rot": (22, -6, -8), "hand_l": (-0.04, -0.34, 1.18), "hand_r": (-0.06, -0.36, 1.22), "elbow_l": (0.22, -0.34, 1.16), "elbow_r": (-0.30, -0.26, 1.24), "foot_l": (0.22, -0.26, 0.095), "foot_r": (-0.24, 0.24, 0.095)}
    choke_atk_squeeze = {**choke_atk_1, "pelvis_pos": (0.0, -0.06, 0.85), "pelvis_rot": (-22, 10, 12), "spine_rot": (-18, 10, 10), "hand_l": (-0.02, -0.30, 1.32), "hand_r": (-0.04, -0.32, 1.36)}
    add("GuillotineChoke_Atk", 31, 16, False, "grapple_paired", [
        (1, choke_atk_1),
        (10, choke_atk_squeeze),
        (20, choke_atk_squeeze),
        (31, choke_atk_1),
    ], pair_dist=D_CH, paired_with="GuillotineChoke_Def")

    choke_def_1 = world_to_defender_pose({"pelvis_pos": (-0.06, -0.78, 0.68), "pelvis_rot": (52, 0, 0), "spine_rot": (22, 0, 0), "chest_rot": (12, 0, 0), "head_rot": (16, 0, 0), "hand_l": (-0.18, -0.26, 1.14), "hand_r": (0.16, -0.28, 1.12), "foot_l": (-0.20, -0.70, 0.095), "foot_r": (0.20, -1.04, 0.095)}, D_CH)
    choke_def_tap = world_to_defender_pose({"pelvis_pos": (-0.06, -0.80, 0.64), "pelvis_rot": (58, 0, 0), "spine_rot": (24, 0, 0), "head_rot": (20, 0, 0), "hand_l": (-0.18, -0.26, 1.18), "hand_r": (0.22, -0.22, 0.92), "foot_l": (-0.20, -0.72, 0.095), "foot_r": (0.20, -1.06, 0.095)}, D_CH)
    add("GuillotineChoke_Def", 31, 16, False, "grapple_paired", [
        (1, choke_def_1),
        (10, choke_def_tap),
        (15, choke_def_1),
        (20, choke_def_tap),
        (25, choke_def_1),
        (31, choke_def_tap),
    ], pair_dist=D_CH, paired_with="GuillotineChoke_Atk")

    # =========================================================================
    # 5. v5.0 REALISTIC MULTI-STRIKE COMBOS & ADVANCED PAIRED GRAPPLING (+16 CLIPS = 66 TOTAL!)
    # =========================================================================
    # Combo_JabCrossHook: fluid 3-piece boxing combination with continuous hip weight transfer!
    add("Combo_JabCrossHook", 43, 28, False, "striking", [
        (1, G),
        (5, {"pelvis_pos": (0.0, -0.08, 0.84), "pelvis_rot": (10, 0, -34), "chest_rot": (12, 0, -24), "head_rot": (-6, -4, 48), "hand_l": (0.02, -0.92, 1.50), "elbow_l": (0.24, -0.46, 1.44), "hand_r": (-0.10, -0.20, 1.50)}),
        (10, {"pelvis_pos": (0.0, -0.06, 0.83), "pelvis_rot": (8, 0, -28), "hand_l": (0.14, -0.34, 1.46), "hand_r": (-0.18, -0.18, 1.46)}),
        # Explosive Rear Cross right off the Jab!
        (16, {"pelvis_pos": (0.02, -0.14, 0.835), "pelvis_rot": (12, 4, 28), "spine_rot": (10, 2, 16), "chest_rot": (14, 4, 26), "head_rot": (-8, 6, -48), "hand_r": (-0.02, -0.96, 1.50), "elbow_r": (-0.22, -0.48, 1.45), "hand_l": (0.16, -0.26, 1.48), "elbow_l": (0.26, -0.14, 1.18)}),
        (22, {"pelvis_pos": (0.04, -0.12, 0.81), "pelvis_rot": (10, 6, 12), "chest_rot": (10, 4, 16), "hand_l": (0.36, -0.34, 1.46), "elbow_l": (0.48, -0.08, 1.44), "hand_r": (-0.10, -0.24, 1.50)}),
        # Whipping Lead Hook finisher!
        (28, {"pelvis_pos": (-0.02, -0.12, 0.84), "pelvis_rot": (8, -6, -50), "spine_rot": (8, -4, -20), "chest_rot": (10, -4, -28), "head_rot": (-6, 4, 66), "hand_l": (-0.20, -0.70, 1.50), "elbow_l": (0.28, -0.52, 1.49), "hand_r": (-0.12, -0.22, 1.50)}),
        (33, {"pelvis_pos": (-0.02, -0.10, 0.84), "pelvis_rot": (8, -5, -42), "hand_l": (-0.22, -0.62, 1.50)}),
        (43, G),
    ])

    # Combo_OneTwoLowKick: Dutch Kickboxing Jab -> Cross -> Step-out Chopping Calf Kick!
    add("Combo_OneTwoLowKick", 47, 32, False, "striking", [
        (1, G),
        (6, {"pelvis_pos": (0.0, -0.08, 0.84), "pelvis_rot": (10, 0, -32), "chest_rot": (12, 0, -22), "hand_l": (0.02, -0.90, 1.50), "hand_r": (-0.10, -0.20, 1.50)}),
        (14, {"pelvis_pos": (0.02, -0.14, 0.835), "pelvis_rot": (12, 4, 24), "chest_rot": (14, 4, 24), "hand_r": (-0.02, -0.94, 1.50), "hand_l": (0.14, -0.26, 1.48)}),
        (22, {"pelvis_pos": (0.12, -0.08, 0.86), "pelvis_rot": (4, 8, -10), "foot_l": (0.24, -0.30, 0.095), "foot_l_rot": (0, 0, 26), "foot_r": (-0.28, 0.14, 0.36), "knee_r": (-0.52, -0.26, 0.56)}),
        (31, {"pelvis_pos": (0.14, -0.10, 0.88), "pelvis_rot": (2, 20, 56), "spine_rot": (2, 10, -14), "chest_rot": (4, 8, -22), "foot_l": (0.24, -0.30, 0.095), "foot_l_rot": (0, 0, 52), "foot_r": (0.18, -0.80, 0.44), "foot_r_rot": (40, -65, 65), "knee_r": (-0.12, -0.62, 0.62), "hand_r": (-0.36, 0.18, 1.22), "hand_l": (0.10, -0.26, 1.52)}),
        (36, {"pelvis_pos": (0.14, -0.08, 0.88), "pelvis_rot": (2, 16, 48), "foot_l": (0.24, -0.30, 0.095), "foot_r": (0.20, -0.74, 0.44)}),
        (47, G),
    ])

    # Combo_CrossBodyKick: Rear Cross -> Heavy Muay Thai Rib Roundhouse!
    add("Combo_CrossBodyKick", 45, 29, False, "striking", [
        (1, G),
        (10, {"pelvis_pos": (0.02, -0.14, 0.835), "pelvis_rot": (12, 4, 24), "chest_rot": (14, 4, 24), "hand_r": (-0.02, -0.94, 1.50), "hand_l": (0.14, -0.26, 1.48)}),
        (19, {"pelvis_pos": (0.14, -0.06, 0.87), "pelvis_rot": (0, 14, 12), "foot_l": (0.24, -0.28, 0.095), "foot_l_rot": (0, 0, 38), "foot_r": (-0.36, 0.08, 0.56), "knee_r": (-0.56, -0.34, 0.86)}),
        (29, {"pelvis_pos": (0.18, -0.08, 0.89), "pelvis_rot": (-8, 34, 70), "spine_rot": (-4, 14, -18), "chest_rot": (-2, 10, -26), "foot_l": (0.24, -0.28, 0.095), "foot_l_rot": (0, 0, 64), "foot_r": (0.10, -0.88, 1.08), "foot_r_rot": (55, -80, 70), "knee_r": (-0.14, -0.62, 1.04), "hand_r": (-0.38, 0.24, 1.12), "hand_l": (0.10, -0.24, 1.52)}),
        (35, {"pelvis_pos": (0.18, -0.08, 0.89), "pelvis_rot": (-8, 30, 62), "foot_l": (0.24, -0.28, 0.095), "foot_r": (0.16, -0.82, 1.04)}),
        (45, G),
    ])

    # SupermanPunch: Iconic MMA fake knee chamber -> airborne leg whip back -> flying right cannon!
    add("SupermanPunch", 35, 17, False, "striking", [
        (1, G),
        (7, {"pelvis_pos": (0.04, -0.04, 0.86), "pelvis_rot": (6, 4, -16), "foot_l": (0.16, -0.24, 0.095), "foot_r": (-0.16, -0.20, 0.58), "knee_r": (-0.16, -0.62, 0.92)}),
        # AIRBORNE SUPERMAN EXTENSION!
        (17, {"pelvis_pos": (0.02, -0.36, 1.12), "pelvis_rot": (24, 6, 28), "spine_rot": (14, 4, 18), "chest_rot": (14, 4, 24), "head_rot": (-18, 4, -46), "hand_r": (-0.02, -1.24, 1.52), "elbow_r": (-0.22, -0.78, 1.48), "hand_l": (0.18, -0.44, 1.44), "foot_l": (0.18, -0.24, 0.34), "foot_r": (-0.22, 0.52, 0.72), "knee_r": (-0.22, 0.16, 0.82)}),
        (24, {"pelvis_pos": (0.02, -0.22, 0.86), "pelvis_rot": (12, 4, 16), "hand_r": (-0.06, -0.74, 1.48), "foot_l": (0.18, -0.34, 0.095), "foot_r": (-0.22, 0.24, 0.14)}),
        (35, G),
    ])

    # SpinningBackFist: blinding 360-deg back-spin whipping right backfist across target!
    add("SpinningBackFist", 35, 16, False, "striking", [
        (1, G),
        (6, {"pelvis_pos": (0.04, -0.06, 0.84), "pelvis_rot": (8, 0, -108), "chest_rot": (8, 0, -26), "foot_l": (0.16, -0.30, 0.095), "foot_l_rot": (0, 0, -95)}),
        (12, {"pelvis_pos": (0.02, -0.14, 0.85), "pelvis_rot": (10, 0, -195), "chest_rot": (10, 0, -28), "hand_r": (0.28, -0.30, 1.48)}),
        (16, {"pelvis_pos": (0.02, -0.16, 0.86), "pelvis_rot": (8, 4, -275), "spine_rot": (8, 2, -24), "chest_rot": (10, 2, -26), "hand_r": (-0.10, -0.94, 1.52), "elbow_r": (0.16, -0.58, 1.50), "foot_l": (0.16, -0.30, 0.095), "foot_r": (-0.18, -0.02, 0.095)}),
        (22, {"pelvis_pos": (0.02, -0.12, 0.85), "pelvis_rot": (6, 2, -335), "hand_r": (-0.34, -0.64, 1.48)}),
        (35, G),
    ])

    # --- PAIR 10: FlyingKnee_Atk / FlyingKnee_Def (Explosive Masvidal Jumping Knee KO! D = 1.32 m) ---
    D_FK = 1.32
    add("FlyingKnee_Atk", 37, 17, False, "grapple_paired", [
        (1, G),
        (7, {"pelvis_pos": (0.0, -0.20, 0.72), "pelvis_rot": (22, 0, -12), "foot_l": (0.16, -0.44, 0.095), "foot_r": (-0.20, 0.04, 0.095)}),
        # FULL AIRBORNE LAUNCH — REAR KNEE SKYROCKETING INTO CHIN!
        (17, {"pelvis_pos": (0.02, -0.68, 1.24), "pelvis_rot": (-14, 6, 14), "spine_rot": (-8, 0, 8), "head_rot": (12, 0, -14), "foot_l": (0.18, -0.34, 0.56), "knee_l": (0.22, -0.54, 0.92), "foot_r": (-0.12, -0.92, 1.12), "knee_r": (-0.02, -1.26, 1.56), "hand_l": (0.28, -0.92, 1.62), "hand_r": (-0.28, -0.52, 1.58)}),
        (25, {"pelvis_pos": (0.02, -0.48, 0.82), "pelvis_rot": (14, 0, -10), "foot_l": (0.18, -0.66, 0.095), "foot_r": (-0.20, -0.24, 0.14)}),
        (37, G),
    ], pair_dist=D_FK, paired_with="FlyingKnee_Def")

    add("FlyingKnee_Def", 37, 17, False, "grapple_paired", [
        (1, world_to_defender_pose({"pelvis_pos": (0.0, -1.32, 0.855), "pelvis_rot": (5, 0, -24), "hand_l": (-0.15, -0.94, 1.44), "hand_r": (0.14, -1.08, 1.46), "foot_l": (-0.16, -1.07, 0.095), "foot_r": (0.20, -1.56, 0.095)}, D_FK)),
        (11, world_to_defender_pose({"pelvis_pos": (0.0, -1.26, 0.78), "pelvis_rot": (18, 0, -10), "hand_l": (-0.18, -0.92, 1.30), "hand_r": (0.18, -0.96, 1.30), "foot_l": (-0.18, -1.04, 0.095), "foot_r": (0.20, -1.50, 0.095)}, D_FK)),
        # VIOLENT CHIN SNAP-BACK FROM FLYING KNEE!
        (17, world_to_defender_pose({"pelvis_pos": (0.0, -1.42, 0.84), "pelvis_rot": (-22, 6, 0), "spine_rot": (-24, 6, 0), "chest_rot": (-22, 6, 0), "head_rot": (-36, 8, 14), "hand_l": (-0.42, -1.16, 1.46), "hand_r": (0.42, -1.24, 1.44), "foot_l": (-0.18, -1.12, 0.14), "foot_r": (0.20, -1.56, 0.095)}, D_FK)),
        (27, world_to_defender_pose({"pelvis_pos": (0.0, -1.52, 0.74), "pelvis_rot": (-14, -6, -8), "head_rot": (-22, 0, 8), "hand_l": (-0.34, -1.22, 1.34), "hand_r": (0.34, -1.26, 1.34), "foot_l": (-0.18, -1.24, 0.095), "foot_r": (0.20, -1.66, 0.095)}, D_FK)),
        (37, world_to_defender_pose({"pelvis_pos": (0.0, -1.32, 0.855), "pelvis_rot": (5, 0, -24), "hand_l": (-0.15, -0.94, 1.44), "hand_r": (0.14, -1.08, 1.46), "foot_l": (-0.16, -1.07, 0.095), "foot_r": (0.20, -1.56, 0.095)}, D_FK)),
    ], pair_dist=D_FK, paired_with="FlyingKnee_Atk")

    # --- PAIR 11: SingleLeg_Atk / SingleLeg_Def (Single-Leg Run-The-Pipe Sweep Dump! D = 1.05 m) ---
    D_SL = 1.05
    add("SingleLeg_Atk", 41, 25, False, "grapple_paired", [
        (1, G),
        (9, {"pelvis_pos": (0.14, -0.36, 0.58), "pelvis_rot": (34, 8, -16), "spine_rot": (22, 0, 0), "hand_l": (-0.02, -0.92, 0.64), "hand_r": (-0.28, -0.88, 0.62), "foot_l": (0.22, -0.58, 0.095), "foot_r": (-0.18, 0.04, 0.095)}),
        # Lift defender's lead leg high into ribs!
        (18, {"pelvis_pos": (0.12, -0.56, 0.84), "pelvis_rot": (10, -8, 18), "hand_l": (0.04, -0.94, 0.96), "hand_r": (-0.20, -0.92, 0.94), "foot_l": (0.24, -0.68, 0.095), "foot_r": (-0.18, -0.26, 0.095)}),
        # Run the pipe twist -> dump defender onto back!
        (26, {"pelvis_pos": (-0.08, -0.78, 0.56), "pelvis_rot": (36, -14, -44), "hand_l": (-0.12, -1.16, 0.52), "hand_r": (-0.34, -1.06, 0.56), "foot_l": (0.20, -0.78, 0.095), "foot_r": (-0.26, -0.44, 0.095)}),
        (41, {"pelvis_pos": (0.0, -0.86, 0.46), "pelvis_rot": (36, 0, 0), "spine_rot": (20, 0, 0), "hand_l": (0.20, -1.26, 0.38), "hand_r": (-0.20, -1.26, 0.38), "foot_l": (0.32, -0.50, 0.10), "foot_r": (-0.32, -0.50, 0.10), "knee_l": (0.34, -0.90, 0.14), "knee_r": (-0.34, -0.90, 0.14)}),
    ], pair_dist=D_SL, paired_with="SingleLeg_Def")

    add("SingleLeg_Def", 41, 25, False, "grapple_paired", [
        (1, world_to_defender_pose({"pelvis_pos": (0.0, -1.05, 0.855), "pelvis_rot": (5, 0, -24), "foot_l": (-0.16, -0.80, 0.095), "foot_r": (0.20, -1.29, 0.095)}, D_SL)),
        (9, world_to_defender_pose({"pelvis_pos": (0.0, -1.08, 0.82), "pelvis_rot": (16, 0, -10), "foot_l": (-0.16, -0.86, 0.24), "foot_r": (0.20, -1.30, 0.095)}, D_SL)),
        # Hopping on ONE LEG while lead leg is trapped high!
        (18, world_to_defender_pose({"pelvis_pos": (0.04, -1.14, 0.90), "pelvis_rot": (-14, -12, 10), "foot_l": (-0.10, -0.88, 0.92), "knee_l": (-0.12, -0.96, 0.98), "foot_r": (0.22, -1.34, 0.095), "hand_l": (-0.34, -0.82, 1.38), "hand_r": (0.34, -0.96, 1.44)}, D_SL)),
        # SWEPT OFF FEET CRASHING TO CANVAS!
        (26, world_to_defender_pose({"pelvis_pos": (0.0, -1.22, 0.28), "pelvis_rot": (-78, -14, 0), "foot_l": (-0.16, -0.78, 0.56), "foot_r": (0.22, -0.88, 0.26), "hand_l": (-0.42, -1.30, 0.42), "hand_r": (0.42, -1.30, 0.42)}, D_SL)),
        (41, world_to_defender_pose({"pelvis_pos": (0.0, -1.22, 0.16), "pelvis_rot": (-88, 0, 0), "spine_rot": (6, 0, 0), "head_rot": (20, 0, 0), "hand_l": (-0.18, -1.38, 0.42), "hand_r": (0.18, -1.38, 0.42), "foot_l": (-0.24, -0.72, 0.18), "foot_r": (0.24, -0.72, 0.18), "knee_l": (-0.30, -0.86, 0.54), "knee_r": (0.30, -0.86, 0.54)}, D_SL)),
    ], pair_dist=D_SL, paired_with="SingleLeg_Atk")

    # --- PAIR 12: HipThrow_Atk / HipThrow_Def (Judo O-Goshi Hip Toss over the Waist! D = 0.68 m) ---
    D_HT = 0.68
    add("HipThrow_Atk", 43, 27, False, "grapple_paired", [
        (1, {"pelvis_pos": (0.0, -0.04, 0.84), "pelvis_rot": (10, 0, -10), "hand_l": (0.14, -0.56, 1.38), "hand_r": (-0.14, -0.56, 1.38), "foot_l": (0.18, -0.22, 0.095), "foot_r": (-0.20, 0.20, 0.095)}),
        # Pivot 170-deg fitting hips deep under defender's center of gravity!
        (12, {"pelvis_pos": (0.04, -0.36, 0.66), "pelvis_rot": (24, 0, -165), "spine_rot": (16, 0, -12), "hand_l": (0.20, -0.58, 1.24), "hand_r": (-0.12, -0.68, 1.06), "foot_l": (0.20, -0.36, 0.095), "foot_r": (-0.18, -0.40, 0.095)}),
        # EXPLOSIVE HIP LIFT & FORWARD BOW LAUNCHING OPPONENT OVER BACK!
        (20, {"pelvis_pos": (0.04, -0.34, 0.84), "pelvis_rot": (54, 12, -160), "spine_rot": (24, 8, -14), "hand_l": (0.22, -0.10, 1.22), "hand_r": (-0.10, -0.32, 1.18), "foot_l": (0.20, -0.36, 0.095), "foot_r": (-0.18, -0.40, 0.095)}),
        # SLAMMED TO MAT & TURN BACK INTO TOP CONTROL!
        (29, {"pelvis_pos": (0.04, -0.20, 0.56), "pelvis_rot": (44, 0, -90), "hand_l": (0.24, 0.14, 0.44), "hand_r": (-0.10, 0.04, 0.48), "foot_l": (0.22, -0.36, 0.095), "foot_r": (-0.20, -0.38, 0.095)}),
        (43, G),
    ], pair_dist=D_HT, paired_with="HipThrow_Def")

    add("HipThrow_Def", 43, 27, False, "grapple_paired", [
        (1, world_to_defender_pose({"pelvis_pos": (0.0, -0.68, 0.83), "pelvis_rot": (12, 0, 8), "hand_l": (-0.20, -0.26, 1.34), "hand_r": (0.20, -0.26, 1.34), "foot_l": (-0.18, -0.50, 0.095), "foot_r": (0.20, -0.88, 0.095)}, D_HT)),
        (12, world_to_defender_pose({"pelvis_pos": (0.04, -0.62, 0.92), "pelvis_rot": (22, 0, 0), "hand_l": (-0.22, -0.34, 1.32), "hand_r": (0.22, -0.34, 1.32), "foot_l": (-0.18, -0.58, 0.16), "foot_r": (0.18, -0.78, 0.16)}, D_HT)),
        # CARTWHEELING COMPLETELY OVER ATTACKER'S HIP IN MID-AIR!
        (20, world_to_defender_pose({"pelvis_pos": (0.04, -0.32, 1.40), "pelvis_rot": (122, 16, 0), "spine_rot": (14, 0, 0), "hand_l": (-0.30, -0.18, 1.24), "hand_r": (0.30, -0.24, 1.18), "foot_l": (-0.22, -0.82, 1.66), "foot_r": (0.22, -0.86, 1.56), "knee_l": (-0.20, -0.58, 1.56), "knee_r": (0.20, -0.62, 1.52)}, D_HT)),
        # CRASHING HARD ONTO CANVAS IN FRONT OF ATTACKER!
        (29, world_to_defender_pose({"pelvis_pos": (0.04, 0.12, 0.16), "pelvis_rot": (-88, 0, 0), "spine_rot": (6, 0, 0), "head_rot": (20, 0, 0), "hand_l": (-0.38, 0.24, 0.20), "hand_r": (0.38, 0.24, 0.20), "foot_l": (-0.22, -0.44, 0.20), "foot_r": (0.22, -0.44, 0.20)}, D_HT)),
        (43, world_to_defender_pose({"pelvis_pos": (0.04, 0.12, 0.16), "pelvis_rot": (-88, 0, 0), "spine_rot": (8, 0, 0), "hand_l": (-0.24, 0.18, 0.34), "hand_r": (0.24, 0.18, 0.34), "foot_l": (-0.22, -0.44, 0.16), "foot_r": (0.22, -0.44, 0.16)}, D_HT)),
    ], pair_dist=D_HT, paired_with="HipThrow_Atk")

    # --- PAIR 13: GuardPass_Atk / GuardPass_Def (Knee-Slice Pass into High Mount! D = 0.78 m) ---
    add("GuardPass_Atk", 35, 18, False, "grapple_paired", [
        (1, gnd_top_1),
        (11, {**gnd_top_1, "pelvis_pos": (0.18, -0.46, 0.56), "pelvis_rot": (30, 12, -24), "foot_l": (0.36, -0.20, 0.10), "knee_l": (0.28, -0.64, 0.20), "foot_r": (-0.24, 0.04, 0.10), "hand_l": (0.24, -0.96, 0.38), "hand_r": (-0.14, -0.88, 0.42)}),
        # Dominant High Mount sitting right on Defender's torso!
        (22, {**gnd_top_1, "pelvis_pos": (0.0, -0.68, 0.52), "pelvis_rot": (16, 0, 0), "spine_rot": (10, 0, 0), "hand_l": (0.24, -1.12, 0.44), "hand_r": (-0.24, -1.12, 0.44), "foot_l": (0.34, -0.32, 0.10), "foot_r": (-0.34, -0.32, 0.10), "knee_l": (0.34, -0.78, 0.14), "knee_r": (-0.34, -0.78, 0.14)}),
        (35, gnd_top_1),
    ], pair_dist=D_GND, paired_with="GuardPass_Def")

    add("GuardPass_Def", 35, 18, False, "grapple_paired", [
        (1, gnd_bot_1),
        (11, world_to_defender_pose({"pelvis_pos": (0.0, -0.78, 0.16), "pelvis_rot": (-88, 12, 0), "spine_rot": (10, 8, 0), "hand_l": (-0.22, -0.92, 0.48), "hand_r": (0.22, -0.94, 0.46), "foot_l": (-0.32, -0.36, 0.16), "foot_r": (0.20, -0.34, 0.22), "knee_l": (-0.42, -0.48, 0.36), "knee_r": (0.30, -0.46, 0.52)}, D_GND)),
        (22, world_to_defender_pose({"pelvis_pos": (0.0, -0.78, 0.16), "pelvis_rot": (-88, 0, 0), "spine_rot": (6, 0, 0), "head_rot": (22, 0, 0), "hand_l": (-0.16, -1.14, 0.44), "hand_r": (0.16, -1.14, 0.44), "foot_l": (-0.28, -0.22, 0.12), "foot_r": (0.28, -0.22, 0.12), "knee_l": (-0.30, -0.44, 0.28), "knee_r": (0.30, -0.44, 0.28)}, D_GND)),
        (35, gnd_bot_1),
    ], pair_dist=D_GND, paired_with="GuardPass_Atk")

    # --- PAIR 14: RearNakedChoke_Atk / RearNakedChoke_Def (Back-Take Hooks-In RNC + Tap! D = 0.42 m) ---
    D_RNC = 0.42
    rnc_atk_base = {
        "pelvis_pos": (0.0, -0.10, 0.22), "pelvis_rot": (-12, 0, 0), "spine_rot": (16, 0, 0), "chest_rot": (14, 0, 0), "head_rot": (6, -12, -10),
        "hand_l": (-0.12, -0.44, 0.78), "hand_r": (0.10, -0.46, 0.76),
        "elbow_l": (0.28, -0.36, 0.74), "elbow_r": (-0.28, -0.38, 0.72),
        "foot_l": (0.24, -0.74, 0.16), "foot_r": (-0.24, -0.74, 0.16),
        "knee_l": (0.34, -0.44, 0.26), "knee_r": (-0.34, -0.44, 0.26),
    }
    rnc_atk_sqz = {**rnc_atk_base, "pelvis_rot": (-22, 0, 0), "spine_rot": (10, 0, 0), "hand_l": (-0.14, -0.38, 0.80), "hand_r": (0.10, -0.40, 0.78)}
    add("RearNakedChoke_Atk", 41, 22, False, "grapple_paired", [
        (1, rnc_atk_base), (14, rnc_atk_sqz), (28, rnc_atk_sqz), (41, rnc_atk_base),
    ], pair_dist=D_RNC, paired_with="RearNakedChoke_Def")

    # Note: Defender sits FACING AWAY from Attacker (chest-to-back tightly locked inside hooks!)
    rnc_def_base = world_to_defender_pose({
        "pelvis_pos": (0.0, -0.36, 0.20), "pelvis_rot": (-8, 0, 180), "spine_rot": (-4, 0, 0), "chest_rot": (4, 0, 0), "head_rot": (-22, 0, 0),
        "hand_l": (-0.08, -0.48, 0.74), "hand_r": (0.20, -0.48, 0.66),
        "foot_l": (-0.18, -0.98, 0.14), "foot_r": (0.18, -0.98, 0.14),
        "knee_l": (-0.20, -0.68, 0.36), "knee_r": (0.20, -0.68, 0.36),
    }, D_RNC)
    rnc_def_tap = world_to_defender_pose({
        "pelvis_pos": (0.0, -0.36, 0.20), "pelvis_rot": (-12, 0, 180), "spine_rot": (-6, 0, 0), "head_rot": (-30, 0, 0),
        "hand_l": (-0.08, -0.46, 0.76), "hand_r": (0.24, -0.38, 0.72),
        "foot_l": (-0.18, -0.98, 0.14), "foot_r": (0.18, -0.98, 0.14),
        "knee_l": (-0.20, -0.68, 0.36), "knee_r": (0.20, -0.68, 0.36),
    }, D_RNC)
    add("RearNakedChoke_Def", 41, 22, False, "grapple_paired", [
        (1, rnc_def_base), (14, rnc_def_tap), (20, rnc_def_base), (26, rnc_def_tap), (32, rnc_def_base), (41, rnc_def_tap),
    ], pair_dist=D_RNC, paired_with="RearNakedChoke_Atk")

    # --- PAIR 15: TriangleChoke_Atk / TriangleChoke_Def (Bottom BJJ Triangle + Tap! D = 0.82 m) ---
    D_TRI = 0.82
    tri_atk_lock = {
        "pelvis_pos": (0.0, 0.04, 0.20), "pelvis_rot": (-76, 0, 0), "spine_rot": (14, 0, 0), "head_rot": (28, 0, 0),
        "hand_l": (0.14, -0.46, 0.56), "hand_r": (-0.14, -0.46, 0.56),  # Pulling Defender's head down!
        "foot_l": (-0.16, -0.44, 0.62), "foot_r": (0.22, -0.64, 0.44),  # Figure-four legs wrapped around neck/shoulder!
        "knee_l": (0.24, -0.48, 0.68), "knee_r": (-0.24, -0.56, 0.56),
    }
    tri_atk_sqz = {**tri_atk_lock, "pelvis_pos": (0.0, 0.04, 0.28), "hand_l": (0.12, -0.40, 0.48), "hand_r": (-0.12, -0.40, 0.48)}
    add("TriangleChoke_Atk", 41, 22, False, "grapple_paired", [
        (1, tri_atk_lock), (15, tri_atk_sqz), (29, tri_atk_sqz), (41, tri_atk_lock),
    ], pair_dist=D_TRI, paired_with="TriangleChoke_Def")

    tri_def_trapped = world_to_defender_pose({
        "pelvis_pos": (0.0, -0.82, 0.44), "pelvis_rot": (52, 0, 0), "spine_rot": (26, 0, 0), "head_rot": (18, 0, 0),
        "hand_l": (-0.22, -0.34, 0.34), "hand_r": (0.26, -0.44, 0.54),
        "foot_l": (-0.28, -1.24, 0.10), "foot_r": (0.28, -1.24, 0.10),
        "knee_l": (-0.30, -0.88, 0.14), "knee_r": (0.30, -0.88, 0.14),
    }, D_TRI)
    tri_def_tap = world_to_defender_pose({
        "pelvis_pos": (0.0, -0.82, 0.42), "pelvis_rot": (58, 0, 0), "spine_rot": (28, 0, 0), "head_rot": (22, 0, 0),
        "hand_l": (-0.22, -0.34, 0.34), "hand_r": (0.22, -0.40, 0.36),  # Tapping hip!
        "foot_l": (-0.28, -1.24, 0.10), "foot_r": (0.28, -1.24, 0.10),
        "knee_l": (-0.30, -0.88, 0.14), "knee_r": (0.30, -0.88, 0.14),
    }, D_TRI)
    add("TriangleChoke_Def", 41, 22, False, "grapple_paired", [
        (1, tri_def_trapped), (14, tri_def_tap), (20, tri_def_trapped), (26, tri_def_tap), (32, tri_def_trapped), (41, tri_def_tap),
    ], pair_dist=D_TRI, paired_with="TriangleChoke_Atk")

    # --- PAIR 16: ClinchUppercut_Atk / Def (Collar-Tie Dirty Boxing Uppercut! D = 0.58 m) ---
    D_CUP = 0.58
    add("ClinchUppercut_Atk", 25, 11, False, "grapple_paired", [
        (1, {"pelvis_pos": (0.0, -0.02, 0.84), "pelvis_rot": (10, 0, -10), "hand_l": (0.08, -0.54, 1.54), "hand_r": (-0.18, -0.20, 1.24)}),
        (11, {"pelvis_pos": (0.02, -0.06, 0.88), "pelvis_rot": (6, 6, 18), "chest_rot": (6, 6, 20), "hand_l": (0.06, -0.52, 1.56), "hand_r": (0.0, -0.54, 1.56), "elbow_r": (-0.16, -0.34, 1.22)}),
        (25, G),
    ], pair_dist=D_CUP, paired_with="ClinchUppercut_Def")
    add("ClinchUppercut_Def", 25, 11, False, "grapple_paired", [
        (1, world_to_defender_pose({"pelvis_pos": (0.0, -0.58, 0.83), "pelvis_rot": (12, 0, 8), "hand_l": (-0.18, -0.22, 1.36), "hand_r": (0.18, -0.22, 1.36)}, D_CUP)),
        (11, world_to_defender_pose({"pelvis_pos": (0.0, -0.62, 0.84), "pelvis_rot": (-6, 0, 0), "head_rot": (-34, 6, 12), "hand_l": (-0.28, -0.30, 1.26), "hand_r": (0.28, -0.30, 1.26)}, D_CUP)),
        (25, world_to_defender_pose({"pelvis_pos": (0.0, -0.58, 0.83), "pelvis_rot": (12, 0, 8)}, D_CUP)),
    ], pair_dist=D_CUP, paired_with="ClinchUppercut_Atk")

    # --- PAIR 17: WallWrestle_Atk / Def (Dagestan Underhook Fence Grind + Thigh Knees! D = 0.54 m) ---
    D_WW = 0.54
    add("WallWrestle_Atk", 31, 16, False, "grapple_paired", [
        (1, {"pelvis_pos": (0.0, -0.04, 0.80), "pelvis_rot": (20, 0, 0), "spine_rot": (16, 0, 0), "hand_l": (0.20, -0.50, 1.26), "hand_r": (-0.20, -0.50, 1.26)}),
        (16, {"pelvis_pos": (0.0, -0.08, 0.82), "pelvis_rot": (14, 4, 8), "hand_l": (0.18, -0.52, 1.22), "hand_r": (-0.18, -0.52, 1.22), "foot_r": (-0.12, -0.18, 0.44), "knee_r": (-0.06, -0.44, 0.68)}),
        (31, {"pelvis_pos": (0.0, -0.04, 0.80), "pelvis_rot": (20, 0, 0), "spine_rot": (16, 0, 0)}),
    ], pair_dist=D_WW, paired_with="WallWrestle_Def")
    add("WallWrestle_Def", 31, 16, False, "grapple_paired", [
        (1, world_to_defender_pose({"pelvis_pos": (0.0, -0.56, 0.82), "pelvis_rot": (-6, 0, 0), "spine_rot": (-4, 0, 0), "hand_l": (-0.22, -0.22, 1.32), "hand_r": (0.22, -0.22, 1.32)}, D_WW)),
        (16, world_to_defender_pose({"pelvis_pos": (0.0, -0.58, 0.80), "pelvis_rot": (-10, 0, 0), "head_rot": (-14, 0, 0), "hand_l": (-0.24, -0.20, 1.18), "hand_r": (0.24, -0.20, 1.18)}, D_WW)),
        (31, world_to_defender_pose({"pelvis_pos": (0.0, -0.56, 0.82), "pelvis_rot": (-6, 0, 0)}, D_WW)),
    ], pair_dist=D_WW, paired_with="WallWrestle_Atk")

    # --- PAIR 18: TakedownScramble_Atk / Def (High-Pace Funk Scramble to Top! D = 0.88 m) ---
    D_SCR = 0.88
    add("TakedownScramble_Atk", 35, 20, False, "grapple_paired", [
        (1, {"pelvis_pos": (0.0, -0.18, 0.56), "pelvis_rot": (32, 0, -10), "hand_l": (0.22, -0.78, 0.72), "hand_r": (-0.22, -0.78, 0.72)}),
        (18, {"pelvis_pos": (0.14, -0.56, 0.54), "pelvis_rot": (36, 18, -32), "hand_l": (0.08, -0.88, 0.62), "hand_r": (-0.28, -0.62, 0.42)}),
        (35, {"pelvis_pos": (0.0, -0.64, 0.52), "pelvis_rot": (40, 0, 0), "hand_l": (0.24, -1.04, 0.34), "hand_r": (-0.24, -1.04, 0.34)}),
    ], pair_dist=D_SCR, paired_with="TakedownScramble_Def")
    add("TakedownScramble_Def", 35, 20, False, "grapple_paired", [
        (1, world_to_defender_pose({"pelvis_pos": (0.0, -0.84, 0.62), "pelvis_rot": (28, 0, 0), "hand_l": (-0.24, -0.52, 0.64), "hand_r": (0.24, -0.52, 0.64)}, D_SCR)),
        (18, world_to_defender_pose({"pelvis_pos": (-0.12, -0.78, 0.40), "pelvis_rot": (-44, -18, 22), "hand_l": (-0.34, -0.44, 0.24), "hand_r": (0.22, -0.58, 0.48)}, D_SCR)),
        (35, world_to_defender_pose({"pelvis_pos": (0.0, -0.82, 0.16), "pelvis_rot": (-88, 0, 0), "hand_l": (-0.22, -0.86, 0.44), "hand_r": (0.22, -0.86, 0.44)}, D_SCR)),
    ], pair_dist=D_SCR, paired_with="TakedownScramble_Atk")

    # --- PAIR 19: GroundEscape_Atk / Def (BJJ Shrimp Escape -> Explosive Standup! D = 0.78 m) ---
    add("GroundEscape_Atk", 35, 20, False, "grapple_paired", [
        (1, gnd_bot_1),
        (14, {"pelvis_pos": (0.14, 0.14, 0.24), "pelvis_rot": (-56, 20, -28), "hand_l": (0.34, 0.04, 0.50), "hand_r": (-0.32, 0.26, 0.12)}),
        (26, {"pelvis_pos": (0.0, 0.06, 0.68), "pelvis_rot": (16, 0, -18), "hand_l": (0.16, -0.34, 1.24), "hand_r": (-0.18, -0.20, 1.24)}),
        (35, G),
    ], pair_dist=D_GND, paired_with="GroundEscape_Def")
    add("GroundEscape_Def", 35, 20, False, "grapple_paired", [
        (1, world_to_defender_pose({"pelvis_pos": (0.0, -0.66, 0.52), "pelvis_rot": (42, 0, 0), "hand_l": (-0.24, -1.04, 0.44), "hand_r": (0.24, -1.04, 0.44)}, D_GND)),
        (16, world_to_defender_pose({"pelvis_pos": (0.0, -0.78, 0.74), "pelvis_rot": (18, 0, 0), "hand_l": (-0.24, -0.58, 1.18), "hand_r": (0.24, -0.58, 1.18)}, D_GND)),
        (35, world_to_defender_pose({"pelvis_pos": (0.0, -0.78, 0.84), "pelvis_rot": (6, 0, -18), "hand_l": (-0.14, -0.44, 1.44), "hand_r": (0.14, -0.56, 1.44)}, D_GND)),
    ], pair_dist=D_GND, paired_with="GroundEscape_Atk")

    # --- PAIR 20: KimuraLock_Atk / Def (Figure-Four Shoulder Lock + Tap! D = 0.72 m) ---
    D_KIM = 0.72
    add("KimuraLock_Atk", 41, 22, False, "grapple_paired", [
        (1, {"pelvis_pos": (0.12, -0.38, 0.42), "pelvis_rot": (34, 12, -26), "hand_l": (-0.06, -0.76, 0.46), "hand_r": (-0.18, -0.68, 0.42), "foot_l": (0.34, -0.22, 0.10), "foot_r": (-0.30, -0.28, 0.10)}),
        (16, {"pelvis_pos": (0.16, -0.42, 0.44), "pelvis_rot": (28, 18, -34), "hand_l": (-0.02, -0.70, 0.56), "hand_r": (-0.14, -0.62, 0.52)}),
        (30, {"pelvis_pos": (0.18, -0.44, 0.46), "pelvis_rot": (24, 22, -38), "hand_l": (0.02, -0.64, 0.62), "hand_r": (-0.10, -0.56, 0.58)}),
        (41, {"pelvis_pos": (0.12, -0.38, 0.42), "pelvis_rot": (34, 12, -26)}),
    ], pair_dist=D_KIM, paired_with="KimuraLock_Def")
    add("KimuraLock_Def", 41, 22, False, "grapple_paired", [
        (1, world_to_defender_pose({"pelvis_pos": (0.0, -0.72, 0.18), "pelvis_rot": (-82, -16, 0), "hand_l": (-0.34, -0.64, 0.44), "hand_r": (0.28, -0.78, 0.28), "foot_l": (-0.24, -0.22, 0.10), "foot_r": (0.24, -0.22, 0.10)}, D_KIM)),
        (18, world_to_defender_pose({"pelvis_pos": (0.0, -0.72, 0.18), "pelvis_rot": (-80, -20, 0), "head_rot": (24, -18, 0), "hand_l": (-0.28, -0.58, 0.56), "hand_r": (0.24, -0.58, 0.22)}, D_KIM)),
        (28, world_to_defender_pose({"pelvis_pos": (0.0, -0.72, 0.18), "pelvis_rot": (-80, -20, 0), "head_rot": (26, -18, 0), "hand_l": (-0.28, -0.58, 0.56), "hand_r": (0.18, -0.64, 0.14)}, D_KIM)),
        (41, world_to_defender_pose({"pelvis_pos": (0.0, -0.72, 0.18), "pelvis_rot": (-82, -16, 0), "hand_l": (-0.34, -0.64, 0.44), "hand_r": (0.28, -0.78, 0.28)}, D_KIM)),
    ], pair_dist=D_KIM, paired_with="KimuraLock_Atk")

    return clips


def build_all_animations():
    arm_obj, meshes = build_rig_and_weights.build_rigged_fighter()
    scene = bpy.context.scene
    scene.render.fps = FPS

    clips = build_clip_definitions()
    manifest = {
        "fps": FPS,
        "clipCount": len(clips),
        "clips": {},
    }

    for clip in clips:
        bake_clip_from_keyframes(
            arm_obj,
            clip["name"],
            clip["keyframes"],
            clip["end_frame"],
            is_loop=clip["is_loop"],
        )
        manifest["clips"][clip["name"]] = {
            "duration": clip["duration"],
            "impactTime": clip["impact_time"],
            "isLoop": clip["is_loop"],
            "category": clip["category"],
            "pairDistance": clip["pair_distance"],
            "pairedWith": clip["paired_with"],
        }

    # Unmute IdleGuard & set as active preview pose, mute all non-deform IK constraints cleanly
    # and REMOVE IK control bones from the final export copy? Keep them in .blend (deform=False)
    # so re-editing is trivial, while glTF/FBX exporters with use_deform_only=True export ONLY clean deform bones!
    arm_obj.animation_data.action = bpy.data.actions["IdleGuard"]
    for pb in arm_obj.pose.bones:
        for c in pb.constraints:
            c.mute = True
        if pb.name in DEFORM_BONES:
            pb.rotation_mode = "QUATERNION"
    scene.frame_set(1)
    bpy.context.view_layer.update()

    out_dir = os.path.dirname(os.path.abspath(__file__))
    anim_blend = os.path.join(out_dir, "dfc_fighter_animated.blend")
    bpy.ops.wm.save_as_mainfile(filepath=anim_blend)

    manifest_path = os.path.join(out_dir, "clips_manifest.json")
    with open(manifest_path, "w", encoding="utf-8") as fp:
        json.dump(manifest, fp, indent=2)

    print(f"[DFC v4 Anim] Baked {len(clips)} MMA & Paired Grappling clips -> {anim_blend}")
    print(f"[DFC v4 Anim] Saved manifest -> {manifest_path}")
    return arm_obj, meshes, manifest


if __name__ == "__main__":
    build_all_animations()
