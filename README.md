# PanTiltLight

A remote-aimed auxiliary light for a car. The light sits on a pan/tilt head bolted to the hood (or roof, or front bumper). A thumb joystick in the cabin aims it. There's no cable between the two: each end has its own ESP32, and they talk over **ESP-NOW**, Espressif's direct peer-to-peer radio link. No Wi-Fi router or phone is involved.

```
   CABIN                                         HOOD
 ┌──────────────────────┐   ESP-NOW, 50 Hz   ┌───────────────────────────┐
 │  Joystick box        │  ───────────────►  │  Light unit               │
 │  ESP32 + 2-axis stick│   stick X/Y,       │  ESP32                    │
 │  + push button + LED │   aim on/off,      │  ├─ pan servo  (GT2 belt) │
 │                      │   light on/off     │  ├─ tilt servo (GT2 belt) │
 │  power: car USB port │  ◄───────────────  │  └─ light via MOSFET/relay│
 └──────────────────────┘   radio ACKs       │  power: fused 12 V tap    │
                                             └───────────────────────────┘
```

**Controls**

| Input | Action |
|---|---|
| Push stick | Moves the light. Farther from centre = faster. Let go and it stays where it is. |
| Short press of the stick | Turns aiming on or off. With aiming off, the head glides back to home (straight ahead). |
| Hold the stick down ~1 s | Turns the light on or off. |

**Status LEDs**

| LED | Fast blink (5 Hz) | Slow blink (1 Hz) | Solid |
|---|---|---|---|
| Green LED, joystick box | No link to the light unit | Linked, aiming off | Linked, aiming on |
| Blue on-board LED, light unit | No link to the joystick box | — | Linked |

---

## Repository layout

```
Code/                    PlatformIO project for BOTH boards (open this folder in VS Code)
  platformio.ini         two environments: "joystick" and "light"
  include/Config.h       pins, MAC addresses, speeds, limits, failsafe options  ← tune here
  include/LinkProtocol.h the radio packet format (shared by both boards)
  include/Radio.h        ESP-NOW setup shared by both boards
  src/joystick/main.cpp  firmware for the joystick box
  src/light/main.cpp     firmware for the light unit
  MainArduinoCode.ino    old one-axis joystick test sketch (not built by PlatformIO)
Electronics/             KiCad wiring schematic (a wiring reference; there is no PCB)
Solidworks/              mechanical CAD: base, cover, hood mount, pulleys, controller box
Other/                   build notes, setup notes, photos
docs/ENGINEERING_ANALYSIS.md   heat, surge, vibration and torque checks (script in Analysis/)
BOM.csv                  what you have and what to buy, with prices
```

> The firmware used to live in two separate PlatformIO projects in OneDrive (`JoystickESP`, `ServoESP`). Those originals were left untouched. `Code/` replaces both of them, and the new firmware adds the safety behaviour described below.

---

## Hardware

### Bill of materials (as currently planned)

Prices, links and what you already own are in [BOM.csv](BOM.csv).

| Part | Where | Notes |
|---|---|---|
| ESP32 DevKit V1 (USB-C) ×2 | one per end | |
| 2-axis analog thumb joystick (B103348) with push button | cabin | Powered from **3.3 V**, never 5 V (see audit) |
| Green LED + 220 Ω resistor | cabin | status LED |
| MG996R servo ×2 *or* DS3218MG ×2 | hood | The notes list MG996R. The CAD uses DS3218MG 270°. Set the pulse range in `Config.h` to match whichever you fit. |
| GT2 pulleys and belt, radial bearings | hood | belt drive for pan and tilt |
| LM2596 buck converter | hood | See the audit: this is too small to run both servos *and* the ESP32 |
| Logic-level N-MOSFET (IRLIZ44N in the schematic) | hood | switches the light |
| Automotive in-line fuse, fuse-box tap | under hood | 2013 Honda Pilot tap circuit, rated 120 W / 10 A |
| Auxiliary LED light | hood | |
| WAGO 221 lever connectors | both | ground and power distribution |
| 9 V battery + LM2596 | cabin | the current plan. Car USB power is recommended instead (see audit). |

### Wiring: joystick box

| From | To | Notes |
|---|---|---|
| Joystick GND | ESP32 GND | |
| Joystick +5V pin | ESP32 **3V3** | The pin is printed "+5V" but it must go to 3.3 V |
| Joystick VRx | GPIO 34 | ADC1, input-only: correct |
| Joystick VRy | GPIO 35 | ADC1, input-only: correct |
| Joystick SW | GPIO 27 | internal pull-up, so no resistor is needed |
| GPIO 14 → 220 Ω → LED anode | LED cathode → GND | |
| Power | ESP32 USB-C from a car USB port (recommended), or 5.0 V from the buck into VIN | |

### Wiring: light unit

| From | To | Notes |
|---|---|---|
| Car 12 V (fuse tap) | **fuse first**, then everything else | |
| Fused 12 V | servo buck IN+, ESP32 buck IN+, light + | |
| Car ground (chassis) | ground WAGO | |
| Servo buck OUT (6.0 V) | both servo red wires | |
| ESP32 buck OUT (5.0 V) | ESP32 VIN | Or share the servo buck. Read audit item 3 first. |
| Pan servo signal | GPIO 12 | GPIO 25 is better: see audit item 7 |
| Tilt servo signal | GPIO 13 | |
| GPIO 27 → 100 Ω → MOSFET gate | 10 kΩ from gate to GND | |
| Light − | MOSFET drain | |
| MOSFET source | ground | |
| All grounds | one common ground WAGO | |

**Set each buck converter's output with a multimeter *before* you connect anything to it.** LM2596 modules often ship with the output turned all the way up, close to the input voltage. That much on the ESP32's VIN will destroy it.

---

## Flashing the firmware

### One-time setup

1. Install [VS Code](https://code.visualstudio.com/) and the **PlatformIO IDE** extension.
2. In VS Code, use **File → Open Folder** and open the **`Code`** folder of this repo (the folder that contains `platformio.ini`).
3. If Windows doesn't show a COM port when you plug in a board, install the USB-serial driver for the chip on your board. That's usually **CP210x**, sometimes **CH340**; the chip is printed next to the USB port.

### Flash a board

1. Plug in **one** board.
2. At the bottom of VS Code, click the environment picker (it shows `Default` or `env:...`) and choose **`env:light`** or **`env:joystick`**.
3. Click **→ Upload** (the arrow in the bottom bar).
4. Click the **plug icon** (Serial Monitor) to watch it run at 115200 baud.

From a terminal in `Code/`, the same thing is:

```powershell
pio run -e light -t upload
```

```powershell
pio run -e joystick -t upload
```

```powershell
pio device monitor
```

If both boards are plugged in at once, uncomment `upload_port` / `monitor_port` under each environment in `platformio.ini`. Set each one to that board's COM port, which you can find in Device Manager → Ports (COM & LPT).

If an upload stalls at `Connecting........`, hold the **BOOT** button on the ESP32 until the upload starts.

### First-time pairing (MAC addresses)

Each board only accepts radio packets from the other board's address.

1. Flash **`light`**. Open the monitor and copy the line `My MAC: XX:XX:...`.
2. Put that address in `LIGHT_UNIT_MAC` in `Code/include/Config.h`.
3. Flash **`joystick`**. Open the monitor and copy its `My MAC:` line into `JOYSTICK_MAC`.
4. Flash **`light`** again so it picks up the joystick's address.

If `JOYSTICK_MAC` is left as all zeros, the light unit accepts packets from any sender. That's fine on the bench, but fill it in before the unit goes on the car.

### First-time tuning (in `Config.h`)

- **Soft limits** (`PAN_MIN_DEG` … `TILT_MAX_DEG`). With the head assembled, aim it slowly and watch the angles printed on the monitor. Set the limits a few degrees short of anything the head could hit, and short of any position that winds up its wires. A servo pushing against a hard stop draws its full stall current and burns out.
- **Servo type.** For MG996R, use 500–2400 µs over 180°. For DS3218MG 270°, use 500–2500 µs over 270°.
- **Direction.** If the light moves the wrong way, flip `JOY_INVERT_X` / `JOY_INVERT_Y`.
- **Feel.** Tune `MAX_SPEED_DEG_S`, `JOY_DEADBAND` and `STICK_SMOOTHING`.

**Changing the packet format.** If you change `LinkProtocol.h`, bump `LINK_VERSION` and re-flash **both** boards. A board on the old version rejects every packet, which the other side treats as a lost link. That's safe, but nothing will work until both match.

---

## What happens when something disconnects

The old firmware had a dangerous bug. If the joystick box lost power or went out of range while the stick was pushed, the light unit kept using the last stick position it had received, forever. With rate control, that meant the head kept turning until it hit its limit. The new firmware tracks when it last received a valid packet and stops acting on stale data.

| Failure | What the light unit does | What you see |
|---|---|---|
| Joystick box loses power, its battery dies, it crashes, or it goes out of range | Within **0.3 s**: the servos **hold their current position** (no sudden move) and the light **turns off**\* | Blue LED blinks fast. Green LED is off or blinking fast. |
| The link comes back | Normal control resumes. The light **stays off** until you hold the button again, so it never turns itself back on. | LEDs return to normal |
| Light unit loses power | The light goes off (the gate pull-down holds the MOSFET off). The servos go limp. | Green LED blinks fast |
| Light unit power returns | The servos go to home and the light stays off | |
| Either ESP32's code freezes | A watchdog reboots it within ~5 s. During the freeze the servos hold their last position and the light stays as it was. After the reboot the light is off. | Serial log: `Reset reason: watchdog` |
| Supply voltage sags (servos stalling, weak buck, dying battery) | The ESP32's brownout detector resets it. The head returns to home. | Serial log: `Reset reason: BROWNOUT`. Fix the power supply (audit item 3). |
| Another ESP-NOW device, or a board with mismatched firmware | Its packets are rejected (wrong sender address, wrong size, wrong magic number or version) | `rejected=` count rises on the monitor |
| Joystick wire unplugged at the box | **Not detected.** A floating analog pin reads random values. The boot calibration prints a warning if the stick reads off-centre at power-up, but a wire that falls out while driving makes the light wander while aiming is on. | Use a locking connector. Short-press to turn aiming off. |

\* `LIGHT_OFF_ON_LINK_LOSS` in `Config.h` controls the light's behaviour. Off is the default: a light you can't turn off is the worse failure on a public road. Set it to `false` if you'd rather keep the light on when the link drops on a trail.

---

## Electronics audit

Ranked by how much each item matters. Items 1–4 should be fixed before the unit goes on the car.

### 1. The light MOSFET is wired incorrectly, so nothing switches the light

As drawn, the MOSFET's **gate** connects to the light's negative terminal, the **drain** goes to ground, and the **source** connects to nothing. No ESP32 pin drives it. A low-side switch should be wired like this:

```
Fused +12 V ──► Light + ;  Light − ──► Drain
Source ──► Ground
ESP32 GPIO 27 ──► 100 Ω ──► Gate ;  10 kΩ from Gate to Source (keeps the light OFF while the ESP32 boots or is unplugged)
```

**Part choice:** the notes say **IRFZ44N** and the schematic says **IRLIZ44N**, which are different parts. The IRFZ44N isn't a logic-level part: at the ESP32's 3.3 V it barely turns on, runs hot, and can fail. The IRLIZ44N/IRLZ44N is logic-level, but it's specified at 4–5 V on the gate, so at 3.3 V it's only adequate for a few amps. Two better options:

- **Most robust:** most off-road lights come with a relay harness. Keep the 30/40 A automotive relay and let a small logic-level MOSFET (for example a 2N7000 or AO3400) switch the relay coil, with a flyback diode across the coil. The relay carries the light current. The ESP32 only switches about 150 mA.
- **Direct:** use a MOSFET rated at a 2.5–3.3 V gate, such as the **IRLB8721**, on a small heatsink.

### 2. The buck converter on the hood is on the unfused side of the fuse

In the schematic, the hood buck converter's input connects to the battery side of F1. Only the light is protected. A short in the buck, a servo or a pinched wire would be fed straight from the car battery. **Put the fuse first, at the fuse-box tap, before anything branches off.** Size it for the light plus both servos. For example, a 36 W light plus both servos stalled draws about 5.5 A, so a 7.5 A fuse. Stay under the tap's 10 A rating.

### 3. One LM2596 can't run two servos and the ESP32

An MG996R draws up to **~2.5 A at stall**, and each one draws a spike every time it starts moving. Two servos come to 5 A or more. A typical LM2596 module manages **~2 A continuously** (3 A is the chip's peak rating with ideal cooling). The ESP32 shares that rail, so when both servos start together, or the wind pushes on the head, the voltage dips and the ESP32 browns out and reboots. Fixes, best first:

- Use a dedicated servo supply rated **≥5 A at 6 V**: an XL4015-based 5 A buck, or an RC-hobby UBEC (5–10 A). Keep the LM2596 for the ESP32 alone.
- Put **1000–2200 µF** of low-ESR capacitance across the servo power, close to the servos.
- The firmware prints `Reset reason: BROWNOUT` at boot when this happens, so you can confirm the problem and the fix.

Also note that **the servo buck's OUT− (V_out_neg) connects to nothing** in the schematic. On LM2596 modules IN− and OUT− are the same copper, so it works, but run it to the ground WAGO anyway.

### 4. Car power is noisy, so protect the electronics

A running car sits at 13.8–14.4 V. Cranking dips it, and load-dump spikes can briefly reach 40 V or more. The LM2596 is rated to 40 V input. On the feed to the electronics (not the light), add:

- a **TVS diode** across the 12 V feed after the fuse, an **SM8S24A**. Small parts such as the 1.5KE24A and SMBJ24A are not enough: a load dump can last 0.4 s and puts about 40 times their rated energy into them ([numbers](docs/ENGINEERING_ANALYSIS.md));
- **reverse-polarity protection**, for example a Schottky diode in series (such as an SS54). It costs about 0.4 V, which the buck doesn't care about.

### 5. The 9 V battery is a poor power source for the joystick box

An ESP32 with its radio on draws about 80–150 mA. A 9 V battery holds about 500 mAh, so it lasts only a few hours, and its voltage sags as it drains. **Power the joystick box from a car USB port into the ESP32's USB-C socket.** That removes the 9 V battery *and* the cabin buck converter entirely. If the box browns out anyway, the light unit's failsafe handles it.

### 6. The status LED is drawn backwards

The schematic has GND → 220 Ω → LED **anode**, and the LED **cathode** → GPIO 14. As drawn, the LED can never light. Use GPIO 14 → 220 Ω → anode, cathode → GND (the firmware drives the pin HIGH to light it). If the LED already works on your bench, the physical wiring is right and only the drawing needs fixing.

### 7. The servo pin assignments disagree, and one is a boot pin

- The schematic puts **Pan on D13 and Tilt on D12**. The code, both old and new, puts **Pan on 12 and Tilt on 13**. Pick one: swap the two signal wires, or swap `PAN_SERVO_PIN` / `TILT_SERVO_PIN` in `Config.h`.
- **GPIO 12 is a strapping pin.** If something holds it HIGH while the ESP32 powers up, the ESP32 sets its flash voltage wrong and won't boot. Most servos won't do that, but it's an avoidable risk. **Move that servo to GPIO 25** and change the constant.

### 8. Wiring that will survive a car

- **Dupont jumper wires and breadboard-style pins will vibrate loose.** Solder or crimp everything. Use locking connectors: JST-XH or similar inside the boxes, and a sealed automotive connector (Deutsch DT or Superseal) where the hood harness enters the light unit.
- Wire the light circuit in **16–18 AWG**. 22 AWG is fine for signals and the ESP32.
- Add strain relief everywhere a wire leaves a box, and use a grommet anywhere a wire passes through metal.

### 9. Heat and water on the hood

- A dark hood in summer sun gets well above **60 °C**, and PLA softens around 55–60 °C. A black box on a parked car reaches about 75–80 °C, which is also too hot for PETG (69 °C). Print every part that lives outside in **ASA**, in white or light grey if you can. A joystick box left on the dashboard needs ASA too.
- Water: the gaskets are a good start. Add a small breather vent (a Gore-style vent plug) so the enclosure doesn't pump in moist air as it heats and cools. Conformal-coat the light-unit ESP32 and the buck converters.
- At highway speed the wind puts a real load on the head. The servos hold against it only while they're powered. The GT2 belt reduction helps. If the head creeps, add more reduction or a friction or detent element.

### 10. Joystick power: correct, but the label is misleading

The joystick's supply is correctly wired to **3V3**. The text label next to it says "+5V". **Never** connect the joystick to 5 V: the ESP32's analog pins only tolerate 3.3 V. Fix the label so nobody "corrects" the wiring later. GPIO 34/35 are good choices because they're on ADC1. ADC2 pins stop working when the radio is on.

### 11. Schematic housekeeping (only matters if you ever make a PCB)

- Both buck converters have the same reference designator, `LM2596-Buck-Converter`. Rename them (for example U4, U5) so KiCad's ERC doesn't flag them.
- Several symbols have unrelated footprints assigned: the fuse as a PLCC-84, the battery as a QFN, the WAGO connectors as the ESP32 module. These are harmless for a wiring diagram.
- `ElectronicSchematic.kicad_pcb` is empty.

### 12. Radio range

The two boards sit only a couple of metres apart, but car body metal and the engine are in between. Watch the `ok=` / `fail=` counters on the joystick box's serial monitor with everything installed. If the link drops, use an **ESP32-WROOM-32U** board, which has a u.FL connector for an external antenna, on the hood unit, and keep its antenna clear of metal.

---

## Bench test before it goes on the car

1. Power the light unit from a bench supply set to 13.8 V with a fuse. Check the 5 V and 6 V rails with a meter before you connect the ESP32 and the servos.
2. Flash both boards and pair them. Check that the green LED blinks slowly (linked).
3. Short-press, then sweep the stick. The head moves smoothly and stops at the soft limits.
4. Hold the button. The light toggles.
5. **Pull the joystick box's power while holding the stick over.** The head must stop within about 0.3 s and the light must turn off.
6. Power the joystick box again. The link resumes and the light stays off.
7. Stall both servos by hand for a moment. Then check the light unit's serial log for `BROWNOUT`. If it's there, fix the power supply (audit item 3).
8. Run it for 30 minutes and feel the buck converters and the MOSFET. If they're too hot to touch, they need a heatsink or a bigger part.

---

## Legal note

In most US states, auxiliary and off-road lights must be **off, and often covered, on public roads**. A movable, aimable light is also more likely to dazzle oncoming drivers. Check your state's rules before using it on the street.
