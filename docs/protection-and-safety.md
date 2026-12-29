# Protection and safety design

Every protection below has a set-point calculated in
`simulation/buck_design.py` and pinned by a unit test. Hardware
verification of each one is in `docs/test-plan.md` (TP-06…TP-09) —
none of them is claimed as tested on hardware yet.

## Fault table

| Fault | Mechanism | Set-point | Behaviour |
|-------|-----------|-----------|-----------|
| Output overload / short | Cycle-by-cycle peak current limit (current-mode control) | 4.2 A peak | Current folds back; hiccup restart if the selected controller supports it, else latch + EN cycle |
| Inductor saturation during fault | Isat ≥ 6 A vs 4.2 A limit | 70 % utilisation at limit | Current limit acts before saturation runaway |
| Input overvoltage / surge | TVS across input (33 V standoff class, e.g. SMBJ33A type) + 60 V devices | Clamp below 60 V device rating | Absorbs bus transients; sustained OV → fuse |
| Reverse polarity | P-channel MOSFET ideal-diode at input | Rds(on) ≤ 20 mΩ → 9 mW at 0.66 A | Blocks reverse connection with ~no drop (a series Schottky would burn 0.3 W) |
| Input short / catastrophic failure | Slow-blow fuse in series with input | 1.5 A (operating 0.66 A avg @ 24 V, 0.87 A @ 18 V) | Opens before tracks/terminals overheat; slow-blow rides through soft-start inrush |
| Start-up inrush | Programmable soft-start | ~5 ms ramp, Cout inrush 0.13 A | No nuisance OCP/fuse trips, controlled dV/dt into load |
| Input undervoltage / sag | EN/UVLO divider | Start at 16 V, below 18 V Vin-min | Clean start/stop, no chatter on a sagging 24 V bus |
| Output overvoltage (FB open / divider fault) | Controller OVP if supported + optional 5.6 V TVS/crowbar footprint on output | Trip ≪ load damage level | Footprint fitted at bring-up decision; a buck with an open FB drives Vout toward Vin — this is the fault that kills loads |
| Overtemperature | Controller thermal shutdown + thermal design margin | Tj est. 64 °C @ 50 °C amb., 84 °C @ 70 °C amb. | Shutdown is the last resort, not the design point |
| Light-load / no-load | Forced CCM (synchronous) | CCM boundary 0.49 A; below it inductor current reverses | Output stays regulated at no load; cost is light-load efficiency (65.7 % @ 0.1 A simulated) — diode-emulation is a roadmap option if standby matters |

## Why these set-points

- **OCP at 4.2 A peak:** normal peak is 3.49 A at full load
  (3 A + ΔIL/2), 3.53 A worst-case at 32 V in. 4.2 A is ~20 % above
  the worst normal peak — no nuisance trips on load transients
  (simulated 1.5→3 A step peaks well below the limit) — while staying
  at 70 % of inductor saturation and within MOSFET pulsed ratings.
- **Fuse 1.5 A slow-blow:** average input current is only 0.66 A
  (15 W out, 94.9 % eff.), but the fuse must carry capacitor inrush
  at plug-in and the 18 V-line current (0.87 A) indefinitely, and
  must open on a shorted high-side FET before the PCB does.
- **UVLO at 16 V:** a 24 V industrial bus that sags to 18 V is still
  a valid operating point for this design (duty 0.28, efficiency
  95.5 % simulated). Starting at 16 V with hysteresis avoids the
  classic start-stop chatter that resets downstream loads.
- **Soft-start 5 ms:** fast enough for sequencing, slow enough that
  output-capacitor inrush (0.13 A) is invisible to the OCP and fuse.

## Safety scope (honest)

- This is a **SELV, low-voltage DC** design (≤ 32 V in, 5 V out). No
  mains, no isolation barrier, no safety certification is claimed.
- Layout clearances are conservative for the voltage (see PCB spec),
  but formal IEC 62368-1 assessment belongs to the end product.
- Bring-up rules (test plan): current-limited bench supply, first
  power at reduced Vin with a resistive load, scope ground-spring on
  SW, never hot-plug the output into a live load during fault tests.
