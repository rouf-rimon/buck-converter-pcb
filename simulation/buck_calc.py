"""First-order design calculations for the 24 V to 5 V / 3 A buck converter.

These are hand-calculation checks to sit alongside the LTspice simulation;
they are not a substitute for simulation or bench measurement.
"""


def duty_cycle(vin, vout):
    return vout / vin


def inductor_ripple_a(vin, vout, inductance_h, freq_hz):
    d = duty_cycle(vin, vout)
    return (vin - vout) * d / (inductance_h * freq_hz)


def output_ripple_v(ripple_a, capacitance_f, freq_hz):
    return ripple_a / (8 * capacitance_f * freq_hz)


def efficiency(pout_w, losses_w):
    return pout_w / (pout_w + losses_w)


if __name__ == "__main__":
    assert abs(duty_cycle(24, 5) - 0.20833) < 1e-4
    assert inductor_ripple_a(24, 5, 10e-6, 400e3) > 0
    assert 0 < efficiency(15, 0.8) < 1
    print("buck_calc checks passed: duty=%.3f" % duty_cycle(24, 5))
