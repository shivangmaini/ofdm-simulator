import React, { useState } from 'react';
import { useSimulation } from '../context/SimulationContext';
import { StatCard } from '../components/StatCard';
import { BlockDiagram } from '../components/BlockDiagram';
import { ParamPanel } from '../components/ParamPanel';
import { ConstellationChart } from '../components/ConstellationChart';
import { WaveformChart } from '../components/WaveformChart';
import { BERChart } from '../components/BERChart';
import { SpectrumChart } from '../components/SpectrumChart';
import { CPVisualization } from '../components/CPVisualization';
import {
  Binary,
  Layers,
  Radio,
  Percent,
  Timer,
  CheckCircle2,
  XCircle,
  Activity,
  BarChart3,
  Waves,
} from 'lucide-react';

export const Dashboard: React.FC = () => {
  const { result, params, loading } = useSimulation();
  const [activeTab, setActiveTab] = useState<'ber' | 'spectrum' | 'cp'>('ber');

  return (
    <div className="space-y-5 max-w-7xl mx-auto px-4 py-5">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 border-b border-navy-800 pb-4">
        <div>
          <div className="flex items-center gap-2">
            <span className="w-2.5 h-2.5 rounded-full bg-cyan-400 animate-pulse"></span>
            <h1 className="text-xl font-bold font-mono text-white tracking-tight">
              OFDM Transmitter–Receiver Simulation Using FFT/IFFT
            </h1>
          </div>
          <p className="text-xs text-slate-400 mt-0.5">
            College Engineering Project Demonstration • Digital Baseband Transceiver with QPSK &amp; AWGN Channel
          </p>
        </div>
        <div className="flex items-center gap-2 text-xs font-mono bg-navy-900 border border-navy-800 px-3 py-1.5 rounded-lg text-emerald-400">
          <Activity className="w-3.5 h-3.5 animate-spin text-emerald-400" />
          <span>Python NumPy DSP Engine Active</span>
        </div>
      </div>

      {/* 11. Compact Results Panel */}
      <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-3">
        <StatCard
          title="Modulation"
          value={result?.modulation ?? params.modulation}
          subtitle={`${result?.subcarrier_indices.length ?? 48} active data tones`}
          accent="cyan"
          icon={<Layers className="w-4 h-4" />}
        />
        <StatCard
          title="Channel SNR"
          value={params.channel_type === 'ideal' ? '∞' : `${result?.snr_db ?? params.snr_db}`}
          unit={params.channel_type === 'ideal' ? '' : 'dB'}
          subtitle={`Model: ${result?.channel_type ?? params.channel_type}`}
          accent="blue"
          icon={<Radio className="w-4 h-4" />}
        />
        <StatCard
          title="Transmitted Bits"
          value={(result?.total_bits ?? 0).toLocaleString()}
          subtitle={`${params.num_symbols} OFDM symbols`}
          accent="violet"
          icon={<Binary className="w-4 h-4" />}
        />
        <StatCard
          title="Bit Errors"
          value={(result?.num_errors ?? 0).toLocaleString()}
          subtitle={`${result?.num_correct ?? 0} correct`}
          accent={result?.num_errors === 0 ? 'emerald' : 'rose'}
          icon={result?.num_errors === 0 ? <CheckCircle2 className="w-4 h-4" /> : <XCircle className="w-4 h-4" />}
        />
        <StatCard
          title="Bit Error Rate"
          value={
            result?.ber === 0
              ? '0.00e0'
              : result?.ber !== undefined
              ? result.ber.toExponential(2)
              : '0.00e0'
          }
          subtitle={result?.ber === 0 ? 'Zero errors observed' : `SER: ${result?.ser.toExponential(2)}`}
          accent={result?.ber === 0 ? 'emerald' : 'amber'}
          icon={<Percent className="w-4 h-4" />}
        />
        <StatCard
          title="Execution Time"
          value={result?.runtime_ms ? result.runtime_ms.toFixed(1) : '0.0'}
          unit="ms"
          subtitle="FFT/IFFT + Slicing"
          accent="emerald"
          icon={<Timer className="w-4 h-4" />}
        />
      </div>

      {/* 12. Animated Block Diagram */}
      <BlockDiagram />

      {/* 6 & 7. Simulation Parameter Controls */}
      <ParamPanel />

      {/* Visualization Grid: Constellation, Waveform, and BER vs SNR / Spectrum / CP */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
        {/* 8. Constellation Diagram */}
        <ConstellationChart />

        {/* 9. Time-Domain Waveform */}
        <WaveformChart />

        {/* 10. Actual Simulated BER vs SNR Curve */}
        <div className="lg:col-span-1">
          <BERChart />
        </div>

        {/* Supplementary View: Spectrum or Cyclic Prefix */}
        <div className="lg:col-span-1 flex flex-col h-full">
          <div className="flex items-center justify-between mb-2">
            <span className="text-xs font-mono uppercase tracking-wider text-slate-400">
              Additional Signal Analysis
            </span>
            <div className="flex bg-navy-900 border border-navy-800 rounded p-0.5 text-xs font-mono">
              <button
                onClick={() => setActiveTab('ber')}
                className={`px-2.5 py-1 rounded transition-colors ${
                  activeTab === 'spectrum' ? 'bg-cyan-500 text-navy-950 font-bold' : 'text-slate-400 hover:text-white'
                }`}
                style={{ display: 'none' }} // internal toggle
              />
              <button
                onClick={() => setActiveTab('spectrum')}
                className={`flex items-center gap-1.5 px-3 py-1 rounded transition-colors ${
                  activeTab === 'spectrum'
                    ? 'bg-cyan-500 text-navy-950 font-bold shadow-sm'
                    : 'text-slate-400 hover:text-white'
                }`}
              >
                <BarChart3 className="w-3.5 h-3.5" />
                <span>Spectrum</span>
              </button>
              <button
                onClick={() => setActiveTab('cp')}
                className={`flex items-center gap-1.5 px-3 py-1 rounded transition-colors ${
                  activeTab === 'cp'
                    ? 'bg-cyan-500 text-navy-950 font-bold shadow-sm'
                    : 'text-slate-400 hover:text-white'
                }`}
              >
                <Waves className="w-3.5 h-3.5" />
                <span>Cyclic Prefix</span>
              </button>
            </div>
          </div>

          <div className="flex-1">
            {activeTab === 'cp' ? <CPVisualization /> : <SpectrumChart />}
          </div>
        </div>
      </div>
    </div>
  );
};
