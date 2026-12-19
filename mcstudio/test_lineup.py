import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
import mc_lib as mc
mc.fresh_scene()
blocks = {}
for x in range(-12, 13):
    for y in range(-6, 20):
        blocks[(x, y, -1)] = "grass"; blocks[(x, y, -2)] = "dirt"
mc.tree(blocks, -6, 8, 0); mc.tree(blocks, 7, 12, 0, 6)
mc.voxels(blocks)
s = mc.steve(); s.root.location = (-2.4, 0, 0)
v = mc.villager(); v.root.location = (-0.8, 0, 0)
b = mc.villager("Baby", baby=True); b.root.location = (0.2, -0.5, 0)
g = mc.iron_golem(); g.root.location = (1.6, 0.3, 0)
w = mc.warden(); w.root.location = (3.8, 1.2, 0)
s.key(1, arm_r=(-30, 0, 0), leg_l=(20, 0, 0), leg_r=(-20, 0, 0), head=(0, 0, 15))
mc.sky(); mc.sun()
cam = mc.camera(lens=28); mc.cam_key(cam, 1, (0.6, -9, 2.2), (0.6, 0, 1.4))
mc.setup_render(preview=os.environ.get("PREVIEW") == "1", samples=32)
sc = bpy.context.scene; sc.frame_start = sc.frame_end = 1
bpy.ops.render.render(animation=True)
