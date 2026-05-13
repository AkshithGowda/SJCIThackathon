import React from 'react';
import { cn } from '../../utils/cn';

interface GlassPanelProps extends React.HTMLAttributes<HTMLDivElement> {
  accent?: boolean;
  borderGlow?: boolean;
}

export function GlassPanel({ 
  className, 
  children, 
  accent = false,
  borderGlow = false,
  ...props 
}: GlassPanelProps) {
  return (
    <div 
      className={cn(
        "rounded-lg overflow-hidden",
        accent ? "glass-panel-accent" : "glass-panel",
        borderGlow && "border-glow",
        className
      )}
      {...props}
    >
      {children}
    </div>
  );
}
