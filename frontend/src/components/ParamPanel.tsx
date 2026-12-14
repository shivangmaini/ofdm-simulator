import React from 'react';
import { useSimulation } from '../context/SimulationContext';
import { Play, RotateCcw, Sliders, Radio, AlertTriangle } from 'lucide-react';
import { ModulationScheme, ChannelType } from '../types';

export const ParamPanel: React.FC = () => {
  const { params, setParams, executeSimulation, resetParams, loading } = useSimulation();

  const isSubcarriersInvalid = params.num_data_subcarriers >= params.fft_size;
  const isCPInvalid = params.cp_length >= params.fft_size;
  const hasError = isSubcarriersInvalid || isCPInvalid;

  const handleFFTChange = (e: React.ChangeEvent<HTMLSelectElement>) => {
    const newFft = Number(e.target.value);
    const recommendedData = Math.floor(newFft * 0.75);
    const recommendedCP = Math.floor(newFft * 0.25);
    setParams((prev) => ({
      ...prev,
      fft_size: newFft,
      num_data_subcarriers: Math.min(prev.num_data_subcarriers, newFft - 1) || recommendedData,
      cp_length: Math.min(prev.cp_length, Math.floor(newFft / 2)) || recommendedCP,
    }));
  };

  return (
    <div className="bg-navy-900/80 border border-navy-700/80 rounded-xl p-4 backdrop-blur-sm shadow-xl space-y-3">
      <div className="flex items-center justify-between border-b border-navy-800 pb-2.5">
        <div className="flex items-center gap-2 text-cyan-400 font-mono text-xs font-bold uppercase tracking-wider">
          <Sliders className="w-3.5 h-3.5" />
          <span>Simulation Controls</span>
        </div>
        <div className="flex items-center gap-2">
          <button
            onClick={resetParams}
            disabled={loading}
            className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-navy-800 hover:bg-navy-750 text-slate-300 hover:text-white text-xs font-mono border border-navy-700 transition-all disabled:opacity-50"
            title="Reset parameters to default QPSK + AWGN"
          >
            <RotateCcw className="w-3.5 h-3.5" />
            <span>Reset</span>
          </button>
          <button
            onClick={() => executeSimulation()}
            disabled={loading || hasError}
            className="flex items-center gap-2 px-5 py-1.5 rounded-lg bg-gradient-to-r from-cyan-500 to-blue-600 text-navy-950 font-mono font-bold text-xs uppercase tracking-wider shadow-md shadow-cyan-500/20 hover:from-cyan-400 hover:to-blue-500 active:scale-95 transition-all disabled:opacity-50"
          >
            <Play className="w-3.5 h-3.5 fill-navy-950" />
            <span>{loading ? 'Simulating...' : 'Run Simulation'}</span>
          </button>
        </div>
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-3">
        {/* SNR Slider */}
        <div className="sm:col-span-2 bg-navy-950/70 p-2.5 rounded-lg border border-navy-800">
          <div className="flex justify-between items-center mb-1">
            <span className="text-[11px] font-mono text-slate-400 uppercase tracking-wider flex items-center gap-1">
              <Radio className="w-3 h-3 text-cyan-400" />
              Channel SNR:
            </span>
            <span className="text-xs font-mono font-bold text-cyan-400">
              {params.channel_type === 'ideal' ? '∞ (Noiseless)' : `${params.snr_db.toFixed(1)} dB`}
            </span>
          </div>
          <input
            type="range"
            min={0}
            max={30}
            step={0.5}
            disabled={params.channel_type === 'ideal' || loading}
            value={params.snr_db}
            onChange={(e) => setParams((prev) => ({ ...prev, snr_db: Number(e.target.value) }))}
            className="w-full h-1.5 bg-navy-900 rounded-lg appearance-none cursor-pointer accent-cyan-400 disabled:opacity-30"
          />
          <div className="flex justify-between text-[10px] font-mono text-slate-500 mt-1">
            <span>0 dB (Severe Noise)</span>
            <span>15 dB</span>
            <span>30 dB (Pristine)</span>
          </div>
        </div>

        {/* Modulation */}
        <div className="bg-navy-950/70 p-2.5 rounded-lg border border-navy-800">
          <label className="block text-[11px] font-mono text-slate-400 uppercase tracking-wider mb-1">
            Modulation
          </label>
          <select
            value={params.modulation}
            onChange={(e) =>
              setParams((prev) => ({ ...prev, modulation: e.target.value as ModulationScheme }))
            }
            className="w-full bg-navy-900 text-slate-200 text-xs font-mono border border-navy-700 rounded px-2.5 py-1.5 focus:outline-none focus:border-cyan-400"
          >
            <option value="QPSK">QPSK (Default, 2 bps)</option>
            <option value="16QAM">16-QAM (4 bps)</option>
            <option value="64QAM">64-QAM (6 bps)</option>
          </select>
        </div>

        {/* Channel Type */}
        <div className="bg-navy-950/70 p-2.5 rounded-lg border border-navy-800">
          <label className="block text-[11px] font-mono text-slate-400 uppercase tracking-wider mb-1">
            Channel Model
          </label>
          <select
            value={params.channel_type}
            onChange={(e) =>
              setParams((prev) => ({ ...prev, channel_type: e.target.value as ChannelType }))
            }
            className="w-full bg-navy-900 text-slate-200 text-xs font-mono border border-navy-700 rounded px-2.5 py-1.5 focus:outline-none focus:border-cyan-400"
          >
            <option value="AWGN">AWGN (Thermal Noise)</option>
            <option value="ideal">Ideal (Noiseless / Lossless)</option>
            <option value="multipath">Multipath Rayleigh Fading</option>
          </select>
        </div>

        {/* FFT & CP settings */}
        <div className="bg-navy-950/70 p-2.5 rounded-lg border border-navy-800 flex gap-2">
          <div className="flex-1">
            <label className="block text-[10px] font-mono text-slate-400 uppercase mb-1">FFT Size</label>
            <select
              value={params.fft_size}
              onChange={handleFFTChange}
              className="w-full bg-navy-900 text-slate-200 text-xs font-mono border border-navy-700 rounded px-2 py-1.5 focus:outline-none focus:border-cyan-400"
            >
              <option value={32}>32</option>
              <option value={64}>64 (Default)</option>
              <option value={128}>128</option>
              <option value={256}>256</option>
            </select>
          </div>
          <div className="flex-1">
            <label className="block text-[10px] font-mono text-slate-400 uppercase mb-1">CP Length</label>
            <input
              type="number"
              min={0}
              max={params.fft_size - 1}
              value={params.cp_length}
              onChange={(e) =>
                setParams((prev) => ({ ...prev, cp_length: Number(e.target.value) }))
              }
              className="w-full bg-navy-900 text-slate-200 text-xs font-mono border border-navy-700 rounded px-2 py-1.5 focus:outline-none focus:border-cyan-400"
            />
          </div>
        </div>
      </div>

      {hasError && (
        <div className="flex items-center gap-2 p-2 bg-rose-500/10 border border-rose-500/30 rounded text-rose-300 text-xs">
          <AlertTriangle className="w-3.5 h-3.5 shrink-0 text-rose-400" />
          <span>Invalid configuration: ensure CP length and active subcarriers are less than FFT size.</span>
        </div>
      )}
    </div>
  );
};
