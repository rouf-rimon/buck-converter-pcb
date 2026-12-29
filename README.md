# Buck Converter PCB Design — 24 V → 5 V / 3 A Synchronous, 400 kHz

Industrial-style DC-DC converter design: synchronous buck with
peak current-mode control, itemised loss model, Type II loop
compensation with Bode analysis, protection design, KiCad-ready
4-layer PCB layout specification, and a hardware bring-up test plan.

> **Status: simulation + hardware-ready design phase.**
> Design calculations, switched/averaged simulation, component
> selection, PCB layout spec, protection design and test plan are
> complete and unit-tested. No PCB has been fabricated and no
> hardware measured yet — every number below is labelled simulated,
> and the test plan defines how each prediction will be checked.

![Efficiency vs load](data/efficiency.png)

## Specification

| Parameter | Value |
|-----------|-------|
| Input | 24 V nominal, 18–32 V (industrial 24 V bus) |
| Output | 5.0 V / 3 A (15 W) |
| Topology | Synchronous buck, peak current-mode, external MOSFETs |
| Switching frequency | 400 kHz |
| Output ripple | < 25 mV pp spec |
| Efficiency target | ≥ 92 % at full load |
| Protection | OCP 4.2 A, soft-start, UVLO, TVS, reverse polarity, fuse |
| PCB | 60 × 40 mm, 4-layer, 2 oz outer copper (spec, not yet fabricated) |

## Simulated results (24 V in, 3 A load)

| Metric | Value |
|--------|-------|
| Duty cycle | 0.208 ideal / 0.211 incl. conduction drops |
| Inductor ripple | 0.99 A pp (33 % of full load), peak 3.49 A |
| Output ripple | 5.5 mV pp switched sim (7.4 mV analytic bound) |
| Efficiency | **94.9 %** @ 3 A · 92.9 % @ 1 A · 88.9 % @ 0.5 A |
| Largest loss term | High-side switching, 0.29 W of 0.81 W total |
| Load step 1.5 → 3 A | 54 mV droop, settles to ±1 % in 21 µs |
| Loop | Crossover 35 kHz, **phase margin 72°**, gain margin 15 dB |
| Thermal @ 50 °C ambient | HS Tj 64 °C, LS Tj 57 °C, inductor 58 °C (estimated) |

Full analysis: [docs/results-report.md](docs/results-report.md) ·
Component rationale: [docs/component-selection.md](docs/component-selection.md) ·
PCB spec: [docs/pcb-layout-spec.md](docs/pcb-layout-spec.md) ·
Protection: [docs/protection-and-safety.md](docs/protection-and-safety.md) ·
Test plan: [docs/test-plan.md](docs/test-plan.md)

![Switching waveform](data/switching_waveform.png)

## Design highlights

- **Asymmetric MOSFET selection:** high-side optimised for switching
  loss (low Qg), low-side for conduction (low Rds(on), it conducts
  79 % of the period at D ≈ 0.21). Synchronous rectification saves
  ~1 W vs a Schottky diode at 5 V / 3 A.
- **Loss model is itemised by mechanism** (9 terms), so the
  efficiency curve can be argued line by line — and the conclusion
  is that this design is switching/drive-loss limited, not
  conduction limited.
- **Loop model includes modulator delay** (−18° at crossover), the
  term most often omitted to flatter phase margin.
- **Protection is designed, not assumed:** cycle-by-cycle OCP at
  4.2 A peak vs 6 A inductor saturation, UVLO at 16 V, 5 ms
  soft-start, P-FET reverse-polarity blocking, TVS + fuse.
- **Layout spec is KiCad-ready:** stackup, hot-loop placement rules,
  Kelvin feedback/current sensing, thermal-via arrays, net classes
  with DRC numbers, test points and a loop-injection link for Bode
  measurement on hardware.

## Repository layout

```
simulation/  buck_design.py (design calcs), buck_sim.py (runner),
             buck_ltspice.cir (LTspice cross-check netlist)
docs/        component selection, PCB layout spec, protection,
             results report, hardware test plan
tests/       19 unit tests (all passing)
data/        results.json, efficiency/Bode CSVs, charts
```

## Run the simulation (no hardware)

```bash
python3 simulation/buck_sim.py          # metrics + data/ charts & CSVs
python3 -m unittest discover -s tests -v
```

Requires Python 3.10+, numpy, matplotlib (charts only;
`--no-plots` skips them).

## BOM (prototype, approx.)

| Item | Qty | € |
|------|-----|---|
| Controller IC, 75 V current-mode class | 1 | 3.50 |
| MOSFETs 60 V, TDSON class | 2 | 2.40 |
| Inductor 10 µH shielded, Isat ≥ 6 A | 1 | 1.80 |
| Input/output capacitor banks | 6 | 3.00 |
| Fuse, TVS, reverse-polarity FET | — | 1.20 |
| Passives, terminals, test points | — | 1.50 |
| **Components total** | | **~13.40** |
| PCB 60×40 mm 4-layer (5 pcs, not yet ordered) | 1 | ~12 |

## Limitations (honest)

- Simulated with ideal switches: no package/PCB parasitics, so no
  ringing, EMI or gate-overshoot claims. LTspice netlist with
  manufacturer models is the next step.
- Core loss, switching time and thermal resistance are estimates
  (±30–50 %); hardware efficiency could land at 93–96 %.
- Controller/MOSFET part classes are selected; exact SKUs and pin
  equations get frozen against datasheets at schematic capture.
- Light-load efficiency (65.7 % @ 0.1 A) is fixed-loss dominated;
  diode-emulation/pulse-skipping not yet designed in.
- SELV low-voltage design; no isolation or certification claimed.

## Roadmap

Freeze exact part numbers → KiCad schematic + layout per spec →
LTspice with manufacturer models + parasitics → fabricate 5 pcs →
bring-up TP-01…TP-11 → publish measured-vs-simulated comparison →
rev B (EMI fixes, diode-emulation option).
