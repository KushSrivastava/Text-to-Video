# Looks for sudden jumps: how hard every joint and every thing speeds up, in every picture of a shot.
import sys
import bpy
import numpy as np
s = bpy.context.scene
J = ["C_Hips", "C_Head", "L_Hand", "R_Hand", "L_LowerArm", "R_LowerArm", "L_LowerLeg", "R_LowerLeg", "L_Foot", "R_Foot"]
for o in s.objects:
    if o.type == "MESH":
        for m in o.modifiers: m.show_viewport = False
arms = [o for o in s.objects if o.type == "ARMATURE"]
things = [bpy.data.objects[n] for n in ("bag", "diary", "diary hinge") if n in bpy.data.objects]
rows = []
for f in range(s.frame_start, s.frame_end + 1):
    s.frame_set(f)
    row = [a.matrix_world @ a.pose.bones["J_Bip_" + j].head for a in arms for j in J]
    row += [a.matrix_world @ a.pose.bones[f"J_Bip_{h}_Hand"].matrix.to_3x3().col[0] * 0.1 for a in arms for h in "LR"]
    rows.append(row + [o.matrix_world.translation.copy() for o in things])
names = [a.name.split()[0] + " " + j for a in arms for j in J] + [a.name.split()[0] + " turn of " + h for a in arms for h in "LR"] + [o.name for o in things]
X = np.array(rows)
step = np.linalg.norm(np.diff(X, axis=0), axis=2) * 1000                       # millimetres per picture
jolt = np.linalg.norm(np.diff(X, n=2, axis=0), axis=2) * 1000
bad = sorted(((jolt[:, i].max(), names[i], int(jolt[:, i].argmax()) / 24, step[:, i].max()) for i in range(len(names))), reverse=True)[:4]
print("RESULT", sys.argv[-1], " | ".join(f"{n} {j:.0f} mm at {t:.1f}s (fastest {v:.0f})" for j, n, t, v in bad), flush=True)