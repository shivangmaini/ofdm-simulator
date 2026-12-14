import React, { createContext, useContext, useState, useEffect, ReactNode } from 'react';
import { SimulationParams, SimulationResult } from '../types';
import { runSimulation } from '../api/client';

interface SimulationContextType {
  params: SimulationParams;
  setParams: React.Dispatch<React.SetStateAction<SimulationParams>>;
  result: SimulationResult | null;
  loading: boolean;
  error: string | null;
  executeSimulation: (overrideParams?: Partial<SimulationParams>) => Promise<void>;
  resetParams: () => void;
  loadDefaultParams: () => void;
}

const DEFAULT_PARAMS: SimulationParams = {
  fft_size: 64,
  num_data_subcarriers: 48,
  modulation: 'QPSK',
  snr_db: 20.0,
  channel_type: 'AWGN',
  cp_length: 16,
  num_symbols: 10,
  seed: 42,
};

const SimulationContext = createContext<SimulationContextType | undefined>(undefined);

export const SimulationProvider: React.FC<{ children: ReactNode }> = ({ children }) => {
  const [params, setParams] = useState<SimulationParams>(DEFAULT_PARAMS);
  const [result, setResult] = useState<SimulationResult | null>(null);
  const [loading, setLoading] = useState<boolean>(false);
  const [error, setError] = useState<string | null>(null);

  const executeSimulation = async (overrideParams?: Partial<SimulationParams>) => {
    const activeParams = overrideParams ? { ...params, ...overrideParams } : params;
    setLoading(true);
    setError(null);
    try {
      const data = await runSimulation(activeParams);
      setResult(data);
    } catch (err: any) {
      setError(err.message || 'Error executing simulation');
    } finally {
      setLoading(false);
    }
  };

  const resetParams = () => {
    setParams(DEFAULT_PARAMS);
  };

  const loadDefaultParams = () => {
    setParams(DEFAULT_PARAMS);
    executeSimulation(DEFAULT_PARAMS);
  };

  // Run initial simulation on load
  useEffect(() => {
    executeSimulation(DEFAULT_PARAMS);
  }, []);

  return (
    <SimulationContext.Provider
      value={{
        params,
        setParams,
        result,
        loading,
        error,
        executeSimulation,
        resetParams,
        loadDefaultParams,
      }}
    >
      {children}
    </SimulationContext.Provider>
  );
};

export const useSimulation = () => {
  const ctx = useContext(SimulationContext);
  if (!ctx) throw new Error('useSimulation must be used within SimulationProvider');
  return ctx;
};
