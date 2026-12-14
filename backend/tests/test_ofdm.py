"""
Unit tests for OFDM subcarrier mapping, IFFT/FFT, and Cyclic Prefix.
"""

import numpy as np
import pytest
from engine.ofdm import (
    get_subcarrier_indices,
    map_to_subcarriers,
    ofdm_modulate,
    add_cyclic_prefix,
    remove_cyclic_prefix,
    ofdm_demodulate,
    extract_data_subcarriers,
)


def test_subcarrier_indices_dc_skipped():
    """Verify DC (bin 0) is never included in active subcarrier indices."""
    indices = get_subcarrier_indices(fft_size=64, num_data_subcarriers=48)
    assert 0 not in indices
    assert len(indices) == 48
    assert np.all(indices < 64)
    assert np.all(indices > 0)


def test_subcarrier_mapping_and_extraction():
    """Verify symbols placed on subcarriers are extracted losslessly."""
    fft_size = 64
    num_data = 48
    symbols = (np.random.randn(num_data) + 1j * np.random.randn(num_data)) / np.sqrt(2)

    freq_domain = map_to_subcarriers(symbols, fft_size, num_data)
    assert len(freq_domain) == fft_size
    assert freq_domain[0] == 0.0  # DC is null

    extracted = extract_data_subcarriers(freq_domain, fft_size, num_data)
    assert np.allclose(symbols, extracted)


def test_ifft_fft_roundtrip():
    """Verify IFFT followed by FFT recovers frequency-domain vector."""
    N = 64
    x_freq = np.random.randn(N) + 1j * np.random.randn(N)
    x_time = ofdm_modulate(x_freq)
    recovered_freq = ofdm_demodulate(x_time)
    assert np.allclose(x_freq, recovered_freq, atol=1e-10)


def test_cyclic_prefix_insertion_and_removal():
    """Verify cyclic prefix copies the end of symbol and is removed properly."""
    N = 64
    cp_len = 16
    x_time = np.random.randn(N) + 1j * np.random.randn(N)

    with_cp = add_cyclic_prefix(x_time, cp_len)
    assert len(with_cp) == N + cp_len

    # The first cp_len samples must match the last cp_len samples
    assert np.allclose(with_cp[:cp_len], x_time[-cp_len:])
    assert np.allclose(with_cp[cp_len:], x_time)

    removed = remove_cyclic_prefix(with_cp, cp_len)
    assert np.allclose(removed, x_time)
