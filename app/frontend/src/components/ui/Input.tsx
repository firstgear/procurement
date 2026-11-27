import React from 'react';
import { cn } from '../../utils';

interface InputProps extends React.InputHTMLAttributes<HTMLInputElement> {}

export function Input({ className, ...props }: InputProps) {
  return (
    <input
      className={cn(
        'w-full px-4 py-2 rounded-lg border border-gray-200 dark:border-gray-800 bg-white dark:bg-slate-900 text-navy dark:text-oat placeholder:text-gray-400 focus:outline-none focus:ring-2 focus:ring-lava',
        className
      )}
      {...props}
    />
  );
}

interface SelectProps extends React.SelectHTMLAttributes<HTMLSelectElement> {}

export function Select({ className, ...props }: SelectProps) {
  return (
    <select
      className={cn(
        'px-4 py-2 rounded-lg border border-gray-200 dark:border-gray-800 bg-white dark:bg-slate-900 text-navy dark:text-oat focus:outline-none focus:ring-2 focus:ring-lava',
        className
      )}
      {...props}
    />
  );
}
