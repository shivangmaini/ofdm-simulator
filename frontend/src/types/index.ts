export type ModulationScheme = 'QPSK' | '16QAM' | '64QAM';
export type ChannelType = 'ideal' | 'AWGN' | 'multipath';

export interface SimulationParams {
  fft_size: number;
  num_data_subcarriers: number;
  modulation: ModulationScheme;
  snr_db: number;
  channel_type: ChannelType;
  cp_length: number;
  num_symbols: number;
  seed: number;
}

export interface DemoStep {
  name: string;
  description: string;
  equation: string;
  input_sample: Record<string, any>;
  output_sample: Record<string, any>;
}

export interface SimulationResult {
  tx_bits: number[];
  rx_bits: number[];
  tx_symbols_i: number[];
  tx_symbols_q: number[];
  rx_symbols_i: number[];
  rx_symbols_q: number[];
  tx_waveform_real: number[];
  tx_waveform_imag: number[];
  rx_waveform_real: number[];
  rx_waveform_imag: number[];
  subcarrier_indices: number[];
  tx_spectrum_magnitude: number[];
  rx_spectrum_magnitude: number[];
  cp_original: number[];
  cp_with_prefix: number[];
  cp_length: number;
  ber: number;
  num_errors: number;
  total_bits: number;
  num_correct: number;
  ser: number;
  snr_db: number;
  modulation: string;
  channel_type: string;
  fft_size: number;
  runtime_ms: number;
  channel_impulse_real: number[];
  channel_impulse_imag: number[];
  channel_freq_magnitude: number[];
  channel_freq_phase: number[];
  demo_steps: DemoStep[];
}

export interface BERSweepParams {
  fft_size: number;
  num_data_subcarriers: number;
  modulation: ModulationScheme;
  channel_type: ChannelType;
  cp_length: number;
  num_symbols: number;
  seed: number;
  snr_min: number;
  snr_max: number;
  snr_step: number;
}

export interface BERSweepResult {
  snr_values: number[];
  simulated_ber: number[];
  theoretical_ber: number[];
  modulation: string;
  channel_type: string;
  total_bits_per_point: number;
}

export interface ExperimentResultItem {
  [key: string]: any;
}

export interface ExperimentResponse {
  experiment_name: string;
  description: string;
  results: ExperimentResultItem[];
}
