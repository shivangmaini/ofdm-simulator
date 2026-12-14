"""
Unit tests for channel models and equalization.
"""

import numpy as np
import pytest
from engine.channel import (
    ideal_channel,
    awgn_channel,
    multipath_channel,
    get_channel_frequency_response,
    frequency_domain_equalize,
)


def test_ideal_channel():
    """Verify ideal channel passes signal unmodified."""
    sig = np.random.randn(100) + 1j * np.random.randn(100)
    out = ideal_channel(sig)
    assert np.allclose(sig, out)


def test_awgn_channel_power():
    """Verify noise variance corresponds to the specified SNR."""
    sig = (np.random.randn(10000) + 1j * np.random.randn(10000)) / np.sqrt(2)
    sig_power = np.mean(np.abs(sig) ** 2)

    snr_db = 10.0
    rx, noise = awgn_channel(sig, snr_db=snr_db, seed=42)

    measured_noise_power = np.mean(np.abs(noise) ** 2)
    expected_noise_power = sig_power / (10.0 ** (snr_db / 10.0))

    # Allow 10% statistical variance for 10000 samples
    assert np.isclose(measured_noise_power, expected_noise_power, rtol=0.1)


def test_multipath_frequency_domain_equalization():
    """Verify frequency-domain equalizer recovers transmitted subcarriers."""
    N = 64
    taps = np.array([1.0, 0.0, 0.5j, 0.2], dtype=complex)
    H = get_channel_frequency_response(taps, N)

    # Frequency-domain transmitted symbols
    tx_fd = np.random.randn(N) + 1j * np.random.randn(N)

    # In frequency domain, received symbol is H * tx_fd (noiseless)
    rx_fd = tx_fd * H

    eq_fd = frequency_domain_equalize(rx_fd, H, epsilon=1e-8)
    assert np.allclose(tx_fd, eq_fd, atol=1e-2)
