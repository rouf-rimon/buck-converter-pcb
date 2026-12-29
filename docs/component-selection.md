# Component selection — 24 V → 5 V / 3 A synchronous buck

> Design-phase document. Values below are the **selection requirements**
> the simulation in `simulation/buck_design.py` was run with, plus the
> part classes that meet them. Exact orderable part numbers, pin
> equations (frequency-set, compensation, current-sense) and derating
> curves must be frozen against the current manufacturer datasheets at
> schematic capture — that step is listed in the roadmap, not claimed
> as done.

## Specification driving the selection

| Parameter | Value | Why |
|-----------|-------|-----|
| Input | 24 V nominal, 18–32 V continuous | Industrial 24 V bus (PLC/sensor supply), ± tolerance + sag |
| Output | 5.0 V / 3 A (15 W) | Logic / USB-class rail from a 24 V cabinet supply |
| Switching frequency | 400 kHz | Balance: small magnetics vs switching loss (see below) |
| Output ripple | < 25 mV pp (0.5 %) | Comfortable for digital loads without post-regulation |
| Load transient | 1.5 ↔ 3 A step, < 150 mV deviation | Typical digital load burst |
| Efficiency target | ≥ 92 % at full load | Thermal headroom in a closed cabinet |
| Ambient | 50 °C design, checked at 70 °C | Control-cabinet environment |

## Topology choice

**Synchronous buck, peak current-mode control, external MOSFETs.**

- At D ≈ 0.21 the low-side device conducts 79 % of the period. A
  Schottky freewheel diode would drop ~0.45 V × 3 A × 0.79 ≈ **1.07 W**;
  a synchronous MOSFET at 8 mΩ drops 9 × 0.79 × 0.008 ≈ **0.06 W**.
  That single decision is worth ~6 efficiency points — synchronous
  rectification is not optional at 5 V / 3 A.
- Current-mode control gives cycle-by-cycle current limiting for free
  (protection), inherent line feed-forward, and a single-pole plant
  that a Type II network compensates with large phase margin
  (simulated 72°, see results report). Voltage-mode would need Type III
  compensation around the LC double pole.
- External MOSFETs (controller IC, not an integrated regulator) keep
  the hot parts on copper I control, allow 60 V devices, and make the
  design reviewable device-by-device — the point of this project.
- 400 kHz: halving fsw would halve the 0.29 W high-side switching loss
  but double the inductor (ripple rule) and slow the transient;
  doubling fsw saves little board area and costs ~0.4 W extra
  switching + gate loss. 400 kHz is the knee of that trade.

## Controller IC

Class: **75 V peak-current-mode synchronous buck controller with
integrated gate drivers** (TI LM5145 family type). Selection criteria:

- Vin rating ≥ 60 V so the controller survives the same transients as
  the MOSFETs; operating range must cover 18–32 V.
- Adjustable fsw to 400 kHz, external compensation pin (Type II),
  programmable soft-start, EN/UVLO, cycle-by-cycle OCP with hiccup or
  latch option, thermal shutdown.
- Integrated bootstrap high-side driver; gate-drive strength matched
  to Qg ≈ 12–18 nC devices at 400 kHz (drive loss 0.12 W total).
- Feedback reference 0.8 V assumed in the divider calculation
  (52.3 kΩ / 10 kΩ → 4.984 V, −0.32 %); re-verify per final part.

## MOSFETs

| Requirement | High-side | Low-side | Rationale |
|-------------|-----------|----------|-----------|
| Vds rating | 60 V | 60 V | 32 V max bus = 53 % derating; headroom for switch-node ringing |
| Rds(on), hot | ≤ 12 mΩ | ≤ 8 mΩ | LS conducts 79 % of period → optimise LS for conduction |
| Qg (total) | ≤ 12 nC | ≤ 18 nC | HS optimised for switching (0.29 W, largest loss term) |
| Package | PowerPAK / TDSON-8 class, exposed pad | same | Thermal vias to ground pour; RthJA ≈ 40 °C/W assumed |
| Body diode | — | fast recovery / low Qrr | Conducts during 20 ns dead time (0.04 W) |

The asymmetry is deliberate and is the classic buck design point:
**high-side = switching-loss device (low Qg/Qgd), low-side =
conduction-loss device (low Rds(on))**. Buying two identical FETs
wastes money on one side and efficiency on the other.
Candidate families: Infineon BSC / OptiMOS TDSON, onsemi FDMS
Power56 class — final SKU frozen after checking Rds(on) at the actual
gate-drive voltage and temperature, and safe operating area.

Simulated device dissipation at 3 A: HS 0.36 W, LS 0.17 W →
Tj ≈ 64 °C / 57 °C at 50 °C ambient (thermal estimate, not measured).

## Inductor

Ripple rule first: ΔIL = (Vin−Vout)·D/(L·fsw). Targeting ΔIL ≈ 33 %
of full load at 24 V gives **L = 10 µH** (ΔIL = 0.99 A pp; 0.90 A at
18 V, 1.05 A at 32 V).

| Requirement | Value |
|-------------|-------|
| Inductance | 10 µH, shielded (EMI: switch node is the aggressor) |
| Saturation current | ≥ 6 A (OCP limit 4.2 A peak; normal peak 3.49 A) |
| RMS / thermal current | ≥ 4 A (operating RMS 3.01 A) |
| DCR | ≤ 15 mΩ (copper loss 0.14 W at 3 A) |
| Core | Ferrite / composite, core loss budgeted 0.08 W at 400 kHz |

Shielded construction (Würth WE-LHMI / Coilcraft XAL class) because
an unshielded drum core next to the feedback divider is an EMI and
regulation problem, not just a radiated-emissions one.

## Capacitors

**Output bank — effective 128 µF, ESR ≈ 5 mΩ.** Ripple budget:
capacitive term ΔIL/(8·fsw·C) = 2.4 mV, ESR term ΔIL·ESR = 4.9 mV,
analytic sum 7.4 mV pp (switched simulation: 5.5 mV pp — the terms
peak at different instants). Composition: 2× 22 µF X7R MLCC (counted
at ~14 µF each after DC-bias derating at 5 V — headline MLCC
capacitance is not usable capacitance) + 1× 100 µF conductive-polymer
(low ESR, holds capacitance over temperature/life, defines the ESR
zero). Voltage rating ≥ 10 V (50 % derating).

**Input bank — effective 120 µF.** The input capacitor carries the
pulsed switch current: RMS = Iout·√(D(1−D)) = **1.22 A** at full
load. Composition: 2× 10 µF / 50 V X7R MLCC placed in the hot loop
(ripple-current and ESL duty) + 100 µF polymer/electrolytic bulk
(hold-up and source-impedance damping). MLCC-only input banks ring
with cable inductance; the bulk cap's ESR is a feature here.

## Sense, feedback, set-points

| Function | Value (simulated/calculated) |
|----------|------------------------------|
| FB divider | 52.3 kΩ / 10 kΩ (E96) → 4.984 V |
| OCP limit | 4.2 A peak (40 % above full load, below Isat 6 A) |
| Current sense | 11.9 mΩ if external sense resistor (0.11 W at 3 A → 2512, 0.5 W); inductor-DCR sensing is the zero-loss alternative, accuracy traded |
| Soft-start | Css ≈ 62 nF for ~5 ms ramp; Cout inrush 0.13 A |
| UVLO start | 16 V (below 18 V Vin-min so a sagging bus doesn't chatter) |
| Compensation | Type II: zero at plant pole ≈ 0.75 kHz, HF pole at fsw/2 = 200 kHz, crossover 35 kHz, PM 72° (simulated) |

## Derating summary

| Stress | Operating | Rating | Utilisation |
|--------|-----------|--------|-------------|
| MOSFET Vds | 32 V max | 60 V | 53 % |
| Inductor peak vs Isat | 3.49 A (4.2 A at OCP) | 6 A | 58 % (70 %) |
| Output cap voltage | 5 V | 10 V | 50 % |
| Input cap voltage | 32 V max | 50 V | 64 % |
| MOSFET Tj @ 70 °C amb. | 84 °C (HS, est.) | 125 °C design limit | 67 % |
| Input fuse | 0.66 A avg @ 24 V | 1.5 A slow-blow | 44 % |

## BOM (prototype, approx. €, excl. PCB)

| Item | Qty | € |
|------|-----|---|
| Controller IC (LM5145 class) | 1 | 3.50 |
| MOSFETs 60 V TDSON class | 2 | 2.40 |
| Inductor 10 µH shielded | 1 | 1.80 |
| Output caps (2× MLCC + polymer) | 3 | 1.60 |
| Input caps (2× MLCC + bulk) | 3 | 1.40 |
| Fuse, TVS, reverse-polarity FET | — | 1.20 |
| Passives, terminals, test points | — | 1.50 |
| **Total components** | | **~13.40** |
| PCB 60×40 mm, 4-layer (5 pcs) | 1 | ~12 (batch) |
