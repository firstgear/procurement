import React from 'react';
import { cn } from '../../utils';

interface BadgeProps {
  children: React.ReactNode;
  variant?: 'default' | 'critical' | 'high' | 'medium' | 'low' | 'success' | 'strategic' | 'preferred' | 'approved' | 'supplier-dominant' | 'buyer-dominant' | 'balanced';
  className?: string;
}

const variantStyles = {
  default: 'bg-gray-100 dark:bg-gray-800 text-gray-800 dark:text-gray-100',
  critical: 'bg-red-100 dark:bg-red-900 text-red-800 dark:text-red-100',
  high: 'bg-orange-100 dark:bg-orange-900 text-orange-800 dark:text-orange-100',
  medium: 'bg-amber-100 dark:bg-amber-900 text-amber-800 dark:text-amber-100',
  low: 'bg-green-100 dark:bg-green-900 text-green-800 dark:text-green-100',
  success: 'bg-green-100 dark:bg-green-900 text-green-800 dark:text-green-100',
  strategic: 'bg-blue-100 dark:bg-blue-900 text-blue-800 dark:text-blue-100',
  preferred: 'bg-blue-100 dark:bg-blue-900 text-blue-800 dark:text-blue-100',
  approved: 'bg-green-100 dark:bg-green-900 text-green-800 dark:text-green-100',
  'supplier-dominant': 'bg-red-100 dark:bg-red-900 text-red-800 dark:text-red-100',
  'buyer-dominant': 'bg-blue-100 dark:bg-blue-900 text-blue-800 dark:text-blue-100',
  balanced: 'bg-green-100 dark:bg-green-900 text-green-800 dark:text-green-100',
};

export function Badge({ children, variant = 'default', className }: BadgeProps) {
  return (
    <span className={cn('inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium', variantStyles[variant], className)}>
      {children}
    </span>
  );
}
