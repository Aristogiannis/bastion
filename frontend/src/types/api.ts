/**
 * Shared API types matching backend Pydantic models.
 *
 * These types mirror the backend DTOs to ensure type-safe
 * communication between frontend and backend services.
 */

// ── Auth ──────────────────────────────────────────────

export interface LoginRequest {
  email: string;
  password: string;
}

export interface RegisterRequest {
  email: string;
  username: string;
  password: string;
}

export interface TokenPair {
  access_token: string;
  refresh_token: string;
  token_type: string;
}

export interface UserResponse {
  id: string;
  email: string;
  username: string;
  created_at: string;
}

// ── Portfolio ─────────────────────────────────────────

export interface Portfolio {
  id: string;
  user_id: string;
  name: string;
  description: string | null;
  created_at: string;
  updated_at: string;
}

export interface PortfolioCreate {
  name: string;
  description?: string;
}

export interface PortfolioUpdate {
  name?: string;
  description?: string;
}

export interface PortfolioSummary extends Portfolio {
  total_value: number;
  total_cost: number;
  total_gain_loss: number;
  total_gain_loss_percent: number;
  holdings_count: number;
}

// ── Holdings ──────────────────────────────────────────

export interface Holding {
  id: string;
  portfolio_id: string;
  symbol: string;
  quantity: number;
  average_cost: number;
  total_cost: number;
}

export interface HoldingDetail extends Holding {
  current_price: number | null;
  market_value: number | null;
  gain_loss: number | null;
  gain_loss_percent: number | null;
  weight: number | null;
}

// ── Transactions ──────────────────────────────────────

export type TransactionType = "BUY" | "SELL" | "DIVIDEND";

export interface Transaction {
  id: string;
  portfolio_id: string;
  symbol: string;
  transaction_type: TransactionType;
  quantity: number;
  price: number;
  total_cost: number;
  notes: string | null;
  executed_at: string;
  created_at: string;
}

export interface TransactionCreate {
  symbol: string;
  transaction_type: TransactionType;
  quantity: number;
  price: number;
  notes?: string;
  executed_at?: string;
}

// ── Market Data ───────────────────────────────────────

export interface Quote {
  symbol: string;
  price: number;
  change: number;
  change_percent: number;
  volume: number;
  timestamp: string;
}

export interface HistoricalBar {
  symbol: string;
  date: string;
  open: number;
  high: number;
  low: number;
  close: number;
  volume: number;
}

export interface MarketStatus {
  is_open: boolean;
  current_time: string;
  next_open: string | null;
  next_close: string | null;
}

// ── Analytics ─────────────────────────────────────────

export interface RiskMetrics {
  portfolio_id: string;
  var_95: number;
  var_99: number;
  sharpe_ratio: number;
  sortino_ratio: number;
  beta: number;
  max_drawdown: number;
  volatility: number;
  calculated_at: string;
}

export interface CorrelationMatrix {
  symbols: string[];
  matrix: number[][];
}

// ── Performance ───────────────────────────────────────

export interface PerformanceResponse {
  portfolio_id: string;
  total_value: number;
  total_cost: number;
  total_gain_loss: number;
  total_gain_loss_percent: number;
  holdings: HoldingDetail[];
  day_change: number;
  day_change_percent: number;
}

// ── Pagination ────────────────────────────────────────

export interface PaginatedResponse<T> {
  items: T[];
  total: number;
  page: number;
  page_size: number;
  total_pages: number;
}

// ── API Error ─────────────────────────────────────────

export interface ApiError {
  detail: string;
  status_code: number;
}
