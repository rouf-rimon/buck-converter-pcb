"""Design calculations for the 24 V -> 5 V / 3 A synchronous buck converter.

Pure functions, no I/O: the simulation script, the tests and the docs all
draw their numbers from here so they can never drift apart.

Status: analytical / averaged-model design phase. Nothing in this file is
a hardware measurement. Component parameters are representative values
for the selected part classes (see docs/component-selection.md) and must
be re-checked against the exact datasheets before fabrication.
"""
from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np


@dataclass(frozen=True)
class BuckDesign:
    # --- specification -------------------------------------------------
    vin_nom: float = 24.0        # V, nominal input (industrial 24 V bus)
    vin_min: float = 18.0        # V
    vin_max: float = 32.0        # V, continuous design maximum
    vout: float = 5.0            # V
    iout_max: float = 3.0        # A
    fsw: float = 400e3           # Hz

    # --- power stage ---------------------------------------------------
    inductance: float = 10e-6    # H, shielded inductor
    inductor_dcr: float = 15e-3  # ohm
    inductor_isat: float = 6.0   # A (selection requirement, > OCP limit)
    cout_eff: float = 128e-6     # F, effective after DC-bias derating
    cout_esr: float = 5e-3       # ohm, equivalent parallel ESR
    cin_eff: float = 120e-6      # F, effective input capacitance

    # --- MOSFETs (60 V class, see component-selection.md) --------------
    rds_hs: float = 12e-3        # ohm, high-side, hot
    rds_ls: float = 8e-3         # ohm, low-side, hot
    qg_hs: float = 12e-9         # C
    qg_ls: float = 18e-9         # C
    vdrive: float = 10.0         # V gate drive
    t_switch: float = 20e-9      # s, combined rise+fall (estimate)
    t_dead: float = 20e-9        # s, dead time per edge
    vf_body: float = 0.8         # V, body-diode drop during dead time

    # --- fixed / semi-fixed losses --------------------------------------
    core_loss_full: float = 0.080   # W at full ripple (estimate)
    iq_controller: float = 2e-3     # A from Vin

    # --- control loop (peak current-mode, Type II) ----------------------
    fc_target: float = 35e3      # Hz crossover target (~fsw/11)
    vref: float = 0.8            # V feedback reference (verify in datasheet)

    # --- protection ------------------------------------------------------
    ocp_limit: float = 4.2       # A peak current limit set-point


D = BuckDesign()


# ----------------------------------------------------------------------
# Steady-state operating point
# ----------------------------------------------------------------------
def duty_cycle(vin: float = D.vin_nom, vout: float = D.vout) -> float:
    """Ideal CCM duty cycle."""
    return vout / vin


def duty_with_drops(iout: float, vin: float = D.vin_nom) -> float:
    """Duty needed once conduction drops are included (first order)."""
    d = duty_cycle(vin)
    r_series = d * D.rds_hs + (1 - d) * D.rds_ls + D.inductor_dcr
    return (D.vout + iout * r_series) / vin


def inductor_ripple(vin: float = D.vin_nom) -> float:
    """Peak-to-peak inductor current ripple, CCM: (Vin-Vout)*D/(L*fsw)."""
    d = duty_cycle(vin)
    return (vin - D.vout) * d / (D.inductance * D.fsw)


def peak_inductor_current(iout: float, vin: float = D.vin_nom) -> float:
    return iout + inductor_ripple(vin) / 2


def inductor_rms(iout: float, vin: float = D.vin_nom) -> float:
    ripple = inductor_ripple(vin)
    return math.sqrt(iout**2 + ripple**2 / 12)


def ccm_boundary_current(vin: float = D.vin_nom) -> float:
    """Load below which a diode-emulation design would enter DCM.

    This design uses forced-CCM synchronous rectification, so the
    inductor current is allowed to go negative at light load; the
    boundary is still the point where ripple stops shrinking.
    """
    return inductor_ripple(vin) / 2


def output_ripple(vin: float = D.vin_nom) -> dict:
    """Output voltage ripple: capacitive term + ESR term (peak-to-peak)."""
    di = inductor_ripple(vin)
    dv_cap = di / (8 * D.fsw * D.cout_eff)
    dv_esr = di * D.cout_esr
    return {"capacitive_v": dv_cap, "esr_v": dv_esr, "total_v": dv_cap + dv_esr}


def input_cap_rms(iout: float, vin: float = D.vin_nom) -> float:
    """RMS ripple current the input capacitor bank must carry."""
    d = duty_cycle(vin)
    return iout * math.sqrt(d * (1 - d))


def input_current_avg(iout: float, vin: float = D.vin_nom) -> float:
    return D.vout * iout / (vin * efficiency(iout, vin))


# ----------------------------------------------------------------------
# Loss model / efficiency
# ----------------------------------------------------------------------
def losses(iout: float, vin: float = D.vin_nom) -> dict:
    """Itemised loss estimate (W). Every term is a named mechanism so the
    efficiency curve can be argued line by line in a design review."""
    d = duty_cycle(vin)
    di = inductor_ripple(vin)
    i_rms = inductor_rms(iout, vin)

    hs_cond = i_rms**2 * d * D.rds_hs
    ls_cond = i_rms**2 * (1 - d) * D.rds_ls
    # Hard switching of the high-side device (voltage/current overlap).
    hs_switch = 0.5 * vin * max(iout, 0.0) * D.t_switch * D.fsw
    gate = (D.qg_hs + D.qg_ls) * D.vdrive * D.fsw
    dead = D.vf_body * abs(iout) * 2 * D.t_dead * D.fsw
    inductor_cu = i_rms**2 * D.inductor_dcr
    # Core loss scales roughly with ripple^2 and is ~load independent in CCM.
    core = D.core_loss_full * (di / inductor_ripple(D.vin_nom)) ** 2
    cap_esr = (di**2 / 12) * D.cout_esr + input_cap_rms(iout, vin) ** 2 * 10e-3
    controller = vin * D.iq_controller

    out = {
        "hs_conduction": hs_cond,
        "ls_conduction": ls_cond,
        "hs_switching": hs_switch,
        "gate_drive": gate,
        "dead_time": dead,
        "inductor_copper": inductor_cu,
        "inductor_core": core,
        "capacitor_esr": cap_esr,
        "controller_iq": controller,
    }
    out["total"] = sum(out.values())
    return out


def efficiency(iout: float, vin: float = D.vin_nom) -> float:
    if iout <= 0:
        return 0.0
    p_out = D.vout * iout
    return p_out / (p_out + losses(iout, vin)["total"])


def efficiency_curve(loads=None, vin: float = D.vin_nom):
    if loads is None:
        loads = np.concatenate(([0.05, 0.1, 0.25, 0.5], np.arange(0.75, 3.01, 0.25)))
    loads = np.asarray(loads, dtype=float)
    eff = np.array([efficiency(float(i), vin) for i in loads])
    return loads, eff


# ----------------------------------------------------------------------
# Control loop: peak current-mode plant + Type II compensation
# ----------------------------------------------------------------------
def loop_response(freqs):
    """Open-loop gain/phase of the compensated current-mode loop.

    Plant (current-mode control-to-output, averaged):
        single pole at fp = 1/(2*pi*Rload*Cout), ESR zero at
        fz = 1/(2*pi*ESR*Cout), plus a transport delay of half a
        switching period for the modulator / sampling effect.
    Compensator (Type II): integrator, zero placed at the plant pole,
    high-frequency pole at fsw/2. Integrator gain is set so |T| = 1
    at fc_target; the resulting phase margin is then a prediction,
    not an input.
    """
    f = np.asarray(freqs, dtype=float)
    s = 2j * np.pi * f
    r_load = D.vout / D.iout_max
    fp = 1 / (2 * np.pi * r_load * D.cout_eff)
    fz_esr = 1 / (2 * np.pi * D.cout_esr * D.cout_eff)

    # Plant normalised to unity DC gain; absolute gain is absorbed into
    # the compensator integrator constant below.
    plant = (1 + s / (2 * np.pi * fz_esr)) / (1 + s / (2 * np.pi * fp))
    delay = np.exp(-s * 0.5 / D.fsw)

    def compensator(k_int):
        return (k_int / s) * (1 + s / (2 * np.pi * fp)) / (1 + s / (2 * np.pi * D.fsw / 2))

    # Solve k_int for unity loop gain at fc_target.
    s_c = 2j * np.pi * D.fc_target
    plant_c = (1 + s_c / (2 * np.pi * fz_esr)) / (1 + s_c / (2 * np.pi * fp))
    comp_unit_c = (1 / s_c) * (1 + s_c / (2 * np.pi * fp)) / (1 + s_c / (2 * np.pi * D.fsw / 2))
    k_int = 1.0 / abs(plant_c * comp_unit_c)

    loop = plant * delay * compensator(k_int)
    gain_db = 20 * np.log10(np.abs(loop))
    phase_deg = np.degrees(np.unwrap(np.angle(loop)))
    return {
        "freq_hz": f,
        "gain_db": gain_db,
        "phase_deg": phase_deg,
        "plant_pole_hz": fp,
        "esr_zero_hz": fz_esr,
        "k_int": k_int,
    }


def loop_margins():
    """Crossover frequency, phase margin and gain margin from the Bode data."""
    freqs = np.logspace(1, math.log10(D.fsw), 4000)
    r = loop_response(freqs)
    g, ph, f = r["gain_db"], r["phase_deg"], r["freq_hz"]

    # Crossover: first 0 dB crossing going down.
    idx = np.where((g[:-1] > 0) & (g[1:] <= 0))[0][0]
    frac = g[idx] / (g[idx] - g[idx + 1])
    fc = float(np.exp(np.log(f[idx]) + frac * (np.log(f[idx + 1]) - np.log(f[idx]))))
    phase_at_fc = float(ph[idx] + frac * (ph[idx + 1] - ph[idx]))
    pm = 180.0 + phase_at_fc

    # Gain margin: gain where phase crosses -180 deg (if it does in range).
    gm = float("inf")
    below = np.where(ph <= -180)[0]
    if len(below):
        j = below[0]
        gm = float(-g[j])
    return {"crossover_hz": fc, "phase_margin_deg": pm, "gain_margin_db": gm,
            "plant_pole_hz": r["plant_pole_hz"], "esr_zero_hz": r["esr_zero_hz"]}


# ----------------------------------------------------------------------
# Switched simulation (fixed duty, steady state) -- "LTspice-style"
# ----------------------------------------------------------------------
def switched_waveform(iout: float = 3.0, vin: float = D.vin_nom,
                      cycles: int = 30, steps_per_cycle: int = 500):
    """Time-domain switched simulation with conduction drops and ESR.

    Ideal switches with Rds(on), inductor DCR, output cap ESR. This is
    the Python equivalent of a first LTspice .tran run: it validates
    ripple and switch-node behaviour, not ringing/EMI (no parasitics).
    """
    period = 1 / D.fsw
    dt = period / steps_per_cycle
    n = cycles * steps_per_cycle
    duty = duty_with_drops(iout, vin)
    r_load = D.vout / iout

    t = np.arange(n) * dt
    i_l = np.empty(n)
    v_out = np.empty(n)
    v_sw = np.empty(n)
    # Start at the inductor-current valley (start of the on-time) so the
    # run begins in steady state instead of ringing for hundreds of cycles.
    i_cur, v_cap = iout - inductor_ripple(vin) / 2, D.vout
    for k in range(n):
        phase = (k % steps_per_cycle) / steps_per_cycle
        # Fraction of this time step the high-side switch is on (avoids
        # duty quantisation to whole time steps).
        hs_frac = min(max((duty - phase) * steps_per_cycle, 0.0), 1.0)
        # Output node: capacitor in series with ESR, load in parallel.
        # Solve v_out from i_l = i_cap + v_out/R, v_out = v_cap + i_cap*ESR.
        i_cap = (i_cur - v_cap / r_load) / (1 + D.cout_esr / r_load)
        v_o = v_cap + i_cap * D.cout_esr
        v_node = hs_frac * (vin - i_cur * D.rds_hs) + (1 - hs_frac) * (-i_cur * D.rds_ls)
        di = (v_node - v_o - i_cur * D.inductor_dcr) / D.inductance * dt
        i_cur += di
        v_cap += i_cap / D.cout_eff * dt
        i_l[k], v_out[k], v_sw[k] = i_cur, v_o, v_node
    return {"t_s": t, "i_l_a": i_l, "v_out_v": v_out, "v_sw_v": v_sw,
            "duty": duty, "dt_s": dt, "steps_per_cycle": steps_per_cycle}


def ripple_from_waveform(wave, last_cycles: int = 5) -> dict:
    n = last_cycles * wave["steps_per_cycle"]
    il, vo = wave["i_l_a"][-n:], wave["v_out_v"][-n:]
    return {
        "i_l_ripple_pp_a": float(il.max() - il.min()),
        "i_l_mean_a": float(il.mean()),
        "v_out_ripple_pp_v": float(vo.max() - vo.min()),
        "v_out_mean_v": float(vo.mean()),
    }


# ----------------------------------------------------------------------
# Load transient (averaged current-mode model)
# ----------------------------------------------------------------------
def load_transient(i_before: float = 1.5, i_after: float = 3.0,
                   t_step: float = 100e-6, t_end: float = 600e-6, dt: float = 0.25e-6):
    """Averaged closed-loop load-step response.

    Voltage loop: PI (the low-frequency part of the Type II network)
    commanding inductor current; the inner current loop is modelled as
    a first-order lag at fsw/6 with slew limiting by the available
    inductor voltage. Output ESR adds the instantaneous step.
    """
    n = int(t_end / dt)
    t = np.arange(n) * dt
    v = np.empty(n)
    i_l = np.empty(n)
    i_load = np.where(t < t_step, i_before, i_after)

    kp = 2 * math.pi * D.fc_target * D.cout_eff          # A/V
    fp = 1 / (2 * math.pi * (D.vout / D.iout_max) * D.cout_eff)
    ki = kp * 2 * math.pi * fp                            # A/(V*s)
    tau_current = 1 / (2 * math.pi * D.fsw / 6)

    v_cap, i_cur, integral = D.vout, i_before, i_before / ki
    for k in range(n):
        i_cap = i_cur - i_load[k]
        v_o = v_cap + i_cap * D.cout_esr
        err = D.vout - v_o
        integral += err * dt
        i_cmd = min(max(kp * err + ki * integral, 0.0), D.ocp_limit)
        # Current loop lag + physical slew limit (Vin-Vout)/L up, -Vout/L down.
        di = (i_cmd - i_cur) / tau_current * dt
        di = min(max(di, -D.vout / D.inductance * dt),
                 (D.vin_nom - D.vout) / D.inductance * dt)
        i_cur += di
        v_cap += i_cap / D.cout_eff * dt
        v[k], i_l[k] = v_o, i_cur
    return {"t_s": t, "v_out_v": v, "i_l_a": i_l, "i_load_a": i_load,
            "t_step_s": t_step}


def transient_metrics(tr) -> dict:
    t, v = tr["t_s"], tr["v_out_v"]
    after = t >= tr["t_step_s"]
    v_min = float(v[after].min())
    # Settling: last time |v - 5 V| exceeds 1 % (50 mV) after the step.
    outside = np.where(after & (np.abs(v - D.vout) > 0.01 * D.vout))[0]
    settle = float(t[outside[-1]] - tr["t_step_s"]) if len(outside) else 0.0
    return {"droop_v": D.vout - v_min, "v_min_v": v_min,
            "overshoot_v": float(v[after].max() - D.vout),
            "settling_1pct_s": settle}


# ----------------------------------------------------------------------
# Thermal estimate
# ----------------------------------------------------------------------
def thermal_estimate(iout: float = 3.0, t_ambient: float = 50.0,
                     vin: float = D.vin_nom) -> dict:
    """Junction / hot-spot estimates with PCB-level thermal resistances.

    RthJA values assume the layout in docs/pcb-layout-spec.md (thermal
    via array under the exposed pad, 2 oz outer copper, ground pour).
    They are estimates to be replaced by thermocouple data at bring-up.
    """
    loss = losses(iout, vin)
    p_hs = loss["hs_conduction"] + loss["hs_switching"] + 0.4 * loss["gate_drive"]
    p_ls = loss["ls_conduction"] + loss["dead_time"] + 0.6 * loss["gate_drive"]
    p_ind = loss["inductor_copper"] + loss["inductor_core"]
    rth = {"hs_mosfet": 40.0, "ls_mosfet": 40.0, "inductor": 35.0}  # degC/W
    return {
        "t_ambient_c": t_ambient,
        "hs_mosfet": {"power_w": p_hs, "rth_ja_c_per_w": rth["hs_mosfet"],
                      "t_junction_c": t_ambient + p_hs * rth["hs_mosfet"]},
        "ls_mosfet": {"power_w": p_ls, "rth_ja_c_per_w": rth["ls_mosfet"],
                      "t_junction_c": t_ambient + p_ls * rth["ls_mosfet"]},
        "inductor": {"power_w": p_ind, "rth_ja_c_per_w": rth["inductor"],
                     "t_hotspot_c": t_ambient + p_ind * rth["inductor"]},
        "total_loss_w": loss["total"],
    }


# ----------------------------------------------------------------------
# Protection / set-point calculations
# ----------------------------------------------------------------------
def feedback_divider(r_bottom: float = 10e3) -> dict:
    """FB divider for Vref = 0.8 V; nearest E96 top resistor chosen."""
    r_top_ideal = r_bottom * (D.vout / D.vref - 1)
    r_top_e96 = 52.3e3
    vout_actual = D.vref * (1 + r_top_e96 / r_bottom)
    return {"r_top_ideal_ohm": r_top_ideal, "r_top_e96_ohm": r_top_e96,
            "r_bottom_ohm": r_bottom, "vout_actual_v": vout_actual,
            "error_pct": 100 * (vout_actual - D.vout) / D.vout}


def uvlo_divider(v_start: float = 16.0, v_en_threshold: float = 1.2,
                 r_bottom: float = 10e3) -> dict:
    """EN/UVLO divider: converter starts at v_start (below vin_min=18 V
    so a sagging 24 V bus does not chatter the output)."""
    r_top = r_bottom * (v_start / v_en_threshold - 1)
    return {"v_start_v": v_start, "r_top_ideal_ohm": r_top,
            "r_bottom_ohm": r_bottom}


def soft_start_cap(t_ss: float = 5e-3, i_ss: float = 10e-6) -> dict:
    """Css for a ~5 ms output ramp: Css = Iss * tss / Vref.
    Inrush into Cout: I = Cout * dV/dt = 128 uF * 5 V / 5 ms = 0.13 A."""
    css = i_ss * t_ss / D.vref
    return {"t_ss_s": t_ss, "css_f": css,
            "cout_inrush_a": D.cout_eff * D.vout / t_ss}


def ocp_sense_resistor(v_sense_threshold: float = 50e-3) -> dict:
    """Current-sense resistor for the 4.2 A peak limit (if external
    sensing is used instead of inductor-DCR sensing)."""
    r = v_sense_threshold / D.ocp_limit
    p = inductor_rms(D.iout_max) ** 2 * r
    return {"r_sense_ohm": r, "power_at_full_load_w": p,
            "ocp_limit_a": D.ocp_limit}
