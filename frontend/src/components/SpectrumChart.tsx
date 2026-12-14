import React, { useMemo } from 'react';
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  Cell,
  Legend,
} from 'recharts';
import { useSimulation } from '../context/SimulationContext';

export const SpectrumChart: React.FC = () => {
  const { result } = useSimulation();

  const data = useMemo(() => {
    if (!result) return [];

    const activeSet = new Set(result.subcarrier_indices);
    const n = result.tx_spectrum_magnitude.length;

    return result.tx_spectrum_magnitude.map((txMag, k) => {
      const rxMag = result.rx_spectrum_magnitude[k] ?? 0;
      const isDC = k === 0;
      const isActive = activeSet.has(k);

      let category: 'DC Null' | 'Active Data' | 'Guard Band';
      if (isDC) category = 'DC Null';
      else if (isActive) category = 'Active Data';
      else category = 'Guard Band';

      return {
        bin: k,
        tx: Number(txMag.toFixed(3)),
        rx: Number(rxMag.toFixed(3)),
        category,
      };
    });
  }, [result]);

  return (
    <div className="bg-navy-900/80 border border-navy-700/80 rounded-xl p-4 backdrop-blur-sm shadow-xl flex flex-col h-full">
      <div className="flex items-center justify-between mb-2">
        <div>
          <h3 className="text-xs font-mono font-bold uppercase tracking-wider text-cyan-400">
            Subcarrier Frequency Spectrum
          </h3>
          <p className="text-[11px] text-slate-400">
            {result?.subcarrier_indices.length ?? 48} active data tones • Bin 0 DC null • Guard bands
          </p>
        </div>
        <div className="flex items-center gap-3 text-[10px] font-mono">
          <span className="flex items-center gap-1 text-cyan-400">
            <span className="w-2.5 h-2.5 bg-cyan-400 rounded-sm"></span> Active Data
          </span>
          <span className="flex items-center gap-1 text-rose-400">
            <span className="w-2.5 h-2.5 bg-rose-500 rounded-sm"></span> DC Null (k=0)
          </span>
          <span className="flex items-center gap-1 text-slate-500">
            <span className="w-2.5 h-2.5 bg-slate-700 rounded-sm"></span> Guard Bins
          </span>
        </div>
      </div>

      <div className="h-[280px] w-full mt-2">
        <ResponsiveContainer width="100%" height="100%">
          <BarChart data={data} margin={{ top: 10, right: 10, bottom: 20, left: 10 }}>
            <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
            <XAxis
              dataKey="bin"
              tick={{ fill: '#94a3b8', fontSize: 10 }}
              stroke="#334155"
              label={{ value: 'Subcarrier Index (k)', position: 'insideBottom', offset: -12, fill: '#64748b', fontSize: 11 }}
            />
            <YAxis
              tick={{ fill: '#94a3b8', fontSize: 10 }}
              stroke="#334155"
              label={{ value: 'Magnitude |X[k]|', angle: -90, position: 'insideLeft', offset: 10, fill: '#64748b', fontSize: 11 }}
            />
            <Tooltip
              content={({ active, payload }) => {
                if (active && payload && payload.length) {
                  const d = payload[0].payload;
                  return (
                    <div className="bg-navy-950 border border-navy-700 p-2 rounded shadow-xl text-xs font-mono">
                      <div className="text-white font-bold">Subcarrier k = {d.bin}</div>
                      <div className="text-slate-400">Type: <span className="font-semibold text-white">{d.category}</span></div>
                      <div className="text-cyan-400">Tx Mag: {d.tx}</div>
                      <div className="text-violet-400">Rx Mag: {d.rx}</div>
                    </div>
                  );
                }
                return null;
              }}
            />
            <Bar dataKey="tx" name="Tx Magnitude" radius={[2, 2, 0, 0]}>
              {data.map((entry) => (
                <Cell
                  key={`cell-${entry.bin}`}
                  fill={
                    entry.category === 'DC Null'
                      ? '#ef4444'
                      : entry.category === 'Active Data'
                      ? '#00e5ff'
                      : '#334155'
                  }
                />
              ))}
            </Bar>
          </BarChart>
        </ResponsiveContainer>
      </div>

      <div className="mt-2 text-[11px] text-slate-400 leading-normal border-t border-navy-800/80 pt-2">
        <span className="text-slate-300 font-semibold">Principle:</span> Frequency-division multiplexing divides wideband channels into parallel narrowband flat-fading subchannels spaced at &Delta;f = 1/T_s, satisfying subcarrier orthogonality.
      </div>
    </div>
  );
};
