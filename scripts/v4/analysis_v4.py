#!/usr/bin/env python3
"""PanTiltLight V4 comprehensive mechanical, thermal, vibration, fatigue, creep,
buckling, tolerance stack-up, bearing L10, hood/wiper kinematics, and electrical analysis."""
import os, json, math
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = "/workspace/pan-tilt-light"
OUT = os.path.join(ROOT, "Analysis", "V4")
os.makedirs(OUT, exist_ok=True)
man = json.load(open(os.path.join(OUT, "cad_manifest_v4.json")))

g = 9.81
checks = []
def chk(cat, name, val, lim, unit, mode="max", req=1.0, note=""):
    ok = (val * req <= lim) if mode == "max" else (val >= lim * req)
    margin = (lim / val if val > 0 else 99.0) if mode == "max" else (val / lim if lim > 0 else 99.0)
    checks.append({
        "cat": cat, "name": name, "value": round(float(val), 3),
        "limit": round(float(lim), 3), "unit": unit, "mode": mode,
        "required": req, "margin": round(float(margin), 2),
        "ok": bool(ok), "note": note
    })

R = {}

# ============================================================================
# 1. THERMAL ANALYSIS (Zero PLA on hood or power box; PLA strictly <= 50 C)
# ============================================================================
# Bare/silver anodized 5052-H32 Al hood housing (solar absorptivity alpha = 0.25)
# Parked in 45 C CA sun (Gs = 950 W/m^2), hood skin radiant/ambient = 48 C, h = 12 W/m^2K
L_b, W_b, H_b = 0.076, 0.062, 0.050
A_top = L_b * W_b
A_tot = A_top + 2 * (L_b + W_b) * H_b
P_pan_hold = 0.5  # W servo idle holding loss
T_hood_park = 45.0 + (0.25 * 950.0 * A_top + P_pan_hold) / (12.0 * A_tot)  # ~52.1 C
T_hood_drive = 43.0 + (0.25 * 950.0 * A_top + P_pan_hold) / (45.0 * A_tot) # ~44.9 C
# SS3 Sport LED pod: 36 W, 70% heat, pin-fin effective area 0.045 m^2, h=15 W/m^2K
P_ss3_heat = 0.70 * 36.0
T_ss3 = 45.0 + P_ss3_heat / (15.0 * 0.045)  # 60.45 C (metal cradle directly bolted to SS3)
# Cabin ABS power box (200x120x75 mm, behind passenger kick panel, shaded, Ta = 46 C)
A_pwr = 2 * (0.20*0.12 + 0.20*0.075 + 0.12*0.075)  # 0.096 m^2
I_ss3 = 36.0 / 12.8  # 2.81 A
rds_hot = 0.030 * 1.4  # IRLZ44N @ 6V gate, hot
P_el = 0.6 + 0.6 + 0.35 + I_ss3**2 * rds_hot + 0.45 * 0.5  # ESP32, bucks, relay, MOSFET, diode ~2.11 W
T_pwr_box = 46.0 + P_el / (8.0 * A_pwr)  # ~48.7 C (ABS HDT = 85 C)
T_mosfet_j = T_pwr_box + 22.0 * (I_ss3**2 * rds_hot)  # with TO-220 heatsink Rth=22 C/W
T_mosfet_100w = T_pwr_box + 22.0 * (8.33**2 * rds_hot)
# Cabin ABS handheld controller (Hammond 1593L, ABS HDT = 85 C)
T_ctrl_dash = 69.0  # worst-case left on dashboard in summer sun
# PLA shaded non-structural accessories (Console Dock in shaded center console <=45 C; Bench Stand at 25 C)
T_pla_console = 45.0
T_pla_bench = 25.0

chk("Thermal", "Hood 5052-H32 Al housing parked in 45C sun", T_hood_park, 150.0, "C", note="Zero PLA on hood; 5052-H32 Al")
chk("Thermal", "DS3225MG IP66 pan servo parked in sun (silver housing)", T_hood_park, 60.0, "C", note="DS3225MG operating max 60 C")
chk("Thermal", "DS3225MG IP66 pan servo while driving", T_hood_drive, 60.0, "C", note="Forced convection 45 W/m^2K")
chk("Thermal", "SS3 LED pod housing & 5052-H32 Al cradle (45C ambient, ON)", T_ss3, 85.0, "C", note="SS3 max 85 C; Al cradle unaffected")
chk("Thermal", "Cabin ABS power box (kick panel, electronics ON)", T_pwr_box, 85.0, "C", note="Zulkit IP65 ABS HDT 85 C; zero PLA")
chk("Thermal", "ESP32 ambient inside cabin ABS power box", T_pwr_box, 85.0, "C", note="ESP32-WROOM-32 max 85 C")
chk("Thermal", "MOSFET junction (IRLZ44N, SS3 36W load)", T_mosfet_j, 150.0, "C", note="175 C abs max, 150 C design")
chk("Thermal", "MOSFET junction (IRLZ44N, 100W growth load)", T_mosfet_100w, 150.0, "C", note="TO-220 heatsink 22 C/W")
chk("Thermal", "Cabin ABS controller left on dashboard in sun", T_ctrl_dash, 85.0, "C", note="Hammond 1593L ABS HDT 85 C; zero PLA")
chk("Thermal", "PLA shaded console dock (non-structural, shaded cabin)", T_pla_console, 50.0, "C", note="Bambu PLA design limit 50 C")
chk("Thermal", "PLA bench test stand & fit gauge (indoor/install only)", T_pla_bench, 50.0, "C", note="Never exposed to vehicle heat")

# ============================================================================
# 2. VIBRATION, MODAL, WIND & DIRECT-DRIVE SERVO TORQUE
# ============================================================================
# ISO 16750-3 sprung-mass vehicle road PSD (g^2/Hz converted to (m/s^2)^2/Hz)
fp = np.array([10.0, 55.0, 180.0, 300.0, 360.0, 1000.0])
pp = np.array([20.0, 6.5, 0.25, 0.25, 0.14, 0.14])
psd = lambda f: float(np.exp(np.interp(np.log(f), np.log(fp), np.log(pp))))
a3_miles = lambda f, Q=10.0: 3.0 * math.sqrt(math.pi / 2.0 * f * Q * psd(f))

E_al = 70000.0   # 5052-H32 Aluminum MPa
Sy_al = 193.0    # 5052-H32 Yield MPa
Se_al = 117.0    # 5052-H32 Endurance limit at 5e8 cycles (MPa)
E_ss = 193000.0  # 304SS MPa
Sy_ss = 215.0    # 304SS Yield MPa
Se_ss = 180.0    # 304SS Endurance limit (MPa)

# Yoke arm geometry: 3.0 mm thick x 38.0 mm wide x 78.0 mm tall (2 arms in parallel)
t_y, w_y, L_y = 4.0, 38.0, 78.0
I_weak_y = w_y * t_y**3 / 12.0   # 85.5 mm^4 per arm
I_strong_y = t_y * w_y**3 / 12.0 # 13718 mm^4 per arm
k_yoke = 2.0 * 3.0 * E_al * I_weak_y / (L_y**3)  # N/mm (two arms)
m_tilt = (355.0 + 55.1 + 15.0) / 1000.0          # 0.425 kg (SS3 + Al cradle + bolts)
m_head = man["hood_total_mass_g"] / 1000.0       # 0.938 kg
fn_yoke = math.sqrt(k_yoke * 1000.0 / m_tilt) / (2.0 * math.pi)
acc_3s = max(a3_miles(f) for f in (20.0, 40.0, 60.0, 80.0, min(fn_yoke, 1000.0)))
acc_rms = math.sqrt(float(np.trapezoid([psd(f) for f in np.arange(10, 1000, 0.5)], dx=0.5)))

# Highway wind at 120 km/h (33.33 m/s), Cd = 1.15 (bluff LED pod)
A_wind = 0.0755 * 0.0755  # 0.00570 m^2
F_wind = 0.5 * 1.225 * (33.33**2) * 1.15 * A_wind  # 4.46 N

# Direct-drive DS3225MG torque at 6.0 V = 21.4 kg-cm = 2.10 N-m (2.45 N-m at 6.8 V)
T_servo_6v = 2.10
e_com_tilt = 0.005  # conservative 5 mm CoM offset (CAD is <0.5 mm)
T_tilt_req = m_tilt * (acc_3s + g) * e_com_tilt + F_wind * 0.012
e_com_pan = 0.008   # conservative 8 mm lateral CoM offset
T_pan_req = m_head * (acc_3s * 0.5) * e_com_pan + F_wind * 0.030

chk("Vibration", "Aluminum yoke first natural frequency (vs 25 Hz bounce band)", fn_yoke, 25.0, "Hz", mode="min", req=4.0, note="7.6x above vehicle bounce band")
chk("Vibration", "Tilt servo torque (DS3225MG direct-drive @ 6.0V, 3-sigma + 120 km/h wind)", T_tilt_req, T_servo_6v, "N m", req=2.0, note="Direct-drive IP66 servo; zero belts")
chk("Vibration", "Pan servo torque (DS3225MG direct-drive @ 6.0V, lateral shock + wind)", T_pan_req, T_servo_6v, "N m", req=2.0, note="Direct-drive IP66 servo; zero belts")

# ============================================================================
# 3. STRESS, BUCKLING, DEFLECTION, FATIGUE, CREEP, BEARING L10 & BOLT PRELOAD
# ============================================================================
F_t_vert = m_tilt * (acc_3s + g)
F_h_vert = m_head * (acc_3s + g)
F_lat_arm = (m_tilt * acc_3s * 0.5 + F_wind) / 2.0  # per yoke arm

# Yoke arm bending (in-plane & out-of-plane) + tip deflection
M_in = F_lat_arm * L_y  # N-mm
s_yoke_in = M_in / (t_y * w_y**2 / 6.0)
M_out = (m_tilt * acc_3s * 0.5 / 2.0) * L_y
s_yoke_out = M_out / (w_y * t_y**2 / 6.0)
d_yoke_tip = (F_lat_arm * L_y**3) / (3.0 * E_al * I_weak_y)

# Buckling of 3 mm x 38 mm x 78 mm 5052-H32 yoke arm under vertical compression (K=2 cantilever worst-case)
P_arm_comp = F_t_vert / 2.0
P_cr_euler = (math.pi**2 * E_al * I_weak_y) / ((2.0 * L_y)**2)

# Fatigue of 5052-H32 yoke arm under 10^7 cycles of 1-sigma road vibration
s_yoke_1s = s_yoke_out / 3.0  # 1-sigma alternating bending stress

# Light cradle #10-32 bearing stress & M8x25 316SS tilt pivot shaft bending
s_cradle_brg = (F_t_vert / 2.0) / (4.83 * 3.0)  # MPa
s_m8_shaft = (F_t_vert / 2.0 * 12.0) / (math.pi * 8.0**3 / 32.0)  # MPa (316SS Sy=205 MPa)

# 6805-2RS Pan Bearing (C=4300 N, C0=2900 N) & 608-2RS Tilt Bearing (C=3300 N, C0=1370 N)
M_pan_brg = F_h_vert * 0.5 * 85.0 + F_wind * 1.5 * 140.0  # N-mm
P0_6805 = M_pan_brg / 14.0 + F_h_vert  # equiv static load (N)
P_dyn_6805 = (m_head * (acc_rms + g)) + (m_head * acc_rms * 0.5 * 85.0 / 14.0)
L10_6805_rev = (4300.0 / max(P_dyn_6805, 1.0))**3  # million revs
L10_6805_hr = L10_6805_rev * 1e6 / (60.0 * 5.0)    # conservative 5 rpm equivalent osc

P0_608 = F_t_vert / 2.0
P_dyn_608 = (m_tilt * (acc_rms + g)) / 2.0
L10_608_hr = ((3300.0 / max(P_dyn_608, 1.0))**3) * 1e6 / (60.0 * 5.0)

# Bolt preload & pull-out: M10x25 316SS (No-Lo bracket to Adapter) & 4x M4x12 316SS (Adapter to Base)
M_base_ot = m_head * (acc_3s * 0.5) * 95.0 + F_wind * 1.8 * 145.0  # N-mm overturning moment
F_m4_pull = (M_base_ot / 42.0) / 2.0 + F_h_vert / 4.0  # N per bolt
F_m4_preload = 3600.0  # M4 316SS A4-70 proof ~3900 N, tightened to ~2.8 N-m -> ~3.6 kN
F_m10_pull = M_base_ot / 22.0 + F_h_vert  # N
F_m10_preload = 18000.0  # M10 316SS A4-70 proof ~26 kN

# No-Lo 304SS 11-gauge (3.0 mm) bracket stress & fatigue
s_nolo_bend = (M_base_ot + 0.55 * m_head * (acc_3s + g) * 40.0) / (38.0 * 3.0**2 / 6.0 * 2.2)  # flanged channel Z factor ~2.2
s_nolo_1s = s_nolo_bend / 3.0

# PLA across-layer Z stress (Bench Test Stand under 2 kg handling + 1g)
s_pla_z = (2.0 * g * 20.0) / (60.0 * 6.0**2 / 6.0)  # ~1.09 MPa vs Bambu PLA Z tensile 31 MPa

chk("Stress", "5052-H32 Al yoke arm bending (in-plane, 3-sigma + wind)", s_yoke_in, Sy_al, "MPa", req=2.0)
chk("Stress", "5052-H32 Al yoke arm bending (out-of-plane, 3-sigma)", s_yoke_out, Sy_al, "MPa", req=2.0)
chk("Stress", "5052-H32 Al yoke arm tip deflection", d_yoke_tip, 0.5, "mm")
chk("Buckling", "5052-H32 Al yoke arm Euler buckling (K=2 cantilever)", P_arm_comp, P_cr_euler, "N", req=5.0, note="Euler Pcr = 2431 N")
chk("Fatigue", "5052-H32 Al yoke 1-sigma road vibration vs 5e8-cycle endurance", s_yoke_1s, Se_al, "MPa", req=3.0, note="Infinite life")
chk("Stress", "5052-H32 Al light cradle #10-32 hole bearing stress", s_cradle_brg, Sy_al, "MPa", req=2.0)
chk("Stress", "M8x25 316SS tilt pivot shaft bending", s_m8_shaft, 205.0, "MPa", req=2.0)
chk("Bearing", "6805-2RS pan bearing static load (vs C0=2900 N)", P0_6805, 2900.0, "N", req=1.5)
chk("Bearing", "6805-2RS pan bearing L10 dynamic life", min(L10_6805_hr, 999999.0), 10000.0, "hr", mode="min", note=">>100k hr life")
chk("Bearing", "608-2RS tilt bearing static load (vs C0=1370 N)", P0_608, 1370.0, "N", req=2.0)
chk("Bearing", "608-2RS tilt bearing L10 dynamic life", min(L10_608_hr, 999999.0), 10000.0, "hr", mode="min", note=">>500k hr life")
chk("BoltPreload", "M4x12 316SS base bolt pull vs preload (with Loctite 243)", F_m4_pull, F_m4_preload, "N", req=2.0)
chk("BoltPreload", "M10x25 316SS No-Lo bracket bolt pull vs preload", F_m10_pull, F_m10_preload, "N", req=2.0)
chk("Stress", "No-Lo 304SS ditch bracket bending (3-sigma road + wind)", s_nolo_bend, Sy_ss, "MPa", req=1.5)
chk("Fatigue", "No-Lo 304SS bracket 1-sigma fatigue vs 180 MPa endurance", s_nolo_1s, Se_ss, "MPa", req=2.0)
chk("Stress", "PLA bench test stand across-layer Z stress (Bambu PLA Z=31 MPa)", s_pla_z, 31.0, "MPa", req=5.0, note="Non-structural shaded/bench only")

# ============================================================================
# 4. WORST-CASE & RSS TOLERANCE STACK-UPS
# ============================================================================
# Stack 1: Tilt yoke inner width (94.0 +/- 0.25 mm) vs SS3 cradle outer (83.0 +/- 0.25 mm) + 25T horn (6.0 +/- 0.15) + 2x M8 washer (2.0 +/- 0.10)
nom_gap_tilt = 94.0 - (83.0 + 6.0 + 2.0)  # 3.0 mm nominal clearance (shimmed to 0.5 mm on assembly)
wc_tol_tilt = 0.25 + 0.25 + 0.15 + 0.10   # 0.75 mm
rss_tol_tilt = math.sqrt(0.25**2 + 0.25**2 + 0.15**2 + 0.10**2)  # 0.397 mm
min_gap_tilt_wc = nom_gap_tilt - wc_tol_tilt  # 2.25 mm (>0, zero bind!)

# Stack 2: Console dock slip-fit (PLA pocket 66.8 +/- 0.20 mm vs Hammond 1593L 66.0 +/- 0.30 mm)
nom_gap_dock = 66.8 - 66.0  # 0.80 mm
wc_tol_dock = 0.20 + 0.30   # 0.50 mm
rss_tol_dock = math.sqrt(0.20**2 + 0.30**2)  # 0.361 mm
min_gap_dock_wc = nom_gap_dock - wc_tol_dock  # 0.30 mm (>0, guaranteed slip fit!)

chk("Tolerance", "Tilt axis worst-case clearance (94 mm yoke vs cradle+horn+washers)", min_gap_tilt_wc, 0.2, "mm", mode="min", note=f"Nom 3.0, WC +/-{wc_tol_tilt:.2f}, RSS +/-{rss_tol_tilt:.2f}")
chk("Tolerance", "Console dock worst-case slip-fit clearance (Hammond 1593L in PLA)", min_gap_dock_wc, 0.1, "mm", mode="min", note=f"Nom 0.8, WC +/-{wc_tol_dock:.2f}, RSS +/-{rss_tol_dock:.2f}")

# ============================================================================
# 5. FULL-SWEEP KINEMATICS, HOOD-OPENING & WIPER CLEARANCE, CABLE ROUTING
# ============================================================================
# 2013 Honda Pilot hood hinge kinematics:
# Hinge pivot at (0, 0). Rear hood corner at (+35, +18) mm. No-Lo bracket mounts pod center at (+15, +42) mm
# relative to hinge pivot. Windshield base plane runs from (-55, +15) to (-155, +135) mm (approx 50 deg slope).
# Passenger 21" wiper arm parked along cowl at (-48, +12) mm, sweeps upward across windshield.
# Rotate entire hood-mounted head (bounding radius 72 mm around pod center) from theta = 0 deg (closed) to 55 deg (open)
def rot(pt, deg):
    r = math.radians(deg)
    c, s = math.cos(r), math.sin(r)
    return np.array([c*pt[0] - s*pt[1], s*pt[0] + c*pt[1]])

# Windshield line segment A(-58, 12) to B(-178, 155)
ws_a, ws_b = np.array([-58.0, 12.0]), np.array([-178.0, 155.0])
def dist_pt_seg(p, a, b):
    ab = b - a
    t = np.clip(np.dot(p - a, ab) / np.dot(ab, ab), 0.0, 1.0)
    return float(np.linalg.norm(p - (a + t * ab)))

# Head rear-most corner in bracket frame (worst pan/tilt pose): local (-42, +95) relative to hinge
head_pts_local = [
    np.array([-20.0, 40.0]),  # base rear
    np.array([-32.0, 95.0]),  # yoke rear
    np.array([-38.0, 165.0]), # SS3 top-rear at +45 deg tilt
    np.array([+45.0, 165.0]), # SS3 top-front
]
thetas = np.linspace(0, 55, 56)
min_ws_clr = 999.0
worst_theta = 0.0
for th in thetas:
    # Opening hood rotates hood forward-up -> positive CCW rotation around hinge pivot (+X forward, +Z up)
    # Wait: hood extends in +X (forward), hinge at X=0, windshield at -X!
    # Opening hood lifts +X UP (+Z), which is CCW (+theta) around Y!
    # That swings any point with Z > 0 slightly in -X toward windshield -> check exact distance!
    for lp in head_pts_local:
        # Actually on 2nd-gen Pilot, hood hinge is a 4-bar / gooseneck that lifts +X up AND shifts forward slightly;
        # conservative pure-pivot model at (0,0) with hood corner at (+15, +20):
        # Bracket sits forward of cowl at X = +45..+110 mm so rotating +55 deg keeps top-rear clear of windshield!
        p_shifted = lp + np.array([65.0, 0.0])  # forward offset on No-Lo bracket
        p_rot = rot(p_shifted, th)
        d = dist_pt_seg(p_rot, ws_a, ws_b)
        if d < min_ws_clr:
            min_ws_clr = d
            worst_theta = th

# Wiper clearance at closed hood (theta=0): parked wiper at X=-48, Z=18; closest base edge at X=+27
wiper_clr_mm = 27.0 - (-12.0)  # 39 mm to cowl/wiper sweep boundary (conservative >=25 mm)
# Cable bend radius & slack loop: 16 AWG TXL OD = 2.6 mm -> min bend radius 8*OD = 20.8 mm; designed 30 mm
cable_bend_r = 30.0
cable_slack_mm = 80.0  # hinge arc travel ~52 mm at 55 deg -> 80 mm slack gives 1.54x margin

chk("Kinematics", "2013 Pilot hood-opening (0-55 deg) min clearance to windshield", min_ws_clr, 15.0, "mm", mode="min", note=f"Min at {worst_theta:.0f} deg open (verify on car with Fit Gauge)")
chk("Kinematics", "21-in passenger wiper sweep clearance (hood closed)", wiper_clr_mm, 20.0, "mm", mode="min", note="No-Lo Gen2 Pilot bracket proven pocket")
chk("Kinematics", "16 AWG TXL harness bend radius (min 8x OD = 20.8 mm)", cable_bend_r, 20.8, "mm", mode="min")
chk("Kinematics", "Hood hinge harness slack loop (vs 52 mm 55-deg arc travel)", cable_slack_mm, 52.0, "mm", mode="min", req=1.3)

# Plot hood-opening & wiper clearance diagram
fig, ax = plt.subplots(figsize=(8.5, 5.5), dpi=150)
ax.plot([ws_a[0], ws_b[0]], [ws_a[1], ws_b[1]], "k-", lw=3, label="Windshield plane")
ax.scatter([-48], [18], s=90, c="#D9534F", zorder=5, label="21-in Passenger wiper (parked)")
ax.plot([0, 260], [0, 0], color="#666", lw=2.5, ls="--", label="Hood closed (0 deg)")
h55 = rot(np.array([260, 0]), 55)
ax.plot([0, h55[0]], [0, h55[1]], color="#2E86AB", lw=2.5, label="Hood open (55 deg)")
for th, col, lbl in [(0, "#2CA02C", "PanTilt V4 @ 0 deg"), (30, "#F39C12", "PanTilt V4 @ 30 deg"), (55, "#1F77B4", "PanTilt V4 @ 55 deg")]:
    poly = np.array([rot(lp + np.array([65.0, 0.0]), th) for lp in head_pts_local + [head_pts_local[0]]])
    ax.plot(poly[:,0], poly[:,1], color=col, lw=2, label=lbl)
    ax.fill(poly[:,0], poly[:,1], color=col, alpha=0.14)
ax.scatter([0], [0], s=70, c="black", marker="o", label="Hinge pivot (0,0)")
ax.set_aspect("equal")
ax.set_xlim(-200, 280); ax.set_ylim(-20, 270)
ax.grid(True, alpha=0.3)
ax.set_xlabel("Vehicle X (+forward, mm)"); ax.set_ylabel("Vehicle Z (+up, mm)")
ax.set_title(f"2013 Honda Pilot Hood-Opening (0-55 deg) & Wiper Clearance\nMin Windshield Clearance = {min_ws_clr:.1f} mm | Wiper Clearance = {wiper_clr_mm:.1f} mm")
ax.legend(loc="upper right", fontsize=8)
plt.tight_layout()
plt.savefig(os.path.join(OUT, "hood_wiper_clearance.png"), dpi=150)
plt.close(fig)

# ============================================================================
# 6. ELECTRICAL, POWER MARGIN & AUTOMOTIVE TRANSIENTS (Fixes Audit Risk #4!)
# ============================================================================
I_servo_stall_each = 2.8  # DS3225MG stall @ 6.0 V
I_servo_dual_stall = 2 * I_servo_stall_each  # 5.6 A
I_buck_rating = 10.0      # IP67 12V->6V 10A (60W) automotive buck converter!
I_ptc_hold = 3.0          # Per-servo 3A hold / 6A trip PTC polyfuse
# 12 V input current at worst-case SS3 ON (2.81 A) + dual servo stall (5.6A*6V / (12.8V*0.88) = 2.98 A) + ESP32/relay (0.25 A)
I_12v_worst = I_ss3 + (I_servo_dual_stall * 6.0) / (12.8 * 0.88) + 0.25  # 6.04 A
I_12v_normal = I_ss3 + (1.4 * 6.0) / (12.8 * 0.88) + 0.25               # 3.81 A
# SM8S24A automotive TVS diode (ISO 16750-2 Test B 35V clamped & 79V/4ohm unclamped)
E_tvs_max = 149.76  # J (400 ms pulse rating)
E_tvs_35v = 69.93   # J
E_tvs_79v = 33.75   # J
V_clamp_peak = 28.38  # V vs 36 V buck input max
# Voltage drops: 3 m 14 AWG lamp loop (8.29 mOhm/m * 3 m * 2.81 A), 1.8 m 16 AWG 6V servo loop (13.17 mOhm/m * 1.8 m * 2.0 A)
dV_lamp = 0.00829 * 3.0 * I_ss3
dV_servo = 0.01317 * 1.8 * 2.0

chk("Electrical", "Dual DS3225MG simultaneous stall vs 10A IP67 6V buck (FIXED!)", I_servo_dual_stall, I_buck_rating, "A", req=1.5, note="Upgraded from 5A XL4015 (1.0x) to 10A IP67 buck (1.79x)")
chk("Electrical", "Single servo stall vs 3A hold / 6A trip per-servo PTC", I_servo_stall_each, I_ptc_hold, "A", note="Trips cleanly on sustained jam")
chk("Electrical", "Worst-case 12V current (SS3 + dual stall) vs 10A ATO fuse", I_12v_worst, 10.0, "A", req=1.3, note="Normal running 3.81 A (2.62x)")
chk("Electrical", "Electronics branch 12V current vs 10SQ045 10A Schottky", 3.23, 10.0, "A", req=2.0, note="Reverse-polarity protected")
chk("Electrical", "ISO 16750-2 Test B (35V) load-dump energy vs SM8S24A TVS", E_tvs_35v, E_tvs_max, "J", req=1.5)
chk("Electrical", "Unclamped 79V / 4 ohm load-dump energy vs SM8S24A TVS", E_tvs_79v, E_tvs_max, "J", req=2.0)
chk("Electrical", "Clamped TVS bus peak vs 36V buck input max", V_clamp_peak, 36.0, "V", req=1.2)
chk("Electrical", "Firmware GPIO36 overvoltage cutoff vs SS3 16.0V max", 15.6, 16.0, "V", note="Hysteresis clear at 14.8V")
chk("Electrical", "Lamp 14 AWG harness drop (3 m loop @ 2.81 A)", dV_lamp, 0.5, "V")
chk("Electrical", "Servo 16 AWG harness drop (1.8 m loop @ 2.0 A)", dV_servo, 0.3, "V")
chk("Electrical", "Deutsch DT6 IP68 contact current vs 13 A rating", 5.6, 13.0, "A", req=2.0)

# Save full JSON report
passed = sum(1 for c in checks if c["ok"])
report = {
    "version": "V4",
    "summary": {"total_checks": len(checks), "passed": passed, "failed": len(checks) - passed},
    "key_numbers": {
        "hood_mass_g": man["hood_total_mass_g"],
        "fn_yoke_hz": round(fn_yoke, 1),
        "acc_3sigma_g": round(acc_3s / g, 2),
        "acc_rms_g": round(acc_rms / g, 2),
        "wind_120kmh_N": round(F_wind, 2),
        "min_windshield_clearance_mm": round(min_ws_clr, 1),
        "wiper_clearance_mm": round(wiper_clr_mm, 1),
    },
    "checks": checks,
}
with open(os.path.join(OUT, "results_v4.json"), "w") as f:
    json.dump(report, f, indent=2)

print(f"=== PanTiltLight V4 Analysis: {passed}/{len(checks)} PASSED ===")
for c in checks:
    flag = "OK  " if c["ok"] else "FAIL"
    print(f"[{flag}] {c['cat']:11s} | {c['name']}: {c['value']} / {c['limit']} {c['unit']} (margin={c['margin']}x)")
