import React from 'react';
import { cn } from '../../utils';

interface SkeletonProps {
  className?: string;
}

export function Skeleton({ className }: SkeletonProps) {
  return (
    <div className={cn('bg-gray-200 dark:bg-gray-800 animate-pulse rounded-lg', className)} />
  );
}
