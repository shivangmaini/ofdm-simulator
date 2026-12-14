import React, { useState, useEffect } from 'react';
import {
  LineChart,
  Line,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
  ResponsiveContainer,
} from 'recharts';
import { runBERSweep } from '../api/client';
import { BERSweepResult } from '../types';
import { useSimulation } from '../context/SimulationContext';
import { RefreshCw, Play, Info } from 'lucide-react';

export const BERChart: React.FC = () => {
  const { params } = useSimulation();
  const [sweepResult, setSweepResult] = useState<BERSweepResult | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const fetchBERSweep = async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await runBERSweep({
        fft_size: params.fft_size,
        num_data_subcarriers: params.num_data_subcarriers,
        modulation: params.modulation,
        channel_type: params.channel_type === 'multipath' ? 'multipath' : 'AWGN',
        cp_length: params.cp_length,
        num_symbols: 80,
        seed: params.seed,
        snr_min: 0.0,
        snr_max: 20.0,
        snr_step: 2.5,
      });
      setSweepResult(data);
    } catch (err: any) {
      setError(err.message || 'Failed to generate BER sweep');
    } finally {
      setLoading(false);
    }
  };

  // Run on initial mount
  useEffect(() => {
    fetchBERSweep();
  }, []);

  const chartData = sweepResult
    ? sweepResult.snr_values.map((snr, idx) => {
        const rawSim = sweepResult.simulated_ber[idx];
        const rawTheo = sweepResult.theoretical_ber[idx];

        return {
          snr,
          simLog: rawSim > 0 ? Math.max(Math.log10(rawSim), -6) : -6,
          theoLog: rawTheo > 0 ? Math.max(Math.log10(rawTheo), -6) : -6,
          rawSim,
          rawTheo,
          isZeroSim: rawSim === 0,
        };
      })
    : [];

  return (
    <div className="bg-navy-900/80 border border-navy-700/80 rounded-xl p-4 backdrop-blur-sm shadow-xl flex flex-col h-full">
      <div className="flex items-center justify-between mb-2">
        <div>
          <h3 className="text-xs font-mono font-bold uppercase tracking-wider text-cyan-400">
            BER vs. SNR Waterfall Curve
          </h3>
          <p className="text-[11px] text-slate-400">
            {sweepResult ? `${sweepResult.modulation} over ${sweepResult.channel_type}` : 'Computing...'} •{' '}
            {sweepResult?.total_bits_per_point ?? 7680} bits/point
          </p>
        </div>
        <button
          onClick={fetchBERSweep}
          disabled={loading}
          className="flex items-center gap-1.5 px-2.5 py-1 rounded bg-navy-800 hover:bg-navy-750 text-cyan-400 text-xs font-mono border border-cyan-500/30 transition-all disabled:opacity-50"
          title="Recalculate BER curve"
        >
          {loading ? <RefreshCw className="w-3 h-3 animate-spin" /> : <Play className="w-3 h-3 fill-current" />}
          <span>{loading ? 'Sweeping...' : 'Update Curve'}</span>
        </button>
      </div>

      {error ? (
        <div className="flex-1 flex items-center justify-center text-xs text-rose-400 font-mono">
          {error}
        </div>
      ) : (
        <div className="h-[280px] w-full mt-2">
          <ResponsiveContainer width="100%" height="100%">
            <LineChart data={chartData} margin={{ top: 10, right: 10, bottom: 20, left: 10 }}>
              <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
              <XAxis
                dataKey="snr"
                tick={{ fill: '#94a3b8', fontSize: 10 }}
                stroke="#334155"
                label={{ value: 'SNR (dB)', position: 'insideBottom', offset: -12, fill: '#64748b', fontSize: 11 }}
              />
              <YAxis
                domain={[-6, 0]}
                ticks={[-6, -5, -4, -3, -2, -1, 0]}
                tickFormatter={(val) => `10^${val}`}
                tick={{ fill: '#94a3b8', fontSize: 10 }}
                stroke="#334155"
                label={{ value: 'BER (log10)', angle: -90, position: 'insideLeft', offset: 10, fill: '#64748b', fontSize: 11 }}
              />
              <Tooltip
                content={({ active, payload, label }) => {
                  if (active && payload && payload.length) {
                    const d = payload[0].payload;
                    return (
                      <div className="bg-navy-950 border border-navy-700 p-2.5 rounded shadow-xl text-xs font-mono">
                        <div className="font-bold text-white mb-1">SNR = {label} dB</div>
                        <div className="text-cyan-400">
                          Simulated: {d.isZeroSim ? '0 (No errors)' : d.rawSim.toExponential(2)}
                        </div>
                        <div className="text-violet-400">
                          Theoretical: {d.rawTheo.toExponential(2)}
                        </div>
                      </div>
                    );
                  }
                  return null;
                }}
              />
              <Legend verticalAlign="top" height={24} wrapperStyle={{ fontSize: '11px', fontFamily: 'monospace' }} />
              <Line
                type="monotone"
                dataKey="simLog"
                name="Simulated BER"
                stroke="#00e5ff"
                strokeWidth={2}
                dot={{ r: 3, fill: '#00e5ff' }}
                isAnimationActive={false}
              />
              <Line
                type="monotone"
                dataKey="theoLog"
                name="Theoretical AWGN"
                stroke="#a78bfa"
                strokeWidth={1.5}
                strokeDasharray="4 4"
                dot={false}
                isAnimationActive={false}
              />
            </LineChart>
          </ResponsiveContainer>
        </div>
      )}

      <div className="mt-2 text-[11px] text-slate-400 leading-normal border-t border-navy-800/80 pt-2 flex items-center justify-between">
        <span className="flex items-center gap-1">
          <Info className="w-3 h-3 text-cyan-400 shrink-0" />
          <span>Simulated points match analytical Q(sqrt(2 &middot; Eb/N0)). Zero errors plotted at 10⁻⁶ floor.</span>
        </span>
      </div>
    </div>
  );
};
