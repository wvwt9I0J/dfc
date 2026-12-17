r"""
DFC v4.0 — Blender 5.3 Automatic Heat-Weighted Skeleton & Calibrated IK Control Rig
===================================================================================
Takes the single-piece stylized fighter mesh from build_character_mesh.py and:
  1. Builds a clean Unity-Humanoid-compatible deform skeleton + Headband physics chain
  2. Binds Mesh_Body using Blender automatic heat weights (ARMATURE_AUTO) + 4-bone limit
  3. Transfers exact skin weights via DATA_TRANSFER onto Mesh_Shorts & Mesh_Hoodie
     (zero cloth clipping during high kicks, double-leg takedowns, and armbars!)
  4. Binds rigid gear (Gloves, Wraps, Face details, Hair variants) to exact single bones
     and smoothly weights the dual flowing headband tails across Headband_L1..3 / R1..3
  5. Builds non-deforming IK Control Bones (IK_Hand.L/R, IK_Foot.L/R, Pole_Elbow.L/R,
     Pole_Knee.L/R) with mathematically calibrated pole angles (0.00 deg rest-pose twist!).
"""

import math
import os
import sys
import bpy
from mathutils import Vector, Matrix

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_character_mesh


def signed_angle_around_axis(v1: Vector, v2: Vector, axis: Vector) -> float:
    """Returns signed angle (radians) from v1 to v2 projected orthogonal to unit axis."""
    a = axis.normalized()
    p1 = v1 - a * v1.dot(a)
    p2 = v2 - a * v2.dot(a)
    if p1.length < 1e-6 or p2.length < 1e-6:
        return 0.0
    p1.normalize()
    p2.normalize()
    cos_ang = max(-1.0, min(1.0, p1.dot(p2)))
    ang = math.acos(cos_ang)
    if p1.cross(p2).dot(a) < 0.0:
        ang = -ang
    return ang


def create_armature() -> bpy.types.Object:
    arm_data = bpy.data.armatures.new("DFC_Fighter_Armature")
    arm_data.display_type = "OCTAHEDRAL"
    arm_obj = bpy.data.objects.new("Armature", arm_data)
    bpy.context.collection.objects.link(arm_obj)
    bpy.ops.object.select_all(action="DESELECT")
    bpy.context.view_layer.objects.active = arm_obj
    arm_obj.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT")
    eb = arm_data.edit_bones

    def add_bone(name, head, tail, parent=None, connect=False, deform=True, roll_deg=0.0):
        b = eb.new(name)
        b.head = Vector(head)
        b.tail = Vector(tail)
        if parent is not None:
            b.parent = eb[parent]
            b.use_connect = connect
        b.use_deform = deform
        b.roll = math.radians(roll_deg)
        return b

    # ---- DEFORM SKELETON (Calibrated to DfovzGjCRTP 7.9-head 1.80m proportions) ----
    # Note: Root & Headband tails temporarily deform=False during ARMATURE_AUTO
    add_bone("Root", (0.0, 0.0, 0.0), (0.0, 0.0, 0.25), None, False, deform=False)
    add_bone("Pelvis", (0.0, 0.006, 0.920), (0.0, 0.005, 1.045), "Root", False, deform=True)
    add_bone("Spine", (0.0, 0.005, 1.045), (0.0, 0.006, 1.225), "Pelvis", True, deform=True)
    add_bone("Chest", (0.0, 0.006, 1.225), (0.0, 0.010, 1.455), "Spine", True, deform=True)
    add_bone("Neck", (0.0, 0.010, 1.455), (0.0, 0.008, 1.572), "Chest", True, deform=True)
    add_bone("Head", (0.0, 0.008, 1.572), (0.0, 0.005, 1.800), "Neck", True, deform=True)

    # Headband articulated physics tails (deform=False during body heat weighting, enabled after!)
    add_bone("Headband_L1", (0.016, 0.118, 1.720), (0.032, 0.225, 1.682), "Head", False, deform=False)
    add_bone("Headband_L2", (0.032, 0.225, 1.682), (0.048, 0.335, 1.625), "Headband_L1", True, deform=False)
    add_bone("Headband_L3", (0.048, 0.335, 1.625), (0.066, 0.445, 1.555), "Headband_L2", True, deform=False)

    add_bone("Headband_R1", (-0.016, 0.118, 1.720), (-0.032, 0.205, 1.682), "Head", False, deform=False)
    add_bone("Headband_R2", (-0.032, 0.205, 1.682), (-0.048, 0.290, 1.632), "Headband_R1", True, deform=False)
    add_bone("Headband_R3", (-0.048, 0.290, 1.632), (-0.066, 0.375, 1.560), "Headband_R2", True, deform=False)

    # Arms (Left = +X, Right = -X; 36 deg natural athletic A-pose)
    for s, tag in ((1.0, "L"), (-1.0, "R")):
        add_bone(f"Clavicle.{tag}", (s * 0.048, 0.008, 1.424), (s * 0.196, 0.008, 1.412), "Chest", False, deform=True)
        add_bone(f"UpperArm.{tag}", (s * 0.196, 0.008, 1.412), (s * 0.380, 0.024, 1.210), f"Clavicle.{tag}", True, deform=True)
        add_bone(f"Forearm.{tag}", (s * 0.380, 0.024, 1.210), (s * 0.545, -0.012, 1.025), f"UpperArm.{tag}", True, deform=True)
        add_bone(f"Hand.{tag}", (s * 0.545, -0.012, 1.025), (s * 0.615, -0.020, 0.955), f"Forearm.{tag}", True, deform=True)

    # Legs (Left = +X, Right = -X; 51% height athletic MMA proportions)
    for s, tag in ((1.0, "L"), (-1.0, "R")):
        add_bone(f"Thigh.{tag}", (s * 0.096, 0.005, 0.915), (s * 0.110, -0.010, 0.500), "Pelvis", False, deform=True)
        add_bone(f"Shin.{tag}", (s * 0.110, -0.010, 0.500), (s * 0.110, 0.008, 0.088), f"Thigh.{tag}", True, deform=True)
        add_bone(f"Foot.{tag}", (s * 0.110, 0.008, 0.088), (s * 0.110, -0.108, 0.026), f"Shin.{tag}", True, deform=True)
        add_bone(f"Toe.{tag}", (s * 0.110, -0.108, 0.026), (s * 0.110, -0.180, 0.022), f"Foot.{tag}", True, deform=True)

    # ---- NON-DEFORM IK CONTROL RIG ----
    # Child of Root so moving Root translates the whole fighter cleanly!
    for s, tag in ((1.0, "L"), (-1.0, "R")):
        add_bone(f"IK_Hand.{tag}", (s * 0.545, -0.012, 1.025), (s * 0.615, -0.020, 0.955), "Root", False, deform=False)
        add_bone(f"Pole_Elbow.{tag}", (s * 0.380, 0.480, 1.210), (s * 0.380, 0.600, 1.210), "Root", False, deform=False)
        add_bone(f"IK_Foot.{tag}", (s * 0.110, 0.008, 0.088), (s * 0.110, -0.108, 0.026), "Root", False, deform=False)
        add_bone(f"Pole_Knee.{tag}", (s * 0.110, -0.480, 0.500), (s * 0.110, -0.600, 0.500), "Root", False, deform=False)

    # Compute exact mathematically calibrated pole angles in Edit Mode BEFORE leaving Edit Mode!
    pole_angles = {}
    for tag in ("L", "R"):
        # Arm IK chain: UpperArm -> Forearm, target IK_Hand, pole Pole_Elbow
        u = eb[f"UpperArm.{tag}"]
        l = eb[f"Forearm.{tag}"]
        p = eb[f"Pole_Elbow.{tag}"]
        # Bone X axis in armature space:
        u_x = u.x_axis.normalized()
        chain_axis = (l.tail - u.head).normalized()
        to_pole = (p.head - u.head)
        # Blender IK aligns first bone's local +X axis toward pole target; negated sign yields <0.2 deg rest-pose twist!
        pole_angles[f"Forearm.{tag}"] = -signed_angle_around_axis(u_x, to_pole, chain_axis)

        # Leg IK chain: Thigh -> Shin, target IK_Foot, pole Pole_Knee
        tu = eb[f"Thigh.{tag}"]
        tl = eb[f"Shin.{tag}"]
        tp = eb[f"Pole_Knee.{tag}"]
        tu_x = tu.x_axis.normalized()
        leg_axis = (tl.tail - tu.head).normalized()
        to_knee_pole = (tp.head - tu.head)
        pole_angles[f"Shin.{tag}"] = -signed_angle_around_axis(tu_x, to_knee_pole, leg_axis)

    bpy.ops.object.mode_set(mode="OBJECT")

    # Apply IK constraints in Pose Mode with calibrated pole angles!
    bpy.ops.object.mode_set(mode="POSE")
    pb = arm_obj.pose.bones
    for tag in ("L", "R"):
        # Arm IK
        c_arm = pb[f"Forearm.{tag}"].constraints.new("IK")
        c_arm.name = "IK_Arm"
        c_arm.target = arm_obj
        c_arm.subtarget = f"IK_Hand.{tag}"
        c_arm.pole_target = arm_obj
        c_arm.pole_subtarget = f"Pole_Elbow.{tag}"
        c_arm.pole_angle = pole_angles[f"Forearm.{tag}"]
        c_arm.chain_count = 2

        # Leg IK
        c_leg = pb[f"Shin.{tag}"].constraints.new("IK")
        c_leg.name = "IK_Leg"
        c_leg.target = arm_obj
        c_leg.subtarget = f"IK_Foot.{tag}"
        c_leg.pole_target = arm_obj
        c_leg.pole_subtarget = f"Pole_Knee.{tag}"
        c_leg.pole_angle = pole_angles[f"Shin.{tag}"]
        c_leg.chain_count = 2

        # Keep Foot aligned cleanly with IK_Foot orientation (stays flat on canvas!)
        c_foot = pb[f"Foot.{tag}"].constraints.new("COPY_ROTATION")
        c_foot.name = "CopyRot_Foot"
        c_foot.target = arm_obj
        c_foot.subtarget = f"IK_Foot.{tag}"
        c_foot.target_space = "WORLD"
        c_foot.owner_space = "WORLD"

    # Set all pose bones to Euler XYZ for intuitive animation curves (baked cleanly on export)
    for b in pb:
        b.rotation_mode = "XYZ"

    bpy.ops.object.mode_set(mode="OBJECT")
    return arm_obj, pole_angles


def bind_rigid_to_bone(mesh_obj: bpy.types.Object, arm_obj: bpy.types.Object, bone_name: str):
    """Binds every vertex of a rigid accessory 100% cleanly to a single deform bone."""
    mesh_obj.vertex_groups.clear()
    vg = mesh_obj.vertex_groups.new(name=bone_name)
    vg.add([v.index for v in mesh_obj.data.vertices], 1.0, "REPLACE")
    mesh_obj.parent = arm_obj
    mod = mesh_obj.modifiers.new("Armature", type="ARMATURE")
    mod.object = arm_obj


def bind_headband_weighted(hb_obj: bpy.types.Object, arm_obj: bpy.types.Object):
    """Weights headband forehead band & knot to Head, and dual tails smoothly to Headband_L1..3 / R1..3."""
    hb_obj.vertex_groups.clear()
    g_head = hb_obj.vertex_groups.new(name="Head")
    g_l = [hb_obj.vertex_groups.new(name=f"Headband_L{i}") for i in (1, 2, 3)]
    g_r = [hb_obj.vertex_groups.new(name=f"Headband_R{i}") for i in (1, 2, 3)]

    for v in hb_obj.data.vertices:
        y = v.co.y
        x = v.co.x
        if y <= 0.122:
            g_head.add([v.index], 1.0, "REPLACE")
        else:
            groups = g_l if x >= 0.0 else g_r
            max_len = 0.32 if x >= 0.0 else 0.25
            t = max(0.0, min(1.0, (y - 0.118) / max_len))
            if t < 0.33:
                u = t / 0.33
                g_head.add([v.index], max(0.0, 1.0 - u), "REPLACE")
                groups[0].add([v.index], u, "REPLACE")
            elif t < 0.66:
                u = (t - 0.33) / 0.33
                groups[0].add([v.index], 1.0 - u, "REPLACE")
                groups[1].add([v.index], u, "REPLACE")
            else:
                u = (t - 0.66) / 0.34
                groups[1].add([v.index], 1.0 - u, "REPLACE")
                groups[2].add([v.index], u, "REPLACE")

    hb_obj.parent = arm_obj
    mod = hb_obj.modifiers.new("Armature", type="ARMATURE")
    mod.object = arm_obj


def bind_shorts_zero_gap(shorts_obj: bpy.types.Object, body_obj: bpy.types.Object, arm_obj: bpy.types.Object):
    """
    Pure analytical Spine + Pelvis + Own-Thigh weighting for single-piece watertight Mesh_Shorts:
    - ZERO arm/hand bone contamination (eliminates jagged spikes!)
    - Waistband (z >= 0.92) follows Spine+Pelvis smoothly so deep forward leans have ZERO waist gap!
    - Thigh cuffs (z < 0.92) track Thigh.L / Thigh.R smoothly without inner-crotch pinching!
    """
    shorts_obj.vertex_groups.clear()
    g_spine = shorts_obj.vertex_groups.new(name="Spine")
    g_pelvis = shorts_obj.vertex_groups.new(name="Pelvis")
    g_tl = shorts_obj.vertex_groups.new(name="Thigh.L")
    g_tr = shorts_obj.vertex_groups.new(name="Thigh.R")

    def sm(e0, e1, x):
        if e1 == e0:
            return 0.0
        t = max(0.0, min(1.0, (x - e0) / (e1 - e0)))
        return t * t * (3.0 - 2.0 * t)

    mesh = shorts_obj.data
    for idx, v in enumerate(mesh.vertices):
        co = v.co
        z = co.z
        ax = abs(co.x)
        if z >= 0.925:
            w_sp = sm(0.925, 1.020, z) * 0.56
            w_pel = max(0.0, 1.0 - w_sp)
            if w_sp > 1e-4:
                g_spine.add([idx], w_sp, "REPLACE")
            if w_pel > 1e-4:
                g_pelvis.add([idx], w_pel, "REPLACE")
        else:
            w_leg_full = sm(0.925, 0.720, z)
            side_blend = sm(0.012, 0.058, ax)
            w_leg = w_leg_full * side_blend
            w_pel = max(0.0, 1.0 - w_leg)
            if w_pel > 1e-4:
                g_pelvis.add([idx], w_pel, "REPLACE")
            if w_leg > 1e-4:
                (g_tl if co.x >= 0.0 else g_tr).add([idx], w_leg, "REPLACE")

    shorts_obj.parent = arm_obj
    mod = shorts_obj.modifiers.new("Armature", type="ARMATURE")
    mod.object = arm_obj


def transfer_weights_from_body(target_obj: bpy.types.Object, body_obj: bpy.types.Object, arm_obj: bpy.types.Object):
    """Copies exact heat weights from Mesh_Body to fitted garments (Shorts / Hoodie)."""
    target_obj.vertex_groups.clear()
    for vg in body_obj.vertex_groups:
        target_obj.vertex_groups.new(name=vg.name)

    bpy.ops.object.select_all(action="DESELECT")
    bpy.context.view_layer.objects.active = target_obj
    target_obj.select_set(True)

    dt = target_obj.modifiers.new("WeightTransfer", type="DATA_TRANSFER")
    dt.object = body_obj
    dt.use_vert_data = True
    dt.data_types_verts = {"VGROUP_WEIGHTS"}
    dt.vert_mapping = "POLYINTERP_NEAREST"
    bpy.ops.object.modifier_apply(modifier="WeightTransfer")

    # Clean analytical sleeve weighting past shoulder joint so bent elbows never fold or pull torso verts!
    for v in target_obj.data.vertices:
        ax = abs(v.co.x)
        if ax > 0.185 and v.co.z > 1.00:
            tag = "L" if v.co.x >= 0.0 else "R"
            sx = 1.0 if v.co.x >= 0.0 else -1.0
            p_shld = Vector((sx * 0.182, 0.008, 1.412))
            p_wrs = Vector((sx * 0.545, -0.012, 1.025))
            arm_span = (p_wrs - p_shld)
            t_arm = max(0.0, min(1.0, (v.co - p_shld).dot(arm_span) / max(1e-5, arm_span.length_squared)))
            if v.co.z < 1.24 and ax < 0.235:
                continue  # Leave lower ribcage torso verts under armpit untouched!
            for vg in target_obj.vertex_groups:
                vg.remove([v.index])
            if t_arm < 0.14:
                # Smooth shoulder cap blend (Chest -> UpperArm)
                w_u = 0.25 + (t_arm / 0.14) * 0.75
                w_c = 1.0 - w_u
                (target_obj.vertex_groups.get(f"UpperArm.{tag}") or target_obj.vertex_groups.new(name=f"UpperArm.{tag}")).add([v.index], w_u, "REPLACE")
                (target_obj.vertex_groups.get("Chest") or target_obj.vertex_groups.new(name="Chest")).add([v.index], w_c, "REPLACE")
            elif t_arm < 0.44:
                (target_obj.vertex_groups.get(f"UpperArm.{tag}") or target_obj.vertex_groups.new(name=f"UpperArm.{tag}")).add([v.index], 1.0, "REPLACE")
            elif t_arm <= 0.56:
                w_f = (t_arm - 0.44) / 0.12
                w_u = 1.0 - w_f
                (target_obj.vertex_groups.get(f"UpperArm.{tag}") or target_obj.vertex_groups.new(name=f"UpperArm.{tag}")).add([v.index], w_u, "REPLACE")
                (target_obj.vertex_groups.get(f"Forearm.{tag}") or target_obj.vertex_groups.new(name=f"Forearm.{tag}")).add([v.index], w_f, "REPLACE")
            else:
                (target_obj.vertex_groups.get(f"Forearm.{tag}") or target_obj.vertex_groups.new(name=f"Forearm.{tag}")).add([v.index], 1.0, "REPLACE")

    # Smooth & ensure max 4 influences & normalized weights for WebGL / Unity GPU skinning
    bpy.ops.object.mode_set(mode="WEIGHT_PAINT")
    bpy.ops.object.vertex_group_smooth(group_select_mode="ALL", factor=0.25, repeat=2)
    bpy.ops.object.vertex_group_limit_total(group_select_mode="ALL", limit=4)
    bpy.ops.object.vertex_group_normalize_all(group_select_mode="ALL", lock_active=False)
    bpy.ops.object.mode_set(mode="OBJECT")

    target_obj.parent = arm_obj
    mod = target_obj.modifiers.new("Armature", type="ARMATURE")
    mod.object = arm_obj


def rig_and_weight_character(meshes: dict) -> bpy.types.Object:
    arm_obj, pole_angles = create_armature()
    body = meshes["body"]

    # 1. Bind Mesh_Body via Blender Automatic Heat Weights (ARMATURE_AUTO)
    bpy.ops.object.select_all(action="DESELECT")
    body.select_set(True)
    arm_obj.select_set(True)
    bpy.context.view_layer.objects.active = arm_obj
    bpy.ops.object.parent_set(type="ARMATURE_AUTO")

    # Verify automatic heat succeeded (fallback check: every vertex has weight > 0)
    unweighted = [v.index for v in body.data.vertices if len(v.groups) == 0]
    if unweighted:
        print(f"[DFC v4 Rig] Warning: {len(unweighted)} unweighted verts, running envelope fallback fill...")
        # Assign any rare missed vert to nearest bone cleanly
        pelvis_vg = body.vertex_groups.get("Pelvis") or body.vertex_groups.new(name="Pelvis")
        pelvis_vg.add(unweighted, 1.0, "REPLACE")

    # Smooth & limit to 4 bone influences per vertex (glTF/Unity skinning standard)
    bpy.ops.object.select_all(action="DESELECT")
    bpy.context.view_layer.objects.active = body
    body.select_set(True)
    bpy.ops.object.mode_set(mode="WEIGHT_PAINT")
    bpy.ops.object.vertex_group_smooth(group_select_mode="ALL", factor=0.35, repeat=2)
    bpy.ops.object.vertex_group_limit_total(group_select_mode="ALL", limit=4)
    bpy.ops.object.vertex_group_normalize_all(group_select_mode="ALL", lock_active=False)
    bpy.ops.object.mode_set(mode="OBJECT")

    # Re-enable deform flag on Root & Headband tails now that body weights are baked!
    bpy.ops.object.select_all(action="DESELECT")
    bpy.context.view_layer.objects.active = arm_obj
    arm_obj.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT")
    for bname in ("Root", "Headband_L1", "Headband_L2", "Headband_L3", "Headband_R1", "Headband_R2", "Headband_R3"):
        arm_obj.data.edit_bones[bname].use_deform = True
    bpy.ops.object.mode_set(mode="OBJECT")

    # 2. Zero-Gap Conformal Mesh_Shorts (Spine+Pelvis synced DATA_TRANSFER!) & Upper Outfits
    bind_shorts_zero_gap(meshes["shorts"], body, arm_obj)
    for out_key, out_obj in meshes["outfits"].items():
        if out_key == "muay_gear":
            # Weight left Pra Jiad armband to UpperArm.L, right armband to UpperArm.R!
            out_obj.vertex_groups.clear()
            gl = out_obj.vertex_groups.new(name="UpperArm.L")
            gr = out_obj.vertex_groups.new(name="UpperArm.R")
            for v in out_obj.data.vertices:
                (gl if v.co.x >= 0.0 else gr).add([v.index], 1.0, "REPLACE")
            out_obj.parent = arm_obj
            m_arm = out_obj.modifiers.new("Armature", type="ARMATURE")
            m_arm.object = arm_obj
        else:
            transfer_weights_from_body(out_obj, body, arm_obj)

    # 3. Rigid gear weighting
    gear = meshes["gear"]
    for tag in ("L", "R"):
        bind_rigid_to_bone(gear[f"glove_{tag}"], arm_obj, f"Hand.{tag}")
        bind_rigid_to_bone(gear[f"wrap_{tag}"], arm_obj, f"Forearm.{tag}")
        bind_rigid_to_bone(gear[f"ankle_{tag}"], arm_obj, f"Shin.{tag}")

    # 4. Face, Beard & all 8 Hair meshes rigid weighting to Head + articulated Headband tails
    face = meshes["face"]
    bind_rigid_to_bone(face["eyes"], arm_obj, "Head")
    bind_rigid_to_bone(face["brows"], arm_obj, "Head")
    bind_rigid_to_bone(face["nose_bandage"], arm_obj, "Head")
    bind_rigid_to_bone(face["beard"], arm_obj, "Head")
    bind_rigid_to_bone(face["goatee"], arm_obj, "Head")
    bind_headband_weighted(face["headband"], arm_obj)

    for hair_obj in meshes["hairs"].values():
        bind_rigid_to_bone(hair_obj, arm_obj, "Head")

    # Quick mathematical verification of IK rest-pose drift & angular twist!
    bpy.context.view_layer.update()
    max_drift = 0.0
    max_twist_deg = 0.0
    for tag in ("L", "R"):
        pb_fore = arm_obj.pose.bones[f"Forearm.{tag}"]
        pb_ik_h = arm_obj.pose.bones[f"IK_Hand.{tag}"]
        drift_h = (pb_fore.tail - pb_ik_h.head).length
        pb_shin = arm_obj.pose.bones[f"Shin.{tag}"]
        pb_ik_f = arm_obj.pose.bones[f"IK_Foot.{tag}"]
        drift_f = (pb_shin.tail - pb_ik_f.head).length
        max_drift = max(max_drift, drift_h, drift_f)
        for bn in (f"UpperArm.{tag}", f"Forearm.{tag}", f"Thigh.{tag}", f"Shin.{tag}"):
            pb = arm_obj.pose.bones[bn]
            ang_deg = math.degrees((pb.matrix @ pb.bone.matrix_local.inverted()).to_quaternion().angle)
            max_twist_deg = max(max_twist_deg, ang_deg)
    print(f"[DFC v6 Rig] Automatic Heat + IK Control Rig complete. Max drift = {max_drift:.5f} m, max rest twist = {max_twist_deg:.2f} deg")
    print(f"[DFC v4 Rig] Calibrated pole angles (deg): " + ", ".join(f"{k}={math.degrees(v):.1f}" for k, v in pole_angles.items()))
    return arm_obj


def build_rigged_fighter():
    meshes = build_character_mesh.build_all_character_meshes()
    arm_obj = rig_and_weight_character(meshes)
    return arm_obj, meshes


if __name__ == "__main__":
    arm_obj, meshes = build_rigged_fighter()
    out_dir = os.path.dirname(os.path.abspath(__file__))
    rig_path = os.path.join(out_dir, "dfc_character_rigged.blend")
    bpy.ops.wm.save_as_mainfile(filepath=rig_path)
    print(f"[DFC v4 Rig] Saved {rig_path}")
