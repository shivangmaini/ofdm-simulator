"""
Gray-coded constellation modulation and demodulation.

Supports QPSK, 16-QAM, and 64-QAM with unit average symbol power normalization.
All constellations use standard Gray-coded bit mappings.
"""

import numpy as np
from typing import Dict, Tuple


# ---------------------------------------------------------------------------
# Constellation tables (built once, cached at module level)
# ---------------------------------------------------------------------------

def _build_qpsk_table() -> Dict[str, complex]:
    """
    QPSK Gray-coded constellation, normalized to unit average power.

    Mapping (Gray code):
        00 → (+1+1j)/√2
        01 → (-1+1j)/√2
        11 → (-1-1j)/√2
        10 → (+1-1j)/√2

    Average power = (4 × 2/2) / 4 = 1.0  ✓
    """
    scale = 1.0 / np.sqrt(2.0)
    return {
        "00": complex(+1, +1) * scale,
        "01": complex(-1, +1) * scale,
        "11": complex(-1, -1) * scale,
        "10": complex(+1, -1) * scale,
    }


def _gray_encode(n: int) -> int:
    """Return Gray code for integer n."""
    return n ^ (n >> 1)


def _build_qam_table(order: int) -> Dict[str, complex]:
    """
    Build a Gray-coded square QAM constellation normalized to unit average
    power.

    For M-QAM (M = order), the grid side length is sqrt(M).
    Each axis uses Gray-coded PAM levels: −(K−1), −(K−3), …, +(K−3), +(K−1)
    where K = sqrt(M).

    The normalization factor is sqrt(2(M−1)/3) for standard M-QAM.
    """
    M = order
    k = int(np.sqrt(M))  # grid side length
    bits_per_axis = int(np.log2(k))
    bits_total = int(np.log2(M))

    # PAM levels: -(k-1), -(k-3), ..., (k-3), (k-1)
    pam_levels = np.arange(k) * 2 - (k - 1)  # e.g. for k=4: [-3, -1, 1, 3]

    # Build Gray-code index → PAM level mapping
    gray_to_level = {}
    for i in range(k):
        gray_to_level[_gray_encode(i)] = pam_levels[i]

    # Normalization: average power = 2(M-1)/3 for un-normalized constellation
    norm = np.sqrt(2.0 * (M - 1) / 3.0)

    table: Dict[str, complex] = {}
    for i_idx in range(k):
        for q_idx in range(k):
            i_gray = _gray_encode(i_idx)
            q_gray = _gray_encode(q_idx)
            i_level = pam_levels[i_idx]
            q_level = pam_levels[q_idx]

            # Bit string: MSBs = I-axis Gray code, LSBs = Q-axis Gray code
            i_bits = format(i_gray, f"0{bits_per_axis}b")
            q_bits = format(q_gray, f"0{bits_per_axis}b")
            bit_string = i_bits + q_bits

            symbol = complex(i_level, q_level) / norm
            table[bit_string] = symbol

    return table


# Pre-built constellation tables
_CONSTELLATIONS = {
    "QPSK": _build_qpsk_table(),
    "16QAM": _build_qam_table(16),
    "64QAM": _build_qam_table(64),
}

# Bits per symbol for each modulation scheme
_BITS_PER_SYMBOL = {
    "QPSK": 2,
    "16QAM": 4,
    "64QAM": 6,
}


def _normalize_scheme(scheme: str) -> str:
    """Normalize modulation scheme name (case-insensitive, strip hyphens/underscores)."""
    s = scheme.upper().replace("-", "").replace("_", "")
    if s not in _CONSTELLATIONS:
        raise ValueError(
            f"Unsupported modulation scheme '{scheme}'. "
            f"Supported: {list(_CONSTELLATIONS.keys())}"
        )
    return s


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def bits_per_symbol(scheme: str) -> int:
    """Return the number of bits per symbol for the given modulation scheme."""
    return _BITS_PER_SYMBOL[_normalize_scheme(scheme)]


def get_constellation(scheme: str) -> Dict[str, complex]:
    """
    Return the constellation mapping table for the given scheme.

    Returns:
        dict mapping bit-string → complex symbol value
    """
    return dict(_CONSTELLATIONS[_normalize_scheme(scheme)])


def modulate(bits: np.ndarray, scheme: str) -> np.ndarray:
    """
    Modulate a bit array into complex constellation symbols.

    Args:
        bits: 1-D array of 0s and 1s. Length must be divisible by bits_per_symbol.
        scheme: Modulation scheme name (e.g. "QPSK", "16QAM", "64QAM").

    Returns:
        1-D complex array of constellation symbols.
    """
    scheme = _normalize_scheme(scheme)
    bps = _BITS_PER_SYMBOL[scheme]
    table = _CONSTELLATIONS[scheme]

    bits = np.asarray(bits, dtype=int).ravel()
    if len(bits) % bps != 0:
        raise ValueError(
            f"Bit array length ({len(bits)}) must be divisible by "
            f"bits_per_symbol ({bps}) for {scheme}."
        )

    num_symbols = len(bits) // bps
    symbols = np.empty(num_symbols, dtype=complex)

    for i in range(num_symbols):
        bit_group = bits[i * bps : (i + 1) * bps]
        key = "".join(str(b) for b in bit_group)
        symbols[i] = table[key]

    return symbols


def demodulate(symbols: np.ndarray, scheme: str) -> np.ndarray:
    """
    Hard-decision demodulation: map each received symbol to the nearest
    constellation point and return the corresponding bit sequence.

    Args:
        symbols: 1-D complex array of received (possibly noisy) symbols.
        scheme: Modulation scheme name.

    Returns:
        1-D integer array of demodulated bits (0s and 1s).
    """
    scheme = _normalize_scheme(scheme)
    bps = _BITS_PER_SYMBOL[scheme]
    table = _CONSTELLATIONS[scheme]

    # Build arrays of reference symbols and their bit strings for vectorized
    # nearest-neighbour search.
    ref_keys = list(table.keys())
    ref_symbols = np.array([table[k] for k in ref_keys])  # (M,)

    symbols = np.asarray(symbols, dtype=complex).ravel()
    num_symbols = len(symbols)
    bits = np.empty(num_symbols * bps, dtype=int)

    # Vectorized minimum-distance decoding
    # Compute distance matrix: (num_symbols, M)
    distances = np.abs(symbols[:, None] - ref_symbols[None, :])  # broadcasting
    nearest_indices = np.argmin(distances, axis=1)

    for i, idx in enumerate(nearest_indices):
        key = ref_keys[idx]
        for j, ch in enumerate(key):
            bits[i * bps + j] = int(ch)

    return bits
