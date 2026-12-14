"""
Performance metrics for OFDM simulation.

Provides BER/SER calculation, theoretical BER curves for QPSK/16-QAM/64-QAM,
and SNR↔Eb/N0 conversion.
"""

import numpy as np
from scipy.special import erfc
from typing import Dict, Union


def calculate_ber(tx_bits: np.ndarray, rx_bits: np.ndarray) -> Dict[str, Union[float, int]]:
    """
    Calculate Bit Error Rate between transmitted and received bits.

    Args:
        tx_bits: 1-D array of transmitted bits (0/1).
        rx_bits: 1-D array of received bits (0/1).

    Returns:
        dict with keys: ber, num_errors, total_bits, num_correct
    """
    tx = np.asarray(tx_bits, dtype=int).ravel()
    rx = np.asarray(rx_bits, dtype=int).ravel()

    # Use the shorter length (handles slight mismatches gracefully)
    length = min(len(tx), len(rx))
    tx = tx[:length]
    rx = rx[:length]

    num_errors = int(np.sum(tx != rx))
    total_bits = int(length)
    num_correct = total_bits - num_errors
    ber = num_errors / total_bits if total_bits > 0 else 0.0

    return {
        "ber": float(ber),
        "num_errors": num_errors,
        "total_bits": total_bits,
        "num_correct": num_correct,
    }


def calculate_ser(tx_symbols: np.ndarray, rx_symbols: np.ndarray) -> Dict[str, Union[float, int]]:
    """
    Calculate Symbol Error Rate.

    Two symbols are considered different if they differ by more than a tiny
    threshold (to handle floating-point precision). For hard-decision decoded
    symbols, we compare the demodulated bit strings, but here we compare
    the complex values directly.

    Args:
        tx_symbols: 1-D complex array of transmitted constellation points.
        rx_symbols: 1-D complex array of received (demodulated) constellation points.

    Returns:
        dict with keys: ser, num_errors, total_symbols
    """
    tx = np.asarray(tx_symbols, dtype=complex).ravel()
    rx = np.asarray(rx_symbols, dtype=complex).ravel()

    length = min(len(tx), len(rx))
    tx = tx[:length]
    rx = rx[:length]

    # Symbols are "equal" if distance < threshold
    threshold = 1e-6
    num_errors = int(np.sum(np.abs(tx - rx) > threshold))
    total_symbols = int(length)
    ser = num_errors / total_symbols if total_symbols > 0 else 0.0

    return {
        "ser": float(ser),
        "num_errors": num_errors,
        "total_symbols": total_symbols,
    }


def _q_function(x: np.ndarray) -> np.ndarray:
    """Q-function: Q(x) = 0.5 * erfc(x / sqrt(2))."""
    return 0.5 * erfc(x / np.sqrt(2.0))


def theoretical_ber_qpsk(snr_db_values: np.ndarray) -> np.ndarray:
    """
    Theoretical BER for QPSK over AWGN channel.

    For QPSK, since 2 bits per symbol and the constellation is equivalent to
    two orthogonal BPSK streams:
        BER = Q(sqrt(2 · Eb/N0))

    Here snr_db_values is interpreted as Eb/N0 in dB.

    Args:
        snr_db_values: Array of Eb/N0 values in dB.

    Returns:
        Array of theoretical BER values.
    """
    snr_db = np.asarray(snr_db_values, dtype=float)
    ebn0_linear = 10.0 ** (snr_db / 10.0)
    return _q_function(np.sqrt(2.0 * ebn0_linear))


def theoretical_ber_16qam(snr_db_values: np.ndarray) -> np.ndarray:
    """
    Theoretical BER for 16-QAM over AWGN channel (Gray-coded, approximate).

    Standard approximation:
        BER ≈ (3/8) · erfc(sqrt((2/5) · Eb/N0))
    
    More precisely for Gray-coded 16-QAM:
        BER ≈ (3/(4·log2(16))) · erfc(sqrt((3·log2(16)·Eb/N0) / (2·(16-1))))
            = (3/16) · erfc(sqrt((4/5) · Eb/N0))
    
    We use the common approximation: BER ≈ (3/8) · erfc(sqrt(2/5 · Eb/N0))

    Args:
        snr_db_values: Array of Eb/N0 values in dB.

    Returns:
        Array of theoretical BER values.
    """
    snr_db = np.asarray(snr_db_values, dtype=float)
    ebn0_linear = 10.0 ** (snr_db / 10.0)
    return (3.0 / 8.0) * erfc(np.sqrt((2.0 / 5.0) * ebn0_linear))


def theoretical_ber_64qam(snr_db_values: np.ndarray) -> np.ndarray:
    """
    Theoretical BER for 64-QAM over AWGN channel (Gray-coded, approximate).

    Standard approximation for M-QAM (M=64, k=log2(M)=6):
        BER ≈ (2(1 - 1/√M)) / log2(M) · erfc(sqrt(3·log2(M)·Eb/N0 / (2(M-1))))
            = (2·(1-1/8)) / 6 · erfc(sqrt(18/(2·63) · Eb/N0))
            = 7/24 · erfc(sqrt(1/7 · Eb/N0))

    Args:
        snr_db_values: Array of Eb/N0 values in dB.

    Returns:
        Array of theoretical BER values.
    """
    snr_db = np.asarray(snr_db_values, dtype=float)
    ebn0_linear = 10.0 ** (snr_db / 10.0)
    M = 64
    k = 6  # log2(64)
    sqrt_M = 8
    coeff = 2.0 * (1.0 - 1.0 / sqrt_M) / k  # 7/24
    arg = (3.0 * k * ebn0_linear) / (2.0 * (M - 1))  # 18/(126) * Eb/N0 = 1/7 * Eb/N0
    return coeff * erfc(np.sqrt(arg))


def get_theoretical_ber(scheme: str, snr_db_values: np.ndarray) -> np.ndarray:
    """
    Dispatch to the correct theoretical BER function based on modulation scheme.

    Args:
        scheme: Modulation scheme ("QPSK", "16QAM", "64QAM").
        snr_db_values: Array of Eb/N0 values in dB.

    Returns:
        Array of theoretical BER values.
    """
    s = scheme.upper().replace("-", "").replace("_", "")
    if s == "QPSK":
        return theoretical_ber_qpsk(snr_db_values)
    elif s == "16QAM":
        return theoretical_ber_16qam(snr_db_values)
    elif s == "64QAM":
        return theoretical_ber_64qam(snr_db_values)
    else:
        raise ValueError(f"No theoretical BER formula for scheme '{scheme}'")


def snr_to_ebn0(
    snr_db: float,
    bits_per_sym: int,
    num_data_subcarriers: int,
    fft_size: int,
    cp_length: int,
) -> float:
    """
    Convert sample-domain SNR to Eb/N0, accounting for modulation order,
    subcarrier utilization, and cyclic prefix overhead.

    Eb/N0 = SNR · (FFT_size + CP_length) / (num_data_subcarriers · bits_per_symbol)

    Wait — the more standard conversion is:

    In OFDM, the SNR per subcarrier relates to Eb/N0 as:
        SNR_subcarrier = Eb/N0 · bits_per_symbol · (num_data / fft_size) · (fft_size / (fft_size + cp))

    So:
        Eb/N0 = SNR · (fft_size / num_data) · ((fft_size + cp) / fft_size) / bits_per_symbol
              = SNR · (fft_size + cp) / (num_data · bits_per_symbol)

    Actually let me reconsider. If SNR is the sample-domain SNR (total signal power
    to noise power ratio), the relationship is:

        Eb/N0 (dB) = SNR (dB) - 10·log10(bits_per_symbol · num_data / (fft_size + cp))

    This accounts for the fact that only a fraction of subcarriers carry data and
    the CP is overhead.

    Args:
        snr_db: Sample-domain SNR in dB.
        bits_per_sym: Bits per symbol for the modulation scheme.
        num_data_subcarriers: Number of data subcarriers.
        fft_size: FFT size.
        cp_length: Cyclic prefix length.

    Returns:
        Eb/N0 in dB.
    """
    spectral_efficiency_factor = bits_per_sym * num_data_subcarriers / (fft_size + cp_length)
    ebn0_db = snr_db - 10.0 * np.log10(spectral_efficiency_factor)
    return float(ebn0_db)
