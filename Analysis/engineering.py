"""PanTiltLight: heat, car electrics, road vibration and servo torque. SI units unless named.
python Analysis/engineering.py -> engineering.json, plots/   (needs numpy, matplotlib)
The SolidWorks sizes, the light's weight and its wattage are ASSUMED. Change them here."""
import json, pathlib, numpy as np, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
H = pathlib.Path(__file__).parent; (H/"plots").mkdir(exist_ok=True); R = {}; g = 9.81
# ---- assumptions ----
BOX = (.130, .080, .060)          # m, 130 x 80 from Code/MasterEquations.txt, height assumed
M_LIGHT, M_HEAD, P_LAMP = .45, .90, 36.       # kg light, kg everything above the post, W
FACE, CD, V = .10*.10, 1.1, 33.3              # m2 light face, drag, m/s (120 km/h)
HDT = {"PLA": (54, 57), "PETG": (62, 69), "ASA": (92, 100)}      # C at 1.8 / 0.45 MPa, Bambu data sheets
STALL = .92                                    # N m, MG996R at 4.8 V (9.4 kgf cm); 1.08 at 6 V
# ---- 1. box temperature: steady state, sun on the lid, air film on lid and sides ----
def box(Ta, a, h, P, G=950.):
    L, W, z = BOX; top = L*W; return Ta+(a*G*top+P)/(h*(top+2*(L+W)*z))
R["box_C"] = {}
for n, a in (("black", .95), ("white", .30)):
    R["box_C"][n] = {"parked, summer, electronics off": box(53, a, 12, 0), "parked, summer, electronics on": box(53, a, 12, 2.5), "driving at 50 km/h": box(43, a, 45, 2.5)}
R["cabin_C"] = {"air after 1 h in sun": 47, "dashboard average after 1 h in sun": 69}     # Arizona State University, 2018
# ---- 2. load dump: 14 V + pulse, 400 ms to 10 %, source and harness resistance, zener-like TVS ----
tau = .4/np.log(10); t = np.arange(0, .6, 1e-4); RH = .25        # ohm: 6 m of 20 AWG, clips and fuse
TVS = {"SMBJ24A": (28.1, 38.9, 15.4, 600), "1.5KE24A": (24.0, 33.2, 45., 1500), "SM8S24A": (28.1, 38.9, 170., 6600)}   # Vbr typ, Vclamp, Ipp, W at 10/1000 us
CAP = {"SMBJ24A": 600*1e-3*1.44, "1.5KE24A": 1500*1e-3*1.44, "SM8S24A": 5200*10e-3*1.44}                               # J, from rated pulses (SM8S: 5200 W 10/10000 us)
def dump(name, Us, Ri, clamp):
    vb, vc, ip, _ = TVS[name]; rd = (vc-vb)/ip; vs = np.minimum(14+(Us-14)*np.exp(-t/tau), clamp or 1e9)
    i = np.maximum(vs-vb, 0)/(Ri+RH+rd); v = np.where(i > 0, vb+rd*i, vs); return v, i, float((v*i).sum()*1e-4)
R["load_dump"] = {}
for c, (Us, Ri, cl) in {"clamped alternator, 35 V": (101, .5, 35), "unclamped, 79 V 4 ohm": (79, 4., None), "unclamped, 101 V 0.5 ohm": (101, .5, None)}.items():
    R["load_dump"][c] = {n: dict(V_peak=float(dump(n, Us, Ri, cl)[0].max()), I_peak=float(dump(n, Us, Ri, cl)[1].max()), energy_J=dump(n, Us, Ri, cl)[2], rated_J=CAP[n], survives=dump(n, Us, Ri, cl)[2] < CAP[n]) for n in TVS}
R["jump_start_26V"] = {"SMBJ24A": "standoff 24 V, breakdown from 26.7 V: ok", "1.5KE24A": "breakdown from 22.8 V: conducts for the full 60 s and burns", "SM8S24A": "breakdown from 26.7 V: ok"}
# ---- 3. rails, wiring, MOSFET, parked drain ----
Il = P_LAMP/14; rds = .060*1.6                 # ohm, IRLZ44N at 3.3 V gate, hot. Data sheet stops at 4 V (0.035), so this is an estimate
R["rails"] = dict(two_servos_stalled_A=5.0, lm2596_A=2.0, xl4015_A=5.0, fuse_A_at_12V=5*6/.88/12+.1+Il, lamp_A=Il, lamp_drop_18AWG_6m_V=Il*.021*6)
R["mosfet"] = {n: dict(loss_W=Il**2*r, junction_C_in_75C_box=75+62*Il**2*r) for n, r in (("IRLZ44N at 3.3 V", rds), ("IRFZ44N at 3.3 V (not logic level)", 1.0))}
Iq = .080*5/.85/12+2*.010*6/.85/12+2*.0075; R["parked_drain"] = dict(mA=Iq*1000, Ah_per_day=Iq*24, days_to_half_of_60Ah=30/(Iq*24))
# ---- 4. road vibration: ISO 16750-3 body-mounted random profile + Miles' equation ----
fp, pp = np.array([10, 55, 180, 300, 360, 1000.]), np.array([20, 6.5, .25, .25, .14, .14])   # (m/s2)^2/Hz, 27.8 m/s2 rms
psd = lambda f: np.exp(np.interp(np.log(f), np.log(fp), np.log(pp)))
a3 = lambda f, Q=10: 3*np.sqrt(np.pi/2*f*Q*psd(f))
R["vibration"] = dict(input_rms_g=float(np.sqrt(np.trapezoid(psd(np.arange(10, 1000, .5)), dx=.5))/g), peak_g={f"{f} Hz mount": float(a3(f)/g) for f in (20, 40, 80, 150)})
Mz = M_HEAD*(a3(40)+g)*.08; Z = (40**4-34**4)/(6*40); R["post"] = dict(moment_Nm=float(Mz), bend_MPa=float(Mz*1000/Z), bolt_pull_N=float(Mz/.030/2))
# ---- 5. tilt servo torque against how far the light's weight sits from the tilt axis ----
wind = .5*1.2*V**2*CD*FACE; Tw = wind*.015
torque = lambda e, a: M_LIGHT*(a+g)*e+Tw
R["servo"] = dict(wind_N=wind, wind_Nm=Tw, torque_at_mm={str(e): float(torque(e/1000, a3(40))) for e in (2, 5, 10, 20)}, max_offset_mm_for_1p5=float((STALL/1.5-Tw)/(M_LIGHT*(a3(40)+g))*1000), static_only_20mm=float(torque(.02, 0)))
json.dump(R, open(H/"engineering.json", "w"), indent=1, default=lambda o: o.item()); print(json.dumps(R, default=lambda o: o.item()))
# ---- plots ----
f1, ax = plt.subplots(figsize=(9, 4)); C = [("Hood box, black, parked", R["box_C"]["black"]["parked, summer, electronics off"]), ("Hood box, black, parked, on", R["box_C"]["black"]["parked, summer, electronics on"]), ("Hood box, white, parked", R["box_C"]["white"]["parked, summer, electronics off"]), ("Hood box, black, driving", R["box_C"]["black"]["driving at 50 km/h"]), ("Dashboard in the sun", 69), ("Cabin air in the sun", 47)]
ax.barh([c[0] for c in C][::-1], [c[1] for c in C][::-1], color="tab:orange")
for (n, (lo, hi)), c in zip(HDT.items(), ("tab:red", "tab:purple", "tab:green")): ax.axvline(hi, c=c, ls="--", label=f"{n} softens, {hi} °C")
ax.axvline(55, c="k", lw=.8, label="MG996R rated limit, 55 °C"); ax.set(xlim=(20, 105), xlabel="°C", title="Summer temperature against material limits"); ax.legend(fontsize=8, loc="lower right"); plt.tight_layout(); plt.savefig(H/"plots"/"temperature.png", dpi=130)
f2, ax = plt.subplots(1, 2, figsize=(11, 4)); vs = np.minimum(14+87*np.exp(-t/tau), 35); ax[0].plot(t*1000, vs, "k", label="car supply, clamped alternator")
for n, c in zip(("1.5KE24A", "SM8S24A"), ("tab:red", "tab:green")): ax[0].plot(t*1000, dump(n, 101, .5, 35)[0], c=c, label=f"with {n}")
ax[0].axhline(36, c="grey", ls="--", lw=.8); ax[0].text(330, 36.4, "XL4015 input limit", fontsize=8); ax[0].set(xlabel="ms", ylabel="V", ylim=(10, 40), title="Load dump voltage at the converters"); ax[0].legend(fontsize=8)
q = R["load_dump"]["clamped alternator, 35 V"]; n = list(q); x = np.arange(3); ax[1].bar(x-.2, [q[k]["energy_J"] for k in n], .38, color="tab:red", label="energy it must absorb"); ax[1].bar(x+.2, [q[k]["rated_J"] for k in n], .38, color="tab:green", label="energy it is rated for")
ax[1].set_yscale("log"); ax[1].set(xticks=x, xticklabels=n, ylabel="J", title="Surge suppressor energy"); ax[1].legend(fontsize=8); plt.tight_layout(); plt.savefig(H/"plots"/"load_dump.png", dpi=130)
f3, ax = plt.subplots(figsize=(7, 4)); e = np.linspace(0, 25, 100)
for f, c in ((20, "tab:orange"), (40, "tab:red"), (80, "tab:purple")): ax.plot(e, torque(e/1000, a3(f)), c=c, label=f"worst rough-road shake, {f} Hz mount")
ax.plot(e, torque(e/1000, 0), "tab:blue", label="smooth road, 120 km/h wind"); ax.axhline(STALL, c="k", label="MG996R stall, 4.8 V"); ax.axhline(STALL/1.5, c="k", ls="--", lw=.8, label="with 1.5x margin")
ax.set(xlabel="distance from tilt axis to the light's centre of mass, mm", ylabel="N·m at the tilt servo", ylim=(0, 2), title="Balance the light on its tilt axis"); ax.legend(fontsize=8); plt.tight_layout(); plt.savefig(H/"plots"/"tilt_torque.png", dpi=130)
