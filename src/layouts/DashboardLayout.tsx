import React from 'react';
import { GlassPanel } from '../components/ui/GlassPanel';
import { Activity, Gauge, Plane, Radio, ShieldAlert } from 'lucide-react';
import { TelemetryCard } from '../components/dashboard/TelemetryCard';
import { SystemStatus } from '../components/dashboard/SystemStatus';

interface DashboardLayoutProps {
  children: React.ReactNode;
}

export function DashboardLayout({ children }: DashboardLayoutProps) {
  return (
    <div className="min-h-screen bg-dark-900 text-white font-mono flex flex-col relative overflow-hidden">
      {/* Background grids and effects */}
      <div className="absolute inset-0 bg-[linear-gradient(rgba(0,240,255,0.03)_1px,transparent_1px),linear-gradient(90deg,rgba(0,240,255,0.03)_1px,transparent_1px)] bg-[size:40px_40px] pointer-events-none" />
      <div className="absolute inset-0 bg-[radial-gradient(circle_at_50%_50%,rgba(0,0,0,0)_0%,rgba(10,10,10,1)_100%)] pointer-events-none z-0" />
      
      {/* Top Header */}
      <header className="h-16 border-b border-white/10 flex items-center justify-between px-6 z-10 bg-dark-900/50 backdrop-blur-md">
        <div className="flex items-center gap-4">
          <div className="flex items-center gap-2 text-accent-cyan">
            <Radio className="w-6 h-6 animate-pulse" />
            <span className="font-bold tracking-[0.2em] text-lg text-glow">SHADOWGRID</span>
          </div>
          <div className="h-4 w-[1px] bg-white/20 mx-2" />
          <div className="text-xs text-gray-400 tracking-widest">OP-SEC: CLASSIFIED</div>
        </div>
        <div className="flex items-center gap-6">
          <div className="flex flex-col items-end">
            <span className="text-xs text-gray-500 font-bold uppercase">Mission Time</span>
            <span className="text-sm text-accent-cyan font-mono tracking-widest">T+04:22:15</span>
          </div>
          <div className="h-8 w-8 rounded-sm border border-accent-red flex items-center justify-center text-accent-red animate-pulse bg-accent-red/10 cursor-pointer hover:bg-accent-red/20 transition-colors">
            <ShieldAlert className="w-5 h-5" />
          </div>
        </div>
      </header>

      {/* Main Grid Layout */}
      <main className="flex-1 grid grid-cols-12 grid-rows-6 gap-4 p-4 z-10 h-[calc(100vh-64px)]">
        
        {/* Left Column - Telemetry */}
        <div className="col-span-3 row-span-6 flex flex-col gap-4">
          <GlassPanel accent className="p-4 mb-2 flex items-center justify-between">
            <div className="flex flex-col">
              <span className="text-xs text-gray-500 uppercase tracking-widest font-bold">Target Vector</span>
              <span className="text-xl font-bold text-white tracking-widest">Aero-Z99</span>
            </div>
            <Plane className="w-8 h-8 text-accent-cyan opacity-80" />
          </GlassPanel>

          <div className="grid grid-cols-2 gap-4">
            <TelemetryCard label="ALT" value="34,200" unit="FT" icon={<Activity className="w-4 h-4"/>} trend="stable" color="cyan" />
            <TelemetryCard label="SPD" value="482" unit="KTS" icon={<Gauge className="w-4 h-4"/>} trend="up" color="green" />
            <TelemetryCard label="FUEL" value="42" unit="%" trend="down" color="red" />
            <TelemetryCard label="TEMP" value="-42" unit="°C" trend="stable" color="cyan" />
          </div>

          <SystemStatus />
          
          <GlassPanel className="flex-1 p-4 relative" borderGlow>
             {/* This would be the Analytics Panel */}
             <div className="absolute inset-0 flex items-center justify-center text-gray-600 text-xs tracking-widest uppercase">
               Analytics Panel
             </div>
          </GlassPanel>
        </div>

        {/* Center/Main Area - Map & 3D Vis */}
        <div className="col-span-6 row-span-6 flex flex-col gap-4">
          {children}
        </div>

        {/* Right Column - Secondary Systems */}
        <div className="col-span-3 row-span-6 flex flex-col gap-4">
           <GlassPanel className="h-64 p-4 relative">
             <div className="absolute top-4 left-4 text-xs font-bold text-accent-cyan uppercase tracking-widest">Network Triangulation</div>
             {/* Placeholder for Triangulation component */}
           </GlassPanel>
           
           <GlassPanel className="flex-1 p-4 relative" borderGlow>
             <div className="absolute top-4 left-4 text-xs font-bold text-accent-cyan uppercase tracking-widest">Black Box Timeline</div>
             {/* Placeholder for Timeline component */}
           </GlassPanel>
        </div>
      </main>
    </div>
  );
}
