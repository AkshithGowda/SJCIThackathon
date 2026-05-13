import React from 'react';
import { GlassPanel } from '../ui/GlassPanel';
import { GlowingText } from '../ui/GlowingText';

interface TelemetryCardProps {
  label: string;
  value: string | number;
  unit?: string;
  icon?: React.ReactNode;
  trend?: 'up' | 'down' | 'stable';
  color?: 'cyan' | 'green' | 'red';
}

export function TelemetryCard({ 
  label, 
  value, 
  unit, 
  icon, 
  trend,
  color = 'cyan'
}: TelemetryCardProps) {
  return (
    <GlassPanel className="p-4 flex flex-col gap-2 relative overflow-hidden group">
      {/* Decorative scanline */}
      <div className="absolute top-0 left-0 w-full h-[1px] bg-white/10 -translate-y-full group-hover:animate-[scan_2s_ease-in-out_infinite]" />
      
      <div className="flex justify-between items-center text-dark-900/60 text-xs font-bold uppercase tracking-widest text-gray-400">
        <span>{label}</span>
        {icon && <div className={`text-accent-${color} opacity-80`}>{icon}</div>}
      </div>
      
      <div className="flex items-baseline gap-1 mt-1">
        <GlowingText color={color} className="text-3xl font-bold font-mono tracking-tight">
          {value}
        </GlowingText>
        {unit && <span className="text-sm text-gray-500 font-mono">{unit}</span>}
      </div>
      
      {trend && (
        <div className="mt-2 text-xs">
          {trend === 'up' && <span className="text-accent-green">▲ INCLINE</span>}
          {trend === 'down' && <span className="text-accent-red">▼ DECLINE</span>}
          {trend === 'stable' && <span className="text-gray-400">■ STABLE</span>}
        </div>
      )}
    </GlassPanel>
  );
}
