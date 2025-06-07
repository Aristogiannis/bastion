/**
 * Market Data API functions.
 */

import apiClient from "@/lib/api-client";
import type { Quote, HistoricalBar, MarketStatus } from "@/types/api";

export async function getQuote(symbol: string): Promise<Quote> {
  const { data } = await apiClient.get<Quote>(`/v1/quotes/${symbol}`);
  return data;
}

export async function getBatchQuotes(symbols: string[]): Promise<Quote[]> {
  const { data } = await apiClient.get<Quote[]>("/v1/quotes/batch", {
    params: { symbols: symbols.join(",") },
  });
  return data;
}

export async function getHistoricalData(
  symbol: string,
  params?: { start_date?: string; end_date?: string; interval?: string }
): Promise<HistoricalBar[]> {
  const { data } = await apiClient.get<HistoricalBar[]>(
    `/v1/historical/${symbol}`,
    { params }
  );
  return data;
}

export async function getMarketStatus(): Promise<MarketStatus> {
  const { data } = await apiClient.get<MarketStatus>("/v1/market/status");
  return data;
}
