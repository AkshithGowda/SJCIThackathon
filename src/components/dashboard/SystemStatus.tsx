import React from 'react';
import { GlassPanel } from '../ui/GlassPanel';
import { StatusIndicator } from '../ui/StatusIndicator';

interface SystemItemProps {
  label: string;
  status: 'online' | 'offline' | 'warning' | 'danger';
}

function SystemItem({ label, status }: SystemItemProps) {
  return (
    <div className="flex items-center justify-between py-2 border-b border-white/5 last:border-0">
      <span className="text-sm font-mono text-gray-300">{label}</span>
      <div className="flex items-center gap-2">
        <span className="text-xs text-gray-500 uppercase font-bold tracking-widest">{status}</span>
        <StatusIndicator status={status} />
      </div>
    </div>
  );
}

export function SystemStatus() {
  return (
    <GlassPanel className="p-4" borderGlow>
      <h3 className="text-xs font-bold text-accent-cyan uppercase tracking-widest mb-4 flex items-center gap-2">
        <span className="w-2 h-2 bg-accent-cyan rounded-full animate-pulse"></span>
        Core Systems
      </h3>
      <div className="flex flex-col">
        <SystemItem label="ENG-01 THRUST" status="online" />
        <SystemItem label="ENG-02 THRUST" status="warning" />
        <SystemItem label="AVIONICS" status="online" />
        <SystemItem label="SATCOM LINK" status="danger" />
        <SystemItem label="LIFE SUPPORT" status="online" />
      </div>
    </GlassPanel>
  );
}
