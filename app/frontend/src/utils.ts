// Format EUR values compactly.
// Defensive: recharts can hand the formatter non-numbers (e.g. the [lower, upper]
// band array from the forecast confidence interval, or null gaps in a series).
// Coerce and guard so a tooltip render can never throw and blank the page.
export function formatEUR(value: number): string {
  const n = typeof value === 'number' ? value : Number(value);
  if (!Number.isFinite(n)) {
    return 'N/A';
  }
  if (n >= 1_000_000_000) {
    return `€${(n / 1_000_000_000).toFixed(2)}bn`;
  }
  if (n >= 1_000_000) {
    return `€${(n / 1_000_000).toFixed(0)}m`;
  }
  if (n >= 1_000) {
    return `€${(n / 1_000).toFixed(0)}k`;
  }
  return `€${n.toFixed(0)}`;
}

// Format compact EUR
export function formatEURCompact(value: number): string {
  const n = typeof value === 'number' ? value : Number(value);
  if (!Number.isFinite(n)) {
    return 'N/A';
  }
  if (n >= 1_000_000_000) {
    return `€${(n / 1_000_000_000).toFixed(1)}B`;
  }
  if (n >= 1_000_000) {
    return `€${(n / 1_000_000).toFixed(1)}M`;
  }
  return `€${(n / 1_000).toFixed(0)}K`;
}

// Format percentage
export function formatPercent(value: number): string {
  return `${value.toFixed(1)}%`;
}

// Format date
export function formatDate(dateStr: string): string {
  const date = new Date(dateStr);
  return date.toLocaleDateString('en-US', {
    year: 'numeric',
    month: 'short',
    day: 'numeric',
  });
}

// Calculate days ago/until
export function formatDaysToExpiry(days: number): string {
  if (days < 0) {
    return `${Math.abs(days)} days ago`;
  }
  if (days === 0) {
    return 'Today';
  }
  return `${days} days`;
}

// Fetch with error handling
export async function fetchAPI<T>(endpoint: string): Promise<T> {
  const response = await fetch(endpoint);
  if (!response.ok) {
    throw new Error(`API error: ${response.status}`);
  }
  return response.json();
}

// Fetch POST
export async function fetchAPIPost<T>(
  endpoint: string,
  body: Record<string, unknown>
): Promise<T> {
  const response = await fetch(endpoint, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  });
  if (!response.ok) {
    throw new Error(`API error: ${response.status}`);
  }
  return response.json();
}

// clsx alternative (inline simple version)
export function cn(...classes: (string | boolean | undefined)[]): string {
  return classes.filter(Boolean).join(' ');
}
