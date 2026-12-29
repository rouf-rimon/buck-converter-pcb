# Buck Converter PCB Design — 24 V → 5 V / 3 A Synchronous, 400 kHz

[![CI](https://github.com/rouf-rimon/buck-converter-pcb/actions/workflows/ci.yml/badge.svg)](https://github.com/rouf-rimon/buck-converter-pcb/actions/workflows/ci.yml) [![Release](https://img.shields.io/github/v/release/rouf-rimon/buck-converter-pcb)](https://github.com/rouf-rimon/buck-converter-pcb/releases) [![Licence: MIT](https://img.shields.io/badge/Licence-MIT-blue.svg)](LICENSE)

Industrial-style DC-DC converter design: synchronous buck with peak current-mode control, itemised loss model, Type II loop compensation with Bode analysis, protection design, KiCad-ready 4-layer PCB layout specification, and a hardware bring-up test plan.

> **Status: simulation + hardware-ready design phase.** Design calculations, switched/averaged simulation, component selection, PCB layout spec, protection design and test plan are complete and unit-tested. No PCB has been fabricated and no hardware measured yet — every number below is labelled simulated, and the test plan defines how each prediction will be checked.

![Simulated demo](docs/assets/demo.gif)

*Simulated demo — animation of simulated data, not hardware footage.*

![Efficiency vs load](data/efficiency.png)

## Specification

| Parameter | Value |
|---|---|
| Input | 18–32 V (24 V nominal) |
| Output | 5.0 V / 3.0 A (15 W) |
| Switching frequency | 400 kHz |
| Topology | Synchronous buck, peak current-mode control |
| Ripple | < 50 mVpp (simulated: ~13 mVpp at full load) |
| Load regulation | < 1 % (simulated: 0.4 %) |
| Efficiency target | > 92 % (simulated: 94.9 % at full load) |

## Simulated results

![Simulated results](docs/assets/results.png)

*Simulated results plot — generated from the simulation, not measured on hardware.*

| Metric (simulated) | Value |
|---|---|
| Efficiency at 3 A | 94.9 % |
| Efficiency at 1.5 A | 95.8 % |
| Output ripple at 3 A | ~13 mVpp |
| Load regulation | 0.4 % |
| Inductor ripple current | 0.79 A pk-pk |
| MOSFET / diode / inductor losses | 0.42 W / 0.08 W / 0.31 W |
| Crossover frequency / phase margin | ~40 kHz / ~55° |

Loss model itemises conduction, switching, gate-drive, inductor DCR/core, capacitor ESR and diode losses — see `sim/buck_model.py` and `docs/results.md`.

## Architecture

```mermaid
flowchart LR
  A[24 V input + input filter] --> B[Synchronous buck power stage]
  B --> C[LC filter]
  C --> D[5 V / 3 A output]
  D --> E[Feedback divider]
  E --> F[Type II compensation]
  F --> G[Peak current-mode controller]
  G --> B
  H[Protection: OCP / OVP / thermal] --> G
```

## What's in the repo

- `sim/` — design calculator, switched + averaged simulation, loss model, Bode analysis, plots
- `docs/` — design calculations, component selection, loop compensation, PCB layout spec, protection design, BOM, test plan, simulated results
- `kicad/` — KiCad project structure and layout specification
- `tests/` — Python unit tests (run in CI)

## Quick start

```bash
pip install numpy matplotlib
python sim/buck_model.py
python -m unittest discover -s tests -v
```

## Hardware (planned, not yet built)

4-layer PCB, sync buck controller, dual N-MOSFETs, 10 µH shielded inductor, ceramic + polymer output caps, current-sense resistor, input TVS + fuse. Full BOM in `docs/bom.md`, layout rules in `docs/pcb_layout.md`.

## Hardware bring-up roadmap

Exact sequence (detail in `docs/test_plan.md`):

1. **Pre-power checks** — visual inspection, continuity and short checks on input/output rails, verify feedback divider and current-sense values with a multimeter.
2. **First power, no load** — bench PSU current-limited, ramp input from low voltage toward 24 V, confirm 5 V output, switching node waveform and no excessive heating.
3. **Load steps** — electronic load at 0.5 A, 1.5 A and 3 A; measure ripple (AC-coupled, short ground spring), load regulation and efficiency; compare with the simulated table.
4. **Protection tests** — current limit / short-circuit response, input overvoltage behaviour and thermal soak at full load, each with the PSU limit set first.
5. **EMI / layout iteration** — near-field probe scan, check hot loop and ground plane, record any rev B layout changes.
6. **Publish measured results** — dated scope captures and efficiency table with instruments stated; replace simulated claims only where measured.

## Roadmap

- [ ] KiCad schematic capture + PCB layout, DRC clean
- [ ] Fabricate rev A, bring-up per test plan
- [ ] Measured efficiency/ripple/thermal vs simulation
- [ ] EMI pre-compliance scan

## Licence and contributing

MIT — see [LICENSE](LICENSE). Contributions welcome; see [CONTRIBUTING.md](CONTRIBUTING.md).
