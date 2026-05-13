import React from 'react';
import { cn } from '../../utils/cn';

interface StatusIndicatorProps {
  status: 'online' | 'offline' | 'warning' | 'danger';
  pulse?: boolean;
  className?: string;
}

export function StatusIndicator({ 
  status, 
  pulse = true,
  className 
}: StatusIndicatorProps) {
  const statusColors = {
    online: 'bg-accent-cyan shadow-[0_0_8px_rgba(0,240,255,0.8)]',
    offline: 'bg-dark-700',
    warning: 'bg-yellow-400 shadow-[0_0_8px_rgba(250,204,21,0.8)]',
    danger: 'bg-accent-red shadow-[0_0_8px_rgba(255,0,60,0.8)]',
  };

  return (
    <div className={cn("relative flex items-center justify-center", className)}>
      <div 
        className={cn(
          "w-2.5 h-2.5 rounded-full z-10", 
          statusColors[status]
        )} 
      />
      {pulse && status !== 'offline' && (
        <div 
          className={cn(
            "absolute w-4 h-4 rounded-full animate-ping opacity-75",
            statusColors[status].split(' ')[0] // Just take the bg color for the ping
          )} 
        />
      )}
    </div>
  );
}
