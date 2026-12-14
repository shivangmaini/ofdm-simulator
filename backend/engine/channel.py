"""
Channel models for OFDM simulation.

Implements ideal (noiseless), AWGN, and multipath fading channels,
plus frequency-domain equalization.
"""

import numpy as np
from typing import Optional, Tuple


# Default multipath channel taps: delays at samples 0, 2, and 5
DEFAULT_MULTIPATH_TAPS = np.array([1.0, 0.0, 0.6j, 0.0, 0.0, 0.3], dtype=complex)


def ideal_channel(signal: np.ndarray) -> np.ndarray:
    """
    Ideal channel: returns the signal unchanged.

    Args:
        signal: 1-D complex transmit signal.

    Returns:
        Copy of the input signal.
    """
    return np.array(signal, dtype=complex)


def awgn_channel(
    signal: np.ndarray,
    snr_db: float,
    seed: Optional[int] = None,
) -> Tuple[np.ndarray, np.ndarray]:
    """
    Additive White Gaussian Noise channel.

    Noise power is computed relative to the measured signal power:
        noise_power = signal_power / 10^(snr_db / 10)

    Complex Gaussian noise: n = (n_r + j·n_i) where n_r, n_i are each
    drawn from N(0, noise_power/2), yielding E[|n|^2] = noise_power.

    Args:
        signal: 1-D complex transmit signal.
        snr_db: Signal-to-noise ratio in dB.
        seed: Random seed for reproducibility.

    Returns:
        (received_signal, noise) tuple.
    """
    rng = np.random.default_rng(seed)
    signal = np.asarray(signal, dtype=complex)

    # Signal power (mean energy per sample)
    sig_power = np.mean(np.abs(signal) ** 2)

    if sig_power < 1e-30:
        # Signal is essentially zero; just return it
        noise = np.zeros_like(signal)
        return signal.copy(), noise

    # Noise power from SNR definition: SNR = P_signal / P_noise
    snr_linear = 10.0 ** (snr_db / 10.0)
    noise_power = sig_power / snr_linear

    # Complex Gaussian noise with variance noise_power
    # Each component (real, imag) has variance noise_power/2
    noise = np.sqrt(noise_power / 2.0) * (
        rng.standard_normal(len(signal)) + 1j * rng.standard_normal(len(signal))
    )

    return signal + noise, noise


def multipath_channel(
    signal: np.ndarray,
    snr_db: float,
    channel_taps: Optional[np.ndarray] = None,
    seed: Optional[int] = None,
) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
    """
    Multipath fading channel with AWGN.

    The signal is convolved with the channel impulse response (taps), then
    AWGN is added. The output is truncated to the original signal length.

    Args:
        signal: 1-D complex transmit signal.
        snr_db: Signal-to-noise ratio in dB (applied after channel filtering).
        channel_taps: Complex channel impulse response. Defaults to
            [1.0, 0.0, 0.6j, 0.0, 0.0, 0.3].
        seed: Random seed for reproducibility.

    Returns:
        (received_signal, noise, channel_taps) tuple.
        received_signal has the same length as the input signal.
    """
    signal = np.asarray(signal, dtype=complex)

    if channel_taps is None:
        channel_taps = DEFAULT_MULTIPATH_TAPS.copy()
    else:
        channel_taps = np.asarray(channel_taps, dtype=complex)

    # Linear convolution with channel, truncate to original length
    # mode='full' gives len(signal) + len(taps) - 1; we keep first len(signal)
    convolved = np.convolve(signal, channel_taps, mode="full")[: len(signal)]

    # Add AWGN to the convolved signal
    received, noise = awgn_channel(convolved, snr_db, seed=seed)

    return received, noise, channel_taps


def get_channel_frequency_response(
    taps: np.ndarray, fft_size: int
) -> np.ndarray:
    """
    Compute the frequency response of a channel given its impulse response.

    H[k] = FFT(h, N) where h is the tap vector zero-padded to length N.

    Args:
        taps: 1-D complex channel impulse response.
        fft_size: FFT size (number of frequency bins).

    Returns:
        1-D complex array of length fft_size (channel frequency response).
    """
    return np.fft.fft(taps, n=fft_size)


def frequency_domain_equalize(
    received_fd: np.ndarray,
    channel_fd: np.ndarray,
    epsilon: float = 1e-8,
) -> np.ndarray:
    """
    MMSE-style frequency-domain equalization with regularization.

    Equalized symbol:
        X_hat[k] = conj(H[k]) / (|H[k]|^2 + ε) · Y[k]

    This avoids division by near-zero channel nulls. When ε → 0 this
    reduces to zero-forcing equalization.

    Args:
        received_fd: 1-D complex received frequency-domain symbols Y[k].
        channel_fd: 1-D complex channel frequency response H[k].
        epsilon: Regularization parameter to prevent divide-by-zero.

    Returns:
        1-D complex equalized frequency-domain symbols.
    """
    received_fd = np.asarray(received_fd, dtype=complex)
    channel_fd = np.asarray(channel_fd, dtype=complex)

    h_conj = np.conj(channel_fd)
    h_mag_sq = np.abs(channel_fd) ** 2

    # MMSE equalizer weight: W = H* / (|H|^2 + ε)
    equalizer = h_conj / (h_mag_sq + epsilon)

    return equalizer * received_fd
