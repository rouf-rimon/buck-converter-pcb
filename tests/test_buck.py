"""Unit tests for the buck converter design calculations.

Run:  python3 -m unittest discover -s tests -v
These tests pin the design intent (spec limits and physics identities),
not just the current numbers: if a component value changes and breaks
the specification, a test should fail.
"""
import math
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "simulation"))
import buck_design as bd  # noqa: E402


class TestOperatingPoint(unittest.TestCase):
    def test_duty_cycle(self):
        self.assertAlmostEqual(bd.duty_cycle(24.0), 5 / 24, places=6)
        self.assertAlmostEqual(bd.duty_cycle(18.0), 5 / 18, places=6)
        self.assertGreater(bd.duty_with_drops(3.0), bd.duty_cycle())

    def test_inductor_ripple_formula_and_range(self):
        expected = (24 - 5) * (5 / 24) / (10e-6 * 400e3)
        self.assertAlmostEqual(bd.inductor_ripple(24.0), expected, places=6)
        # Design rule: ripple 20-40 % of full load across the input range.
        for vin in (18.0, 24.0, 32.0):
            frac = bd.inductor_ripple(vin) / 3.0
            self.assertTrue(0.20 < frac < 0.40, f"Vin={vin}: ripple {frac:.0%}")

    def test_peak_current_below_ocp_and_saturation(self):
        peak = bd.peak_inductor_current(3.0, vin=32.0)  # worst-case ripple
        self.assertLess(peak, bd.D.ocp_limit)
        self.assertLess(bd.D.ocp_limit, bd.D.inductor_isat)

    def test_ccm_boundary(self):
        self.assertAlmostEqual(bd.ccm_boundary_current(),
                               bd.inductor_ripple() / 2, places=9)

    def test_output_ripple_meets_spec(self):
        # Spec: < 25 mV pp (0.5 % of 5 V) across the input range.
        for vin in (18.0, 24.0, 32.0):
            self.assertLess(bd.output_ripple(vin)["total_v"], 0.025)

    def test_input_cap_rms(self):
        d = 5 / 24
        self.assertAlmostEqual(bd.input_cap_rms(3.0),
                               3.0 * math.sqrt(d * (1 - d)), places=6)
        # Selected bank must be rated above this (selection requirement).
        self.assertLess(bd.input_cap_rms(3.0), 1.5)


class TestEfficiency(unittest.TestCase):
    def test_full_load_efficiency(self):
        eff = bd.efficiency(3.0)
        self.assertTrue(0.92 < eff < 0.97, f"efficiency {eff:.1%}")

    def test_efficiency_falls_at_light_load_and_high_vin(self):
        self.assertLess(bd.efficiency(0.1), bd.efficiency(3.0))
        self.assertLess(bd.efficiency(3.0, vin=32.0), bd.efficiency(3.0, vin=18.0))

    def test_losses_sum_and_dominant_term(self):
        loss = bd.losses(3.0)
        parts = sum(v for k, v in loss.items() if k != "total")
        self.assertAlmostEqual(parts, loss["total"], places=9)
        # At 400 kHz / 24 V the high-side switching loss is the largest
        # single term -- the key design trade-off of this converter.
        biggest = max((k for k in loss if k != "total"), key=lambda k: loss[k])
        self.assertEqual(biggest, "hs_switching")

    def test_energy_balance(self):
        iout = 3.0
        p_in = bd.input_current_avg(iout) * 24.0
        self.assertAlmostEqual(p_in, 5.0 * iout + bd.losses(iout)["total"], places=6)


class TestSwitchedSimulation(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.wave = bd.switched_waveform(iout=3.0)
        cls.rip = bd.ripple_from_waveform(cls.wave)

    def test_switched_ripple_matches_analytic(self):
        self.assertAlmostEqual(self.rip["i_l_ripple_pp_a"],
                               bd.inductor_ripple(), delta=0.05)
        # Switched Vout ripple is below the analytic sum because the
        # capacitive and ESR terms peak at different instants.
        self.assertLess(self.rip["v_out_ripple_pp_v"],
                        bd.output_ripple()["total_v"])
        self.assertLess(self.rip["v_out_ripple_pp_v"], 0.025)

    def test_switched_steady_state(self):
        self.assertAlmostEqual(self.rip["v_out_mean_v"], 5.0, delta=0.02)
        self.assertAlmostEqual(self.rip["i_l_mean_a"], 3.0, delta=0.05)


class TestLoopAndTransient(unittest.TestCase):
    def test_loop_margins(self):
        m = bd.loop_margins()
        self.assertTrue(20e3 < m["crossover_hz"] < 60e3)
        self.assertTrue(45 < m["phase_margin_deg"] < 85,
                        f"PM {m['phase_margin_deg']:.0f} deg")
        self.assertGreater(m["gain_margin_db"], 10)

    def test_load_step_droop_and_settling(self):
        m = bd.transient_metrics(bd.load_transient(1.5, 3.0))
        self.assertLess(m["droop_v"], 0.150)          # spec: < 150 mV (3 %)
        self.assertLess(m["settling_1pct_s"], 200e-6)
        down = bd.transient_metrics(bd.load_transient(3.0, 1.5))
        self.assertLess(down["overshoot_v"], 0.150)


class TestThermalAndSetpoints(unittest.TestCase):
    def test_thermal_headroom(self):
        for t_amb in (50.0, 70.0):
            th = bd.thermal_estimate(3.0, t_ambient=t_amb)
            self.assertLess(th["hs_mosfet"]["t_junction_c"], 125)
            self.assertLess(th["ls_mosfet"]["t_junction_c"], 125)
            self.assertLess(th["inductor"]["t_hotspot_c"], 125)

    def test_feedback_divider(self):
        fb = bd.feedback_divider()
        self.assertLess(abs(fb["error_pct"]), 1.0)
        self.assertAlmostEqual(fb["vout_actual_v"], 4.984, places=3)

    def test_soft_start_inrush(self):
        ss = bd.soft_start_cap()
        self.assertLess(ss["cout_inrush_a"], 0.5)     # << OCP limit
        self.assertTrue(10e-9 < ss["css_f"] < 1e-6)  # standard cap range

    def test_uvlo_starts_below_vin_min(self):
        self.assertLess(bd.uvlo_divider()["v_start_v"], bd.D.vin_min)

    def test_ocp_sense_resistor(self):
        ocp = bd.ocp_sense_resistor()
        self.assertAlmostEqual(ocp["r_sense_ohm"] * bd.D.ocp_limit, 0.050, places=6)
        self.assertLess(ocp["power_at_full_load_w"], 0.25)  # 2512 / 0.5 W part


if __name__ == "__main__":
    unittest.main()
