# Learning notes — buck converter design

Study notes behind this project, in my own words, with the numbers
from this design as the running example (24 V → 5 V / 3 A, 400 kHz).
Interview questions at the end are ones I should be able to answer
without notes.

## 1. How a buck converter works

Two switches alternately connect the inductor to Vin (high-side on,
fraction D of the period) and to ground (low-side on, fraction 1−D).
The inductor + output capacitor average the resulting square wave
(0 ↔ Vin at the switch node) down to Vout.

- Volt-second balance on the inductor over one cycle:
  (Vin−Vout)·D = Vout·(1−D) → **Vout = D·Vin** (ideal CCM).
  Here D = 5/24 = 0.208. With conduction drops, D = 0.211.
- Inductor ripple: **ΔIL = (Vin−Vout)·D/(L·fsw)** = 0.99 A pp here.
  Design rule: ΔIL = 20–40 % of full load. Smaller L → more ripple,
  higher peak/RMS currents, more core loss; larger L → slower
  transient, bigger part.
- Output ripple has two terms: capacitive ΔIL/(8·fsw·C) and ESR
  ΔIL·ESR. They peak at different instants, so adding them is a
  conservative bound (7.4 mV here vs 5.5 mV in switched simulation).
- Input capacitor sees pulsed current: RMS = Iout·√(D(1−D)) = 1.22 A
  here — often the most stressed capacitor in the converter.

## 2. CCM vs DCM

- **CCM (continuous conduction):** inductor current never reaches
  zero. Ripple is load-independent, Vout = D·Vin, control is
  well-behaved. Boundary at Iout = ΔIL/2 = 0.49 A here.
- **DCM (discontinuous):** current hits zero and stays there part of
  the cycle (diode designs). Gain becomes load-dependent, ripple
  shrinks at light load, loop dynamics change (plant becomes
  first-order). Better light-load efficiency, worse regulation
  behaviour.
- **Forced CCM (this design):** synchronous FETs conduct both ways,
  so current goes negative below 0.49 A instead of stopping. Output
  stays tightly regulated at no load; price is fixed losses
  dominating at light load (65.7 % at 0.1 A simulated).
  Diode-emulation (turn LS off at zero crossing) recovers DCM
  efficiency with synchronous hardware — a controller feature.

## 3. Where the losses are

At 3 A, total loss 0.81 W, efficiency 94.9 % (simulated):

1. **High-side switching loss** ½·Vin·I·(tr+tf)·fsw = 0.29 W —
   biggest term. Scales with Vin and fsw, not with Rds(on).
2. **Inductor copper** I²·DCR = 0.14 W.
3. **Gate drive** Qg·Vdrive·fsw = 0.12 W — a fixed tax per cycle,
   brutal at light load.
4. Conduction: HS I²·D·Rds = 0.02 W, LS I²·(1−D)·Rds = 0.06 W.
   At D = 0.21 the low-side device is the conduction device.
5. Dead-time body-diode, core, capacitor ESR, controller Iq.

Design consequences: HS FET = low Qg/Qgd (switching device),
LS FET = low Rds(on) (conduction device). Raising fsw shrinks L and
C but taxes efficiency twice (switching + gate). Synchronous
rectification vs Schottky: 0.06 W vs ~1.07 W here — at low Vout the
diode drop is a fixed percentage of output voltage, which is why
5 V and especially 3.3/1.8 V rails are always synchronous.

## 4. Control and compensation

- **Voltage-mode:** duty from error amp vs ramp. Plant has the LC
  double pole (here ~4.4 kHz resonance, high Q) → needs Type III
  compensation (two zeros). No inherent current limit.
- **Current-mode (this design):** inner loop forces inductor current
  to follow the error-amp output each cycle. Plant collapses to a
  single pole at 1/(2π·Rload·Cout) ≈ 0.75 kHz → **Type II**
  compensation (integrator + one zero + HF pole). Bonus:
  cycle-by-cycle current limit and line feed-forward for free.
  Watch-out: slope compensation needed at D > 0.5 (not our case,
  D ≈ 0.21) to prevent subharmonic oscillation.
- Compensation recipe used: zero at the plant pole, HF pole at
  fsw/2, integrator gain for crossover at 35 kHz (≈ fsw/11).
  Result: phase margin 72°, gain margin 15 dB — including the
  modulator delay of half a switching period, which costs 18° at
  crossover and is the term beginners forget.
- Rules of thumb: crossover ≤ fsw/10 (sampling effects), PM ≥ 45°
  (60°+ for a well-damped transient), check margins at min/max Vin
  and load, because the plant pole moves with Rload.

## 5. PCB layout rules that actually matter

1. **Hot loop** (Cin → HS → LS → Cin) as small as physically
   possible. Its inductance × di/dt = switch-node ringing and EMI.
   This is the #1 layout rule in power electronics.
2. **Solid ground plane** under the power stage; no splits.
   Return currents follow the path of least inductance (under the
   trace), not least resistance, at switching frequencies.
3. **Switch-node copper minimal** — enough for current/heat, no
   more. It's a 24 V, 10 ns-edge antenna/capacitor plate.
4. **Kelvin sensing** for feedback and current sense: sense at the
   capacitor/sense-resistor terminals with dedicated traces, or
   load-current IR drops become regulation error.
5. **Gate loops tight**, gate resistor at the gate pin (fit-optional
   for ringing tuning), bootstrap cap next to the controller.
6. **Thermal vias** under exposed pads into ground pours — the
   difference between RthJA 40 °C/W and 80 °C/W is layout, not the
   datasheet.
7. Feedback/compensation components next to the controller, far
   from SW and the inductor; shielded inductor.

## 6. Protection checklist

Cycle-by-cycle OCP (set above worst normal peak, below inductor
Isat) · soft-start (inrush) · UVLO with hysteresis (no chatter) ·
input TVS + fuse · reverse-polarity P-FET · output OVP thinking
(open FB → Vout runs toward Vin — the load-killer fault) ·
thermal shutdown as last resort, thermal design as first.

## 7. Interview questions (answer without notes)

1. Derive Vout = D·Vin from volt-second balance. What changes in DCM?
2. Why is the low-side MOSFET the conduction-loss device here, and
   when would that flip? (D > 0.5, i.e. Vin < 2·Vout.)
3. Your efficiency is 95 % at 3 A but 66 % at 0.1 A. Why? How do
   you fix light-load efficiency? (Fixed losses; diode emulation,
   pulse skipping, lower fsw at light load.)
4. Why current-mode control? What does slope compensation do and
   when is it needed?
5. How do you choose L? What breaks if L is half / double?
6. Output ripple is dominated by which term with MLCCs vs
   electrolytics? Why does MLCC headline capacitance lie? (DC-bias
   derating.)
7. What is the hot loop, why does its area matter, and how do you
   measure switch-node ringing correctly? (Ground spring, short
   loop, bandwidth.)
8. Phase margin 72° at crossover 35 kHz — how did you get there,
   and what happens to the transient if PM drops to 20°?
9. The FB divider top resistor fails open. What happens, and how
   do you protect the load?
10. How would you verify this design on the bench, in what order?
    (Test plan TP-01…TP-11 — first power current-limited, then
    regulation, ripple, efficiency, Bode, transient, protection.)
11. 24 V bus sags to 18 V at full load. What changes? (D rises to
    0.28, input current 0.87 A, efficiency improves slightly —
    switching loss falls with Vin.)
12. Why 60 V MOSFETs on a 32 V-max bus? (Ringing headroom +
    derating practice.)
