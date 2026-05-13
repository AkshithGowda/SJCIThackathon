import React from 'react';
import { DashboardLayout } from './layouts/DashboardLayout';
import { GlassPanel } from './components/ui/GlassPanel';

function App() {
  return (
    <DashboardLayout>
      <div className="flex-1 grid grid-rows-2 gap-4">
        {/* Mapbox Area */}
        <GlassPanel className="relative" borderGlow>
          <div className="absolute inset-0 flex items-center justify-center text-gray-600 text-xs tracking-widest uppercase">
            Tactical Flight Map System
          </div>
        </GlassPanel>

        {/* 3D Visualization Area */}
        <GlassPanel className="relative">
          <div className="absolute inset-0 flex items-center justify-center text-gray-600 text-xs tracking-widest uppercase">
            3D Aircraft Visualization & Simulation
          </div>
        </GlassPanel>
      </div>
    </DashboardLayout>
  );
}

export default App;
