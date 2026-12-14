"""
OFDM simulation orchestrator.

Runs the full transmit → channel → receive pipeline and collects all
intermediate signals for visualization and analysis.
"""

import time
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any

import numpy as np

from engine.modulation import modulate, demodulate, bits_per_symbol, get_constellation
from engine.ofdm import (
    get_subcarrier_indices,
    map_to_subcarriers,
    ofdm_modulate,
    add_cyclic_prefix,
    remove_cyclic_prefix,
    ofdm_demodulate,
    extract_data_subcarriers,
)
from engine.channel import (
    ideal_channel,
    awgn_channel,
    multipath_channel,
    get_channel_frequency_response,
    frequency_domain_equalize,
)
from engine.metrics import calculate_ber, calculate_ser, get_theoretical_ber, snr_to_ebn0


@dataclass
class SimulationConfig:
    """Configuration parameters for a single OFDM simulation run."""
    fft_size: int = 64
    num_data_subcarriers: int = 48
    modulation: str = "QPSK"
    snr_db: float = 20.0
    channel_type: str = "AWGN"  # "ideal", "AWGN", "multipath"
    cp_length: int = 16
    num_symbols: int = 10
    seed: int = 42


@dataclass
class SimulationResult:
    """Complete results from a simulation run, including intermediate signals."""
    tx_bits: np.ndarray
    rx_bits: np.ndarray
    tx_symbols: np.ndarray          # complex constellation symbols
    rx_symbols: np.ndarray          # complex received symbols (after equalization)
    tx_waveform: np.ndarray         # complex time-domain TX waveform
    rx_waveform: np.ndarray         # complex time-domain RX waveform
    subcarrier_indices: np.ndarray
    tx_freq_domain: np.ndarray      # frequency-domain data for first OFDM symbol
    rx_freq_domain: np.ndarray      # frequency-domain data for first received symbol
    ber_stats: dict
    ser_stats: dict
    config: SimulationConfig
    channel_response: dict          # impulse/frequency response (multipath)
    runtime_seconds: float
    ofdm_symbol_no_cp: np.ndarray   # one OFDM symbol before CP (time domain)
    ofdm_symbol_with_cp: np.ndarray # same symbol after CP insertion
    demo_steps: list                # step-by-step numerical demo data


def _normalize_channel_type(ch: str) -> str:
    """Normalize channel type string."""
    s = ch.strip().upper()
    if s in ("IDEAL", "NONE", "NOISELESS"):
        return "ideal"
    elif s in ("AWGN",):
        return "AWGN"
    elif s in ("MULTIPATH", "FADING", "MULTIPATH_FADING"):
        return "multipath"
    else:
        raise ValueError(
            f"Unknown channel type '{ch}'. Use 'ideal', 'AWGN', or 'multipath'."
        )


def run_simulation(config: SimulationConfig) -> SimulationResult:
    """
    Run the complete OFDM transmit → channel → receive pipeline.

    Steps:
    1. Generate random bits
    2. Modulate to constellation symbols
    3. OFDM: map to subcarriers → IFFT → add CP (per symbol)
    4. Concatenate into waveform, pass through channel
    5. OFDM Rx: remove CP → FFT → extract subcarriers → equalize → demodulate
    6. Calculate BER/SER
    7. Package all results
    """
    t_start = time.perf_counter()

    rng = np.random.default_rng(config.seed)
    channel_type = _normalize_channel_type(config.channel_type)

    # --- Step 1: Generate random bits ---
    bps = bits_per_symbol(config.modulation)
    total_data_symbols = config.num_data_subcarriers * config.num_symbols
    total_bits = total_data_symbols * bps
    tx_bits = rng.integers(0, 2, size=total_bits).astype(int)

    # --- Step 2: Modulate ---
    tx_symbols = modulate(tx_bits, config.modulation)

    # --- Step 3: OFDM Tx (symbol by symbol) ---
    subcarrier_indices = get_subcarrier_indices(
        config.fft_size, config.num_data_subcarriers
    )
    symbol_len_no_cp = config.fft_size
    symbol_len_with_cp = config.fft_size + config.cp_length

    tx_time_symbols = []       # list of time-domain OFDM symbols (with CP)
    tx_time_symbols_no_cp = [] # without CP (for visualization)
    tx_freq_all = []           # frequency-domain symbols

    for sym_idx in range(config.num_symbols):
        # Extract data symbols for this OFDM symbol
        start = sym_idx * config.num_data_subcarriers
        end = start + config.num_data_subcarriers
        data_syms = tx_symbols[start:end]

        # Map to subcarriers (frequency domain)
        freq_vec = map_to_subcarriers(
            data_syms, config.fft_size, config.num_data_subcarriers
        )
        tx_freq_all.append(freq_vec)

        # IFFT → time domain
        time_vec = ofdm_modulate(freq_vec)
        tx_time_symbols_no_cp.append(time_vec)

        # Add cyclic prefix
        time_with_cp = add_cyclic_prefix(time_vec, config.cp_length)
        tx_time_symbols.append(time_with_cp)

    # Concatenate into continuous waveform
    tx_waveform = np.concatenate(tx_time_symbols)

    # Save first symbol for CP visualization
    ofdm_symbol_no_cp = tx_time_symbols_no_cp[0].copy()
    ofdm_symbol_with_cp = tx_time_symbols[0].copy()

    # --- Step 4: Channel ---
    channel_taps_used = None
    channel_freq_resp = None
    noise = None

    if channel_type == "ideal":
        rx_waveform = ideal_channel(tx_waveform)
    elif channel_type == "AWGN":
        rx_waveform, noise = awgn_channel(tx_waveform, config.snr_db, seed=config.seed)
    elif channel_type == "multipath":
        rx_waveform, noise, channel_taps_used = multipath_channel(
            tx_waveform, config.snr_db, seed=config.seed
        )
        channel_freq_resp = get_channel_frequency_response(
            channel_taps_used, config.fft_size
        )
    else:
        raise ValueError(f"Invalid channel type: {channel_type}")

    # --- Step 5: OFDM Rx (symbol by symbol) ---
    rx_data_symbols_all = []
    rx_freq_all = []

    for sym_idx in range(config.num_symbols):
        # Extract this OFDM symbol (with CP) from received waveform
        start = sym_idx * symbol_len_with_cp
        end = start + symbol_len_with_cp

        if end > len(rx_waveform):
            # Handle edge case where channel convolution shortened the signal
            break

        rx_sym_with_cp = rx_waveform[start:end]

        # Remove CP
        rx_sym = remove_cyclic_prefix(rx_sym_with_cp, config.cp_length)

        # FFT → frequency domain
        rx_freq = ofdm_demodulate(rx_sym)
        rx_freq_all.append(rx_freq)

        # Extract data subcarriers
        rx_data = extract_data_subcarriers(
            rx_freq, config.fft_size, config.num_data_subcarriers
        )

        # Equalize if multipath
        if channel_type == "multipath" and channel_freq_resp is not None:
            channel_on_data = channel_freq_resp[subcarrier_indices]
            rx_data = frequency_domain_equalize(rx_data, channel_on_data)

        rx_data_symbols_all.append(rx_data)

    rx_symbols = np.concatenate(rx_data_symbols_all)

    # --- Step 6: Demodulate ---
    rx_bits = demodulate(rx_symbols, config.modulation)

    # Calculate metrics
    # Ensure same length for comparison
    min_bits = min(len(tx_bits), len(rx_bits))
    ber_stats = calculate_ber(tx_bits[:min_bits], rx_bits[:min_bits])

    # For SER: re-modulate rx_bits to get decoded symbols for comparison
    rx_bits_trimmed = rx_bits[:min_bits]
    rx_decoded_symbols = modulate(rx_bits_trimmed, config.modulation)
    tx_symbols_trimmed = tx_symbols[: len(rx_decoded_symbols)]
    ser_stats = calculate_ser(tx_symbols_trimmed, rx_decoded_symbols)

    # --- Step 7: Build channel response dict ---
    channel_response = {}
    if channel_type == "multipath" and channel_taps_used is not None:
        channel_response = {
            "impulse_real": channel_taps_used.real.tolist(),
            "impulse_imag": channel_taps_used.imag.tolist(),
            "freq_magnitude": np.abs(channel_freq_resp).tolist(),
            "freq_phase": np.angle(channel_freq_resp).tolist(),
        }

    # --- Build demo steps ---
    demo_steps = _build_demo_steps(
        config, tx_bits, tx_symbols, tx_freq_all[0],
        ofdm_symbol_no_cp, ofdm_symbol_with_cp,
        rx_freq_all[0] if rx_freq_all else np.array([]),
        rx_symbols[:config.num_data_subcarriers] if len(rx_symbols) >= config.num_data_subcarriers else rx_symbols,
        rx_bits,
    )

    runtime = time.perf_counter() - t_start

    return SimulationResult(
        tx_bits=tx_bits,
        rx_bits=rx_bits[:min_bits],
        tx_symbols=tx_symbols,
        rx_symbols=rx_symbols,
        tx_waveform=tx_waveform,
        rx_waveform=rx_waveform[:len(tx_waveform)],  # trim to same length
        subcarrier_indices=subcarrier_indices,
        tx_freq_domain=tx_freq_all[0],
        rx_freq_domain=rx_freq_all[0] if rx_freq_all else np.zeros(config.fft_size, dtype=complex),
        ber_stats=ber_stats,
        ser_stats=ser_stats,
        config=config,
        channel_response=channel_response,
        runtime_seconds=runtime,
        ofdm_symbol_no_cp=ofdm_symbol_no_cp,
        ofdm_symbol_with_cp=ofdm_symbol_with_cp,
        demo_steps=demo_steps,
    )


def _build_demo_steps(
    config: SimulationConfig,
    tx_bits: np.ndarray,
    tx_symbols: np.ndarray,
    tx_freq: np.ndarray,
    ofdm_no_cp: np.ndarray,
    ofdm_with_cp: np.ndarray,
    rx_freq: np.ndarray,
    rx_data_symbols: np.ndarray,
    rx_bits: np.ndarray,
) -> list:
    """
    Build step-by-step demo data with actual numerical samples from the simulation.

    Each step contains: name, description, equation, input_sample, output_sample.
    """
    bps = bits_per_symbol(config.modulation)
    # Show first few samples for each step
    n_show = min(8, len(tx_bits))
    n_sym_show = min(4, len(tx_symbols))

    steps = []

    # Step 1: Bit Generation
    steps.append({
        "name": "Bit Generation",
        "description": f"Generate {len(tx_bits)} random bits using seed {config.seed}.",
        "equation": "b[n] ∈ {0, 1}, n = 0, 1, ..., N_bits - 1",
        "input_sample": {"seed": config.seed, "total_bits": int(len(tx_bits))},
        "output_sample": {"first_bits": tx_bits[:n_show].tolist()},
    })

    # Step 2: Constellation Mapping
    first_bits_for_sym = tx_bits[:n_sym_show * bps].tolist()
    first_syms = tx_symbols[:n_sym_show]
    steps.append({
        "name": f"{config.modulation} Modulation",
        "description": f"Map groups of {bps} bits to complex symbols using Gray-coded {config.modulation} constellation.",
        "equation": f"s[k] = Constellation(b[{bps}k], ..., b[{bps}k+{bps-1}])",
        "input_sample": {"bit_groups": [first_bits_for_sym[i*bps:(i+1)*bps] for i in range(n_sym_show)]},
        "output_sample": {
            "symbols_real": first_syms.real.tolist(),
            "symbols_imag": first_syms.imag.tolist(),
        },
    })

    # Step 3: Subcarrier Mapping
    sc_indices = get_subcarrier_indices(config.fft_size, config.num_data_subcarriers)
    steps.append({
        "name": "Subcarrier Mapping",
        "description": f"Place {config.num_data_subcarriers} data symbols onto {config.fft_size}-point FFT grid, skipping DC.",
        "equation": "X[k] = s[m] for k ∈ data_indices, X[k] = 0 otherwise",
        "input_sample": {"num_data_subcarriers": config.num_data_subcarriers, "fft_size": config.fft_size},
        "output_sample": {
            "subcarrier_indices": sc_indices[:8].tolist(),
            "spectrum_magnitude_first8": np.abs(tx_freq[:8]).tolist(),
        },
    })

    # Step 4: IFFT (OFDM Modulation)
    steps.append({
        "name": "IFFT (OFDM Modulation)",
        "description": f"Apply {config.fft_size}-point IFFT to transform frequency-domain symbol to time domain.",
        "equation": "x[n] = (1/N) Σ_{k=0}^{N-1} X[k] · e^{j2πkn/N}",
        "input_sample": {
            "freq_domain_magnitude_first8": np.abs(tx_freq[:8]).tolist(),
        },
        "output_sample": {
            "time_domain_real_first8": ofdm_no_cp.real[:8].tolist(),
            "time_domain_imag_first8": ofdm_no_cp.imag[:8].tolist(),
        },
    })

    # Step 5: Cyclic Prefix
    steps.append({
        "name": "Cyclic Prefix Insertion",
        "description": f"Copy last {config.cp_length} samples and prepend to create guard interval.",
        "equation": "x_cp[n] = x[(n - L_cp) mod N], n = 0, ..., N + L_cp - 1",
        "input_sample": {
            "symbol_length": config.fft_size,
            "cp_length": config.cp_length,
        },
        "output_sample": {
            "total_length": config.fft_size + config.cp_length,
            "cp_samples_real": ofdm_with_cp[:config.cp_length].real.tolist(),
            "end_samples_real": ofdm_no_cp[-config.cp_length:].real.tolist(),
            "match": bool(np.allclose(
                ofdm_with_cp[:config.cp_length],
                ofdm_no_cp[-config.cp_length:]
            )),
        },
    })

    # Step 6: Channel
    steps.append({
        "name": f"Channel ({config.channel_type})",
        "description": (
            f"Pass signal through {config.channel_type} channel at SNR = {config.snr_db} dB."
            if config.channel_type != "ideal"
            else "Ideal channel: signal passes through unchanged."
        ),
        "equation": "y[n] = h[n] * x[n] + w[n]" if config.channel_type == "multipath" else "y[n] = x[n] + w[n]",
        "input_sample": {"snr_db": config.snr_db, "channel_type": config.channel_type},
        "output_sample": {"waveform_length": len(ofdm_with_cp) * config.num_symbols},
    })

    # Step 7: FFT (OFDM Demodulation)
    n_rx_show = min(8, len(rx_freq))
    steps.append({
        "name": "FFT (OFDM Demodulation)",
        "description": f"Remove CP, then apply {config.fft_size}-point FFT to recover frequency-domain symbols.",
        "equation": "Y[k] = Σ_{n=0}^{N-1} y[n] · e^{-j2πkn/N}",
        "input_sample": {"fft_size": config.fft_size},
        "output_sample": {
            "rx_freq_magnitude_first8": np.abs(rx_freq[:n_rx_show]).tolist(),
            "rx_freq_phase_first8": np.angle(rx_freq[:n_rx_show]).tolist(),
        },
    })

    # Step 8: Demodulation
    n_rx_sym_show = min(4, len(rx_data_symbols))
    n_rx_bit_show = min(8, len(rx_bits))
    steps.append({
        "name": "Demodulation (Hard Decision)",
        "description": "Map each received symbol to the nearest constellation point.",
        "equation": "ŝ[k] = argmin_{c ∈ C} |y_eq[k] - c|",
        "input_sample": {
            "rx_symbols_real": rx_data_symbols[:n_rx_sym_show].real.tolist(),
            "rx_symbols_imag": rx_data_symbols[:n_rx_sym_show].imag.tolist(),
        },
        "output_sample": {
            "decoded_bits": rx_bits[:n_rx_bit_show].tolist(),
        },
    })

    return steps


def run_ber_sweep(
    config: SimulationConfig,
    snr_range: List[float],
) -> dict:
    """
    Run BER vs SNR sweep across multiple SNR values.

    For each SNR point, runs a full simulation and records the BER.
    Also computes the theoretical BER curve for comparison.

    Args:
        config: Base simulation config (snr_db will be overridden per point).
        snr_range: List of SNR values (dB) to simulate.

    Returns:
        dict with keys:
            snr_values, simulated_ber, theoretical_ber,
            modulation, channel_type, total_bits_per_point
    """
    simulated_ber = []
    bps = bits_per_symbol(config.modulation)
    total_bits_per_point = config.num_data_subcarriers * config.num_symbols * bps

    for snr in snr_range:
        cfg = SimulationConfig(
            fft_size=config.fft_size,
            num_data_subcarriers=config.num_data_subcarriers,
            modulation=config.modulation,
            snr_db=snr,
            channel_type=config.channel_type,
            cp_length=config.cp_length,
            num_symbols=config.num_symbols,
            seed=config.seed,
        )
        result = run_simulation(cfg)
        simulated_ber.append(result.ber_stats["ber"])

    # Compute theoretical BER curve
    # Convert SNR to Eb/N0 for theoretical comparison
    snr_array = np.array(snr_range)
    ebn0_values = np.array([
        snr_to_ebn0(s, bps, config.num_data_subcarriers, config.fft_size, config.cp_length)
        for s in snr_range
    ])

    try:
        theoretical = get_theoretical_ber(config.modulation, ebn0_values).tolist()
    except ValueError:
        theoretical = [0.0] * len(snr_range)

    return {
        "snr_values": list(snr_range),
        "simulated_ber": simulated_ber,
        "theoretical_ber": theoretical,
        "modulation": config.modulation,
        "channel_type": config.channel_type,
        "total_bits_per_point": total_bits_per_point,
    }
