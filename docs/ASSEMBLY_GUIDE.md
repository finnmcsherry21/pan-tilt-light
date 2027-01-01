# PanTiltLight V4 — First-Power-On & Vehicle Bring-Up Checklist

## Phase A: Bench Electrical Bring-Up (DO NOT connect ESP32 or servos yet!)
1. [ ] **Visual & Continuity Check:** Verify zero shorts between `+12V`, `+6V`, `+5V`, and `GND` inside the Zulkit ABS power box using your AstroAI multimeter. Confirm `SM8S24A` TVS and `10SQ045` Schottky polarity stripes.
2. [ ] **Trim LM2596 to 5.00 V:** Power the box from a bench 12 V supply (or your 3S Li-ion pack) through a **10 A fuse**. Measure LM2596 output = **5.00 V ± 0.05 V** before connecting the ESP32!
3. [ ] **Verify IP67 6 V 10 A Buck:** Measure the 6 V servo rail = **6.00 V ± 0.15 V** at both PTC outputs.
4. [ ] **Verify GPIO36 Vbat Divider:** With 12.6 V on the input bus, measure the `100 kΩ / 22 kΩ` divider tap = **2.27 V** (must be < 3.3 V; 3.3 V Zener clamps fault surges).

## Phase B: Firmware Flash & ESP-NOW Pairing
5. [ ] **Flash Light Unit:** Connect power-box ESP32 via USB-C and run `pio run -e light -t upload`. Open Serial Monitor (115200) and record `My MAC: ...`.
6. [ ] **Flash Joystick Unit:** Copy the Light Unit MAC into `LIGHT_UNIT_MAC` in `Code/include/Config.h`, flash `pio run -e joystick -t upload`, record its MAC, put it into `JOYSTICK_MAC`, and re-flash `env:light`.
7. [ ] **Verify Failsafe & Voltage Cutoff:**
   - Power both boards on the bench (with the metal head bolted to `P_Bench_Test_Stand_V4`).
   - Confirm staggered servo startup (pan homes first, then 500 ms later tilt homes — zero brownout resets).
   - Short-press joystick button → aiming ON (solid green LED); move stick → smooth pan/tilt motion within soft limits.
   - Hold joystick button 0.8 s → SS3 LED pod turns ON (only when 12 V bus is 11.2–15.6 V; blocked in USB-only bench mode).
   - Unplug joystick USB → within **300 ms**, light turns **OFF** and servos hold still.

## Phase C: 2013 Honda Pilot Vehicle Installation & Clearance Verification
8. [ ] **Fit Gauge Check:** Open hood, mark passenger hinge (`60120-SZA-A00ZZ`) paint line, and check hinge bolt spacing & 25 mm cowl/wiper clearance with `P_Hinge_Fit_Gauge_V4`. Remove gauge.
9. [ ] **Mount Bracket & Head:** Install No-Lo Designs 304SS bracket under passenger hinge (loosen bolts one side at a time, torque to **16–19 N·m** / 12–14 ft-lb). Apply 3 mm EPDM pad under platform. Bolt 4 mm 6061-T6 adapter + metal head with M10×25 316SS + blue Loctite 243.
10. [ ] **Harness & Fuse Tap:** Route Deutsch DT6 harness through hood/fender gap with an **80 mm slack loop** at the hinge (≥ 30 mm bend radius), through firewall grommet to kick-panel ABS box, and tap interior **fuse #35 ACC** with the **10 A mini ATO fuse tap**.
11. [ ] **Hood & Wiper Clearance Gate:** Slowly open hood from 0° to 55° while watching the top-rear edge of the SS3 pod (verify ≥ 15 mm clearance to windshield/cowl). Close hood and run the 21" passenger wiper on HIGH (verify ≥ 20 mm clearance).
12. [ ] **Road-Safety Check:** Confirm light defaults **OFF** on ignition key-on and homes straight forward. Keep OFF on public roads.
