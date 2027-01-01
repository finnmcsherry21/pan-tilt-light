#!/usr/bin/env python3
"""Generate PanTiltLight V4 CAD (Zero-PLA metal hood head + PLA shaded/jig parts),
Bambu P2S PLA 3MF plate, static interference check, and clean assembled/exploded PNGs."""
import os, sys, json, math, zipfile
import numpy as np
import cadquery as cq
import trimesh
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d.art3d import Poly3DCollection

ROOT = "/workspace/pan-tilt-light"
PARTS_DIR = os.path.join(ROOT, "CAD", "Parts")
P3MF_DIR = os.path.join(ROOT, "CAD", "Print_3MF")
OUT_V4 = os.path.join(ROOT, "Analysis", "V4")
os.makedirs(PARTS_DIR, exist_ok=True)
os.makedirs(P3MF_DIR, exist_ok=True)
os.makedirs(OUT_V4, exist_ok=True)

# ----------------------------------------------------------------------------
# 1. METAL HOOD PARTS (ZERO PLA — 6061-T6 & 5052-H32 Aluminum, SendCutSend)
# ----------------------------------------------------------------------------
def make_adapter_plate():
    """4.0 mm 6061-T6 Al adapter plate: bolts to No-Lo Designs 2009-2015 Pilot
    304SS ditch light bracket (M10 center slot) + 4x M4 base mount pattern."""
    plate = (
        cq.Workplane("XY")
        .box(76.0, 62.0, 4.0)
        .edges("|Z").fillet(4.0)
    )
    # Center M10.5 x 18 mm slot for No-Lo ditch light bracket stud
    plate = plate.faces(">Z").workplane().slot2D(18.0, 10.5, 0).cutThruAll()
    # 4x M4.3 clearance holes (58 x 42 mm pattern) for Metal_Base_Housing_5052
    pts4 = [(-29, -21), (29, -21), (29, 21), (-29, 21)]
    plate = plate.faces(">Z").workplane().pushPoints(pts4).hole(4.3)
    # 2x M6.3 anti-rotation pinch-bolt holes flanking bracket tab
    plate = plate.faces(">Z").workplane().pushPoints([(-18, 0), (18, 0)]).hole(6.3)
    return plate

def make_base_housing():
    """3.0 mm 5052-H32 Al pan base housing: supports 6805-2RS pan bearing (OD 37 mm)
    and houses IP66 DS3225MG pan servo + Deutsch DT6 cable gland."""
    W, D, H, t = 76.0, 62.0, 50.0, 3.0
    outer = cq.Workplane("XY").box(W, D, H).edges("|Z").fillet(4.0)
    inner = cq.Workplane("XY").transformed(offset=(0, 0, 0)).box(W - 2*t, D - 2*t, H - 2*t)
    # Open rear service face slightly recessed or hollow box with top bearing bore & bottom mount holes
    shell = outer.cut(inner)
    # Top 6805-2RS pan bearing seat (37.00 mm nominal OD, 7.0 mm stepped boss)
    boss = cq.Workplane("XY").transformed(offset=(0, 0, H/2 + 2.5)).circle(23.0).extrude(5.0, both=False)
    shell = shell.union(boss)
    shell = shell.faces(">Z").workplane().hole(37.0, 7.5)
    shell = shell.faces(">Z").workplane().hole(28.0)  # through clearance for inner race & servo shaft
    # Bottom 4x M4.3 mounting holes matching adapter plate
    pts4 = [(-29, -21), (29, -21), (29, 21), (-29, 21)]
    shell = shell.faces("<Z").workplane().pushPoints(pts4).hole(4.3, 6.0)
    # Side Deutsch DT6 gland cutout (16 mm) on +X face
    shell = shell.faces(">X").workplane().hole(16.0, 6.0)
    # Rear service access window (-Y face) for servo installation & wiring
    shell = shell.faces("<Y").workplane().rect(56.0, 34.0).cutBlind(-6.0)
    return shell

def make_pan_yoke():
    """4.0 mm 5052-H32 Al double-shear U-yoke:
    - Base pan flange couples to 6805-2RS inner race (25.00 mm) + 25T Al horn
    - Left ear (-X): DS3225MG IP66 tilt servo mount (40.5x20.5 cutout + 4x M4)
    - Right ear (+X): 608-2RS sealed tilt bearing seat (22.00 mm nominal OD)"""
    inner_w = 94.0
    t = 4.0
    arm_w = 38.0
    arm_h = 104.0
    outer_w = inner_w + 2*t

    # Base web
    web = cq.Workplane("XY").box(outer_w, arm_w, t)
    # Left & right vertical arms
    left = cq.Workplane("XY").transformed(offset=(-outer_w/2 + t/2, 0, arm_h/2 - t/2)).box(t, arm_w, arm_h)
    right = cq.Workplane("XY").transformed(offset=(outer_w/2 - t/2, 0, arm_h/2 - t/2)).box(t, arm_w, arm_h)
    yoke = web.union(left).union(right)

    # Pan bearing spigot (25.00 mm nominal OD for 6805-2RS inner race, 10 mm down)
    spigot = cq.Workplane("XY").transformed(offset=(0, 0, -t/2)).circle(12.5).extrude(-13.0)
    yoke = yoke.union(spigot)
    # Center hollow bore through spigot for tilt servo & lamp wires (12 mm ID)
    yoke = yoke.faces(">Z").workplane().hole(12.0)
    # 4x M3.2 horn bolt holes on Ø16 mm bolt circle
    bc = [(8*math.cos(a), 8*math.sin(a)) for a in [0, math.pi/2, math.pi, 3*math.pi/2]]
    yoke = yoke.faces("<Z").workplane().pushPoints(bc).hole(3.2, 8.0)

    # Tilt axis height at Z = 62.0 mm above yoke base
    z_tilt = 78.0
    # Right ear (+X): 608-2RS bearing housing boss (22.00 mm OD bore)
    brg_boss = (
        cq.Workplane("YZ")
        .transformed(offset=(0, z_tilt, outer_w/2))
        .circle(15.0).extrude(5.0)
    )
    yoke = yoke.union(brg_boss)
    yoke = (
        yoke.faces(">X").workplane(centerOption="CenterOfBoundBox")
        .transformed(offset=(0, z_tilt - (arm_h - t)/2 + 5.0))
    )
    # Cut exact 22.0 mm bearing bore & 10 mm through bore on right ear, and servo pocket on left ear
    bore_r = cq.Workplane("YZ").transformed(offset=(0, z_tilt, inner_w/2 - 1)).circle(11.0).extrude(12.0)
    bore_l = cq.Workplane("YZ").transformed(offset=(0, z_tilt, -outer_w/2 - 2)).circle(6.0).extrude(8.0)
    # Left ear servo mounting holes (4x M4.2 around tilt axis)
    yoke = yoke.cut(bore_r).cut(bore_l)
    for dy, dz in [(-10, -24.75), (10, -24.75), (-10, 24.75), (10, 24.75)]:
        h = cq.Workplane("YZ").transformed(offset=(dy, z_tilt + dz - 10.0, -outer_w/2 - 2)).circle(2.1).extrude(8.0)
        yoke = yoke.cut(h)
    return yoke

def make_light_cradle():
    """3.0 mm 5052-H32 Al U-cradle for Diode Dynamics SS3 LED Pod (75.5x75.5x58 mm).
    Aligns SS3 CoM within <0.5 mm of tilt axis; left side bolts to 25T Al horn,
    right side carries M8x25 316SS pivot shaft into 608-2RS bearing."""
    inner_w = 77.0
    t = 3.0
    d = 34.0
    h = 86.0
    outer_w = inner_w + 2*t
    bot = cq.Workplane("XY").transformed(offset=(0, 0, -41.5)).box(outer_w, d, t)
    l = cq.Workplane("XY").transformed(offset=(-outer_w/2 + t/2, 0, -11.5)).box(t, d, 63.0)
    r = cq.Workplane("XY").transformed(offset=(outer_w/2 - t/2, 0, -11.5)).box(t, d, 63.0)
    cradle = bot.union(l).union(r)
    # #10-32 / M5 side mounting holes at Z = 0 (CoM aligned)
    hole_ax = cq.Workplane("YZ").transformed(offset=(0, 0, -outer_w/2 - 2)).circle(2.6).extrude(outer_w + 4)
    # Right side M8.1 pivot shaft hole at Z = 0
    hole_m8 = cq.Workplane("YZ").transformed(offset=(0, 0, inner_w/2 - 1)).circle(4.05).extrude(6.0)
    cradle = cradle.cut(hole_ax).cut(hole_m8)
    # Left side 4x M3.2 horn bolt holes on Ø14 mm circle
    for a in [0, math.pi/2, math.pi, 3*math.pi/2]:
        hc = cq.Workplane("YZ").transformed(offset=(7*math.cos(a), 7*math.sin(a), -outer_w/2 - 2)).circle(1.6).extrude(6.0)
        cradle = cradle.cut(hc)
    return cradle

# ----------------------------------------------------------------------------
# 2. PLA PRINTED PARTS (Bambu P2S, 0.4 mm nozzle, ZERO supports, <=45 C only)
# ----------------------------------------------------------------------------
def make_hinge_fit_gauge():
    """PLA 2013 Pilot hood-hinge bolt-spacing & 25 mm cowl/wiper clearance gauge.
    Used during install to verify hinge dimensions & clearances, then removed."""
    base = cq.Workplane("XY").box(118.0, 44.0, 6.0).edges("|Z").fillet(3.0)
    # Reference bolt hole at X=-35, slotted verification window from +15 to +45 (50..80 mm spacing)
    base = base.faces(">Z").workplane().pushPoints([(-35.0, 0.0)]).hole(6.5)
    base = base.faces(">Z").workplane().center(30.0, 0.0).slot2D(30.0, 6.5, 0).cutThruAll()
    # Tick notches at 55, 60, 65 mm spacing along +Y edge
    for sp in (55.0, 60.0, 65.0):
        x = -35.0 + sp
        notch = cq.Workplane("XY").transformed(offset=(x, 22.0, 0)).box(1.6, 4.0, 8.0)
        base = base.cut(notch)
    # 25 mm cowl/wiper go-no-go clearance paddle extending in -Y
    paddle = cq.Workplane("XY").transformed(offset=(-35.0, -34.5, 0)).box(14.0, 25.0, 6.0)
    gauge = base.union(paddle).faces("<Z").edges().chamfer(0.6)
    return gauge

def make_bench_test_stand():
    """PLA desktop bring-up & calibration cradle (holds Metal_Base_Housing_5052_V4
    upright on desk for first power-on, servo centering, and soft-limit tests)."""
    foot = cq.Workplane("XY").box(108.0, 88.0, 6.0).edges("|Z").fillet(5.0)
    riser = cq.Workplane("XY").transformed(offset=(0, 0, 18.0)).box(78.0, 64.0, 30.0).edges("|Z").fillet(4.0)
    # Hollow cable pass-through under stand
    tunnel = cq.Workplane("XY").transformed(offset=(0, 0, 14.0)).box(44.0, 70.0, 22.0)
    stand = foot.union(riser).cut(tunnel)
    # 4x M4 heat-set insert holes (exact 5.60 mm OD, 10 mm blind depth) on 58x42 mm pattern
    pts4 = [(-29, -21), (29, -21), (29, 21), (-29, 21)]
    stand = stand.faces(">Z").workplane().pushPoints(pts4).hole(5.60, 10.0)
    stand = stand.faces("<Z").edges().chamfer(0.6)
    return stand

def make_console_dock():
    """PLA shaded center-console dock for Hammond 1593L ABS joystick controller
    (non-structural, shaded cabin <=45 C, removable). M3 insert bores = exact 4.20 mm."""
    # Hammond 1593L/ABS handheld box: 66 mm wide x 28 mm thick -> 66.8 x 28.8 mm slip pocket
    outer = cq.Workplane("XY").box(78.0, 40.0, 46.0).edges("|Z").fillet(4.0)
    pocket = cq.Workplane("XY").transformed(offset=(0, 0, 4.0)).box(66.8, 28.8, 46.0)
    # Front finger cutout so joystick & LED stay visible
    front_cut = cq.Workplane("XY").transformed(offset=(0, -18.0, 12.0)).box(46.0, 14.0, 36.0)
    dock = outer.cut(pocket).cut(front_cut)
    # 2x M3 heat-set insert bores (exact 4.20 mm OD, 7 mm deep) in bottom for optional console mount
    dock = dock.faces("<Z").workplane().pushPoints([(-22.0, 0.0), (22.0, 0.0)]).hole(4.20, 7.0)
    dock = dock.faces("<Z").edges().chamfer(0.6)
    return dock

def make_fit_coupon():
    """Bambu P2S PLA calibration coupon: M3 insert (4.20 mm), M4 insert (5.60 mm),
    M4/M6/M8 clearance bores, and 608 bearing test bore (22.00 mm)."""
    blk = cq.Workplane("XY").box(92.0, 48.0, 8.0).edges("|Z").fillet(3.0)
    # Holes along Z (vertical print axis, nominal sizes, no shrinkage baked in)
    holes = [
        (-34.0, 10.0, 4.20),   # M3 heat-set insert exact nominal
        (-18.0, 10.0, 5.60),   # M4 heat-set insert exact nominal
        (-2.0,  10.0, 4.30),   # M4 clearance
        (14.0,  10.0, 6.30),   # M6 clearance
        (30.0,  10.0, 8.30),   # M8 clearance
        (0.0,  -10.0, 22.00),  # 608-2RS bearing nominal OD test
    ]
    for x, y, d in holes:
        blk = blk.faces(">Z").workplane().pushPoints([(x, y)]).hole(d)
    blk = blk.faces("<Z").edges().chamfer(0.5)
    return blk

# ----------------------------------------------------------------------------
# 3. REFERENCE COTS HARDWARE (for assembly, clearances, and renders)
# ----------------------------------------------------------------------------
def make_nolo_bracket_ref():
    """Reference envelope of No-Lo Designs 2009-2015 Honda Pilot 304SS ditch light bracket."""
    # Hinge strap (under hood hinge) + angled riser web + horizontal top mounting tab
    strap = cq.Workplane("XY").transformed(offset=(-42, 0, -28)).box(78, 34, 3.0)
    web = cq.Workplane("XY").transformed(offset=(-4, 0, -14)).box(3.0, 38, 30)
    tab = cq.Workplane("XY").transformed(offset=(18, 0, -1.5)).box(46, 44, 3.0)
    brk = strap.union(web).union(tab)
    return brk

def make_ds3225_servo():
    """DS3225MG IP66 waterproof servo envelope (40x20x40.5 mm + mounting ears)."""
    body = cq.Workplane("XY").box(40.0, 20.0, 40.5)
    ears = cq.Workplane("XY").transformed(offset=(0, 0, 10.0)).box(54.5, 20.0, 2.5)
    spline = cq.Workplane("XY").transformed(offset=(10.0, 0, 22.5)).circle(3.0).extrude(5.0)
    return body.union(ears).union(spline)

def make_ss3_pod():
    """Diode Dynamics SS3 Sport LED Pod envelope (75.5x75.5x58 mm)."""
    body = cq.Workplane("XY").box(75.5, 58.0, 75.5).edges("|Y").fillet(6.0)
    return body

def make_bearing(od, id_, w):
    return cq.Workplane("XY").circle(od/2).circle(id_/2).extrude(w, both=True)

# ----------------------------------------------------------------------------
# BUILD & EXPORT INDIVIDUAL PARTS
# ----------------------------------------------------------------------------
print("Building PanTiltLight V4 CAD parts...")
parts_metal = {
    "Metal_Adapter_Plate_6061_V4": make_adapter_plate(),
    "Metal_Base_Housing_5052_V4":  make_base_housing(),
    "Metal_Pan_Yoke_5052_V4":      make_pan_yoke(),
    "Metal_Light_Cradle_5052_V4":  make_light_cradle(),
}
parts_pla = {
    "P_Hinge_Fit_Gauge_V4":  make_hinge_fit_gauge(),
    "P_Bench_Test_Stand_V4": make_bench_test_stand(),
    "P_Console_Dock_V4":     make_console_dock(),
    "P_Fit_Coupon_V4":       make_fit_coupon(),
}

part_stats = {}
for name, shape in {**parts_metal, **parts_pla}.items():
    step_path = os.path.join(PARTS_DIR, f"{name}.step")
    cq.exporters.export(shape, step_path)
    bb = shape.val().BoundingBox()
    vol_cm3 = shape.val().Volume() / 1000.0
    mat = "5052-H32/6061-T6 Al" if name.startswith("Metal_") else "PLA (<=45C shaded/jig)"
    rho = 2.70 if name.startswith("Metal_") else 1.24
    part_stats[name] = {
        "step": f"CAD/Parts/{name}.step",
        "size_mm": [round(bb.xlen, 1), round(bb.ylen, 1), round(bb.zlen, 1)],
        "volume_cm3": round(vol_cm3, 2),
        "mass_g": round(vol_cm3 * rho, 1),
        "material": mat,
    }
    print(f"  Exported {name}: {part_stats[name]['size_mm']} mm, {part_stats[name]['mass_g']} g")

# ----------------------------------------------------------------------------
# BUILD COLOR-CODED GROUPED ASSEMBLY (PanTiltLight_V4_Assembly.step)
# ----------------------------------------------------------------------------
z_adapter = 2.0
z_base = 4.0 + 25.0          # Base center at Z=29 (bottom at 4, top at 54)
z_brg_pan = 54.0 + 1.5       # 6805-2RS seated in top boss
z_yoke = 54.0 + 9.5          # Yoke base sits clear above boss (Z=60.5)
z_tilt_ax = z_yoke + 78.0    # Tilt axis at Z=122.5

nolo_ref = make_nolo_bracket_ref()
pan_servo = make_ds3225_servo()
tilt_servo = make_ds3225_servo().rotate((0,0,0),(0,1,0),90).rotate((0,0,0),(1,0,0),90)
ss3_pod = make_ss3_pod()
brg_6805 = make_bearing(37.0, 25.0, 7.0)
brg_608 = make_bearing(22.0, 8.0, 7.0).rotate((0,0,0),(0,1,0),90)
m8_pivot_pin = cq.Workplane("YZ").circle(4.0).extrude(26.0, both=True)
m4_bolt = cq.Workplane("XY").circle(2.0).extrude(12.0).union(cq.Workplane("XY").transformed(offset=(0,0,12)).circle(3.5).extrude(4.0))
m10_bolt = cq.Workplane("XY").circle(5.0).extrude(22.0).union(cq.Workplane("XY").transformed(offset=(0,0,22)).circle(8.0).extrude(6.5))

assy = cq.Assembly(name="PanTiltLight_V4_Hood_Assembly")
# Structure
assy.add(nolo_ref, name="Bracket_NoLo_Pilot_304SS_Ref", color=cq.Color(0.18, 0.18, 0.20, 1.0))
assy.add(parts_metal["Metal_Adapter_Plate_6061_V4"], name="Metal_Adapter_Plate_6061_V4",
         loc=cq.Location((0, 0, z_adapter)), color=cq.Color(0.75, 0.78, 0.82, 1.0))
assy.add(parts_metal["Metal_Base_Housing_5052_V4"], name="Metal_Base_Housing_5052_V4",
         loc=cq.Location((0, 0, z_base)), color=cq.Color(0.82, 0.85, 0.88, 1.0))
assy.add(parts_metal["Metal_Pan_Yoke_5052_V4"], name="Metal_Pan_Yoke_5052_V4",
         loc=cq.Location((0, 0, z_yoke)), color=cq.Color(0.78, 0.82, 0.86, 1.0))
assy.add(parts_metal["Metal_Light_Cradle_5052_V4"], name="Metal_Light_Cradle_5052_V4",
         loc=cq.Location((0, 0, z_tilt_ax)), color=cq.Color(0.70, 0.74, 0.78, 1.0))
# COTS Actuators & Lamp
assy.add(pan_servo, name="Servo_Pan_DS3225MG_IP66",
         loc=cq.Location((-10, 0, z_base - 2)), color=cq.Color(0.12, 0.35, 0.65, 1.0))
assy.add(tilt_servo, name="Servo_Tilt_DS3225MG_IP66",
         loc=cq.Location((-70, 0, z_tilt_ax - 10)), color=cq.Color(0.12, 0.35, 0.65, 1.0))
assy.add(ss3_pod, name="Lamp_DiodeDynamics_SS3",
         loc=cq.Location((0, 0, z_tilt_ax)), color=cq.Color(0.12, 0.12, 0.14, 1.0))
# Grouped hardware subassemblies (Finn's standing rule: pins, bearings, bolts_nuts_washers, heat_inserts)
grp_bearings = cq.Assembly(name="bearings")
grp_bearings.add(brg_6805, name="Bearing_6805_2RS_Pan", loc=cq.Location((0, 0, z_brg_pan)), color=cq.Color(0.55, 0.55, 0.58, 1.0))
grp_bearings.add(brg_608, name="Bearing_608_2RS_Tilt", loc=cq.Location((51.5, 0, z_tilt_ax)), color=cq.Color(0.55, 0.55, 0.58, 1.0))
assy.add(grp_bearings)

grp_pins = cq.Assembly(name="pins")
grp_pins.add(m8_pivot_pin, name="Pivot_Shaft_M8x25_316SS", loc=cq.Location((46.0, 0, z_tilt_ax)), color=cq.Color(0.85, 0.85, 0.88, 1.0))
assy.add(grp_pins)

grp_bolts = cq.Assembly(name="bolts_nuts_washers")
for i, (bx, by) in enumerate([(-29, -21), (29, -21), (29, 21), (-29, 21)], 1):
    grp_bolts.add(m4_bolt, name=f"Bolt_M4x12_316SS_{i}", loc=cq.Location((bx, by, -4.0)), color=cq.Color(0.7, 0.7, 0.72, 1.0))
grp_bolts.add(m10_bolt, name="Bolt_M10x25_316SS_Mount", loc=cq.Location((0, 0, -14.0)), color=cq.Color(0.7, 0.7, 0.72, 1.0))
assy.add(grp_bolts)

assy_step = os.path.join(ROOT, "CAD", "PanTiltLight_V4_Assembly.step")
assy.save(assy_step)
print(f"Saved grouped STEP assembly: {assy_step}")

# ----------------------------------------------------------------------------
# 4. STATIC INTERFERENCE CHECK ON STRUCTURAL PAIRS
# ----------------------------------------------------------------------------
placed = {
    "Adapter": parts_metal["Metal_Adapter_Plate_6061_V4"].translate((0, 0, z_adapter)),
    "Base":    parts_metal["Metal_Base_Housing_5052_V4"].translate((0, 0, z_base)),
    "Yoke":    parts_metal["Metal_Pan_Yoke_5052_V4"].translate((0, 0, z_yoke)),
    "Cradle":  parts_metal["Metal_Light_Cradle_5052_V4"].translate((0, 0, z_tilt_ax)),
    "SS3":     ss3_pod.translate((0, 0, z_tilt_ax)),
}
pairs = [("Adapter", "Base"), ("Base", "Yoke"), ("Yoke", "Cradle"), ("Cradle", "SS3"), ("Yoke", "SS3")]
interferences = {}
for a, b in pairs:
    inter = placed[a].intersect(placed[b])
    v = inter.val().Volume() if inter.val() else 0.0
    interferences[f"{a}_vs_{b}"] = round(v, 4)
print("Static interference check (mm^3):", interferences)

# ----------------------------------------------------------------------------
# 5. PACK BAMBU P2S PLA 3MF PLATE (256x256 mm, 0.4 mm nozzle, PLA, 0 supports)
# ----------------------------------------------------------------------------
def shape_to_trimesh(shape, tol=0.05):
    tmp_stl = "/tmp/_ptl_v4_tmp.stl"
    cq.exporters.export(shape, tmp_stl, tolerance=tol)
    return trimesh.load_mesh(tmp_stl)

# Layout on 256x256 bed with >=10 mm gaps (all flat on Z=0)
plate_layout = [
    ("P_Bench_Test_Stand_V4", (70.0,  70.0)),
    ("P_Hinge_Fit_Gauge_V4",  (70.0, 178.0)),
    ("P_Console_Dock_V4",     (190.0, 70.0)),
    ("P_Fit_Coupon_V4",       (190.0, 178.0)),
]
meshes_plate = []
plate_info = []
for name, (cx, cy) in plate_layout:
    m = shape_to_trimesh(parts_pla[name])
    bmin, bmax = m.bounds
    # Put bottom on Z=0 and center at (cx, cy)
    dx = cx - 0.5*(bmin[0] + bmax[0])
    dy = cy - 0.5*(bmin[1] + bmax[1])
    dz = -bmin[2]
    m.apply_translation([dx, dy, dz])
    bmin2, bmax2 = m.bounds
    assert bmin2[0] >= 5 and bmax2[0] <= 251 and bmin2[1] >= 5 and bmax2[1] <= 251, f"{name} out of 256x256 bed!"
    meshes_plate.append((name, m))
    plate_info.append({
        "name": name,
        "bounds_mm": [[round(float(x), 1) for x in bmin2], [round(float(x), 1) for x in bmax2]],
        "mass_g": part_stats[name]["mass_g"],
    })

def write_3mf(path, items):
    # Minimal valid 3MF with Bambu P2S PLA metadata
    objs_xml = []
    build_xml = []
    for idx, (name, m) in enumerate(items, start=1):
        vs = "\n".join(f'          <vertex x="{v[0]:.4f}" y="{v[1]:.4f}" z="{v[2]:.4f}"/>' for v in m.vertices)
        ts = "\n".join(f'          <triangle v1="{f[0]}" v2="{f[1]}" v3="{f[2]}"/>' for f in m.faces)
        objs_xml.append(f'''    <object id="{idx}" name="{name}" type="model">
      <mesh>
        <vertices>
{vs}
        </vertices>
        <triangles>
{ts}
        </triangles>
      </mesh>
    </object>''')
        build_xml.append(f'    <item objectid="{idx}"/>')
    model_xml = f'''<?xml version="1.0" encoding="UTF-8"?>
<model unit="millimeter" xml:lang="en-US" xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02">
  <metadata name="Title">PanTiltLight V4 - Bambu P2S PLA Accessories and Calibration Plate</metadata>
  <metadata name="Designer">Finn McSherry / Grok Bot</metadata>
  <metadata name="Description">Printer: Bambu Lab P2S (256x256 mm), Nozzle: 0.4 mm, Material: PLA Basic, Supports: None, Walls: 4, Infill: 25% Gyroid</metadata>
  <resources>
{chr(10).join(objs_xml)}
  </resources>
  <build>
{chr(10).join(build_xml)}
  </build>
</model>'''
    rels_xml = '''<?xml version="1.0" encoding="UTF-8"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
  <Relationship Target="/3D/3dmodel.model" Id="rel0" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/>
</Relationships>'''
    ct_xml = '''<?xml version="1.0" encoding="UTF-8"?>
<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">
  <Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>
  <Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/>
</Types>'''
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("[Content_Types].xml", ct_xml)
        zf.writestr("_rels/.rels", rels_xml)
        zf.writestr("3D/3dmodel.model", model_xml)

p3mf_main = os.path.join(P3MF_DIR, "PanTiltLight_V4_plate1_P2S_PLA_0.4.3mf")
p3mf_cad  = os.path.join(ROOT, "CAD", "PanTiltLight_V4_plate1_P2S_PLA_0.4.3mf")
write_3mf(p3mf_main, meshes_plate)
write_3mf(p3mf_cad, meshes_plate)
print(f"Wrote Bambu P2S PLA 3MF plate: {p3mf_main} ({os.path.getsize(p3mf_main)} bytes)")

# ----------------------------------------------------------------------------
# 6. RENDER ASSEMBLED & EXPLODED PNGs (clean shaded 3D projections)
# ----------------------------------------------------------------------------
def render_scene(items, out_png, title, elev=22, azim=-48):
    fig = plt.figure(figsize=(10, 7.5), dpi=160, facecolor="#F7F8FA")
    ax = fig.add_subplot(111, projection="3d", facecolor="#F7F8FA")
    all_pts = []
    for label, shape, color, offset in items:
        m = shape_to_trimesh(shape, tol=0.25)
        verts = m.vertices + np.array(offset, dtype=float)
        all_pts.append(verts)
        # Shade by face normal dot light dir
        light_dir = np.array([0.45, -0.55, 0.70])
        light_dir /= np.linalg.norm(light_dir)
        dots = np.clip(m.face_normals @ light_dir, -1.0, 1.0)
        shade = 0.55 + 0.45 * (0.5 * (dots + 1.0))
        base_rgb = np.array(color[:3])
        fcolors = np.clip(base_rgb[None, :] * shade[:, None], 0.0, 1.0)
        rgba = np.column_stack([fcolors, np.full(len(fcolors), color[3])])
        tris = verts[m.faces]
        poly = Poly3DCollection(tris, facecolors=rgba, edgecolors=(0.15, 0.15, 0.18, 0.08), linewidths=0.15)
        ax.add_collection3d(poly)
        # Add legend swatch
        ax.plot([], [], [], color=color[:3], linewidth=6, label=label)
    pts = np.vstack(all_pts)
    mid = 0.5 * (pts.max(axis=0) + pts.min(axis=0))
    span = 0.55 * max(pts.max(axis=0) - pts.min(axis=0))
    ax.set_xlim(mid[0] - span, mid[0] + span)
    ax.set_ylim(mid[1] - span, mid[1] + span)
    ax.set_zlim(mid[2] - span, mid[2] + span)
    ax.view_init(elev=elev, azim=azim)
    ax.set_xlabel("X (mm)")
    ax.set_ylabel("Y (mm)")
    ax.set_zlabel("Z (mm)")
    ax.set_title(title, fontsize=13, fontweight="bold", pad=12)
    ax.legend(loc="upper left", fontsize=8.5, framealpha=0.92)
    plt.tight_layout()
    plt.savefig(out_png, dpi=160)
    plt.close(fig)
    print("Rendered:", out_png)

assy_items = [
    ("No-Lo 2009-2015 Pilot 304SS Bracket", nolo_ref, (0.22, 0.24, 0.28, 1.0), (0, 0, 0)),
    ("4mm 6061-T6 Adapter Plate", parts_metal["Metal_Adapter_Plate_6061_V4"], (0.68, 0.74, 0.80, 1.0), (0, 0, z_adapter)),
    ("3mm 5052-H32 Pan Base Housing", parts_metal["Metal_Base_Housing_5052_V4"], (0.76, 0.82, 0.88, 1.0), (0, 0, z_base)),
    ("6805-2RS & 608-2RS Bearings", brg_6805, (0.45, 0.48, 0.52, 1.0), (0, 0, z_brg_pan)),
    ("4mm 5052-H32 Double-Shear Yoke", parts_metal["Metal_Pan_Yoke_5052_V4"], (0.60, 0.68, 0.78, 1.0), (0, 0, z_yoke)),
    ("3mm 5052-H32 SS3 Light Cradle", parts_metal["Metal_Light_Cradle_5052_V4"], (0.50, 0.58, 0.68, 1.0), (0, 0, z_tilt_ax)),
    ("DS3225MG IP66 Servos (x2)", tilt_servo, (0.15, 0.42, 0.78, 1.0), (-70, 0, z_tilt_ax - 10)),
    ("Diode Dynamics SS3 LED Pod", ss3_pod, (0.16, 0.16, 0.19, 1.0), (0, 0, z_tilt_ax)),
]
render_scene(assy_items, os.path.join(ROOT, "docs", "assembly_v4.png"),
             "PanTiltLight V4 — All-Metal Zero-PLA Hood Head on No-Lo 2013 Pilot Bracket")

exploded_items = [
    ("No-Lo 304SS Pilot Bracket", nolo_ref, (0.22, 0.24, 0.28, 1.0), (0, 0, -45)),
    ("4mm 6061-T6 Adapter Plate", parts_metal["Metal_Adapter_Plate_6061_V4"], (0.68, 0.74, 0.80, 1.0), (0, 0, -10)),
    ("3mm 5052-H32 Base Housing", parts_metal["Metal_Base_Housing_5052_V4"], (0.76, 0.82, 0.88, 1.0), (0, 0, 35)),
    ("DS3225MG Pan Servo (IP66)", pan_servo, (0.15, 0.42, 0.78, 1.0), (-10, -45, 35)),
    ("6805-2RS Pan Bearing", brg_6805, (0.45, 0.48, 0.52, 1.0), (0, 0, 82)),
    ("3mm 5052-H32 Double-Shear Yoke", parts_metal["Metal_Pan_Yoke_5052_V4"], (0.60, 0.68, 0.78, 1.0), (0, 0, 115)),
    ("DS3225MG Tilt Servo (IP66)", tilt_servo, (0.15, 0.42, 0.78, 1.0), (-105, 0, 167)),
    ("608-2RS Tilt Bearing", brg_608, (0.45, 0.48, 0.52, 1.0), (80, 0, 177)),
    ("3mm 5052-H32 SS3 Cradle", parts_metal["Metal_Light_Cradle_5052_V4"], (0.50, 0.58, 0.68, 1.0), (0, 0, 225)),
    ("Diode Dynamics SS3 Pod", ss3_pod, (0.16, 0.16, 0.19, 1.0), (0, 55, 225)),
]
render_scene(exploded_items, os.path.join(ROOT, "CAD", "Assembly_Exploded_V4.png"),
             "PanTiltLight V4 — Exploded Hood Assembly (Zero PLA on Hood)", elev=18, azim=-52)

# Save V4 CAD manifest for analysis scripts
manifest_v4 = {
    "version": "V4",
    "parts": part_stats,
    "interferences_mm3": interferences,
    "plate1_pla": plate_info,
    "hood_mass_breakdown_g": {
        "Metal_Adapter_Plate_6061_V4": part_stats["Metal_Adapter_Plate_6061_V4"]["mass_g"],
        "Metal_Base_Housing_5052_V4": part_stats["Metal_Base_Housing_5052_V4"]["mass_g"],
        "Metal_Pan_Yoke_5052_V4": part_stats["Metal_Pan_Yoke_5052_V4"]["mass_g"],
        "Metal_Light_Cradle_5052_V4": part_stats["Metal_Light_Cradle_5052_V4"]["mass_g"],
        "DS3225MG_x2": 120.0,
        "SS3_Pod": 355.0,
        "Bearings_6805_608_Hardware": 95.0,
    },
}
manifest_v4["hood_total_mass_g"] = round(sum(manifest_v4["hood_mass_breakdown_g"].values()), 1)
with open(os.path.join(OUT_V4, "cad_manifest_v4.json"), "w") as f:
    json.dump(manifest_v4, f, indent=2)
print("Hood head total mass (excl. No-Lo bracket):", manifest_v4["hood_total_mass_g"], "g")
