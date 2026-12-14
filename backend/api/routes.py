"""
FastAPI route handlers for OFDM Simulator API.
"""

from typing import List, Dict, Any
import numpy as np
from fastapi import APIRouter, HTTPException

from api.models import (
    SimulationRequest,
    SimulationResponse,
    BERSweepRequest,
    BERSweepResponse,
    ExperimentRequest,
    ExperimentResponse,
)
from engine.simulation import (
    SimulationConfig,
    run_simulation,
    run_ber_sweep,
)

router = APIRouter()


@router.get("/health")
def health_check() -> Dict[str, str]:
    """Health check endpoint."""
    return {"status": "ok", "service": "ofdm-simulator"}


@router.post("/simulate", response_model=SimulationResponse)
def simulate(request: SimulationRequest) -> SimulationResponse:
    """Run a single OFDM simulation."""
    if request.num_data_subcarriers >= request.fft_size:
        raise HTTPException(
            status_code=400,
            detail=f"num_data_subcarriers ({request.num_data_subcarriers}) must be < fft_size ({request.fft_size})",
        )
    if request.cp_length >= request.fft_size:
        raise HTTPException(
            status_code=400,
            detail=f"cp_length ({request.cp_length}) must be < fft_size ({request.fft_size})",
        )

    try:
        config = SimulationConfig(
            fft_size=request.fft_size,
            num_data_subcarriers=request.num_data_subcarriers,
            modulation=request.modulation,
            snr_db=request.snr_db,
            channel_type=request.channel_type,
            cp_length=request.cp_length,
            num_symbols=request.num_symbols,
            seed=request.seed,
        )
        res = run_simulation(config)

        # Sampling limits to keep payload responsive and light
        max_bits = 200
        max_symbols = 500
        max_waveform = 1000

        tx_b = res.tx_bits[:max_bits].tolist()
        rx_b = res.rx_bits[:max_bits].tolist()

        tx_s = res.tx_symbols[:max_symbols]
        rx_s = res.rx_symbols[:max_symbols]

        tx_w = res.tx_waveform[:max_waveform]
        rx_w = res.rx_waveform[:max_waveform]

        # Channel response arrays
        ch_resp = res.channel_response or {}
        imp_real = ch_resp.get("impulse_real", [])
        imp_imag = ch_resp.get("impulse_imag", [])
        freq_mag = ch_resp.get("freq_magnitude", [])
        freq_phase = ch_resp.get("freq_phase", [])

        return SimulationResponse(
            tx_bits=tx_b,
            rx_bits=rx_b,
            tx_symbols_i=tx_s.real.tolist(),
            tx_symbols_q=tx_s.imag.tolist(),
            rx_symbols_i=rx_s.real.tolist(),
            rx_symbols_q=rx_s.imag.tolist(),
            tx_waveform_real=tx_w.real.tolist(),
            tx_waveform_imag=tx_w.imag.tolist(),
            rx_waveform_real=rx_w.real.tolist(),
            rx_waveform_imag=rx_w.imag.tolist(),
            subcarrier_indices=res.subcarrier_indices.tolist(),
            tx_spectrum_magnitude=np.abs(res.tx_freq_domain).tolist(),
            rx_spectrum_magnitude=np.abs(res.rx_freq_domain).tolist(),
            cp_original=res.ofdm_symbol_no_cp.real.tolist(),
            cp_with_prefix=res.ofdm_symbol_with_cp.real.tolist(),
            cp_length=config.cp_length,
            ber=float(res.ber_stats["ber"]),
            num_errors=int(res.ber_stats["num_errors"]),
            total_bits=int(res.ber_stats["total_bits"]),
            num_correct=int(res.ber_stats["num_correct"]),
            ser=float(res.ser_stats["ser"]),
            snr_db=float(config.snr_db),
            modulation=config.modulation,
            channel_type=config.channel_type,
            fft_size=config.fft_size,
            runtime_ms=float(res.runtime_seconds * 1000.0),
            channel_impulse_real=imp_real,
            channel_impulse_imag=imp_imag,
            channel_freq_magnitude=freq_mag,
            channel_freq_phase=freq_phase,
            demo_steps=res.demo_steps,
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/ber-curve", response_model=BERSweepResponse)
def ber_curve(request: BERSweepRequest) -> BERSweepResponse:
    """Run a BER vs SNR sweep across a range of SNR values."""
    if request.snr_max <= request.snr_min:
        raise HTTPException(
            status_code=400,
            detail="snr_max must be strictly greater than snr_min",
        )

    snr_vals = np.arange(request.snr_min, request.snr_max + request.snr_step / 2.0, request.snr_step).tolist()
    if len(snr_vals) > 50:
        raise HTTPException(status_code=400, detail="Too many SNR points requested (max 50).")

    config = SimulationConfig(
        fft_size=request.fft_size,
        num_data_subcarriers=request.num_data_subcarriers,
        modulation=request.modulation,
        channel_type=request.channel_type,
        cp_length=request.cp_length,
        num_symbols=request.num_symbols,
        seed=request.seed,
    )

    try:
        results = run_ber_sweep(config, snr_vals)
        return BERSweepResponse(
            snr_values=[float(x) for x in results["snr_values"]],
            simulated_ber=[float(x) for x in results["simulated_ber"]],
            theoretical_ber=[float(x) for x in results["theoretical_ber"]],
            modulation=results["modulation"],
            channel_type=results["channel_type"],
            total_bits_per_point=int(results["total_bits_per_point"]),
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/experiment", response_model=ExperimentResponse)
def experiment(request: ExperimentRequest) -> ExperimentResponse:
    """Run predefined educational experiments."""
    eid = request.experiment_id
    seed = request.seed

    try:
        if eid == 1:
            name = "Experiment 1: Ideal Channel (Perfect Recovery)"
            desc = "Demonstrates that with no noise or distortion, the receiver achieves BER = 0 across all modulations."
            results = []
            for mod in ["QPSK", "16QAM", "64QAM"]:
                cfg = SimulationConfig(modulation=mod, channel_type="ideal", snr_db=30, num_symbols=20, seed=seed)
                res = run_simulation(cfg)
                results.append({
                    "modulation": mod,
                    "channel": "ideal",
                    "snr_db": 30.0,
                    "ber": res.ber_stats["ber"],
                    "ser": res.ser_stats["ser"],
                    "total_bits": res.ber_stats["total_bits"],
                    "num_errors": res.ber_stats["num_errors"],
                })

        elif eid == 2:
            name = "Experiment 2: SNR Comparison (Low, Medium, High SNR)"
            desc = "Compares constellation dispersion, bit error rate, and symbol error rate under different noise levels."
            results = []
            for snr in [5.0, 15.0, 25.0]:
                cfg = SimulationConfig(modulation="16QAM", channel_type="AWGN", snr_db=snr, num_symbols=50, seed=seed)
                res = run_simulation(cfg)
                results.append({
                    "snr_db": snr,
                    "modulation": "16QAM",
                    "channel": "AWGN",
                    "ber": res.ber_stats["ber"],
                    "ser": res.ser_stats["ser"],
                    "total_bits": res.ber_stats["total_bits"],
                    "num_errors": res.ber_stats["num_errors"],
                })

        elif eid == 3:
            name = "Experiment 3: Modulation Order Comparison"
            desc = "Compares QPSK, 16-QAM, and 64-QAM at a moderate SNR (14 dB) showing spectral efficiency vs reliability tradeoff."
            results = []
            for mod in ["QPSK", "16QAM", "64QAM"]:
                cfg = SimulationConfig(modulation=mod, channel_type="AWGN", snr_db=14.0, num_symbols=50, seed=seed)
                res = run_simulation(cfg)
                results.append({
                    "modulation": mod,
                    "channel": "AWGN",
                    "snr_db": 14.0,
                    "ber": res.ber_stats["ber"],
                    "ser": res.ser_stats["ser"],
                    "total_bits": res.ber_stats["total_bits"],
                    "num_errors": res.ber_stats["num_errors"],
                })

        elif eid == 4:
            name = "Experiment 4: Cyclic Prefix Effect under Multipath"
            desc = "Examines how an adequate CP (>= max channel delay) prevents inter-carrier and inter-symbol interference."
            results = []
            # Channel taps have max delay of 5 samples. Compare CP=0, CP=2, CP=8, CP=16
            for cp in [0, 2, 8, 16]:
                cfg = SimulationConfig(modulation="QPSK", channel_type="multipath", cp_length=cp, snr_db=25.0, num_symbols=50, seed=seed)
                res = run_simulation(cfg)
                results.append({
                    "cp_length": cp,
                    "modulation": "QPSK",
                    "channel": "multipath",
                    "snr_db": 25.0,
                    "ber": res.ber_stats["ber"],
                    "ser": res.ser_stats["ser"],
                    "total_bits": res.ber_stats["total_bits"],
                    "num_errors": res.ber_stats["num_errors"],
                })

        elif eid == 5:
            name = "Experiment 5: Multipath Rayleigh Fading vs AWGN"
            desc = "Contrasts flat AWGN degradation with frequency-selective multipath fading and MMSE equalization."
            results = []
            for ch in ["AWGN", "multipath"]:
                cfg = SimulationConfig(modulation="QPSK", channel_type=ch, cp_length=16, snr_db=15.0, num_symbols=50, seed=seed)
                res = run_simulation(cfg)
                results.append({
                    "channel": ch,
                    "modulation": "QPSK",
                    "snr_db": 15.0,
                    "ber": res.ber_stats["ber"],
                    "ser": res.ser_stats["ser"],
                    "total_bits": res.ber_stats["total_bits"],
                    "num_errors": res.ber_stats["num_errors"],
                })

        elif eid == 6:
            name = "Experiment 6: BER vs SNR Characterization"
            desc = "Generates a full BER curve from 0 to 20 dB SNR for QPSK over AWGN with theoretical benchmark."
            cfg = SimulationConfig(modulation="QPSK", channel_type="AWGN", num_symbols=100, seed=seed)
            snr_vals = [0.0, 3.0, 6.0, 9.0, 12.0, 15.0, 18.0]
            sweep = run_ber_sweep(cfg, snr_vals)
            results = [
                {
                    "snr_db": s,
                    "simulated_ber": b,
                    "theoretical_ber": t,
                }
                for s, b, t in zip(sweep["snr_values"], sweep["simulated_ber"], sweep["theoretical_ber"])
            ]
        else:
            raise HTTPException(status_code=400, detail="Invalid experiment_id. Use 1-6.")

        return ExperimentResponse(
            experiment_name=name,
            description=desc,
            results=results,
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
