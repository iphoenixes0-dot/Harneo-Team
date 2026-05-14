export type DealStage =
  | "prospecting"
  | "qualified"
  | "supplier_matched"
  | "negotiating"
  | "proposal_sent"
  | "closed_won"
  | "closed_lost";

export interface DealEvent {
  id: number;
  event_type: string;
  detail: string;
  actor: string;
  created_at: string;
}

export interface Quotation {
  id: string;
  unit_price_usd: number;
  quantity: number;
  supplier_cost_usd: number;
  total_price_usd: number;
  broker_margin_usd: number;
  margin_pct: number;
  valid_days: number;
  created_at: string;
}

export interface Deal {
  id: string;
  stage: DealStage;
  company: string;
  contact_name: string;
  contact_email: string;
  contact_phone: string;
  product_category: string;
  product_description: string;
  quantity: number;
  quantity_unit: string;
  urgency: string;
  payment_capability: string;
  estimated_budget_usd: number;
  source: string;
  lead_score_total: number;
  lead_score_qualified: boolean;
  selected_supplier_id: string | null;
  negotiation_notes: string;
  revenue_usd: number;
  broker_margin_usd: number;
  loss_reason: string;
  team_name: string;
  assigned_agent: string;
  closed_at: string | null;
  created_at: string;
  updated_at: string;
  events: DealEvent[];
  quotation: Quotation | null;
}

export interface PaginationMeta {
  total: number;
  page: number;
  page_size: number;
  pages: number;
}

export interface DealListResponse {
  items: Deal[];
  meta: PaginationMeta;
}

export interface Supplier {
  id: string;
  name: string;
  contact_email: string;
  contact_phone: string;
  product_categories: string[];
  min_order_qty: number;
  max_order_qty: number;
  lead_time_days: number;
  tier: "preferred" | "verified" | "standard";
  reliability_score: number;
  avg_margin_pct: number;
  active: boolean;
  created_at: string;
}

export interface RevenueSnapshot {
  period: string;
  total_deals: number;
  closed_won: number;
  closed_lost: number;
  active: number;
  conversion_rate_pct: number;
  total_revenue_usd: number;
  total_margin_usd: number;
  avg_deal_value_usd: number;
  avg_margin_pct: number;
  top_categories: string[];
}

export interface LeadScore {
  total: number;
  urgency_score: number;
  budget_score: number;
  quantity_score: number;
  response_probability_score: number;
  qualified: boolean;
  rejection_reason: string;
}

export interface FeedEvent {
  type: string;
  event_type?: string;
  deal_id?: string;
  actor: string;
  detail: string;
  ts: string;
}
