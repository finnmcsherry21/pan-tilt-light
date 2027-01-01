# PanTiltLight V4 — Bambu P2S Print Guide (PLA Only)

**Critical Thermal Rule:** **ZERO structural, hood-mounted, or power-box parts are 3D-printed in PLA.** All exterior hood parts are 5052-H32/6061-T6 aluminum and 304SS, and both cabin enclosures are 85 °C-rated off-the-shelf ABS.

Only four shaded / bench / install accessories are printed on Finn's **Bambu Lab P2S** (256×256 mm bed, 0.4 mm nozzle, **PLA Basic**, **0 supports**):

## Single Print Plate: `CAD/Print_3MF/PanTiltLight_V4_plate1_P2S_PLA_0.4.3mf`

| Part | Size (mm) | Mass (g) | Orientation | Supports | Thermal Service Limit | Purpose |
|---|---|---:|---|---|---|---|
| `P_Fit_Coupon_V4` | 92 × 48 × 8 | 38.5 | Flat (Z-up) | None | Indoor | Print FIRST to tune XY hole compensation |
| `P_Hinge_Fit_Gauge_V4` | 118 × 69 × 6 | 39.4 | Flat (Z-up) | None | Install only | Verify 2013 Pilot hinge & 25 mm cowl clearance, then remove |
| `P_Bench_Test_Stand_V4` | 108 × 88 × 36 | 177.6 | Flat (Z-up) | None | Indoor (25 °C) | Holds metal hood head upright for bench bring-up |
| `P_Console_Dock_V4` | 78 × 40 × 46 | 67.5 | Upright (Z-up) | None | Shaded cabin ≤ 45 °C | Non-structural center-console dock for Hammond 1593L ABS box |

**Total PLA filament:** ~323 g (fits on 1 P2S plate with ≥ 10 mm gaps).

## Slicer Settings (Bambu Studio — P2S, 0.4 mm nozzle, PLA Basic)
- **Layer height:** 0.20 mm
- **Wall loops (perimeters):** 4 walls (~1.8 mm)
- **Top / Bottom shells:** 5 layers
- **Infill:** 25% Gyroid
- **Supports:** **Disabled (None)** — all bed-facing edges have 0.5–0.6 mm 45° chamfers
- **Hole compensation:** CAD holes are exact nominal (**M3 insert = 4.20 mm OD**, **M4 insert = 5.60 mm OD**, **608 test bore = 22.00 mm**). Tune *XY Hole Compensation* in Bambu Studio using `P_Fit_Coupon_V4` before printing the full plate.
- **Heat-set inserts:** Iron at ~225 °C for PLA; press 4× M4×6×6 mm inserts into `P_Bench_Test_Stand_V4` and 2× M3×6×4.2 mm inserts into `P_Console_Dock_V4`.
