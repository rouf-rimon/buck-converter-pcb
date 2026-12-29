# Hardware bring-up and test plan

For the phase after PCB fabrication. Each test names the simulated
prediction it checks, so hardware results land in a table against the
model — that comparison, including where the model was wrong, is the
deliverable. **None of these tests has been run yet.**

Safety: current-limited bench supply (limit 1 A for first power),
resistive/electronic load, scope ground-spring for SW measurements,
discharge output caps before rework. SELV only (≤ 32 V DC).

| ID | Test | Method | Simulated prediction | Acceptance |
|----|------|--------|----------------------|------------|
| TP-01 | First power, no load | Vin ramp 0→24 V, current limit 0.3 A | Starts at UVLO 16 V, Vout 4.984 V (divider) | Vout 5 V ±2 %, no oscillation on SW |
| TP-02 | Line/load regulation | Vin 18/24/32 V × load 0/1.5/3 A | Vout set by divider −0.32 % | ±1 % over all corners |
| TP-03 | Output ripple | Scope AC-coupled, 20 MHz BW, tip-and-barrel at Cout | 5.5 mV pp (switched sim) | < 25 mV pp at 3 A |
| TP-04 | Efficiency | 4-wire Vin/Iin, Vout/Iout, 0.1–3 A sweep | 94.9 % @ 3 A, curve in data/efficiency_curve.csv | ≥ 92 % @ 3 A; curve shape matches |
| TP-05 | Loop Bode | Injection transformer at FB 0 Ω link, network analyser / FRA | fc 35 kHz, PM 72°, GM 15 dB | PM ≥ 45°, GM ≥ 10 dB |
| TP-06 | Load transient | Electronic load 1.5↔3 A, fast slew | 54 mV deviation, settle 21 µs | < 150 mV, no sustained ringing |
| TP-07 | Switch-node stress | Scope SW at 32 V in, 3 A: peak, ringing freq. | Not modelled (no parasitics) — measure and compare with LTspice + parasitics | Vsw peak < 48 V (80 % of FET rating) |
| TP-08 | Thermal soak | 3 A, 1 h, thermocouples on FETs/inductor + IR camera | Tj ≈ 64/57/58 °C @ 50 °C amb. (scaled) | All < 100 °C at room ambient, no hot spots |
| TP-09 | Protection | Short output (current-limited supply), reverse input, hot-plug | OCP 4.2 A peak, fuse intact on short, reverse blocked | No damage, clean recovery, fuse only opens on input fault |
| TP-10 | Soft-start / UVLO | Scope Vout + Vin ramp up/down | 5 ms ramp, start 16 V, no chatter | Monotonic ramp, single clean start/stop |
| TP-11 | EMI pre-scan (optional) | Near-field probe over hot loop / SW, LISN if available | Shielded inductor + tight hot loop by design | No gross peaks; fix list for rev B |

## Equipment

Bench PSU 0–30 V / 5 A with current limit · electronic load or
power resistors (5 V/3 A = 1.67 Ω, 25 W) · oscilloscope ≥ 100 MHz
with ground spring · 2× multimeters (4-wire where possible) ·
thermocouples/IR camera · FRA or network analyser for TP-05
(university lab) · current probe if available for iL.
