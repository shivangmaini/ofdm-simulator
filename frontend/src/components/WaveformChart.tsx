import React, { useState, useMemo } from 'react';
import {
  LineChart,
  Line,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
  ResponsiveContainer,
  ReferenceArea,
} from 'recharts';
import { useSimulation } from '../context/SimulationContext';

export const WaveformChart: React.FC = () => {
  const { result } = useSimulation();
  const [component, setComponent] = useState<'real' | 'imag' | 'mag'>('real');
  const [windowSize, setWindowSize] = useState<number>(128);

  const chartData = useMemo(() => {
    if (!result || !result.tx_waveform_real.length) return [];

    const limit = Math.min(result.tx_waveform_real.length, windowSize);
    const data = [];
    for (let i = 0; i < limit; i++) {
      const txR = result.tx_waveform_real[i];
      const txI = result.tx_waveform_imag[i];
      const rxR = result.rx_waveform_real[i] ?? 0;
      const rxI = result.rx_waveform_imag[i] ?? 0;

      let txVal = txR;
      let rxVal = rxR;

      if (component === 'imag') {
        txVal = txI;
        rxVal = rxI;
      } else if (component === 'mag') {
        txVal = Math.sqrt(txR * txR + txI * txI);
        rxVal = Math.sqrt(rxR * rxR + rxI * rxI);
      }

      data.push({
        sample: i,
        tx: Number(txVal.toFixed(4)),
        rx: Number(rxVal.toFixed(4)),
        isCP: i < result.cp_length,
      });
    }
    return data;
  }, [result, component, windowSize]);

  const cpLen = result?.cp_length ?? 16;

  return (
    <div className="bg-navy-900/80 border border-navy-700/80 rounded-xl p-4 backdrop-blur-sm shadow-xl flex flex-col h-full">
      <div className="flex flex-wrap items-center justify-between gap-2 mb-2">
        <div>
          <h3 className="text-xs font-mono font-bold uppercase tracking-wider text-cyan-400">
            Time-Domain Waveform (Tx vs Rx)
          </h3>
          <p className="text-[11px] text-slate-400">
            Shaded cyan zone: First Symbol Cyclic Prefix (Samples 0 to {cpLen - 1})
          </p>
        </div>

        <div className="flex items-center gap-2">
          {/* Component Toggle */}
          <div className="flex rounded-md bg-navy-950 p-0.5 border border-navy-800 text-[11px] font-mono">
            {(['real', 'imag', 'mag'] as const).map((c) => (
              <button
                key={c}
                onClick={() => setComponent(c)}
                className={`px-2 py-0.5 rounded capitalize ${
                  component === c
                    ? 'bg-cyan-500 text-navy-950 font-bold'
                    : 'text-slate-400 hover:text-white'
                }`}
              >
                {c}
              </button>
            ))}
          </div>

          {/* Window size */}
          <select
            value={windowSize}
            onChange={(e) => setWindowSize(Number(e.target.value))}
            className="bg-navy-950 text-slate-300 text-[11px] font-mono border border-navy-800 rounded px-2 py-0.5 focus:outline-none focus:border-cyan-500"
          >
            <option value={80}>80 samples</option>
            <option value={128}>128 samples</option>
            <option value={256}>256 samples</option>
            <option value={512}>512 samples</option>
          </select>
        </div>
      </div>

      <div className="h-[280px] w-full mt-2">
        <ResponsiveContainer width="100%" height="100%">
          <LineChart data={chartData} margin={{ top: 10, right: 10, bottom: 20, left: 10 }}>
            <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
            <XAxis
              dataKey="sample"
              tick={{ fill: '#94a3b8', fontSize: 10 }}
              stroke="#334155"
              label={{ value: 'Time Sample Index (n)', position: 'insideBottom', offset: -12, fill: '#64748b', fontSize: 11 }}
            />
            <YAxis
              tick={{ fill: '#94a3b8', fontSize: 10 }}
              stroke="#334155"
              label={{ value: `Amplitude (${component})`, angle: -90, position: 'insideLeft', offset: 10, fill: '#64748b', fontSize: 11 }}
            />
            <Tooltip
              content={({ active, payload, label }) => {
                if (active && payload && payload.length) {
                  return (
                    <div className="bg-navy-950 border border-navy-700 p-2 rounded shadow-xl text-xs font-mono">
                      <div className="text-slate-400">Sample: {label} {Number(label) < cpLen ? '(CP)' : ''}</div>
                      <div className="text-cyan-400 font-bold">TX: {payload[0]?.value}</div>
                      <div className="text-violet-400 font-bold">RX: {payload[1]?.value}</div>
                    </div>
                  );
                }
                return null;
              }}
            />
            <Legend verticalAlign="top" height={24} wrapperStyle={{ fontSize: '11px', fontFamily: 'monospace' }} />

            {/* Shaded area indicating Cyclic Prefix */}
            {cpLen > 0 && (
              <ReferenceArea
                x1={0}
                x2={Math.min(cpLen - 1, windowSize - 1)}
                fill="#00e5ff"
                fillOpacity={0.08}
                stroke="#00e5ff"
                strokeOpacity={0.3}
                strokeDasharray="2 2"
              />
            )}

            <Line
              type="monotone"
              dataKey="tx"
              name="Transmitted (Tx)"
              stroke="#00e5ff"
              strokeWidth={1.5}
              dot={false}
              isAnimationActive={false}
            />
            <Line
              type="monotone"
              dataKey="rx"
              name="Received (Rx)"
              stroke="#a78bfa"
              strokeWidth={1.2}
              dot={false}
              strokeDasharray="3 3"
              isAnimationActive={false}
            />
          </LineChart>
        </ResponsiveContainer>
      </div>

      <div className="mt-2 text-[11px] text-slate-400 leading-normal border-t border-navy-800/80 pt-2">
        <span className="text-slate-300 font-semibold">Note:</span> The waveform is composite Gaussian-like due to the Central Limit Theorem summing multiple orthogonal subcarriers via IFFT (high Peak-to-Average Power Ratio - PAPR).
      </div>
    </div>
  );
};
