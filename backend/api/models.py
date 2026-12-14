"""
Pydantic v2 models for OFDM simulator API request/response validation.
"""

from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field, field_validator


class SimulationRequest(BaseModel):
    """Request body for a single OFDM simulation run."""
    fft_size: int = Field(default=64, ge=8, le=2048, description="FFT size (must be power of 2)")
    num_data_subcarriers: int = Field(default=48, ge=1, description="Number of data subcarriers")
    modulation: str = Field(default="QPSK", description="Modulation scheme: QPSK, 16QAM, 64QAM")
    snr_db: float = Field(default=20.0, ge=-10.0, le=60.0, description="SNR in dB")
    channel_type: str = Field(default="AWGN", description="Channel type: ideal, AWGN, multipath")
    cp_length: int = Field(default=16, ge=0, description="Cyclic prefix length")
    num_symbols: int = Field(default=10, ge=1, le=1000, description="Number of OFDM symbols")
    seed: int = Field(default=42, ge=0, description="Random seed")

    @field_validator("fft_size")
    @classmethod
    def fft_size_power_of_2(cls, v: int) -> int:
        if v & (v - 1) != 0:
            raise ValueError(f"fft_size must be a power of 2, got {v}")
        return v

    @field_validator("modulation")
    @classmethod
    def validate_modulation(cls, v: str) -> str:
        normalized = v.upper().replace("-", "").replace("_", "")
        if normalized not in ("QPSK", "16QAM", "64QAM"):
            raise ValueError(f"Unsupported modulation: {v}. Use QPSK, 16QAM, or 64QAM")
        return normalized

    @field_validator("channel_type")
    @classmethod
    def validate_channel(cls, v: str) -> str:
        normalized = v.strip().upper()
        valid = {"IDEAL", "NONE", "NOISELESS", "AWGN", "MULTIPATH", "FADING", "MULTIPATH_FADING"}
        if normalized not in valid:
            raise ValueError(f"Unsupported channel: {v}. Use ideal, AWGN, or multipath")
        return v

    @field_validator("num_data_subcarriers")
    @classmethod
    def validate_subcarriers(cls, v: int, info) -> int:
        # Can't fully validate without fft_size, but basic check
        if v < 1:
            raise ValueError("num_data_subcarriers must be >= 1")
        return v


class SimulationResponse(BaseModel):
    """Response body for a single simulation run with all visualization data."""
    # Bit data (truncated for display)
    tx_bits: List[int]
    rx_bits: List[int]

    # Constellation data
    tx_symbols_i: List[float]
    tx_symbols_q: List[float]
    rx_symbols_i: List[float]
    rx_symbols_q: List[float]

    # Waveform data (time domain)
    tx_waveform_real: List[float]
    tx_waveform_imag: List[float]
    rx_waveform_real: List[float]
    rx_waveform_imag: List[float]

    # Spectrum data
    subcarrier_indices: List[int]
    tx_spectrum_magnitude: List[float]
    rx_spectrum_magnitude: List[float]

    # Cyclic prefix visualization
    cp_original: List[float]
    cp_with_prefix: List[float]
    cp_length: int

    # Performance metrics
    ber: float
    num_errors: int
    total_bits: int
    num_correct: int
    ser: float

    # Configuration echo
    snr_db: float
    modulation: str
    channel_type: str
    fft_size: int
    runtime_ms: float

    # Channel response (multipath)
    channel_impulse_real: List[float]
    channel_impulse_imag: List[float]
    channel_freq_magnitude: List[float]
    channel_freq_phase: List[float]

    # Step-by-step demo
    demo_steps: List[Dict[str, Any]]


class BERSweepRequest(BaseModel):
    """Request body for BER vs SNR sweep."""
    fft_size: int = Field(default=64, ge=8, le=2048)
    num_data_subcarriers: int = Field(default=48, ge=1)
    modulation: str = Field(default="QPSK")
    channel_type: str = Field(default="AWGN")
    cp_length: int = Field(default=16, ge=0)
    num_symbols: int = Field(default=100, ge=1, le=10000)
    seed: int = Field(default=42, ge=0)
    snr_min: float = Field(default=0.0, ge=-10.0)
    snr_max: float = Field(default=30.0, le=60.0)
    snr_step: float = Field(default=2.0, gt=0.0, le=30.0)

    @field_validator("fft_size")
    @classmethod
    def fft_size_power_of_2(cls, v: int) -> int:
        if v & (v - 1) != 0:
            raise ValueError(f"fft_size must be a power of 2, got {v}")
        return v

    @field_validator("modulation")
    @classmethod
    def validate_modulation(cls, v: str) -> str:
        normalized = v.upper().replace("-", "").replace("_", "")
        if normalized not in ("QPSK", "16QAM", "64QAM"):
            raise ValueError(f"Unsupported modulation: {v}")
        return normalized

    @field_validator("channel_type")
    @classmethod
    def validate_channel(cls, v: str) -> str:
        normalized = v.strip().upper()
        valid = {"IDEAL", "NONE", "NOISELESS", "AWGN", "MULTIPATH", "FADING", "MULTIPATH_FADING"}
        if normalized not in valid:
            raise ValueError(f"Unsupported channel: {v}")
        return v


class BERSweepResponse(BaseModel):
    """Response body for BER sweep results."""
    snr_values: List[float]
    simulated_ber: List[float]
    theoretical_ber: List[float]
    modulation: str
    channel_type: str
    total_bits_per_point: int


class ExperimentRequest(BaseModel):
    """Request body for predefined experiments."""
    experiment_id: int = Field(ge=1, le=6, description="Experiment ID (1-6)")
    seed: int = Field(default=42, ge=0)


class ExperimentResponse(BaseModel):
    """Response body for experiment results."""
    experiment_name: str
    description: str
    results: List[Dict[str, Any]]
