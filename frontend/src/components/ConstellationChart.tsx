import React, { useMemo } from 'react';
import {
  ScatterChart,
  Scatter,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  ReferenceLine,
} from 'recharts';
import { useSimulation } from '../context/SimulationContext';

export const ConstellationChart: React.FC = () => {
  const { result, params } = useSimulation();

  // Combine transmitted (reference) and received symbols
  const { rxPoints, txReferencePoints, bound } = useMemo(() => {
    if (!result) return { rxPoints: [], txReferencePoints: [], bound: 1.5 };

    const rx = [];
    const limit = Math.min(result.rx_symbols_i.length, 300);
    for (let i = 0; i < limit; i++) {
      rx.push({
        x: Number(result.rx_symbols_i[i].toFixed(3)),
        y: Number(result.rx_symbols_q[i].toFixed(3)),
        type: 'Received',
      });
    }

    // Unique reference points from TX
    const uniqueMap = new Map<string, { x: number; y: number; type: string }>();
    for (let i = 0; i < result.tx_symbols_i.length; i++) {
      const x = Number(result.tx_symbols_i[i].toFixed(3));
      const y = Number(result.tx_symbols_q[i].toFixed(3));
      const key = `${x},${y}`;
      if (!uniqueMap.has(key)) {
        uniqueMap.set(key, { x, y, type: 'Ideal' });
      }
    }
    const tx = Array.from(uniqueMap.values());

    const maxAbs = Math.max(
      ...rx.map((p) => Math.max(Math.abs(p.x), Math.abs(p.y))),
      ...tx.map((p) => Math.max(Math.abs(p.x), Math.abs(p.y))),
      1.2
    );
    const b = Math.ceil(maxAbs * 1.2 * 10) / 10;

    return { rxPoints: rx, txReferencePoints: tx, bound: b };
  }, [result]);

  return (
    <div className="bg-navy-900/80 border border-navy-700/80 rounded-xl p-4 backdrop-blur-sm shadow-xl flex flex-col h-full">
      <div className="flex items-center justify-between mb-2">
        <div>
          <h3 className="text-xs font-mono font-bold uppercase tracking-wider text-cyan-400">
            I/Q Constellation Diagram
          </h3>
          <p className="text-[11px] text-slate-400">
            {params.modulation} • {rxPoints.length} received symbols plotted
          </p>
        </div>
        <div className="flex items-center gap-3 text-[11px] font-mono">
          <span className="flex items-center gap-1.5 text-cyan-400">
            <span className="w-2.5 h-2.5 rounded-full bg-cyan-400 inline-block"></span>
            Ideal
          </span>
          <span className="flex items-center gap-1.5 text-violet-400">
            <span className="w-2 h-2 rounded-full bg-violet-400/80 inline-block"></span>
            Received
          </span>
        </div>
      </div>

      <div className="h-[280px] w-full mt-2">
        <ResponsiveContainer width="100%" height="100%">
          <ScatterChart margin={{ top: 10, right: 10, bottom: 20, left: 10 }}>
            <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
            <ReferenceLine x={0} stroke="#334155" strokeWidth={1.5} />
            <ReferenceLine y={0} stroke="#334155" strokeWidth={1.5} />
            <XAxis
              type="number"
              dataKey="x"
              name="In-Phase (I)"
              domain={[-bound, bound]}
              tick={{ fill: '#94a3b8', fontSize: 10 }}
              stroke="#334155"
              label={{ value: 'In-Phase (I)', position: 'insideBottom', offset: -12, fill: '#64748b', fontSize: 11 }}
            />
            <YAxis
              type="number"
              dataKey="y"
              name="Quadrature (Q)"
              domain={[-bound, bound]}
              tick={{ fill: '#94a3b8', fontSize: 10 }}
              stroke="#334155"
              label={{ value: 'Quadrature (Q)', angle: -90, position: 'insideLeft', offset: 10, fill: '#64748b', fontSize: 11 }}
            />
            <Tooltip
              cursor={{ strokeDasharray: '3 3' }}
              content={({ active, payload }) => {
                if (active && payload && payload.length) {
                  const data = payload[0].payload;
                  return (
                    <div className="bg-navy-950 border border-navy-700 p-2 rounded shadow-xl text-xs font-mono">
                      <div className="font-bold text-white mb-0.5">{data.type} Symbol</div>
                      <div className="text-cyan-400">I: {data.x.toFixed(3)}</div>
                      <div className="text-violet-400">Q: {data.y.toFixed(3)}</div>
                    </div>
                  );
                }
                return null;
              }}
            />
            {/* Received noisy cloud */}
            <Scatter name="Received" data={rxPoints} fill="#a78bfa" opacity={0.6} r={2.5} />
            {/* Ideal constellation markers */}
            <Scatter name="Ideal" data={txReferencePoints} fill="#00e5ff" opacity={1.0} r={5} />
          </ScatterChart>
        </ResponsiveContainer>
      </div>

      <div className="mt-2 text-[11px] text-slate-400 leading-normal border-t border-navy-800/80 pt-2">
        <span className="text-slate-300 font-semibold">Insight:</span> As SNR drops, additive Gaussian noise spreads received symbols outward into clusters around each ideal point. If dispersion crosses decision boundaries, bit errors occur.
      </div>
    </div>
  );
};
