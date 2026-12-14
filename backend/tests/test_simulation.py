"""
Integration tests for the complete OFDM simulation pipeline.
"""

import numpy as np
import pytest
from engine.simulation import SimulationConfig, run_simulation, run_ber_sweep


def test_simulation_ideal_channel_zero_ber():
    """Verify ideal channel yields BER = 0 for all modulations."""
    for mod in ["QPSK", "16QAM", "64QAM"]:
        cfg = SimulationConfig(
            modulation=mod,
            channel_type="ideal",
            num_symbols=10,
            seed=42,
        )
        res = run_simulation(cfg)
        assert res.ber_stats["ber"] == 0.0, f"Ideal channel had BER > 0 for {mod}"
        assert res.ber_stats["num_errors"] == 0


def test_simulation_reproducibility():
    """Verify same seed produces identical results."""
    cfg1 = SimulationConfig(modulation="QPSK", channel_type="AWGN", snr_db=10, seed=1234)
    cfg2 = SimulationConfig(modulation="QPSK", channel_type="AWGN", snr_db=10, seed=1234)

    res1 = run_simulation(cfg1)
    res2 = run_simulation(cfg2)

    assert np.array_equal(res1.tx_bits, res2.tx_bits)
    assert np.array_equal(res1.rx_bits, res2.rx_bits)
    assert res1.ber_stats["ber"] == res2.ber_stats["ber"]


def test_simulation_ber_decreases_with_snr():
    """Verify higher SNR results in lower or equal BER."""
    cfg_low = SimulationConfig(modulation="QPSK", channel_type="AWGN", snr_db=2.0, num_symbols=50, seed=99)
    cfg_high = SimulationConfig(modulation="QPSK", channel_type="AWGN", snr_db=18.0, num_symbols=50, seed=99)

    res_low = run_simulation(cfg_low)
    res_high = run_simulation(cfg_high)

    assert res_low.ber_stats["ber"] > res_high.ber_stats["ber"]
    assert res_high.ber_stats["ber"] == 0.0 or res_high.ber_stats["ber"] < 0.01


def test_ber_sweep():
    """Verify BER sweep produces expected keys and output lengths."""
    cfg = SimulationConfig(modulation="QPSK", channel_type="AWGN", num_symbols=20, seed=42)
    snrs = [0.0, 5.0, 10.0]
    out = run_ber_sweep(cfg, snrs)

    assert len(out["snr_values"]) == 3
    assert len(out["simulated_ber"]) == 3
    assert len(out["theoretical_ber"]) == 3
    assert out["modulation"] == "QPSK"
