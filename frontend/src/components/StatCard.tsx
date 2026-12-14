import React from 'react';

interface StatCardProps {
  title: string;
  value: string | number;
  subtitle?: string;
  unit?: string;
  accent?: 'cyan' | 'violet' | 'emerald' | 'amber' | 'rose' | 'blue';
  icon?: React.ReactNode;
}

export const StatCard: React.FC<StatCardProps> = ({
  title,
  value,
  subtitle,
  unit,
  accent = 'cyan',
  icon,
}) => {
  const accentBorder = {
    cyan: 'border-cyan-500/30 hover:border-cyan-500/60 shadow-cyan-950/20',
    violet: 'border-violet-500/30 hover:border-violet-500/60 shadow-violet-950/20',
    emerald: 'border-emerald-500/30 hover:border-emerald-500/60 shadow-emerald-950/20',
    amber: 'border-amber-500/30 hover:border-amber-500/60 shadow-amber-950/20',
    rose: 'border-rose-500/30 hover:border-rose-500/60 shadow-rose-950/20',
    blue: 'border-blue-500/30 hover:border-blue-500/60 shadow-blue-950/20',
  }[accent];

  const accentText = {
    cyan: 'text-cyan-400',
    violet: 'text-violet-400',
    emerald: 'text-emerald-400',
    amber: 'text-amber-400',
    rose: 'text-rose-400',
    blue: 'text-blue-400',
  }[accent];

  return (
    <div
      className={`bg-navy-900/80 backdrop-blur-sm border rounded-lg p-4 transition-all duration-200 shadow-lg ${accentBorder}`}
    >
      <div className="flex items-center justify-between text-xs font-mono uppercase tracking-wider text-slate-400 mb-1">
        <span>{title}</span>
        {icon && <span className={`${accentText} opacity-80`}>{icon}</span>}
      </div>
      <div className="flex items-baseline gap-1.5">
        <span className="text-2xl font-bold font-mono tracking-tight text-white">{value}</span>
        {unit && <span className="text-xs font-mono text-slate-400">{unit}</span>}
      </div>
      {subtitle && <div className="text-xs text-slate-400 mt-1 truncate">{subtitle}</div>}
    </div>
  );
};
