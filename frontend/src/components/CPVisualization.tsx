import React, { useMemo } from 'react';
import {
  LineChart,
  Line,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  ReferenceArea,
  Legend,
} from 'recharts';
import { useSimulation } from '../context/SimulationContext';
import { ArrowLeftRight, ShieldCheck } from 'lucide-react';

export const CPVisualization: React.FC = () => {
  const { result } = useSimulation();

  const { data, cpLen, n } = useMemo(() => {
    if (!result) return { data: [], cpLen: 16, n: 64 };

    const cp = result.cp_length;
    const fft = result.fft_size;
    const full = result.cp_with_prefix;
    const orig = result.cp_original;

    const items = [];
    for (let i = 0; i < full.length; i++) {
      items.push({
        idx: i,
        withCP: Number(full[i].toFixed(4)),
        // Align original symbol by shifting after the CP region
        origSymbol: i >= cp ? Number(orig[i - cp].toFixed(4)) : null,
        isPrefix: i < cp,
        isCopiedSource: i >= full.length - cp,
      });
    }

    return { data: items, cpLen: cp, n: fft };
  }, [result]);

  return (
    <div className="bg-navy-900/80 border border-navy-700/80 rounded-xl p-4 backdrop-blur-sm shadow-xl flex flex-col h-full">
      <div className="flex items-center justify-between mb-2">
        <div>
          <div className="flex items-center gap-1.5 text-cyan-400">
            <ShieldCheck className="w-4 h-4" />
            <h3 className="text-xs font-mono font-bold uppercase tracking-wider">
              Cyclic Prefix Insertion Mechanism
            </h3>
          </div>
          <p className="text-[11px] text-slate-400">
            Copying last {cpLen} samples (Indices {n - cpLen} to {n - 1}) → Prepending as Guard Interval (Indices 0 to {cpLen - 1})
          </p>
        </div>
        <div className="flex items-center gap-2 text-xs font-mono bg-navy-950 px-2.5 py-1 rounded border border-navy-800">
          <ArrowLeftRight className="w-3.5 h-3.5 text-cyan-400" />
          <span className="text-slate-300">Total Symbol: {n + cpLen} samples ({cpLen} CP + {n} IFFT)</span>
        </div>
      </div>

      <div className="h-[280px] w-full mt-2">
        <ResponsiveContainer width="100%" height="100%">
          <LineChart data={data} margin={{ top: 10, right: 10, bottom: 20, left: 10 }}>
            <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
            <XAxis
              dataKey="idx"
              tick={{ fill: '#94a3b8', fontSize: 10 }}
              stroke="#334155"
              label={{ value: 'Sample Index in Transmitted Symbol (n)', position: 'insideBottom', offset: -12, fill: '#64748b', fontSize: 11 }}
            />
            <YAxis
              tick={{ fill: '#94a3b8', fontSize: 10 }}
              stroke="#334155"
              label={{ value: 'Real Amplitude', angle: -90, position: 'insideLeft', offset: 10, fill: '#64748b', fontSize: 11 }}
            />
            <Tooltip
              content={({ active, payload, label }) => {
                if (active && payload && payload.length) {
                  const idx = Number(label);
                  let note = '';
                  if (idx < cpLen) note = 'Cyclic Prefix (Copied from end)';
                  else if (idx >= n) note = 'Source region (Copied to prefix)';
                  else note = 'Payload IFFT sample';

                  return (
                    <div className="bg-navy-950 border border-navy-700 p-2 rounded shadow-xl text-xs font-mono">
                      <div className="text-white font-bold">Sample index n = {label}</div>
                      <div className="text-cyan-400">{note}</div>
                      <div className="text-slate-300">Amplitude: {payload[0]?.value}</div>
                    </div>
                  );
                }
                return null;
              }}
            />
            <Legend verticalAlign="top" height={24} wrapperStyle={{ fontSize: '11px', fontFamily: 'monospace' }} />

            {/* Shaded Cyclic Prefix Zone at the start */}
            {cpLen > 0 && (
              <ReferenceArea
                x1={0}
                x2={cpLen - 1}
                fill="#00e5ff"
                fillOpacity={0.15}
                stroke="#00e5ff"
                strokeOpacity={0.5}
                strokeDasharray="3 3"
              />
            )}

            {/* Shaded Source Zone at the end */}
            {cpLen > 0 && (
              <ReferenceArea
                x1={n}
                x2={n + cpLen - 1}
                fill="#8b5cf6"
                fillOpacity={0.15}
                stroke="#8b5cf6"
                strokeOpacity={0.5}
                strokeDasharray="3 3"
              />
            )}

            <Line
              type="monotone"
              dataKey="withCP"
              name="Waveform with CP"
              stroke="#00e5ff"
              strokeWidth={1.8}
              dot={false}
              isAnimationActive={false}
            />
          </LineChart>
        </ResponsiveContainer>
      </div>

      <div className="mt-2 text-[11px] text-slate-400 leading-normal border-t border-navy-800/80 pt-2 flex items-center justify-between">
        <div>
          <span className="text-cyan-400 font-semibold">Cyan Box (Left):</span> Prepended Prefix •{' '}
          <span className="text-violet-400 font-semibold">Violet Box (Right):</span> Copied Tail
        </div>
        <div className="text-emerald-400 font-mono text-[10px]">
          100% Identical Samples (Circular Extension)
        </div>
      </div>
    </div>
  );
};
