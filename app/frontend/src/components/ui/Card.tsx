import React from 'react';
import { cn } from '../../utils';

interface CardProps {
  children: React.ReactNode;
  className?: string;
}

export function Card({ children, className }: CardProps) {
  return (
    <div className={cn('rounded-xl bg-white dark:bg-slate-900 border border-gray-200 dark:border-gray-800 shadow-sm', className)}>
      {children}
    </div>
  );
}

export function CardHeader({ children, className }: CardProps) {
  return <div className={cn('px-6 py-4 border-b border-gray-200 dark:border-gray-800', className)}>{children}</div>;
}

export function CardContent({ children, className }: CardProps) {
  return <div className={cn('px-6 py-4', className)}>{children}</div>;
}

export function CardTitle({ children, className }: CardProps) {
  return <h2 className={cn('text-lg font-semibold text-navy dark:text-oat', className)}>{children}</h2>;
}

export function CardDescription({ children, className }: CardProps) {
  return <p className={cn('text-sm text-gray-600 dark:text-gray-400', className)}>{children}</p>;
}
