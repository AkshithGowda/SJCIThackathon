import React from 'react';
import { cn } from '../../utils/cn';

interface GlowingTextProps extends React.HTMLAttributes<HTMLSpanElement> {
  color?: 'cyan' | 'green' | 'red';
}

export function GlowingText({ 
  className, 
  children, 
  color = 'cyan',
  ...props 
}: GlowingTextProps) {
  const colorClass = {
    cyan: 'text-accent-cyan text-glow',
    green: 'text-accent-green text-glow-green',
    red: 'text-accent-red text-glow-red',
  }[color];

  return (
    <span 
      className={cn(colorClass, className)}
      {...props}
    >
      {children}
    </span>
  );
}
