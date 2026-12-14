import React, { useState, useEffect } from 'react';
import { useSimulation } from '../context/SimulationContext';
import { Cpu, ArrowRight } from 'lucide-react';

interface BlockInfo {
  id: string;
  name: string;
  shortName: string;
  stage: 'tx' | 'channel' | 'rx';
  purpose: string;
  equation: string;
  pythonOperation: string;
}

const BLOCKS: BlockInfo[] = [
  {
    id: 'bit_gen',
    name: '1. Binary Bit Generator',
    shortName: 'Bit Gen',
    stage: 'tx',
    purpose: 'Generates independent uniform random binary bits using a seeded pseudorandom number generator.',
    equation: 'b_i \\in \\{0, 1\\}, \\quad P(b_i = 0) = P(b_i = 1) = 0.5',
    pythonOperation: 'rng.integers(0, 2, size=total_bits)',
  },
  {
    id: 'modulator',
    name: '2. QPSK Symbol Modulator',
    shortName: 'QPSK Mod',
    stage: 'tx',
    purpose: 'Maps bit pairs to unit-power Gray-coded complex constellation points.',
    equation: 's_m = \\frac{1}{\\sqrt{2}} (\\pm 1 \\pm j), \\quad \\mathbb{E}[|s_m|^2] = 1.0',
    pythonOperation: 'modulate(bits, "QPSK")',
  },
  {
    id: 'sp_conv',
    name: '3. Serial-to-Parallel & Subcarrier Mapper',
    shortName: 'Subcarrier Map',
    stage: 'tx',
    purpose: 'Allocates data symbols across orthogonal subcarriers, skipping DC bin (k=0).',
    equation: 'X[k] = s_m \\text{ for active bins } k, \\quad X[0] = 0 \\text{ (DC null)}',
    pythonOperation: 'map_to_subcarriers(symbols, fft_size, num_data_subcarriers)',
  },
  {
    id: 'ifft',
    name: '4. IFFT (OFDM Modulation)',
    shortName: 'IFFT (N-pt)',
    stage: 'tx',
    purpose: 'Transforms frequency-domain subcarrier symbols into a composite time-domain waveform.',
    equation: 'x[n] = \\frac{1}{N} \\sum_{k=0}^{N-1} X[k] \\, e^{j 2\\pi k n / N}',
    pythonOperation: 'np.fft.ifft(freq_domain)',
  },
  {
    id: 'cp_add',
    name: '5. Cyclic Prefix Insertion',
    shortName: '+ CP Guard',
    stage: 'tx',
    purpose: 'Copies the last L_cp samples and prepends them to eliminate ISI and maintain orthogonality.',
    equation: 'x_{cp}[n] = x[(n - L_{cp}) \\bmod N]',
    pythonOperation: 'np.concatenate([x[-cp_length:], x])',
  },
  {
    id: 'channel',
    name: '6. AWGN Channel',
    shortName: 'AWGN Channel',
    stage: 'channel',
    purpose: 'Simulates physical wireless transmission by injecting complex additive Gaussian thermal noise.',
    equation: 'y[n] = x_{cp}[n] + w[n], \\quad w[n] \\sim \\mathcal{CN}\\left(0, \\sigma^2 = \\frac{P_{\\text{sig}}}{10^{\\text{SNR}/10}}\\right)',
    pythonOperation: 'awgn_channel(tx_waveform, snr_db, seed)',
  },
  {
    id: 'cp_rem',
    name: '7. Cyclic Prefix Removal',
    shortName: '- CP Stripping',
    stage: 'rx',
    purpose: 'Discards the guard interval containing channel transient tails.',
    equation: 'y_{sync}[n] = y[n + L_{cp}], \\quad n = 0, \\dots, N-1',
    pythonOperation: 'received[cp_length : cp_length + fft_size]',
  },
  {
    id: 'fft',
    name: '8. FFT (OFDM Demodulation)',
    shortName: 'FFT (N-pt)',
    stage: 'rx',
    purpose: 'Converts time-domain samples back into frequency-domain subcarrier complex symbols.',
    equation: 'Y[k] = \\sum_{n=0}^{N-1} y[n] \\, e^{-j 2\\pi k n / N}',
    pythonOperation: 'np.fft.fft(time_signal)',
  },
  {
    id: 'equalizer',
    name: '9. Channel Equalizer & Slicer',
    shortName: 'Equalize & Slice',
    stage: 'rx',
    purpose: 'Inverts channel fading and slices received complex symbols to the nearest Gray constellation point.',
    equation: '\\hat{s} = \\arg\\min_{c \\in \\mathcal{C}} |Y[k] - c|^2',
    pythonOperation: 'demodulate(symbols, "QPSK")',
  },
  {
    id: 'ber_calc',
    name: '10. BER Calculator',
    shortName: 'BER Calc',
    stage: 'rx',
    purpose: 'Compares recovered bits with original transmitted bits to compute BER and SER.',
    equation: '\\text{BER} = \\frac{\\text{Bit Errors}}{\\text{Total Bits}}',
    pythonOperation: 'calculate_ber(tx_bits, rx_bits)',
  },
];

export const BlockDiagram: React.FC = () => {
  const { loading } = useSimulation();
  const [activeAnimIndex, setActiveAnimIndex] = useState<number | null>(null);
  const [selectedBlock, setSelectedBlock] = useState<BlockInfo | null>(null);

  // Animate stages sequentially when loading
  useEffect(() => {
    if (loading) {
      let idx = 0;
      setActiveAnimIndex(0);
      const interval = setInterval(() => {
        idx++;
        if (idx < BLOCKS.length) {
          setActiveAnimIndex(idx);
        } else {
          clearInterval(interval);
          setActiveAnimIndex(null);
        }
      }, 100);
      return () => clearInterval(interval);
    } else {
      setActiveAnimIndex(null);
    }
  }, [loading]);

  return (
    <div className="bg-navy-900/80 border border-navy-700/80 rounded-xl p-4 backdrop-blur-sm shadow-xl">
      <div className="flex items-center justify-between mb-3">
        <div className="flex items-center gap-2">
          <Cpu className="w-4 h-4 text-cyan-400" />
          <h2 className="text-xs font-mono uppercase tracking-wider font-semibold text-slate-200">
            OFDM Communication Pipeline (Transmitter → Channel → Receiver)
          </h2>
        </div>
        <div className="flex items-center gap-3 text-[11px] font-mono">
          <span className="flex items-center gap-1 text-cyan-400">
            <span className="w-2 h-2 rounded-full bg-cyan-400"></span> Tx
          </span>
          <span className="flex items-center gap-1 text-amber-400">
            <span className="w-2 h-2 rounded-full bg-amber-400"></span> Channel
          </span>
          <span className="flex items-center gap-1 text-violet-400">
            <span className="w-2 h-2 rounded-full bg-violet-400"></span> Rx
          </span>
        </div>
      </div>

      {/* Pipeline Blocks Row */}
      <div className="relative overflow-x-auto pb-2 pt-1">
        <div className="flex items-center gap-1.5 min-w-max">
          {BLOCKS.map((block, index) => {
            const isAnimated = activeAnimIndex === index;
            const isSelected = selectedBlock?.id === block.id;

            let badgeColor = '';
            if (isAnimated) {
              badgeColor = 'bg-cyan-400 text-navy-950 ring-2 ring-cyan-300 scale-105 shadow-lg shadow-cyan-500/50';
            } else if (isSelected) {
              badgeColor = 'bg-navy-750 text-white border-cyan-400 ring-1 ring-cyan-400/40';
            } else if (block.stage === 'tx') {
              badgeColor = 'bg-navy-800 text-cyan-300 border-cyan-500/30 hover:border-cyan-400';
            } else if (block.stage === 'channel') {
              badgeColor = 'bg-navy-800 text-amber-300 border-amber-500/30 hover:border-amber-400';
            } else {
              badgeColor = 'bg-navy-800 text-violet-300 border-violet-500/30 hover:border-violet-400';
            }

            return (
              <React.Fragment key={block.id}>
                <button
                  onClick={() => setSelectedBlock(isSelected ? null : block)}
                  className={`px-2.5 py-2 rounded-lg border font-mono text-[11px] font-medium transition-all duration-150 flex flex-col items-center min-w-[84px] shadow-sm ${badgeColor}`}
                >
                  <span className="text-[9px] uppercase tracking-wider opacity-60">
                    {block.stage}
                  </span>
                  <span className="font-semibold whitespace-nowrap">{block.shortName}</span>
                </button>
                {index < BLOCKS.length - 1 && (
                  <ArrowRight
                    className={`w-3 h-3 shrink-0 ${
                      activeAnimIndex !== null && activeAnimIndex >= index
                        ? 'text-cyan-400'
                        : 'text-slate-600'
                    }`}
                  />
                )}
              </React.Fragment>
            );
          })}
        </div>
      </div>

      {/* Selected Block Details */}
      {selectedBlock && (
        <div className="mt-3 pt-3 border-t border-navy-800 bg-navy-950/60 rounded-lg p-3 text-xs">
          <div className="flex items-center justify-between mb-1.5">
            <span className="font-bold text-white font-mono">{selectedBlock.name}</span>
            <span className="text-[10px] font-mono text-cyan-400 uppercase">
              Stage: {selectedBlock.stage.toUpperCase()}
            </span>
          </div>
          <p className="text-slate-300 text-[11px] mb-2">{selectedBlock.purpose}</p>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-2 text-[11px] font-mono">
            <div className="bg-navy-900 p-2 rounded border border-navy-800">
              <span className="text-cyan-400 text-[10px] block uppercase">Governing Equation:</span>
              <span className="text-slate-200">{selectedBlock.equation}</span>
            </div>
            <div className="bg-navy-900 p-2 rounded border border-navy-800">
              <span className="text-emerald-400 text-[10px] block uppercase">NumPy Implementation:</span>
              <span className="text-slate-200">{selectedBlock.pythonOperation}</span>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
