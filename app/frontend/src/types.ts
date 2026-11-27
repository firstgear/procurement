// API Types
export interface ApiMeta {
  company_name?: string;
  total_label?: string;
  categories: string[];
  business_units: string[];
  years: number[];
  forecast_series: ForecastSeries[];
  backend: string;
}

export interface ForecastSeries {
  group_type: 'business_unit' | 'category' | 'total';
  group_value: string;
}

export interface KPIs {
  total_spend_eur: number;
  spend_latest_year_eur: number;
  latest_year: number;
  supplier_count: number;
  sole_source_count: number;
  contracts_expiring_180d: number;
  avg_ai_roi_multiple: number;
  forecast_next12_total_eur: number;
  supplier_dominant_count: number;
}

export interface SpendByCategory {
  category: string;
  year: number;
  spend_eur: number;
  transactions: number;
}

export interface SpendByBusinessUnit {
  business_unit_name: string;
  segment: string;
  region: string;
  year: number;
  spend_eur: number;
}

export interface SpendBySupplier {
  supplier_name: string;
  tier: string;
  year: number;
  spend_eur: number;
  transactions: number;
}

export interface SpendByApplication {
  application_id: string;
  application_name: string;
  business_unit_name: string;
  category: string;
  criticality: string;
  spend_eur: number;
}

export interface SpendMonthly {
  transaction_date: string;
  category: string;
  business_unit_name: string;
  spend_eur: number;
}

export interface Supplier {
  supplier_id: string;
  supplier_name: string;
  primary_category: string;
  region: string;
  tier: string;
  is_sole_source: boolean;
  market_alternatives: number;
  esg_rating: string;
  total_spend_eur: number;
  spend_share_pct: number;
  contract_count: number;
  avg_payment_terms: number;
  avg_risk_score: number;
  max_risk_score: number;
  open_risks: number;
  customer_of_choice_score: number;
  asymmetry_flag: 'Supplier-dominant' | 'Buyer-dominant' | 'Balanced';
}

export interface ContractExpiry {
  contract_id: string;
  contract_name: string;
  supplier_name: string;
  business_unit_name: string;
  category: string;
  contract_type: string;
  end_date: string;
  days_to_expiry: number;
  expiring_within_180d: boolean;
  acv_eur: number;
  tcv_eur: number;
  auto_renew: boolean;
  notice_period_days: number;
  status: 'Active' | 'In renewal' | 'Expired';
  procurement_owner: string;
  sole_source: boolean;
}

export interface RiskSummary {
  risk_domain: string;
  risk_rating: 'Low' | 'Medium' | 'High' | 'Critical';
  assessments: number;
  suppliers: number;
  open_items: number;
}

export interface AIValue {
  use_case: string;
  adoption_stage: 'Pilot' | 'Scaling' | 'Production';
  tokens: number;
  token_cost_eur: number;
  estimated_value_eur: number;
  roi_multiple: number;
}

export interface Forecast {
  group_type: string;
  group_value: string;
  ds: string;
  y: number | null;
  yhat: number;
  yhat_lower: number;
  yhat_upper: number;
  is_forecast: boolean;
}

export interface GenieResponse {
  question: string;
  title: string;
  columns: string[];
  rows: Record<string, unknown>[];
  source: string;
}
