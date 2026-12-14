"""
OFDM transmitter and receiver operations.

Implements subcarrier mapping, IFFT/FFT modulation/demodulation,
and cyclic prefix insertion/removal.
"""

import numpy as np
from typing import Tuple


def get_subcarrier_indices(fft_size: int, num_data_subcarriers: int) -> np.ndarray:
    """
    Compute the FFT-bin indices used for data subcarriers.

    Data subcarriers are placed symmetrically around DC (index 0), skipping DC.
    Half of the subcarriers go in the positive-frequency bins (indices 1, 2, ...),
    and the other half go in the negative-frequency bins (indices N-1, N-2, ...).

    Args:
        fft_size: Total number of FFT bins (N).
        num_data_subcarriers: Number of data subcarriers to place.

    Returns:
        1-D integer array of subcarrier indices, sorted in ascending order.
    """
    if num_data_subcarriers >= fft_size:
        raise ValueError(
            f"num_data_subcarriers ({num_data_subcarriers}) must be < fft_size ({fft_size})"
        )

    half = num_data_subcarriers // 2
    # Positive-frequency bins: 1, 2, ..., half
    pos_indices = np.arange(1, half + 1)
    # Negative-frequency bins: N - half, N - half + 1, ..., N - 1
    neg_indices = np.arange(fft_size - half, fft_size)

    # If odd number of data subcarriers, add one more positive-frequency bin
    if num_data_subcarriers % 2 == 1:
        pos_indices = np.arange(1, half + 2)

    indices = np.concatenate([pos_indices, neg_indices])
    return np.sort(indices)


def map_to_subcarriers(
    symbols: np.ndarray,
    fft_size: int,
    num_data_subcarriers: int,
) -> np.ndarray:
    """
    Map data symbols onto active subcarriers in the frequency domain.

    Symbols are placed on the data subcarrier indices, with all other bins
    (including DC) set to zero.

    Args:
        symbols: 1-D complex array of length num_data_subcarriers.
        fft_size: Total FFT size.
        num_data_subcarriers: Number of data subcarriers.

    Returns:
        1-D complex array of length fft_size (frequency-domain OFDM symbol).
    """
    symbols = np.asarray(symbols, dtype=complex)
    if len(symbols) != num_data_subcarriers:
        raise ValueError(
            f"Expected {num_data_subcarriers} symbols, got {len(symbols)}"
        )

    freq_domain = np.zeros(fft_size, dtype=complex)
    indices = get_subcarrier_indices(fft_size, num_data_subcarriers)
    freq_domain[indices] = symbols
    return freq_domain


def ofdm_modulate(freq_domain: np.ndarray) -> np.ndarray:
    """
    Convert frequency-domain OFDM symbol to time domain via IFFT.

    NumPy's ifft applies the 1/N scaling by default. We use this consistently
    throughout the pipeline (ifft at Tx, fft at Rx).

    Args:
        freq_domain: 1-D complex array (frequency-domain symbol).

    Returns:
        1-D complex array (time-domain OFDM symbol).
    """
    return np.fft.ifft(freq_domain)


def add_cyclic_prefix(time_signal: np.ndarray, cp_length: int) -> np.ndarray:
    """
    Insert a cyclic prefix by copying the last `cp_length` samples to the front.

    The cyclic prefix converts linear convolution (from the channel) into
    circular convolution, enabling single-tap frequency-domain equalization.

    Args:
        time_signal: 1-D complex time-domain OFDM symbol of length N.
        cp_length: Number of samples to copy from the end to the beginning.

    Returns:
        1-D complex array of length N + cp_length.
    """
    if cp_length < 0:
        raise ValueError(f"cp_length must be >= 0, got {cp_length}")
    if cp_length > len(time_signal):
        raise ValueError(
            f"cp_length ({cp_length}) exceeds signal length ({len(time_signal)})"
        )
    cp = time_signal[-cp_length:]
    return np.concatenate([cp, time_signal])


def remove_cyclic_prefix(received: np.ndarray, cp_length: int) -> np.ndarray:
    """
    Remove the cyclic prefix by discarding the first `cp_length` samples.

    Args:
        received: 1-D complex received signal (length N + cp_length).
        cp_length: Number of samples to discard from the front.

    Returns:
        1-D complex array of length N (the original OFDM symbol duration).
    """
    if cp_length < 0:
        raise ValueError(f"cp_length must be >= 0, got {cp_length}")
    return received[cp_length:]


def ofdm_demodulate(time_signal: np.ndarray) -> np.ndarray:
    """
    Convert time-domain signal back to frequency domain via FFT.

    This is the inverse of ofdm_modulate. Since ofdm_modulate uses ifft (1/N),
    we use fft here so the round-trip is identity.

    Args:
        time_signal: 1-D complex time-domain OFDM symbol.

    Returns:
        1-D complex array (frequency-domain symbol).
    """
    return np.fft.fft(time_signal)


def extract_data_subcarriers(
    freq_domain: np.ndarray,
    fft_size: int,
    num_data_subcarriers: int,
) -> np.ndarray:
    """
    Extract data symbols from the received frequency-domain OFDM symbol.

    Uses the same subcarrier indices as `map_to_subcarriers`.

    Args:
        freq_domain: 1-D complex frequency-domain array of length fft_size.
        fft_size: Total FFT size.
        num_data_subcarriers: Number of data subcarriers.

    Returns:
        1-D complex array of length num_data_subcarriers.
    """
    indices = get_subcarrier_indices(fft_size, num_data_subcarriers)
    return freq_domain[indices]
