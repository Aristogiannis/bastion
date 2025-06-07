/**
 * React Query hooks for market data.
 */

import { useQuery } from "@tanstack/react-query";
import {
  getQuote,
  getBatchQuotes,
  getHistoricalData,
  getMarketStatus,
} from "@/lib/api/market";

export const marketKeys = {
  all: ["market"] as const,
  quote: (symbol: string) => [...marketKeys.all, "quote", symbol] as const,
  batch: (symbols: string[]) =>
    [...marketKeys.all, "batch", symbols.sort().join(",")] as const,
  historical: (
    symbol: string,
    params?: Record<string, unknown>
  ) => [...marketKeys.all, "historical", symbol, params] as const,
  status: () => [...marketKeys.all, "status"] as const,
};

export function useQuote(symbol: string) {
  return useQuery({
    queryKey: marketKeys.quote(symbol),
    queryFn: () => getQuote(symbol),
    enabled: !!symbol,
    refetchInterval: 30000,
  });
}

export function useBatchQuotes(symbols: string[]) {
  return useQuery({
    queryKey: marketKeys.batch(symbols),
    queryFn: () => getBatchQuotes(symbols),
    enabled: symbols.length > 0,
    refetchInterval: 30000,
  });
}

export function useHistoricalData(
  symbol: string,
  params?: { start_date?: string; end_date?: string; interval?: string }
) {
  return useQuery({
    queryKey: marketKeys.historical(symbol, params),
    queryFn: () => getHistoricalData(symbol, params),
    enabled: !!symbol,
  });
}

export function useMarketStatus() {
  return useQuery({
    queryKey: marketKeys.status(),
    queryFn: getMarketStatus,
    refetchInterval: 60000,
  });
}
