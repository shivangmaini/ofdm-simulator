"""
Unit tests for constellation modulation and demodulation.
"""

import numpy as np
import pytest
from engine.modulation import (
    modulate,
    demodulate,
    get_constellation,
    bits_per_symbol,
)


def test_bits_per_symbol():
    assert bits_per_symbol("QPSK") == 2
    assert bits_per_symbol("16QAM") == 4
    assert bits_per_symbol("64QAM") == 6


def test_constellation_normalization():
    """Verify average symbol energy equals 1.0 for all constellations."""
    for scheme in ["QPSK", "16QAM", "64QAM"]:
        table = get_constellation(scheme)
        symbols = np.array(list(table.values()))
        avg_power = np.mean(np.abs(symbols) ** 2)
        assert np.isclose(avg_power, 1.0, atol=1e-6), f"{scheme} average power was {avg_power}"


def test_qpsk_roundtrip_noiseless():
    """Verify lossless modulation & demodulation for QPSK."""
    rng = np.random.default_rng(123)
    bits = rng.integers(0, 2, size=200)
    symbols = modulate(bits, "QPSK")
    recovered = demodulate(symbols, "QPSK")
    assert np.array_equal(bits, recovered)


def test_16qam_roundtrip_noiseless():
    """Verify lossless modulation & demodulation for 16-QAM."""
    rng = np.random.default_rng(456)
    bits = rng.integers(0, 2, size=400)
    symbols = modulate(bits, "16QAM")
    recovered = demodulate(symbols, "16QAM")
    assert np.array_equal(bits, recovered)


def test_64qam_roundtrip_noiseless():
    """Verify lossless modulation & demodulation for 64-QAM."""
    rng = np.random.default_rng(789)
    bits = rng.integers(0, 2, size=600)
    symbols = modulate(bits, "64QAM")
    recovered = demodulate(symbols, "64QAM")
    assert np.array_equal(bits, recovered)
