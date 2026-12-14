import {
  SimulationParams,
  SimulationResult,
  BERSweepParams,
  BERSweepResult,
  ExperimentResponse,
} from '../types';

const API_BASE = '/api';

export async function runSimulation(params: SimulationParams): Promise<SimulationResult> {
  const res = await fetch(`${API_BASE}/simulate`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(params),
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(err.detail || 'Simulation failed');
  }
  return res.json();
}

export async function runBERSweep(params: BERSweepParams): Promise<BERSweepResult> {
  const res = await fetch(`${API_BASE}/ber-curve`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(params),
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(err.detail || 'BER sweep failed');
  }
  return res.json();
}

export async function runExperiment(id: number, seed: number = 42): Promise<ExperimentResponse> {
  const res = await fetch(`${API_BASE}/experiment`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ experiment_id: id, seed }),
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(err.detail || 'Experiment failed');
  }
  return res.json();
}

export async function checkHealth(): Promise<{ status: string }> {
  const res = await fetch(`${API_BASE}/health`);
  return res.json();
}
