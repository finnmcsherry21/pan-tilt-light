# Engineering analysis

Calculated, not measured. Script: [`Analysis/engineering.py`](../Analysis/engineering.py). The SolidWorks files could not be opened for this, so **the box height, the mount size, the light's weight (450 g) and its power (36 W) are assumed.** Put in your real numbers and run it again. No FEA was run.

## Result

Three things would fail on the car: PLA or PETG parts on a hot hood, the surge suppressor this README used to recommend, and one LM2596 feeding both servos. An unbalanced light can also overload the tilt servo on rough roads.

| Check | Result | Limit | Verdict |
|---|---|---|---|
| Black hood box, parked in summer sun | 75 °C, or 81 °C with the electronics on | PLA 57 °C, PETG 69 °C, ASA 100 °C | **ASA only** |
| White hood box, same day | 60 °C, or 66 °C with the electronics on | Same | Still too hot for PLA |
| Joystick box on the dashboard | 69 °C | PLA 57 °C | **Not PLA, or keep it off the dash** |
| Joystick box in the cabin air | 47 °C | PLA 57 °C | OK |
| MG996R servos on a hot hood | 60 to 81 °C parked, 50 °C driving | Rated to 55 °C | Let it cool by driving first |
| 1.5KE24A in a clamped load dump | Absorbs 92 J | Rated about 2 J | **Fails** |
| SMBJ24A in a clamped load dump | Absorbs 42 J | Rated about 0.9 J | **Fails** |
| SM8S24A in a clamped load dump | Absorbs 68 J, holds 29 V | Rated about 75 J | OK, 1.1x |
| 26 V jump start for 60 s | 1.5KE24A conducts from 22.8 V. SM8S24A does not until 26.7 V | | Use SM8S24A |
| Both servos stalled | 5.0 A at 6 V | LM2596 2 A, XL4015 5 A | **Needs the 5 A converter** |
| Battery current, light on and both servos stalled | 5.5 A | 7.5 A fuse, 10 A tap | OK. A 5 A fuse could blow |
| IRLZ44N switching 36 W at 3.3 V | 0.6 W, 114 °C junction in a 75 °C box | 175 °C | OK |
| Tilt torque, light 5 / 10 / 20 mm off balance | 0.61 / 1.11 / 2.11 N·m on rough road | 0.92 N·m stall | **Keep within 5 mm** |
| Wind on the light at 120 km/h | 7 N, 0.11 N·m | 0.92 N·m | OK |
| 40 mm square mount post, 3 mm wall | 3.1 MPa, 267 N pull per bolt | about 15 MPa hot, across layers | OK, use through-bolts |
| Battery drain while parked | 66 mA, half of a 60 Ah battery in 19 days | | Use a tap that turns off with the ignition |

## Changes made

- **Link glitch fixed.** If a radio packet arrived in the instant between two clock reads, the light unit thought the link was 49 days old. It dropped the link for one cycle, which blinked the light and jerked the aim.
- **Servos start one at a time,** 0.5 s apart, at power-up. Two start-up currents at once could reset the ESP32.
- **Limits are checked while compiling.** A home position outside the soft limits, or a limit beyond the servo's travel, now stops the build.
- **README audit corrected:** SM8S24A instead of 1.5KE24A or SMBJ24A, ASA instead of "PETG or ASA", and a 7.5 A fuse for a 36 W light.
- **[`BOM.csv`](../BOM.csv) added,** checked against the hardware tracker. $62.16 to buy, before shipping and tax.

Both firmware builds compile (joystick 56.5 %, light 57.0 % of program space). Neither has been run on a board. The SolidWorks files and KiCad schematic were not changed.

## Heat

![Summer temperature against material limits](../Analysis/plots/temperature.png)

Hood box: 53 °C air just above a hot hood, 950 W/m² of sun, slow air. Dashboard and cabin air: averages after one hour in full sun, measured by Arizona State University in 2018.

## Load dump

![Load dump voltage and suppressor energy](../Analysis/plots/load_dump.png)

A load dump happens when the battery lead comes off while the alternator is charging. Most modern alternators limit it to about 35 V, but it lasts up to 0.4 s. The 1.5KE and SMBJ parts are made for pulses hundreds of times shorter.

Wire it in this order: **fuse, SM8S24A across 12 V and ground, series Schottky diode, then both converters.** On an old alternator with no limiting (101 V), even the SM8S24A would fail, and the fuse should then open.

## Road vibration and balance

![Tilt servo torque](../Analysis/plots/tilt_torque.png)

This uses the ISO 16750-3 random vibration profile for parts on a car body, and a mount that rings 10 times at resonance. That is a worst case of about 22 g. Normal driving is far gentler.

## Watch out for

- **Balance the light.** Set its centre of mass within 5 mm of the tilt axis, or add a counterweight.
- **Check the light's own voltage rating.** It connects straight to the car, so it needs to survive 35 V, or have its own suppressor.
- **Pan is still on GPIO 12,** a boot pin. The firmware was left alone so it matches your current wiring. Move it to GPIO 25 when you rewire, and change `PAN_SERVO_PIN`.
- **Fill in `JOYSTICK_MAC` and the soft limits** before it goes on the car. All zeros accepts any sender.
- **Do not leave the 9 V battery in the cabin.** Use the car's USB port.

## Assumptions

- Servo stall 0.92 N·m and 2.5 A each. Hot servos will give less.
- 0.25 ohm of wiring, fuse and clips between the battery and the box. A shorter, thicker run makes the surge harder on the SM8S24A.
- The IRLZ44N data sheet stops at 4 V on the gate, so its 3.3 V resistance (0.1 ohm hot) is an estimate.
- Suppressor energy ratings come from their single-pulse power ratings at 25 °C. They fall as the box gets hot, so the 1.1x margin is thin.
