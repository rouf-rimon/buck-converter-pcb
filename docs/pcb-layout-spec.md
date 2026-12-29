# PCB layout specification — KiCad-ready

> Layout **specification**, written so the board can be captured in
> KiCad without re-deriving decisions. No PCB has been fabricated yet;
> DRC numbers below are the rules to enter, not a claim of a routed
> board. Board: 60 × 40 mm, 4-layer, components on top, screw
> terminals for 24 V in / 5 V out.

## Stackup

| Layer | Function | Copper |
|-------|----------|--------|
| L1 (top) | Power stage, switch node, components | 2 oz (70 µm) |
| L2 | **Solid ground plane** — no splits under the power stage | 1 oz |
| L3 | Power pours (VIN, VOUT), low-speed routing | 1 oz |
| L4 (bottom) | Ground pour + feedback/compensation routing | 2 oz |

1.6 mm total, FR-4, ENIG or HASL-lead-free. The unbroken L2 ground
directly under L1 gives every switching current a tight return path
and keeps loop inductance — hence switch-node ringing and EMI — low.
2 oz outer copper is for current spreading and heat, not ampacity:
3 A needs only ~1 mm of 1 oz track for a 10 °C rise; pours are used
everywhere in the power path anyway.

## Placement (in priority order)

1. **Hot loop first:** input MLCCs → high-side FET → low-side FET →
   back to input MLCCs. This loop carries the full pulsed current at
   400 kHz; its area sets ringing/EMI. Target: loop perimeter < 20 mm,
   MLCCs within 2 mm of the FETs, no vias in the loop if avoidable.
2. Controller adjacent to the FETs, gate-drive traces short and
   paired with their Kelvin source returns.
3. Inductor at the switch node, output caps immediately after it;
   output terminal after the caps (load current must not cross the
   feedback sense point).
4. Feedback divider and compensation next to the controller FB/COMP
   pins, away from the switch node and inductor.
5. Input protection chain (fuse → reverse-polarity FET → TVS → bulk
   cap) along the input edge, in current-flow order.

## Routing rules

- **Switch node (SW):** copper only as large as current + heat need.
  Every extra mm² is a capacitor plate radiating at 400 kHz with
  ~24 V / 10 ns edges. No SW pour on L3/L4, keep SW away from FB.
- **Gate loops:** HS gate + bootstrap loop and LS gate loop routed as
  tight pairs over the L2 ground; gate resistors (0–10 Ω, fit-optional
  for ringing tuning) at the FET gate pins.
- **Kelvin sensing:** FB divider senses VOUT at the output-capacitor
  terminals via its own thin trace pair (sense + ground sense), not
  from the output pour — 3 A × pour resistance is regulation error.
  Current-sense resistor (if fitted) gets Kelvin taps to the
  controller sense pins, routed as a differential pair.
- **Grounding:** single solid ground; controller analog ground joins
  at one point near the low-side FET source / input cap ground.
  No ground splits — current-mode control at 400 kHz wants the plane.
- **Thermal:** exposed pads of both FETs and the controller soldered
  to L1 pours with a thermal-via array (0.3 mm drill, ~1 mm grid,
  tented/filled to avoid solder wicking) into L2/L4 ground. This is
  what justifies the RthJA ≈ 40 °C/W used in the thermal estimate;
  without the vias that number is fiction.
- **Stitching:** ground stitching vias around the board edge and
  around the power stage, ~5 mm pitch, to tie L2/L4 pours.
- **Creepage/clearance:** 24 V SELV bus, but designed conservatively:
  ≥ 0.5 mm clearance on VIN/SW nets, ≥ 1 mm from VIN to SELV-side
  low-voltage nets at the terminals, no copper under the inductor
  keep-out if the selected part requires it. (Final check against
  IEC 62368-1 / 60664 for the end application is a compliance task,
  not claimed here.)

## KiCad net classes (enter these)

| Net class | Nets | Track width | Clearance | Via |
|-----------|------|-------------|-----------|-----|
| POWER | VIN, VOUT, GND pours | 1.0 mm min (pours preferred) | 0.30 mm | 0.6/0.3 mm |
| SW | switch node | 1.0 mm (pour, minimal area) | 0.30 mm | avoid |
| GATE | gate drives, bootstrap | 0.30 mm | 0.20 mm | 0.45/0.25 mm |
| SENSE | FB, COMP, current sense, SS, EN | 0.20 mm | 0.20 mm | 0.45/0.25 mm |
| Default | everything else | 0.25 mm | 0.20 mm | 0.45/0.25 mm |

## Testability (designed in, not added later)

- Test points: VIN, SW (with ground loop point beside it for a
  low-inductance scope probe spring), VOUT, FB, COMP, EN, GND ×3.
- 0 Ω links / solder jumpers: FB divider top (loop-injection point
  for Bode measurement with a network analyser), gate resistors.
- Silkscreen: polarity, pin-1 marks, board rev + date, "24 V IN /
  5 V 3 A OUT" at terminals, high-current path marking.
- Fiducials ×3 for assembly; 4× M3 mounting holes with ground
  connection option (solder-jumper selectable chassis tie).

## Manufacturing notes

- JLCPCB/PCBWay-class 4-layer process is sufficient; specify 2 oz
  outer copper explicitly (not default).
- Panelisation not needed at prototype quantity (5 pcs).
- Assembly: all SMT except terminals; hand-solderable package sizes
  (0402 minimum avoided — 0603 passives) for rework during bring-up.
