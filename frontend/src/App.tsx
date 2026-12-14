import React from 'react';
import { SimulationProvider } from './context/SimulationContext';
import { Dashboard } from './pages/Dashboard';

export const App: React.FC = () => {
  return (
    <SimulationProvider>
      <div className="min-h-screen bg-navy-950 text-slate-100 font-sans selection:bg-cyan-500 selection:text-navy-950">
        <Dashboard />
      </div>
    </SimulationProvider>
  );
};

export default App;
