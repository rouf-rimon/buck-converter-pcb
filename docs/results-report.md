# Simulation results report

All numbers from `python3 simulation/buck_sim.py` (raw data:
`data/results.json`, `data/efficiency_curve.csv`, `data/bode_data.csv`).
**Simulated — analytical, averaged-model and switched-ideal-switch
models. No hardware has been built or measured.**

## Operating point (24 V → 5 V / 3 A, 400 kHz)

| Quantity | Value |
|----------|-------|
| Duty cycle (ideal / incl. conduction drops) | 0.208 / 0.211 |
| Inductor ripple | 0.99 A pp (33 % of full load); 0.90 A @ 18 V, 1.05 A @ 32 V |
| Peak / RMS inductor current | 3.49 A / 3.01 A |
| CCM boundary | 0.49 A (forced CCM below this) |
| Output ripple, analytic | 7.4 mV pp (2.4 mV capacitive + 4.9 mV ESR) |
| Output ripple, switched simulation | **5.5 mV pp**, Vout mean 5.001 V, iL ripple 1.00 A pp |
| Input capacitor RMS current | 1.22 A |
| Average input current | 0.66 A |

The analytic and switched ripple numbers differ for a physical reason:
the capacitive and ESR ripple terms peak at different instants in the
cycle, so summing them (7.4 mV) is a conservative bound and the
switched waveform (5.5 mV) is the better estimate. Both are far under
the 25 mV spec — margin that absorbs MLCC derating error and ageing.

![Switching waveform](../data/switching_waveform.png)

## Efficiency (loss model, itemised)

| Load | 0.1 A | 0.5 A | 1 A | 1.5 A | 2 A | 3 A |
|------|-------|-------|-----|-------|-----|-----|
| Efficiency @ 24 V | 65.7 % | 88.9 % | 92.9 % | 94.1 % | 94.6 % | **94.9 %** |

Full-load efficiency vs line: 95.5 % @ 18 V, 94.9 % @ 24 V,
94.2 % @ 32 V (switching loss scales with Vin).

Loss breakdown at 3 A (total 0.81 W):

| Mechanism | W | Share |
|-----------|---|-------|
| High-side switching | 0.288 | 36 % |
| Inductor copper (DCR) | 0.136 | 17 % |
| Gate drive | 0.120 | 15 % |
| Inductor core (est.) | 0.080 | 10 % |
| Low-side conduction | 0.058 | 7 % |
| Controller Iq | 0.048 | 6 % |
| Dead-time body diode | 0.038 | 5 % |
| High-side conduction | 0.023 | 3 % |
| Capacitor ESR | 0.015 | 2 % |

Reading of the table: at 400 kHz this converter is **switching- and
drive-loss limited, not conduction limited**. The next efficiency
point would come from a lower-Qg high-side FET or lower fsw, not from
bigger copper. Light-load efficiency is dominated by fixed losses
(gate drive + core + Iq ≈ 0.25 W), which is why 0.1 A sits at 65.7 %;
diode-emulation / pulse-skipping is the roadmap fix if standby power
becomes a requirement.

![Efficiency](../data/efficiency.png)

## Load transient (averaged current-mode model)

1.5 A → 3 A step: **54 mV droop** (1.1 % of 5 V), settles inside
±1 % in **21 µs**, no ringing. Reverse step: 54 mV overshoot.
Spec was < 150 mV — margin ≈ 2.8×, which covers ESR growth and
loop-gain error in the real compensation network.

![Transient](../data/transient.png)

## Control loop (Type II, peak current-mode)

| Quantity | Value |
|----------|-------|
| Plant pole (Rload·Cout) | 0.75 kHz |
| ESR zero | 249 kHz |
| Crossover frequency | 35 kHz (≈ fsw/11) |
| **Phase margin** | **72°** |
| Gain margin | 15 dB |

Model includes the modulator transport delay (half a switching
period, −18° at crossover) — omitting it is the usual way simulated
phase margins come out flatteringly wrong. 72° predicts the
well-damped transient above; the hardware check is a Bode injection
measurement at the FB 0 Ω link (test plan TP-05), acceptance PM ≥ 45°.

![Bode](../data/bode.png)

## Thermal estimate

| Device | Dissipation | RthJA assumed | Tj @ 50 °C amb. | Tj @ 70 °C amb. |
|--------|-------------|---------------|-----------------|-----------------|
| High-side MOSFET | 0.36 W | 40 °C/W | 64 °C | 84 °C |
| Low-side MOSFET | 0.17 W | 40 °C/W | 57 °C | 77 °C |
| Inductor | 0.22 W | 35 °C/W | 58 °C | 78 °C |

No heatsink, no airflow assumed — just the thermal-via/ground-pour
layout in the PCB spec. All junctions ≥ 40 °C below a 125 °C design
limit even at 70 °C ambient. RthJA is the softest number in this
report; TP-08 replaces it with thermocouple data.

## What the simulation does not show (honest limits)

- Switch-node ringing, EMI and gate-drive overshoot — no package/PCB
  parasitics in the model. The LTspice netlist
  (`simulation/buck_ltspice.cir`) plus manufacturer MOSFET models is
  the next step, then bench measurement.
- Core loss, switching time and RthJA are estimates with ±30–50 %
  uncertainty; efficiency could plausibly land at 93–96 % on hardware.
- Compensation component values are derived from the loop model, not
  yet from a specific controller's error-amp parameters.
