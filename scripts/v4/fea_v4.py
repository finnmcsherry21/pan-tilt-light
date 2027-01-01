#!/usr/bin/env python3
"""Two-mesh linear static 3D tet10 P2 FEA independence study on Metal_Pan_Yoke_5052_V4.step
under combined worst-case 3-sigma automotive road shock + 1g gravity + 120 km/h highway wind."""
import os, sys, json
import numpy as np
sys.path.insert(0, "/workspace/mechatronics-analysis")
import fea

ROOT = "/workspace/pan-tilt-light"
STEP = os.path.join(ROOT, "CAD", "Parts", "Metal_Pan_Yoke_5052_V4.step")
OUT = os.path.join(ROOT, "Analysis", "V4")
os.makedirs(OUT, exist_ok=True)

# 5052-H32 Aluminum: E = 70,000 MPa, nu = 0.33, rho = 2.68e-9 tonne/mm^3, Sy = 193 MPa
E_MPa, nu, rho, Sy = 70000.0, 0.33, 2.68e-9, 193.0
# Combined worst-case 3-sigma vertical (-48 N) + lateral/wind (+26 N) on tilt axis
F_vec = [0.0, 26.0, -48.0]

out = []
for h in (5.5, 3.5):
    print(f"Meshing Metal_Pan_Yoke_5052_V4 at h={h} mm ...", flush=True)
    m, mat, q = fea.mesh_step([STEP], h)
    p = m.p
    zmin, zmax = float(p[2].min()), float(p[2].max())
    M = fea.Model(m, mat, [(E_MPa, nu, rho)])
    # Clamp bottom pan spigot / bearing flange
    M.clamp(lambda x, y, z: z <= zmin + 12.5)
    # Apply combined road shock + highway wind force on upper tilt ears
    M.force(F_vec, lambda x, y, z: z >= zmax - 24.0)
    M.solve().stress()
    pk = M.peak(away=lambda x, y, z: z <= zmin + 15.0)
    disp = float(np.linalg.norm(M.nod, axis=0).max())
    eq_err = float(np.linalg.norm(M.Fsum + M.R))
    row = {
        "h_mm": h,
        **q,
        "vm_max_MPa": round(float(pk["max"]), 3),
        "vm_p999_MPa": round(float(pk["p999"]), 3),
        "disp_max_mm": round(disp, 4),
        "residual": float(M.residual),
        "F_applied_N": [round(float(v), 4) for v in M.Fsum],
        "R_reaction_N": [round(float(v), 4) for v in M.R],
        "force_equilibrium_err_N": eq_err,
        "sf_yield_max": round(Sy / float(pk["max"]), 2),
        "sf_yield_p999": round(Sy / float(pk["p999"]), 2),
    }
    out.append(row)
    print(" ", json.dumps(row), flush=True)
    if h == 3.5:
        fea.plot(M, M.vm, os.path.join(OUT, "fea_yoke_v4.png"),
                 f"V4 5052-H32 Al Yoke von Mises (h={h} mm, peak {pk['max']:.2f} MPa, SF={Sy/pk['max']:.1f}x)",
                 "MPa", vmax=pk["max"])

d_p999 = abs(out[1]["vm_p999_MPa"] - out[0]["vm_p999_MPa"]) / max(out[1]["vm_p999_MPa"], 1e-6) * 100.0
d_disp = abs(out[1]["disp_max_mm"] - out[0]["disp_max_mm"]) / max(out[1]["disp_max_mm"], 1e-6) * 100.0
summary = {
    "part": "Metal_Pan_Yoke_5052_V4",
    "material": "5052-H32 Aluminum (E=70 GPa, nu=0.33, Sy=193 MPa)",
    "load_N": F_vec,
    "meshes": out,
    "convergence_pct": {"vm_p999_delta_pct": round(d_p999, 2), "disp_delta_pct": round(d_disp, 2)},
}
with open(os.path.join(OUT, "fea_yoke_v4.json"), "w") as f:
    json.dump(summary, f, indent=2)
print("Convergence (%):", summary["convergence_pct"])
