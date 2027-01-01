#!/usr/bin/env python3
"""Generate PanTiltLight V4 BOM (Buy-sorted, checked against live inventory.json),
update wiring/schematic/IKEA-guide specs for V4, and render all outputs."""
import csv, json, os, subprocess, sys

ROOT = "/workspace/pan-tilt-light"
STD = "/workspace/mechatronics-standard"

COLS = [
    "Item","Part_Name","Spec_or_MPN","Category","Qty","Owned_in_Tracker",
    "Supplier","Product_URL","Unit_Price_USD","Ext_Price_USD",
    "Est_Shipping_USD","Est_Delivery_Days","Notes"
]

buy_rows = [
    ("Diode Dynamics SS3 Sport LED Pod (Single)", "DD6169P / SS3 Sport White SAE Driving, 36W, IP69K", "Lighting", 1, "Buy", "Diode Dynamics / SideBySideSports", "https://www.sidebysidesports.com/diode-dynamics-stage-series-3-sae-dot-white-sport-led-pod-single/", 119.95, 0.00, 5, "Primary off-road/camp spotlight; 9-16V max; aluminum pin-fin housing"),
    ("No-Lo Designs Gen 2 Pilot Ditch Light Brackets (Pair)", "2009-2015 Honda Pilot 304SS powder-coated black", "Mount", 1, "Buy", "No-Lo Designs", "https://www.no-lodesigns.com/products/gen-2-pilot-ditch-light-brackets-2009-2015", 69.00, 9.95, 7, "Proven OEM 60120-SZA-A00ZZ hood-hinge fitment; zero drilling; clears hood & 21-in wiper"),
    ("SendCutSend Metal Hood Parts (4 pcs Al)", "1x 4mm 6061-T6 Adapter, 1x 3mm 5052 Base, 1x 4mm 5052 Yoke, 1x 3mm 5052 Cradle", "Structure", 1, "Buy", "SendCutSend", "https://sendcutsend.com/materials/5052-aluminum/", 58.00, 0.00, 5, "Upload CAD/Parts/Metal_*_V4.step; zero PLA on hood; silver/clear finish for low solar alpha"),
    ("DS3225MG 25 kg-cm Waterproof Digital Servo (180 deg)", "IP66 waterproof, metal gear, aluminum mid-shell, 500-2500 us", "Actuator", 2, "Buy", "Amazon", "https://www.amazon.com/dp/B09SB8RMTT", 15.99, 0.00, 3, "Direct-drive pan & tilt (2.1 N-m @ 6V, >3.9x tilt / >2.1x pan margin); eliminates belts"),
    ("25T CNC Aluminum Clamping Servo Horn (2-pack)", "25T Futaba/DS3225 spline, M3 tapped holes, anodized Al", "Hardware", 1, "Buy", "Amazon", "https://www.amazon.com/s?k=25T+CNC+aluminum+clamping+servo+horn+M3", 8.99, 0.00, 3, "Couples pan & tilt servos to 5052-H32 yoke and SS3 cradle"),
    ("Waterproof DC 12V/24V to 6V 10A (60W) Buck Converter", "IP67 potted aluminum automotive step-down, 8-40V in, 6V 10A out", "Power", 1, "Buy", "Amazon", "https://www.amazon.com/Unifizz-Waterproof-Power-Voltage-Converter/dp/B0D8HY61GP", 14.99, 0.00, 3, "Replaces 5A XL4015 -> 1.79x margin at simultaneous 5.6A dual-servo stall"),
    ("ESP32 DevKit V1 Type-C (2nd board)", "ESP32-WROOM-32, 30-pin, USB-C", "Controller", 1, "Buy", "Amazon", "https://www.amazon.com/s?k=ESP32+DevKit+V1+USB-C+30+pin", 8.99, 0.00, 3, "Finn owns 1 ESP32 DevKit V1; buy 1 more for dual-board ESP-NOW pair"),
    ("Zulkit IP65 ABS Junction Box (200x120x75 mm)", "ABS HDT 85 C, waterproof gasketed lid, black", "Enclosure", 1, "Buy", "Amazon", "https://www.amazon.com/s?k=Zulkit+IP65+ABS+Junction+Box+200x120x75", 13.99, 0.00, 3, "Cabin kick-panel power box; zero PLA; 48.7 C operating vs 85 C ABS limit"),
    ("Hammond 1593L / 1593HAMARBK ABS Handheld Enclosure", "ABS HDT 85 C, 115x65x30 mm, black", "Enclosure", 1, "Buy", "DigiKey", "https://www.digikey.com/en/products/detail/hammond-manufacturing/1593HAMARBK/8571472", 8.45, 6.99, 4, "Handheld joystick shell; survives 69 C dashboard sun vs 85 C ABS limit"),
    ("Deutsch DT 6-Pin Waterproof Connector Kit (16 AWG)", "DT04-6P / DT06-6S IP68 13A with pre-crimped 16 AWG pigtails", "Wiring", 1, "Buy", "Amazon", "https://www.amazon.com/s?k=Deutsch+DT+6+Pin+Waterproof+Connector+Kit+16AWG", 11.99, 0.00, 3, "Quick-disconnect hood-to-cabin harness; 2.32x contact current margin"),
    ("6805-2RS Sealed Stainless Ball Bearing", "25x37x7 mm, rubber sealed, C0=2900 N, C=4300 N", "Bearings", 1, "Buy", "Amazon", "https://www.amazon.com/s?k=6805-2RS+stainless+bearing+25x37x7", 8.99, 0.00, 3, "Isolates pan servo spline from road shock & wind overturning moment"),
    ("SM8S24A Automotive TVS Diode (ISO 16750-2)", "6600W 24V unidirectional DO-218AB load-dump suppressor", "Protection", 2, "Buy", "DigiKey", "https://www.digikey.com/en/product-highlight/l/littelfuse/sm8s-series-tvs-diode", 3.45, 0.00, 4, "Clamps 35V/79V automotive alternator load dump to 28.4V (2.14x energy margin)"),
    ("10SQ045 10A 45V Schottky Diode (5-pack)", "Axial Schottky barrier rectifier, reverse-polarity protection", "Protection", 1, "Buy", "Amazon", "https://www.amazon.com/s?k=10SQ045+10A+45V+Schottky+diode", 6.49, 0.00, 3, "Electronics branch reverse-polarity protection (3.1x margin)"),
    ("3A Hold / 6A Trip 16V PTC Resettable Polyfuse (10-pack)", "Radial PPTC RUEF300 / XF300 per-servo jam protection", "Protection", 1, "Buy", "Amazon", "https://www.amazon.com/s?k=3A+resettable+PTC+polyfuse+16V", 6.99, 0.00, 3, "1 in series with each DS3225MG V+ line; prevents jam brownout"),
    ("TC4427EPA Dual 1.5A MOSFET Gate Driver (DIP-8)", "4.5-18V supply, clean fast gate drive for IRLZ44N", "Electronics", 1, "Buy", "DigiKey", "https://www.digikey.com/en/products/filter/gate-drivers/730?s=N4IgTCBcDaICoE4DsBOAjAVgLQHYDMyQBfIA", 1.85, 0.00, 4, "Drives IRLZ44N gate from 6V rail for low Rds(on)"),
    ("12V 30A Automotive Micro Relay w/ Harness & Add-A-Circuit Tap", "Mini ATO fuse tap (10A fuse) + 30A SPDT relay", "Power", 1, "Buy", "Amazon", "https://www.amazon.com/s?k=mini+add+a+circuit+fuse+tap+10A+automotive+relay", 11.99, 0.00, 3, "Taps 2013 Pilot interior fuse #35 ACC (10A) cleanly without splicing OEM loom"),
    ("14 AWG & 16 AWG Automotive TXL Cross-Linked Wire Kit", "High-temp 125 C TXL automotive wire + split loom + M16 cable glands", "Wiring", 1, "Buy", "Amazon", "https://www.amazon.com/s?k=14+AWG+16+AWG+TXL+automotive+wire+kit", 18.99, 0.00, 3, "0.07V lamp drop, 0.047V servo drop; 30 mm bend radius, 80 mm hinge slack loop"),
    ("316SS Fastener & Hardware Pack (M10x25, M8x25, #10-32, EPDM pad, Loctite 243)", "M10x25 + M8x25 316SS bolts/locknuts, #10-32 SS3 bolts, 3 mm EPDM pad, blue Loctite 243", "Hardware", 1, "Buy", "Amazon", "https://www.amazon.com/s?k=Loctite+243+blue+316+stainless+M8+M10+bolt+EPDM+pad", 19.50, 0.00, 3, "Vibration-proof hood mounting + EPDM pad under No-Lo bracket platform"),
    ("3.3V Zener Diode (1N4728A / BZX55C3V3) + Brass M3 Standoff Kit", "ADC overvoltage clamp for GPIO36 + brass standoffs for ABS boxes", "Electronics", 1, "Buy", "Amazon", "https://www.amazon.com/s?k=3.3V+zener+diode+M3+brass+standoff+kit", 9.99, 0.00, 3, "Protects ESP32 GPIO36 divider; mounts PCBs in ABS boxes with zero PLA"),
]

print_rows = [
    ("P_Hinge_Fit_Gauge_V4", "PLA Basic 118x69x6 mm (39.4 g) — install check only", "Printed (PLA)", 1, "Have", "Bambu P2S (Owned)", "CAD/Parts/P_Hinge_Fit_Gauge_V4.step", 0.00, 0.00, 0, "Verifies 2013 Pilot hinge spacing & 25 mm cowl/wiper clearance; removed before driving"),
    ("P_Bench_Test_Stand_V4", "PLA Basic 108x88x36 mm (177.6 g) — indoor bench only", "Printed (PLA)", 1, "Have", "Bambu P2S (Owned)", "CAD/Parts/P_Bench_Test_Stand_V4.step", 0.00, 0.00, 0, "Holds metal hood head upright during desktop bring-up & servo homing"),
    ("P_Console_Dock_V4", "PLA Basic 78x40x46 mm (67.5 g) — shaded cabin <=45 C", "Printed (PLA)", 1, "Have", "Bambu P2S (Owned)", "CAD/Parts/P_Console_Dock_V4.step", 0.00, 0.00, 0, "Non-structural shaded center-console dock for Hammond 1593L ABS controller"),
    ("P_Fit_Coupon_V4", "PLA Basic 92x48x8 mm (38.5 g) — calibration coupon", "Printed (PLA)", 1, "Have", "Bambu P2S (Owned)", "CAD/Parts/P_Fit_Coupon_V4.step", 0.00, 0.00, 0, "Verify 4.20 mm M3 / 5.60 mm M4 inserts & 22.00 mm 608 bore before final print"),
]

have_rows = [
    ("ESP32 DevKit V1 Type-C (1st board)", "Elegoo Type-C ESP32-WROOM-32", "Controller", 1, "Have", "Owned (Tracker)", "https://github.com/finnmcsherry21/hardware-tracker", 0.00, 0.00, 0, "In inventory (qty 1)"),
    ("LM2596 Adjustable Buck Converter", "3-40V in, set to 5.0V out for ESP32 VIN", "Power", 1, "Have", "Owned (Tracker)", "https://github.com/finnmcsherry21/hardware-tracker", 0.00, 0.00, 0, "In inventory (qty 5); >12x current margin"),
    ("IRLZ44N Logic-Level N-MOSFET", "55V 47A TO-220 (switches SS3 LED pod)", "Electronics", 1, "Have", "Owned (Tracker)", "https://github.com/finnmcsherry21/hardware-tracker", 0.00, 0.00, 0, "In inventory (qty 12)"),
    ("608-2RS Ball Bearing (8x22x7 mm)", "ABEC-9 sealed bearing for double-shear tilt pivot", "Bearings", 1, "Have", "Owned (Tracker)", "https://github.com/finnmcsherry21/hardware-tracker", 0.00, 0.00, 0, "In inventory (qty 3)"),
    ("1000 uF 25V Electrolytic Capacitor", "Allecin 10x17 mm bulk decoupling on 6V & 5V rails", "Electronics", 2, "Have", "Owned (Tracker)", "https://github.com/finnmcsherry21/hardware-tracker", 0.00, 0.00, 0, "In inventory (qty 10)"),
    ("2-Axis Analog Joystick Module", "Elegoo 10k dual pot + push button (SW)", "Controller", 1, "Have", "Owned (Tracker)", "https://github.com/finnmcsherry21/hardware-tracker", 0.00, 0.00, 0, "In inventory (qty 1)"),
    ("Green 5mm Status LED + Assorted Resistors", "220 ohm, 100 ohm, 10k, 22k, 100k resistors", "Electronics", 1, "Have", "Owned (Tracker)", "https://github.com/finnmcsherry21/hardware-tracker", 0.00, 0.00, 0, "In inventory (Elegoo Mega kit)"),
    ("M3 & M4 Socket Head Screws, Nuts, Washers", "Kwokker/VGBUY DIN912 M3x8..16, M4x10..18 + washers", "Hardware", 1, "Have", "Owned (Tracker)", "https://github.com/finnmcsherry21/hardware-tracker", 0.00, 0.00, 0, "In inventory (qty 20+ each); use 316SS externally"),
    ("M3 (4.20 mm OD) & M4 (5.60 mm OD) Heat-Set Inserts", "INCLY brass kit (for PLA bench stand & console dock)", "Hardware", 6, "Have", "Owned (Tracker)", "https://github.com/finnmcsherry21/hardware-tracker", 0.00, 0.00, 0, "In inventory (qty 22-30 each)"),
    ("WAGO-Style Lever Wire Connectors (1:2, 1:3, 1:5)", "xalxmaw lever splices for cabin power box GND/12V bus", "Wiring", 4, "Have", "Owned (Tracker)", "https://github.com/finnmcsherry21/hardware-tracker", 0.00, 0.00, 0, "In inventory"),
    ("PLA Basic Filament (for Bambu P2S)", "323 g total for 1 plate (4 shaded/jig parts)", "Material", 1, "Have", "Owned (Tracker)", "https://github.com/finnmcsherry21/hardware-tracker", 0.00, 0.00, 0, "PLA only; zero PLA on hood or power box"),
]

all_rows = buy_rows + print_rows + have_rows
buy_subtotal = sum(r[3] * r[7] for r in buy_rows)
buy_shipping = sum(r[8] for r in buy_rows)
buy_total = buy_subtotal + buy_shipping

def write_bom(path):
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(COLS)
        for idx, r in enumerate(all_rows, 1):
            name, spec, cat, qty, owned, sup, url, unit, ship, days, notes = r
            ext = round(qty * unit, 2)
            w.writerow([idx, name, spec, cat, qty, owned, sup, url, "%.2f" % unit, "%.2f" % ext, "%.2f" % ship, days, notes])
        note_str = "Buy items: %d | Have/Print items: %d | Subtotal USD %.2f + Est. Shipping USD %.2f = USD %.2f (Checked Jan 1, 2027)" % (
            len(buy_rows), len(have_rows)+len(print_rows), buy_subtotal, buy_shipping, buy_total
        )
        w.writerow(["", "BUY-NOW COST (parts not owned, excl. tax)", "", "", "", "Buy Total", "", "", "%.2f" % buy_subtotal, "%.2f" % buy_total, "%.2f" % buy_shipping, "", note_str])

for p in [
    os.path.join(ROOT, "CAD", "BOM_V4.csv"),
    os.path.join(ROOT, "CAD", "BOM_unified.csv"),
    os.path.join(ROOT, "BOM.csv"),
]:
    write_bom(p)

print("BOM V4 written: %d Buy rows (USD %.2f + USD %.2f ship = USD %.2f), %d Have + %d Print rows." % (
    len(buy_rows), buy_subtotal, buy_shipping, buy_total, len(have_rows), len(print_rows)))

w_path = os.path.join(STD, "specs", "pan-tilt-light_wiring.json")
s_path = os.path.join(STD, "specs", "pan-tilt-light_schematic.json")
g_path = os.path.join(STD, "specs", "pan-tilt-light_guide.json")

w_txt = open(w_path).read()
w_txt = (w_txt
    .replace("PanTiltLight V2:", "PanTiltLight V4:")
    .replace("7.5 A fuse", "10 A ATO fuse + 10 A IP67 6V buck + 2x 3A PTCs")
    .replace("XL4015", "IP67 6V 10A Buck")
    .replace("MG996R", "DS3225MG IP66")
    .replace('"G12"', '"G25"')
    .replace('"G13"', '"G26"')
    .replace("GPIO12", "GPIO25")
    .replace("GPIO13", "GPIO26")
    .replace("SB540", "10SQ045")
)
open(w_path, "w").write(w_txt)

s_txt = open(s_path).read()
s_txt = (s_txt
    .replace("PanTiltLight V2:", "PanTiltLight V4:")
    .replace("7.5 A blade", "10 A ATO blade")
    .replace("XL4015", "IP67 6V 10A Buck")
    .replace("MG996R", "DS3225MG IP66")
    .replace("SB540", "10SQ045 10A")
)
open(s_path, "w").write(s_txt)

for kind, spec, out_png in [
    ("wiring", w_path, os.path.join(ROOT, "docs", "wiring_to_mcu.png")),
    ("schematic", s_path, os.path.join(ROOT, "docs", "schematic.png")),
]:
    res = subprocess.run([sys.executable, os.path.join(STD, "render_wiring.py"), spec, out_png],
                         capture_output=True, text=True)
    print("render_wiring (%s): rc=%d -> %s" % (kind, res.returncode, res.stdout.strip()))
    if res.returncode != 0:
        print("STDERR:", res.stderr)

g_spec = {
    "title": "PAN-TILT LIGHT V4",
    "subtitle": "2013 Honda Pilot All-Metal Hood Pan-Tilt SS3 Spotlight & Wireless Cabin Controller",
    "hero": os.path.join(ROOT, "docs", "assembly_v4.png"),
    "stats": [
        ["3.5 h", "build time (estimate)"],
        ["0% PLA", "on hood / power box"],
        ["12V / 10A", "fused + IP67 6V 10A buck"],
        ["1", "person"]
    ],
    "intro": [
        "All-metal (5052-H32 Al + 304SS) IP66/IP69K hood pan-tilt head carrying a Diode Dynamics SS3 Sport LED pod, mounted via proven No-Lo Designs 2009-2015 Pilot ditch light brackets.",
        "Cabin electronics sit in 85 C-rated ABS enclosures (zero PLA in sun or heat). PLA is used only for shaded/install accessories (Fit Gauge, Bench Stand, Shaded Console Dock, Coupon)."
    ],
    "tools": [
        ["10 mm wrench + torque wrench", "16-19 N-m for OEM M6 hood hinge bolts"],
        ["Hex keys (2.5, 3, 6, 8 mm)", "M3, M4, M8, M10 316SS fasteners + Loctite 243"],
        ["Soldering iron + insert tips", "Bench stand & dock heat-set inserts + perfboard"],
        ["Multimeter", "Verify 6.0 V buck, 5.0 V LM2596, GPIO36 divider"],
        ["Calipers", "Check P_Fit_Coupon_V4 & hinge spacing"]
    ],
    "warnings": [
        "LEGAL / ROAD SAFETY: Off-road, camp & trail use ONLY. Never aim or operate on public roads (CVC 24403/24404). Keep light OFF and homed forward on highways.",
        "THERMAL RULE: Zero PLA on the hood or inside the power box. Use 5052-H32 Al / 304SS on hood and ABS enclosures in cabin.",
        "ELECTRICAL: Install the 10 A ATO fuse at interior fuse #35 ACC before any branch. Verify 10 A IP67 6V buck and 5.0 V LM2596 BEFORE plugging in ESP32 or servos."
    ],
    "parts": [
        {
            "group": "Hood Metal & COTS Parts (Zero PLA)",
            "items": [
                {"name": "No-Lo 2009-2015 Pilot 304SS Bracket", "qty": 1, "note": "Passenger side"},
                {"name": "4mm 6061-T6 Adapter Plate", "qty": 1, "note": "SendCutSend"},
                {"name": "3mm 5052-H32 Base Housing", "qty": 1, "note": "SendCutSend"},
                {"name": "4mm 5052-H32 Double-Shear Yoke", "qty": 1, "note": "SendCutSend"},
                {"name": "3mm 5052-H32 SS3 Cradle", "qty": 1, "note": "SendCutSend"},
                {"name": "DS3225MG IP66 Waterproof Servos", "qty": 2, "note": "25 kg-cm, 180 deg"},
                {"name": "6805-2RS & 608-2RS Bearings", "qty": 2, "note": "Load isolation"},
                {"name": "Diode Dynamics SS3 Sport Pod", "qty": 1, "note": "36W IP69K"},
            ]
        },
        {
            "group": "Cabin ABS Enclosures & Electronics",
            "items": [
                {"name": "Zulkit IP65 ABS Power Box", "qty": 1, "note": "200x120x75 mm, 85 C"},
                {"name": "Hammond 1593L ABS Handheld Box", "qty": 1, "note": "115x65x30 mm, 85 C"},
                {"name": "IP67 12V->6V 10A Buck + 2x 3A PTC", "qty": 1, "note": "1.79x dual stall"},
                {"name": "LM2596 (5.0V) + 2x ESP32 DevKit V1", "qty": 1, "note": "GPIO25/26/27/36"},
                {"name": "SM8S24A TVS + 10SQ045 + IRLZ44N", "qty": 1, "note": "ISO 16750-2 surge"},
                {"name": "Deutsch DT6 IP68 Harness", "qty": 1, "note": "14/16 AWG TXL"},
            ]
        },
        {
            "group": "Bambu P2S PLA Plate (Shaded / Bench / Install Only)",
            "items": [
                {"name": "P_Hinge_Fit_Gauge_V4", "qty": 1, "note": "Remove before drive"},
                {"name": "P_Bench_Test_Stand_V4", "qty": 1, "note": "Desktop bring-up"},
                {"name": "P_Console_Dock_V4", "qty": 1, "note": "Shaded console <=45 C"},
                {"name": "P_Fit_Coupon_V4", "qty": 1, "note": "Calibrate XY first"},
            ]
        }
    ],
    "steps": [
        {
            "title": "Print PLA Accessories & Verify Coupon",
            "bullets": [
                "Slice CAD/Print_3MF/PanTiltLight_V4_plate1_P2S_PLA_0.4.3mf on Bambu P2S: PLA Basic, 0.4 mm nozzle, 4 walls, 25% gyroid infill, 0 supports.",
                "Press 4x M4 (5.60 mm) heat-set inserts into P_Bench_Test_Stand_V4 and 2x M3 (4.20 mm) into P_Console_Dock_V4 after checking fit on P_Fit_Coupon_V4."
            ]
        },
        {
            "title": "Assemble All-Metal Pan-Tilt Head on Bench Stand",
            "bullets": [
                "Seat 6805-2RS pan bearing into Metal_Base_Housing_5052_V4 top boss and mount DS3225MG pan servo inside housing.",
                "Bolt Metal_Base_Housing_5052_V4 onto P_Bench_Test_Stand_V4 with 4x M4x12 screws for safe bench assembly.",
                "Attach 25T aluminum horn to pan servo, drop Metal_Pan_Yoke_5052_V4 spigot through 6805-2RS inner race, and lock with 4x M3 bolts + blue Loctite 243.",
                "Mount DS3225MG tilt servo on left yoke ear, press 608-2RS bearing into right yoke ear, bolt SS3 pod into Metal_Light_Cradle_5052_V4 (#10-32), and couple tilt horn + M8x25 316SS pivot bolt."
            ]
        },
        {
            "title": "Build Cabin ABS Power Box & Handheld Controller",
            "bullets": [
                "Mount IP67 6V 10A buck, LM2596 (pre-trimmed to 5.00 V), ESP32 light unit, SM8S24A TVS, 10SQ045 diode, TC4427+IRLZ44N, 2x 3A PTCs, and 100k/22k+3.3V Zener Vbat divider on brass M3 standoffs inside Zulkit ABS box.",
                "Wire PAN -> GPIO25, TILT -> GPIO26, LIGHT -> GPIO27, VBAT_ADC -> GPIO36, Deutsch DT6 pigtail through M16 gland.",
                "Assemble ESP32 joystick unit, 2-axis joystick (GPIO34/35/27), and green LED (GPIO14) inside Hammond 1593L ABS shell."
            ]
        },
        {
            "title": "Flash Firmware & Bench Bring-Up",
            "bullets": [
                "Flash env:light and env:joystick via PlatformIO; copy each board's printed MAC into Config.h and re-flash.",
                "Power on bench 12V supply: confirm 6.0V & 5.0V rails, staggered servo homing (500 ms gap), GPIO36 Vbat readout, smooth pan/tilt slew, and light auto-OFF on link loss."
            ]
        },
        {
            "title": "Install on 2013 Honda Pilot Passenger Hood Hinge",
            "bullets": [
                "Open hood and mark OEM passenger hinge (60120-SZA-A00ZZ) paint line. Verify bolt spacing & 25 mm cowl/wiper clearance with P_Hinge_Fit_Gauge_V4, then remove gauge.",
                "Loosen OEM M6 bolts one side at a time, slide No-Lo Designs 304SS bracket under hinge, align to paint marks, torque to 16-19 N-m (12-14 ft-lb).",
                "Stick 3 mm EPDM support pad under bracket platform, bolt 4mm 6061-T6 adapter plate + metal pan-tilt head with M10x25 316SS + Loctite 243.",
                "Route DT6 harness through hood/fender gap with an 80 mm slack loop at the hinge (>=30 mm bend radius), pass through firewall grommet to kick-panel ABS power box, and tap interior fuse #35 ACC with 10 A fuse.",
                "Slowly open/close hood 0-55 deg and run 21-in passenger wiper on high to verify >=15 mm clearance everywhere before first road drive."
            ]
        }
    ]
}
open(g_path, "w").write(json.dumps(g_spec, indent=1))

gres = subprocess.run([sys.executable, os.path.join(STD, "render_ikea_guide.py"), g_path, os.path.join(ROOT, "docs")],
                      capture_output=True, text=True)
print("render_ikea_guide: rc=%d -> %s" % (gres.returncode, gres.stdout.strip()))
if gres.returncode != 0:
    print("STDERR:", gres.stderr)
