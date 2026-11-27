import React from 'react';
import { Card, CardContent } from './ui/Card';
import { cn } from '../utils';

interface KPICardProps {
  label: string;
  value: string | number;
  subtext?: string;
  icon?: React.ReactNode;
  className?: string;
}

export function KPICard({ label, value, subtext, icon, className }: KPICardProps) {
  return (
    <Card className={className}>
      <CardContent className="flex items-start justify-between pt-6 pb-6">
        <div className="flex-1">
          <p className="text-sm text-gray-600 dark:text-gray-400 mb-2">{label}</p>
          <p className="text-2xl font-bold text-navy dark:text-oat">{value}</p>
          {subtext && <p className="text-xs text-gray-500 dark:text-gray-500 mt-1">{subtext}</p>}
        </div>
        {icon && <div className="text-lava ml-4">{icon}</div>}
      </CardContent>
    </Card>
  );
}
