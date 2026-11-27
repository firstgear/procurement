import { useState, useEffect, Component, type ReactNode } from 'react';
import { Sun, Moon, Menu } from 'lucide-react';
import { KPICard } from './components/KPICard';
import { Card, CardContent, CardHeader, CardTitle } from './components/ui/Card';
import { Badge } from './components/ui/Badge';
import { Button } from './components/ui/Button';
import { Table, TableBody, TableCell, TableHeader, TableRow } from './components/ui/Table';
import { Input, Select } from './components/ui/Input';
import { Skeleton } from './components/ui/Skeleton';
import {
  BarChart, Bar, LineChart, Line, AreaChart, Area, PieChart, Pie, Cell, ScatterChart, Scatter,
  XAxis, YAxis, ZAxis, CartesianGrid, Tooltip, Legend, ResponsiveContainer, ComposedChart,
} from 'recharts';
import {
  formatEUR, formatEURCompact, formatPercent, formatDate, formatDaysToExpiry,
  fetchAPI, fetchAPIPost, cn,
} from './utils';
import type {
  KPIs, ApiMeta, SpendByCategory, SpendBySupplier, Supplier, ContractExpiry,
  RiskSummary, AIValue, Forecast, SpendByApplication, SpendByBusinessUnit,
  SpendMonthly, GenieResponse,
} from './types';
import './App.css';

// ===== Persona / branding (served by the backend from COMPANY_NAME) =====
type AppConfig = { title: string; company_name: string; total_label: string; backend: string };
const DEFAULT_CONFIG: AppConfig = {
  title: 'Next-Gen IT Procurement', company_name: 'Scaldis Bank Group',
  total_label: 'Scaldis Bank Group (total)', backend: 'local',
};
let configPromise: Promise<AppConfig> | null = null;
function useAppConfig(): AppConfig {
  const [cfg, setCfg] = useState<AppConfig>(DEFAULT_CONFIG);
  useEffect(() => {
    configPromise ??= fetch('/api/config').then((r) => r.json()).catch(() => DEFAULT_CONFIG);
    configPromise.then(setCfg);
  }, []);
  return cfg;
}

type ViewType = 'overview' | 'spend' | 'suppliers' | 'contracts' | 'forecast' | 'genie';

// Tooltip formatter for the forecast charts. The confidence-interval Area uses a
// `band` value of [lower, upper] (an array); recharts calls the formatter for it too,
// so render it as a range instead of pushing an array into formatEUR.
function formatForecastTooltip(value: unknown, name: unknown): [string, string] | string {
  if (Array.isArray(value)) {
    return [`${formatEUR(value[0] as number)} – ${formatEUR(value[1] as number)}`, String(name)];
  }
  return formatEUR(value as number);
}

// Catches render errors from a view (e.g. a chart) and shows a fallback instead of
// letting React 19 unmount the whole app and leave a blank page. Keyed by view so
// switching tabs clears a prior error.
class ViewErrorBoundary extends Component<{ children: ReactNode }, { error: Error | null }> {
  state: { error: Error | null } = { error: null };

  static getDerivedStateFromError(error: Error) {
    return { error };
  }

  render() {
    if (this.state.error) {
      return (
        <div className="p-6 text-sm text-gray-600 dark:text-gray-400">
          <p className="font-medium text-lava">Something went wrong rendering this view.</p>
          <button className="mt-2 underline" onClick={() => this.setState({ error: null })}>
            Try again
          </button>
        </div>
      );
    }
    return this.props.children;
  }
}

// ===== View Components =====

function OverviewView() {
  const cfg = useAppConfig();
  const [kpis, setKPIs] = useState<KPIs | null>(null);
  const [spend, setSpend] = useState<SpendByCategory[]>([]);
  const [suppliers, setSuppliers] = useState<Supplier[]>([]);
  const [forecast, setForecast] = useState<Forecast[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const load = async () => {
      try {
        const [kpisData, spendData, suppliersData, forecastData] = await Promise.all([
          fetchAPI<KPIs>('/api/kpis'),
          fetchAPI<SpendByCategory[]>('/api/spend/by-category'),
          fetchAPI<Supplier[]>('/api/suppliers'),
          fetchAPI<Forecast[]>('/api/forecast?group_type=total'),
        ]);
        setKPIs(kpisData);
        setSpend(spendData);
        setSuppliers(suppliersData);
        setForecast(forecastData);
      } finally {
        setLoading(false);
      }
    };
    load();
  }, []);

  if (loading) return <div className="space-y-6"><Skeleton className="h-24" /></div>;

  if (!kpis) return <div>Error loading KPIs</div>;

  const categoryData = spend.reduce((acc, d) => {
    const existing = acc.find((x) => x.category === d.category);
    if (existing) {
      existing.spend_eur += d.spend_eur;
    } else {
      acc.push({ ...d });
    }
    return acc;
  }, [] as typeof spend);

  const latestYearSpend = spend.filter((d) => d.year === kpis.latest_year);
  const categoryShare = latestYearSpend.sort((a, b) => b.spend_eur - a.spend_eur);

  const top10 = suppliers
    .sort((a, b) => b.total_spend_eur - a.total_spend_eur)
    .slice(0, 10);

  const colors = ['#FF3621', '#00A972', '#FFAB00', '#8BCAE7', '#AB4057', '#919191'];

  return (
    <div className="space-y-6">
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
        <KPICard label="Total IT Spend" value={formatEUR(kpis.total_spend_eur)} subtext="All years" />
        <KPICard label={`${kpis.latest_year} Spend`} value={formatEUR(kpis.spend_latest_year_eur)} />
        <KPICard label="Active Suppliers" value={kpis.supplier_count} />
        <KPICard label="Expiring <180d" value={kpis.contracts_expiring_180d} />
        <KPICard label="Avg AI ROI" value={`${kpis.avg_ai_roi_multiple.toFixed(1)}×`} />
        <KPICard label="Sole-Source" value={kpis.sole_source_count} />
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <Card>
          <CardHeader>
            <CardTitle>Spend by Category (2022-2026)</CardTitle>
          </CardHeader>
          <CardContent>
            <ResponsiveContainer width="100%" height={300}>
              <BarChart data={categoryData}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e5e3de" />
                <XAxis dataKey="category" />
                <YAxis tickFormatter={(v) => formatEUR(v as number)} width={72} />
                <Tooltip formatter={(v) => formatEUR(v as number)} />
                <Bar dataKey="spend_eur" fill="#FF3621" />
              </BarChart>
            </ResponsiveContainer>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>Category Share ({kpis.latest_year})</CardTitle>
          </CardHeader>
          <CardContent>
            <ResponsiveContainer width="100%" height={300}>
              <PieChart>
                <Pie
                  data={categoryShare}
                  dataKey="spend_eur"
                  nameKey="category"
                  cx="50%"
                  cy="50%"
                  outerRadius={80}
                  label={(e) => e.category.slice(0, 10)}
                >
                  {categoryShare.map((_, idx) => (
                    <Cell key={`cell-${idx}`} fill={colors[idx % colors.length]} />
                  ))}
                </Pie>
                <Tooltip formatter={(v) => formatEUR(v as number)} />
              </PieChart>
            </ResponsiveContainer>
          </CardContent>
        </Card>
      </div>

      <Card>
        <CardHeader>
          <CardTitle>Top 10 Suppliers</CardTitle>
        </CardHeader>
        <CardContent>
          <ResponsiveContainer width="100%" height={300}>
            <BarChart
              data={top10}
              layout="vertical"
              margin={{ left: 150, right: 30 }}
            >
              <CartesianGrid strokeDasharray="3 3" stroke="#e5e3de" />
              <XAxis type="number" tickFormatter={(v) => formatEUR(v as number)} />
              <YAxis dataKey="supplier_name" type="category" width={140} fontSize={12} />
              <Tooltip formatter={(v) => formatEUR(v as number)} />
              <Bar dataKey="total_spend_eur" fill="#FF3621" />
            </BarChart>
          </ResponsiveContainer>
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle>Forecast: {cfg.total_label}</CardTitle>
        </CardHeader>
        <CardContent>
          <ResponsiveContainer width="100%" height={300}>
            <ComposedChart data={forecast.map((f) => ({ ...f, band: [f.yhat_lower, f.yhat_upper] }))}>
              <CartesianGrid strokeDasharray="3 3" stroke="#e5e3de" />
              <XAxis dataKey="ds" tickFormatter={(d) => String(d).slice(0, 7)} minTickGap={24} fontSize={12} />
              <YAxis tickFormatter={(v) => formatEUR(v as number)} width={72} />
              <Tooltip formatter={formatForecastTooltip} />
              <Legend />
              <Area
                type="monotone"
                dataKey="band"
                fill="#FF3621"
                stroke="none"
                fillOpacity={0.12}
                legendType="none"
                name="80% interval"
              />
              <Line
                type="monotone"
                dataKey="y"
                stroke="#FF3621"
                strokeWidth={2}
                name="Actual"
                dot={false}
              />
              <Line
                type="monotone"
                dataKey="yhat"
                stroke="#FF3621"
                strokeWidth={2}
                strokeDasharray="5 5"
                name="Forecast"
                dot={false}
              />
            </ComposedChart>
          </ResponsiveContainer>
        </CardContent>
      </Card>
    </div>
  );
}

function SpendAnalyticsView() {
  const [meta, setMeta] = useState<ApiMeta | null>(null);
  const [spend, setSpend] = useState<SpendByCategory[]>([]);
  const [bu, setBU] = useState<SpendByBusinessUnit[]>([]);
  const [suppliers, setSuppliers] = useState<SpendBySupplier[]>([]);
  const [apps, setApps] = useState<SpendByApplication[]>([]);
  const [category, setCategory] = useState('');
  const [businessUnit, setBusinessUnit] = useState('');
  const [year, setYear] = useState(2025);
  const [loading, setLoading] = useState(true);
  const [searchApp, setSearchApp] = useState('');
  const [sortAppBy, setSortAppBy] = useState<'name' | 'spend'>('spend');

  useEffect(() => {
    const load = async () => {
      try {
        const [metaData, spendData, buData, suppliersData, appsData] = await Promise.all([
          fetchAPI<ApiMeta>('/api/meta'),
          fetchAPI<SpendByCategory[]>('/api/spend/by-category'),
          fetchAPI<SpendByBusinessUnit[]>('/api/spend/by-business-unit'),
          fetchAPI<SpendBySupplier[]>('/api/spend/by-supplier'),
          fetchAPI<SpendByApplication[]>('/api/spend/by-application'),
        ]);
        setMeta(metaData);
        setSpend(spendData);
        setBU(buData);
        setSuppliers(suppliersData);
        setApps(appsData);
        setCategory(metaData.categories[0] || '');
        setBusinessUnit(metaData.business_units[0] || '');
      } finally {
        setLoading(false);
      }
    };
    load();
  }, []);

  if (loading || !meta) return <div>Loading...</div>;

  const spendByYear = spend.filter((d) => !category || d.category === category);
  const top15Suppliers = suppliers
    .reduce((acc, d) => {
      const existing = acc.find((x) => x.supplier_name === d.supplier_name);
      if (existing) {
        existing.spend_eur += d.spend_eur;
      } else {
        acc.push({ ...d });
      }
      return acc;
    }, [] as typeof suppliers)
    .sort((a, b) => b.spend_eur - a.spend_eur)
    .slice(0, 15);

  const buData = bu.filter((d) => !businessUnit || d.business_unit_name === businessUnit);
  const buByYear = buData.reduce((acc, d) => {
    const existing = acc.find((x) => x.business_unit_name === d.business_unit_name);
    if (existing) {
      existing.spend_eur += d.spend_eur;
    } else {
      acc.push({ ...d });
    }
    return acc;
  }, [] as typeof bu);

  const filteredApps = apps
    .filter((a) => !searchApp || a.application_name.toLowerCase().includes(searchApp.toLowerCase()))
    .sort((a, b) => (sortAppBy === 'spend' ? b.spend_eur - a.spend_eur : a.application_name.localeCompare(b.application_name)));

  return (
    <div className="space-y-6">
      <div className="flex gap-4 flex-wrap">
        <div className="flex-1 min-w-48">
          <label className="block text-sm font-medium mb-2">Category</label>
          <Select value={category} onChange={(e) => setCategory(e.target.value)}>
            {meta.categories.map((c) => (
              <option key={c} value={c}>
                {c}
              </option>
            ))}
          </Select>
        </div>
        <div className="flex-1 min-w-48">
          <label className="block text-sm font-medium mb-2">Business Unit</label>
          <Select value={businessUnit} onChange={(e) => setBusinessUnit(e.target.value)}>
            {meta.business_units.map((bu) => (
              <option key={bu} value={bu}>
                {bu}
              </option>
            ))}
          </Select>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <Card>
          <CardHeader>
            <CardTitle>Spend by Category Over Time</CardTitle>
          </CardHeader>
          <CardContent>
            <ResponsiveContainer width="100%" height={300}>
              <AreaChart data={spendByYear}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e5e3de" />
                <XAxis dataKey="year" />
                <YAxis tickFormatter={(v) => formatEUR(v as number)} width={72} />
                <Tooltip formatter={(v) => formatEUR(v as number)} />
                <Area type="monotone" dataKey="spend_eur" fill="#FF3621" stroke="#FF3621" />
              </AreaChart>
            </ResponsiveContainer>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>Spend by Business Unit</CardTitle>
          </CardHeader>
          <CardContent>
            <ResponsiveContainer width="100%" height={300}>
              <BarChart data={buByYear}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e5e3de" />
                <XAxis dataKey="business_unit_name" angle={-45} textAnchor="end" height={80} />
                <YAxis tickFormatter={(v) => formatEUR(v as number)} width={72} />
                <Tooltip formatter={(v) => formatEUR(v as number)} />
                <Bar dataKey="spend_eur" fill="#00A972" />
              </BarChart>
            </ResponsiveContainer>
          </CardContent>
        </Card>
      </div>

      <Card>
        <CardHeader>
          <CardTitle>Top 15 Suppliers</CardTitle>
        </CardHeader>
        <CardContent>
          <ResponsiveContainer width="100%" height={300}>
            <BarChart
              data={top15Suppliers}
              layout="vertical"
              margin={{ left: 120, right: 30 }}
            >
              <CartesianGrid strokeDasharray="3 3" stroke="#e5e3de" />
              <XAxis type="number" tickFormatter={(v) => formatEUR(v as number)} />
              <YAxis dataKey="supplier_name" type="category" width={110} fontSize={11} />
              <Tooltip formatter={(v) => formatEUR(v as number)} />
              <Bar dataKey="spend_eur" fill="#FFAB00" />
            </BarChart>
          </ResponsiveContainer>
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle>Spend per Application</CardTitle>
          <p className="text-sm text-gray-600 dark:text-gray-400 mt-2">
            Application-level spend breakdown (not per supplier)
          </p>
        </CardHeader>
        <CardContent>
          <div className="mb-4 flex gap-4">
            <Input
              placeholder="Search applications..."
              value={searchApp}
              onChange={(e) => setSearchApp(e.target.value)}
              className="flex-1"
            />
            <Select value={sortAppBy} onChange={(e) => setSortAppBy(e.target.value as 'name' | 'spend')}>
              <option value="spend">Sort by Spend</option>
              <option value="name">Sort by Name</option>
            </Select>
          </div>
          <Table>
            <TableHeader>
              <TableRow>
                <TableCell header>Application</TableCell>
                <TableCell header>Business Unit</TableCell>
                <TableCell header>Category</TableCell>
                <TableCell header>Criticality</TableCell>
                <TableCell header>Spend</TableCell>
              </TableRow>
            </TableHeader>
            <TableBody>
              {filteredApps.slice(0, 20).map((app) => (
                <TableRow key={app.application_id}>
                  <TableCell>{app.application_name}</TableCell>
                  <TableCell>{app.business_unit_name}</TableCell>
                  <TableCell>{app.category}</TableCell>
                  <TableCell>
                    <Badge
                      variant={
                        app.criticality === 'Critical'
                          ? 'critical'
                          : app.criticality === 'High'
                            ? 'high'
                            : 'medium'
                      }
                    >
                      {app.criticality}
                    </Badge>
                  </TableCell>
                  <TableCell className="font-mono">{formatEUR(app.spend_eur)}</TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
        </CardContent>
      </Card>
    </div>
  );
}

function SuppliersView() {
  const [suppliers, setSuppliers] = useState<Supplier[]>([]);
  const [loading, setLoading] = useState(true);
  const [searchSupplier, setSearchSupplier] = useState('');
  const [sortBy, setSortBy] = useState<'spend' | 'risk'>('spend');

  useEffect(() => {
    const load = async () => {
      try {
        const data = await fetchAPI<Supplier[]>('/api/suppliers');
        setSuppliers(data);
      } finally {
        setLoading(false);
      }
    };
    load();
  }, []);

  if (loading) return <div>Loading...</div>;

  const filtered = suppliers
    .filter((s) => !searchSupplier || s.supplier_name.toLowerCase().includes(searchSupplier.toLowerCase()))
    .sort((a, b) => (sortBy === 'spend' ? b.total_spend_eur - a.total_spend_eur : b.open_risks - a.open_risks));

  const scatterData = suppliers.map((s) => ({
    x: s.spend_share_pct,
    y: s.customer_of_choice_score,
    name: s.supplier_name,
    size: Math.max(5, s.total_spend_eur / 5_000_000),
    asymmetry: s.asymmetry_flag,
  }));

  const asymmetryColor = (flag: string) => {
    switch (flag) {
      case 'Supplier-dominant':
        return '#FF3621';
      case 'Buyer-dominant':
        return '#8BCAE7';
      default:
        return '#00A972';
    }
  };

  return (
    <div className="space-y-6">
      <Card>
        <CardHeader>
          <CardTitle>Supplier Asymmetry Analysis</CardTitle>
          <p className="text-sm text-gray-600 dark:text-gray-400 mt-2">
            Spend share vs. customer-of-choice score. Size = total spend.
          </p>
        </CardHeader>
        <CardContent>
          <ResponsiveContainer width="100%" height={400}>
            <ScatterChart margin={{ top: 10, right: 30, bottom: 40, left: 10 }}>
              <CartesianGrid strokeDasharray="3 3" stroke="#e5e3de" />
              <XAxis
                dataKey="x"
                name="Spend share"
                type="number"
                tickFormatter={(v) => `${v}%`}
                label={{ value: 'Spend share %', position: 'insideBottom', offset: -15 }}
              />
              <YAxis
                dataKey="y"
                name="Customer-of-Choice"
                type="number"
                domain={[0, 100]}
                label={{ value: 'Customer-of-choice', angle: -90, position: 'insideLeft' }}
              />
              <ZAxis dataKey="size" range={[60, 500]} />
              <Tooltip
                cursor={{ strokeDasharray: '3 3' }}
                content={({ active, payload }) => {
                  if (active && payload?.[0]) {
                    const data = payload[0].payload as typeof scatterData[0];
                    return (
                      <div className="bg-white dark:bg-slate-900 p-2 rounded border border-gray-200 dark:border-gray-800 text-xs">
                        <p className="font-bold">{data.name}</p>
                        <p>Spend: {formatEUR(data.size * 5_000_000)}</p>
                        <p>Share: {data.x.toFixed(1)}%</p>
                        <p>Score: {data.y.toFixed(0)}</p>
                        <p>{data.asymmetry}</p>
                      </div>
                    );
                  }
                  return null;
                }}
              />
              <Legend verticalAlign="top" align="center" height={32} iconType="circle"
                      wrapperStyle={{ paddingBottom: 8, fontSize: 13 }} />
              {['Supplier-dominant', 'Buyer-dominant', 'Balanced'].map((flag) => (
                <Scatter
                  key={flag}
                  name={flag}
                  data={scatterData.filter((d) => d.asymmetry === flag)}
                  fill={asymmetryColor(flag)}
                />
              ))}
            </ScatterChart>
          </ResponsiveContainer>
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle>Understanding Asymmetry</CardTitle>
        </CardHeader>
        <CardContent className="space-y-3">
          <div className="flex gap-3">
            <div className="w-3 h-3 rounded-full bg-red-500 flex-shrink-0 mt-1" />
            <div>
              <p className="font-medium text-sm">Supplier-Dominant</p>
              <p className="text-xs text-gray-600 dark:text-gray-400">
                High spend share + low customer-of-choice score = supplier power risk
              </p>
            </div>
          </div>
          <div className="flex gap-3">
            <div className="w-3 h-3 rounded-full bg-blue-400 flex-shrink-0 mt-1" />
            <div>
              <p className="font-medium text-sm">Buyer-Dominant</p>
              <p className="text-xs text-gray-600 dark:text-gray-400">
                Lower spend share, customer prefers us = strategic advantage
              </p>
            </div>
          </div>
          <div className="flex gap-3">
            <div className="w-3 h-3 rounded-full bg-green-500 flex-shrink-0 mt-1" />
            <div>
              <p className="font-medium text-sm">Balanced</p>
              <p className="text-xs text-gray-600 dark:text-gray-400">
                Healthy mutual value. Sole-source suppliers may fall here.
              </p>
            </div>
          </div>
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle>Supplier Details</CardTitle>
        </CardHeader>
        <CardContent>
          <div className="mb-4 flex gap-4">
            <Input
              placeholder="Search suppliers..."
              value={searchSupplier}
              onChange={(e) => setSearchSupplier(e.target.value)}
              className="flex-1"
            />
            <Select value={sortBy} onChange={(e) => setSortBy(e.target.value as 'spend' | 'risk')}>
              <option value="spend">Sort by Spend</option>
              <option value="risk">Sort by Risk</option>
            </Select>
          </div>
          <Table>
            <TableHeader>
              <TableRow>
                <TableCell header>Supplier</TableCell>
                <TableCell header>Tier</TableCell>
                <TableCell header>Category</TableCell>
                <TableCell header>Spend</TableCell>
                <TableCell header>Share</TableCell>
                <TableCell header>Asymmetry</TableCell>
                <TableCell header>Risks</TableCell>
                <TableCell header>CoC Score</TableCell>
                <TableCell header>ESG</TableCell>
              </TableRow>
            </TableHeader>
            <TableBody>
              {filtered.slice(0, 20).map((s) => (
                <TableRow key={s.supplier_id}>
                  <TableCell>{s.supplier_name}</TableCell>
                  <TableCell>
                    <Badge variant={s.tier === 'Strategic' ? 'strategic' : 'approved'}>
                      {s.tier}
                    </Badge>
                  </TableCell>
                  <TableCell>{s.primary_category}</TableCell>
                  <TableCell className="font-mono">{formatEUR(s.total_spend_eur)}</TableCell>
                  <TableCell>{formatPercent(s.spend_share_pct)}</TableCell>
                  <TableCell>
                    <Badge variant={s.asymmetry_flag.toLowerCase().replace('-', '-') as any}>
                      {s.asymmetry_flag}
                    </Badge>
                  </TableCell>
                  <TableCell>{s.open_risks}</TableCell>
                  <TableCell>{s.customer_of_choice_score.toFixed(0)}</TableCell>
                  <TableCell>{s.esg_rating}</TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
        </CardContent>
      </Card>
    </div>
  );
}

function ContractsView() {
  const [contracts, setContracts] = useState<ContractExpiry[]>([]);
  const [risks, setRisks] = useState<RiskSummary[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const load = async () => {
      try {
        const [contractData, riskData] = await Promise.all([
          fetchAPI<ContractExpiry[]>('/api/contracts/expiry'),
          fetchAPI<RiskSummary[]>('/api/risk/summary'),
        ]);
        setContracts(contractData);
        setRisks(riskData);
      } finally {
        setLoading(false);
      }
    };
    load();
  }, []);

  if (loading) return <div>Loading...</div>;

  const expiring = contracts.filter((c) => c.expiring_within_180d).sort((a, b) => a.days_to_expiry - b.days_to_expiry);
  const active = contracts.filter((c) => c.status === 'Active').length;
  const renewal = contracts.filter((c) => c.status === 'In renewal').length;
  const expired = contracts.filter((c) => c.status === 'Expired').length;

  const riskMatrix = ['Low', 'Medium', 'High', 'Critical'].map((rating) => ({
    rating,
    count: risks.filter((r) => r.risk_rating === rating).reduce((s, r) => s + r.assessments, 0),
  }));

  return (
    <div className="space-y-6">
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        <KPICard label="Active" value={active} />
        <KPICard label="In Renewal" value={renewal} />
        <KPICard label="Expired" value={expired} />
      </div>

      <Card>
        <CardHeader>
          <CardTitle>Expiring Within 180 Days</CardTitle>
        </CardHeader>
        <CardContent>
          <Table>
            <TableHeader>
              <TableRow>
                <TableCell header>Contract</TableCell>
                <TableCell header>Supplier</TableCell>
                <TableCell header>Business Unit</TableCell>
                <TableCell header>Category</TableCell>
                <TableCell header>End Date</TableCell>
                <TableCell header>Days to Expiry</TableCell>
                <TableCell header>ACV</TableCell>
                <TableCell header>Owner</TableCell>
                <TableCell header>Sole Source</TableCell>
              </TableRow>
            </TableHeader>
            <TableBody>
              {expiring.slice(0, 25).map((c) => (
                <TableRow key={c.contract_id}>
                  <TableCell className="font-medium">{c.contract_name}</TableCell>
                  <TableCell>{c.supplier_name}</TableCell>
                  <TableCell>{c.business_unit_name}</TableCell>
                  <TableCell>{c.category}</TableCell>
                  <TableCell>{formatDate(c.end_date)}</TableCell>
                  <TableCell className="font-mono">{formatDaysToExpiry(c.days_to_expiry)}</TableCell>
                  <TableCell className="font-mono">{formatEUR(c.acv_eur)}</TableCell>
                  <TableCell>{c.procurement_owner}</TableCell>
                  <TableCell>
                    {c.sole_source && <Badge variant="critical">Sole-source</Badge>}
                  </TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle>Risk Summary by Domain</CardTitle>
        </CardHeader>
        <CardContent>
          <Table>
            <TableHeader>
              <TableRow>
                <TableCell header>Domain</TableCell>
                <TableCell header>Critical</TableCell>
                <TableCell header>High</TableCell>
                <TableCell header>Medium</TableCell>
                <TableCell header>Low</TableCell>
                <TableCell header>Open Items</TableCell>
              </TableRow>
            </TableHeader>
            <TableBody>
              {risks.map((r) => (
                <TableRow key={r.risk_domain}>
                  <TableCell className="font-medium">{r.risk_domain}</TableCell>
                  <TableCell>
                    {r.risk_rating === 'Critical' ? r.assessments : 0}
                  </TableCell>
                  <TableCell>
                    {r.risk_rating === 'High' ? r.assessments : 0}
                  </TableCell>
                  <TableCell>
                    {r.risk_rating === 'Medium' ? r.assessments : 0}
                  </TableCell>
                  <TableCell>
                    {r.risk_rating === 'Low' ? r.assessments : 0}
                  </TableCell>
                  <TableCell className="font-mono text-lava font-bold">{r.open_items}</TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
        </CardContent>
      </Card>
    </div>
  );
}

function ForecastView() {
  const [meta, setMeta] = useState<ApiMeta | null>(null);
  const [forecast, setForecast] = useState<Forecast[]>([]);
  const [aiValue, setAIValue] = useState<AIValue[]>([]);
  const [series, setSeries] = useState('');
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const load = async () => {
      try {
        const metaData = await fetchAPI<ApiMeta>('/api/meta');
        setMeta(metaData);
        setSeries(metaData.total_label ?? (metaData.forecast_series.find((x) => x.group_type === 'total')?.group_value || ''));
      } finally {
      }
    };
    load();
  }, []);

  useEffect(() => {
    if (!series) return;
    const load = async () => {
      try {
        const [forecastData, aiData] = await Promise.all([
          fetchAPI<Forecast[]>(
            `/api/forecast?group_value=${encodeURIComponent(series)}`
          ),
          fetchAPI<AIValue[]>('/api/ai/value'),
        ]);
        setForecast(forecastData);
        setAIValue(aiData);
      } finally {
        setLoading(false);
      }
    };
    load();
  }, [series]);

  if (loading || !meta) return <div>Loading...</div>;

  const aiChartData = aiValue.map((v) => ({
    use_case: v.use_case.slice(0, 15),
    token_cost_eur: v.token_cost_eur,
    estimated_value_eur: v.estimated_value_eur,
  }));

  return (
    <div className="space-y-6">
      <div>
        <label className="block text-sm font-medium mb-2">Forecast Series</label>
        <Select value={series} onChange={(e) => setSeries(e.target.value)}>
          {meta.forecast_series.map((s) => (
            <option key={`${s.group_type}-${s.group_value}`} value={s.group_value}>
              {s.group_value}
            </option>
          ))}
        </Select>
      </div>

      <Card>
        <CardHeader>
          <CardTitle>Spend Forecast with Confidence Interval</CardTitle>
        </CardHeader>
        <CardContent>
          <ResponsiveContainer width="100%" height={400}>
            <ComposedChart data={forecast.map((f) => ({ ...f, band: [f.yhat_lower, f.yhat_upper] }))}>
              <CartesianGrid strokeDasharray="3 3" stroke="#e5e3de" />
              <XAxis dataKey="ds" tickFormatter={(d) => String(d).slice(0, 7)} minTickGap={24} fontSize={12} />
              <YAxis tickFormatter={(v) => formatEUR(v as number)} width={72} />
              <Tooltip formatter={formatForecastTooltip} />
              <Legend />
              <Area
                type="monotone"
                dataKey="band"
                fill="#FF3621"
                stroke="none"
                fillOpacity={0.15}
                name="80% interval"
              />
              <Line
                type="monotone"
                dataKey="y"
                stroke="#FF3621"
                strokeWidth={2.5}
                name="Actual"
                dot={false}
              />
              <Line
                type="monotone"
                dataKey="yhat"
                stroke="#FF3621"
                strokeWidth={2}
                strokeDasharray="5 5"
                name="Forecast"
                dot={false}
              />
            </ComposedChart>
          </ResponsiveContainer>
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle>AI Value by Use Case</CardTitle>
        </CardHeader>
        <CardContent>
          <ResponsiveContainer width="100%" height={300}>
            <BarChart data={aiChartData}>
              <CartesianGrid strokeDasharray="3 3" stroke="#e5e3de" />
              <XAxis dataKey="use_case" angle={-45} textAnchor="end" height={80} />
              <YAxis tickFormatter={(v) => formatEUR(v as number)} width={72} />
              <Tooltip formatter={(v) => formatEUR(v as number)} />
              <Legend />
              <Bar dataKey="token_cost_eur" fill="#FFAB00" name="Token Cost" />
              <Bar dataKey="estimated_value_eur" fill="#00A972" name="Estimated Value" />
            </BarChart>
          </ResponsiveContainer>
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle>AI Tokenomics & ROI</CardTitle>
        </CardHeader>
        <CardContent>
          <Table>
            <TableHeader>
              <TableRow>
                <TableCell header>Use Case</TableCell>
                <TableCell header>Stage</TableCell>
                <TableCell header>Tokens</TableCell>
                <TableCell header>Token Cost</TableCell>
                <TableCell header>Value</TableCell>
                <TableCell header>ROI Multiple</TableCell>
              </TableRow>
            </TableHeader>
            <TableBody>
              {aiValue.map((v) => (
                <TableRow key={v.use_case}>
                  <TableCell>{v.use_case}</TableCell>
                  <TableCell>
                    <Badge
                      variant={
                        v.adoption_stage === 'Production'
                          ? 'success'
                          : v.adoption_stage === 'Scaling'
                            ? 'medium'
                            : 'low'
                      }
                    >
                      {v.adoption_stage}
                    </Badge>
                  </TableCell>
                  <TableCell className="font-mono">{(v.tokens / 1_000_000).toFixed(1)}M</TableCell>
                  <TableCell className="font-mono">{formatEUR(v.token_cost_eur)}</TableCell>
                  <TableCell className="font-mono">{formatEUR(v.estimated_value_eur)}</TableCell>
                  <TableCell className="font-mono font-bold text-green-600">
                    {v.roi_multiple.toFixed(2)}×
                  </TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
        </CardContent>
      </Card>
    </div>
  );
}

function GenieView() {
  const [question, setQuestion] = useState('');
  const [result, setResult] = useState<GenieResponse | null>(null);
  const [loading, setLoading] = useState(false);

  const sampleQuestions = [
    'What is our total IT spend by category?',
    'Which applications cost us the most?',
    'Which contracts expire within the next 180 days?',
    'Which suppliers are sole-source or supplier-dominant?',
    'How much of our IT spend goes to vendors headquartered outside EMEA?',
    'What is the forecast total IT spend for the next 12 months?',
    'Which risk domains have the most open assessments?',
  ];

  const handleAsk = async (q: string) => {
    setQuestion(q);
    setLoading(true);
    try {
      const response = await fetchAPIPost<GenieResponse>('/api/genie/ask', { question: q });
      setResult(response);
    } catch (e) {
      console.error('Genie error:', e);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="space-y-6">
      <Card>
        <CardHeader>
          <CardTitle>Ask Your Data with Databricks Genie</CardTitle>
        </CardHeader>
        <CardContent className="space-y-4">
          <div className="flex gap-2">
            <Input
              placeholder="Ask a question about your procurement data..."
              value={question}
              onChange={(e) => setQuestion(e.target.value)}
              onKeyDown={(e) => e.key === 'Enter' && handleAsk(question)}
            />
            <Button onClick={() => handleAsk(question)} disabled={!question || loading}>
              {loading ? 'Asking...' : 'Ask'}
            </Button>
          </div>

          <div>
            <p className="text-sm text-gray-600 dark:text-gray-400 mb-3">Try a sample question:</p>
            <div className="flex flex-wrap gap-2">
              {sampleQuestions.map((q) => (
                <Button
                  key={q}
                  variant="secondary"
                  size="sm"
                  onClick={() => handleAsk(q)}
                  disabled={loading}
                >
                  {q.slice(0, 40)}...
                </Button>
              ))}
            </div>
          </div>
        </CardContent>
      </Card>

      {result && (
        <Card>
          <CardHeader>
            <CardTitle>{result.title}</CardTitle>
            <Badge variant="default" className="mt-2">
              {result.source}
            </Badge>
          </CardHeader>
          <CardContent>
            <Table>
              <TableHeader>
                <TableRow>
                  {result.columns.map((col) => (
                    <TableCell key={col} header>
                      {col}
                    </TableCell>
                  ))}
                </TableRow>
              </TableHeader>
              <TableBody>
                {result.rows.map((row, idx) => (
                  <TableRow key={idx}>
                    {result.columns.map((col) => (
                      <TableCell key={`${idx}-${col}`}>
                        {typeof row[col] === 'number' && col.includes('eur')
                          ? formatEUR(row[col] as number)
                          : String(row[col])}
                      </TableCell>
                    ))}
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          </CardContent>
        </Card>
      )}
    </div>
  );
}

// ===== Main App =====

function App() {
  const cfg = useAppConfig();
  const [currentView, setCurrentView] = useState<ViewType>('overview');
  const [darkMode, setDarkMode] = useState(false);
  const [sidebarOpen, setSidebarOpen] = useState(false);

  const navItems: { id: ViewType; label: string }[] = [
    { id: 'overview', label: 'Overview' },
    { id: 'spend', label: 'Spend Analytics' },
    { id: 'suppliers', label: 'Supplier 360' },
    { id: 'contracts', label: 'Contracts & Risk' },
    { id: 'forecast', label: 'Forecast & AI' },
    { id: 'genie', label: 'Ask Your Data' },
  ];

  useEffect(() => {
    if (darkMode) {
      document.documentElement.classList.add('dark');
    } else {
      document.documentElement.classList.remove('dark');
    }
  }, [darkMode]);

  const renderView = () => {
    switch (currentView) {
      case 'overview':
        return <OverviewView />;
      case 'spend':
        return <SpendAnalyticsView />;
      case 'suppliers':
        return <SuppliersView />;
      case 'contracts':
        return <ContractsView />;
      case 'forecast':
        return <ForecastView />;
      case 'genie':
        return <GenieView />;
      default:
        return <OverviewView />;
    }
  };

  return (
    <div className={`flex h-screen bg-oat dark:bg-navy ${darkMode ? 'dark' : ''}`}>
      {/* Sidebar */}
      <aside
        className={cn(
          'fixed md:static w-64 h-screen bg-white dark:bg-slate-900 border-r border-gray-200 dark:border-gray-800 transition-all z-40',
          sidebarOpen ? 'translate-x-0' : '-translate-x-full md:translate-x-0'
        )}
      >
        <div className="p-6 border-b border-gray-200 dark:border-gray-800">
          <h1 className="text-xl font-bold text-navy dark:text-oat">
            {cfg.company_name}
            <br />
            <span className="text-sm font-normal text-gray-600 dark:text-gray-400">
              IT Procurement
            </span>
          </h1>
        </div>
        <nav className="p-4 space-y-2">
          {navItems.map((item) => (
            <button
              key={item.id}
              onClick={() => {
                setCurrentView(item.id);
                setSidebarOpen(false);
              }}
              className={cn(
                'w-full text-left px-4 py-2 rounded-lg transition-colors',
                currentView === item.id
                  ? 'bg-lava text-white'
                  : 'text-navy dark:text-oat hover:bg-gray-100 dark:hover:bg-gray-800'
              )}
            >
              {item.label}
            </button>
          ))}
        </nav>
        <div className="absolute bottom-6 left-6 right-6 space-y-3 text-xs text-gray-600 dark:text-gray-400">
          <p>
            <span className="text-lava font-bold">Powered by</span> Databricks
          </p>
          <p>Synthetic demo data · Databricks Data + AI Platform</p>
        </div>
      </aside>

      {/* Main Content */}
      <div className="flex-1 flex flex-col overflow-hidden">
        {/* Header */}
        <header className="bg-white dark:bg-slate-900 border-b border-gray-200 dark:border-gray-800 px-6 py-4 flex items-center justify-between">
          <div className="flex items-center gap-4">
            <button
              onClick={() => setSidebarOpen(!sidebarOpen)}
              className="md:hidden"
            >
              <Menu size={24} className="text-navy dark:text-oat" />
            </button>
            <h1 className="text-2xl font-bold text-navy dark:text-oat">{cfg.company_name} · IT Procurement</h1>
          </div>
          <div className="flex items-center gap-4">
            <p className="text-xs text-gray-600 dark:text-gray-400">
              Powered by Databricks
            </p>
            <button
              onClick={() => setDarkMode(!darkMode)}
              className="p-2 rounded-lg hover:bg-gray-100 dark:hover:bg-gray-800 transition-colors"
            >
              {darkMode ? (
                <Sun size={20} className="text-oat" />
              ) : (
                <Moon size={20} className="text-navy" />
              )}
            </button>
          </div>
        </header>

        {/* Content */}
        <main className="flex-1 overflow-auto p-6">
          <ViewErrorBoundary key={currentView}>{renderView()}</ViewErrorBoundary>
        </main>

        {/* Footer */}
        <footer className="bg-white dark:bg-slate-900 border-t border-gray-200 dark:border-gray-800 px-6 py-3 text-xs text-gray-600 dark:text-gray-400">
          Synthetic demo data · Databricks Data + AI Platform
        </footer>
      </div>
    </div>
  );
}

export default App;
