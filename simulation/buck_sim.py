#!/usr/bin/env python3
"""Run the full buck-converter simulation suite and write results.

    python3 simulation/buck_sim.py            # charts + CSV + JSON + report
    python3 simulation/buck_sim.py --no-plots # numbers only

Outputs (data/): switching_waveform.png, efficiency.png, transient.png,
bode.png, efficiency_curve.csv, bode_data.csv, results.json

All results are simulated (analytical / averaged / switched-ideal
models in buck_design.py). No hardware has been built or measured yet.
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import buck_design as bd  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"


def collect_results() -> dict:
    d = bd.D
    wave = bd.switched_waveform(iout=3.0)
    rip_wave = bd.ripple_from_waveform(wave)
    rip = bd.output_ripple()
    tr = bd.load_transient(1.5, 3.0)
    tr_m = bd.transient_metrics(tr)
    margins = bd.loop_margins()
    therm = bd.thermal_estimate(3.0, t_ambient=50.0)
    loss = bd.losses(3.0)
    return {
        "status": "simulated - no hardware built or measured",
        "spec": {"vin_nom_v": d.vin_nom, "vin_range_v": [d.vin_min, d.vin_max],
                 "vout_v": d.vout, "iout_max_a": d.iout_max, "fsw_hz": d.fsw,
                 "inductance_h": d.inductance, "cout_eff_f": d.cout_eff},
        "operating_point_24v_3a": {
            "duty_ideal": bd.duty_cycle(),
            "duty_with_drops": bd.duty_with_drops(3.0),
            "inductor_ripple_pp_a": bd.inductor_ripple(),
            "inductor_ripple_pct_of_full_load": 100 * bd.inductor_ripple() / 3.0,
            "peak_inductor_current_a": bd.peak_inductor_current(3.0),
            "inductor_rms_a": bd.inductor_rms(3.0),
            "ccm_boundary_a": bd.ccm_boundary_current(),
            "output_ripple_mv_pp": rip["total_v"] * 1e3,
            "output_ripple_capacitive_mv": rip["capacitive_v"] * 1e3,
            "output_ripple_esr_mv": rip["esr_v"] * 1e3,
            "input_cap_rms_a": bd.input_cap_rms(3.0),
            "input_current_avg_a": bd.input_current_avg(3.0),
        },
        "switched_waveform_check": rip_wave,
        "efficiency": {f"{i:g}a": bd.efficiency(i) for i in (0.1, 0.5, 1.0, 1.5, 2.0, 3.0)},
        "losses_3a_w": loss,
        "transient_1p5_to_3a": tr_m,
        "loop": margins,
        "thermal_50c_ambient": therm,
        "setpoints": {
            "feedback_divider": bd.feedback_divider(),
            "uvlo_divider": bd.uvlo_divider(),
            "soft_start": bd.soft_start_cap(),
            "ocp_sense": bd.ocp_sense_resistor(),
        },
    }


def write_csvs() -> None:
    loads, eff = bd.efficiency_curve()
    with open(DATA / "efficiency_curve.csv", "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["iout_a", "efficiency_pct", "loss_w"])
        for i, e in zip(loads, eff):
            w.writerow([f"{i:.2f}", f"{100*e:.2f}", f"{bd.losses(float(i))['total']:.4f}"])
    freqs = np.logspace(1, np.log10(bd.D.fsw), 400)
    bode = bd.loop_response(freqs)
    with open(DATA / "bode_data.csv", "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["freq_hz", "loop_gain_db", "loop_phase_deg"])
        for f, g, p in zip(bode["freq_hz"], bode["gain_db"], bode["phase_deg"]):
            w.writerow([f"{f:.1f}", f"{g:.2f}", f"{p:.1f}"])


def write_plots() -> None:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    # Switching waveform: last 4 cycles of the 30-cycle run.
    wave = bd.switched_waveform(iout=3.0)
    spc = wave["steps_per_cycle"]
    sl = slice(-4 * spc, None)
    t_us = (wave["t_s"][sl] - wave["t_s"][sl][0]) * 1e6
    fig, axes = plt.subplots(3, 1, sharex=True, figsize=(8, 6))
    axes[0].plot(t_us, wave["v_sw_v"][sl]); axes[0].set_ylabel("Vsw [V]")
    axes[0].set_title("Switched simulation, 24 V -> 5 V / 3 A, 400 kHz (simulated, ideal switches)")
    axes[1].plot(t_us, wave["i_l_a"][sl]); axes[1].set_ylabel("iL [A]")
    axes[2].plot(t_us, wave["v_out_v"][sl] * 1e3); axes[2].set_ylabel("Vout [mV]")
    axes[2].set_xlabel("time [us]")
    for ax in axes:
        ax.grid(alpha=0.3)
    fig.tight_layout(); fig.savefig(DATA / "switching_waveform.png", dpi=150); plt.close(fig)

    loads, eff = bd.efficiency_curve()
    fig, ax = plt.subplots(figsize=(8, 4.5))
    ax.plot(loads, 100 * eff, marker="o")
    ax.set_xlabel("load current [A]"); ax.set_ylabel("efficiency [%]")
    ax.set_title("Efficiency vs load at 24 V in (simulated loss model)")
    ax.grid(alpha=0.3); fig.tight_layout()
    fig.savefig(DATA / "efficiency.png", dpi=150); plt.close(fig)

    tr = bd.load_transient(1.5, 3.0)
    fig, ax = plt.subplots(figsize=(8, 4.5))
    ax.plot(tr["t_s"] * 1e6, tr["v_out_v"], label="Vout [V]")
    ax.plot(tr["t_s"] * 1e6, tr["i_load_a"], label="load [A]")
    ax.axhline(5.0, ls="--", alpha=0.5)
    ax.set_xlabel("time [us]"); ax.set_title("Load step 1.5 A -> 3 A (averaged model, simulated)")
    ax.legend(); ax.grid(alpha=0.3); fig.tight_layout()
    fig.savefig(DATA / "transient.png", dpi=150); plt.close(fig)

    freqs = np.logspace(1, np.log10(bd.D.fsw), 800)
    bode = bd.loop_response(freqs)
    m = bd.loop_margins()
    fig, axes = plt.subplots(2, 1, sharex=True, figsize=(8, 6))
    axes[0].semilogx(freqs, bode["gain_db"]); axes[0].axhline(0, ls="--", alpha=0.5)
    axes[0].axvline(m["crossover_hz"], ls=":", alpha=0.7)
    axes[0].set_ylabel("loop gain [dB]")
    axes[0].set_title(f"Bode plot, Type II current-mode loop: fc = {m['crossover_hz']/1e3:.1f} kHz, "
                      f"phase margin = {m['phase_margin_deg']:.0f} deg (simulated)")
    axes[1].semilogx(freqs, bode["phase_deg"]); axes[1].axhline(-180, ls="--", alpha=0.5)
    axes[1].axvline(m["crossover_hz"], ls=":", alpha=0.7)
    axes[1].set_ylabel("phase [deg]"); axes[1].set_xlabel("frequency [Hz]")
    for ax in axes:
        ax.grid(alpha=0.3, which="both")
    fig.tight_layout(); fig.savefig(DATA / "bode.png", dpi=150); plt.close(fig)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--no-plots", action="store_true")
    args = ap.parse_args()
    DATA.mkdir(exist_ok=True)

    results = collect_results()
    (DATA / "results.json").write_text(json.dumps(results, indent=2) + "\n")
    write_csvs()
    if not args.no_plots:
        write_plots()

    op = results["operating_point_24v_3a"]
    print("Buck converter simulation  (24 V -> 5 V / 3 A, 400 kHz)  [SIMULATED]")
    print(f"  duty (ideal / with drops)   {op['duty_ideal']:.3f} / {op['duty_with_drops']:.3f}")
    print(f"  inductor ripple             {op['inductor_ripple_pp_a']:.2f} A pp "
          f"({op['inductor_ripple_pct_of_full_load']:.0f} % of full load)")
    print(f"  peak inductor current       {op['peak_inductor_current_a']:.2f} A "
          f"(OCP limit {bd.D.ocp_limit:.1f} A, Isat req. {bd.D.inductor_isat:.0f} A)")
    print(f"  output ripple (analytic)    {op['output_ripple_mv_pp']:.1f} mV pp")
    sw = results["switched_waveform_check"]
    print(f"  output ripple (switched)    {sw['v_out_ripple_pp_v']*1e3:.1f} mV pp, "
          f"iL ripple {sw['i_l_ripple_pp_a']:.2f} A pp, Vout mean {sw['v_out_mean_v']:.3f} V")
    print("  efficiency                  " + ", ".join(
        f"{k}: {100*v:.1f} %" for k, v in results["efficiency"].items()))
    tr = results["transient_1p5_to_3a"]
    print(f"  load step 1.5->3 A          droop {tr['droop_v']*1e3:.0f} mV, "
          f"settles to 1 % in {tr['settling_1pct_s']*1e6:.0f} us")
    lp = results["loop"]
    print(f"  loop                        fc {lp['crossover_hz']/1e3:.1f} kHz, "
          f"phase margin {lp['phase_margin_deg']:.0f} deg, gain margin "
          f"{'inf' if lp['gain_margin_db'] == float('inf') else f'{lp['gain_margin_db']:.0f} dB'}")
    th = results["thermal_50c_ambient"]
    print(f"  thermal @ 50 C ambient      HS Tj {th['hs_mosfet']['t_junction_c']:.0f} C, "
          f"LS Tj {th['ls_mosfet']['t_junction_c']:.0f} C, "
          f"inductor {th['inductor']['t_hotspot_c']:.0f} C, "
          f"total loss {th['total_loss_w']:.2f} W")
    print(f"  wrote {DATA}/results.json, efficiency_curve.csv, bode_data.csv"
          + ("" if args.no_plots else ", 4 PNG charts"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
