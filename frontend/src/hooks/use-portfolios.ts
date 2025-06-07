/**
 * React Query hooks for portfolio operations.
 */

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  getPortfolios,
  getPortfolio,
  createPortfolio,
  updatePortfolio,
  deletePortfolio,
  getHoldings,
  getPerformance,
} from "@/lib/api/portfolios";
import type { PortfolioCreate, PortfolioUpdate } from "@/types/api";

export const portfolioKeys = {
  all: ["portfolios"] as const,
  lists: () => [...portfolioKeys.all, "list"] as const,
  detail: (id: string) => [...portfolioKeys.all, "detail", id] as const,
  holdings: (id: string) => [...portfolioKeys.all, "holdings", id] as const,
  performance: (id: string) =>
    [...portfolioKeys.all, "performance", id] as const,
};

export function usePortfolios() {
  return useQuery({
    queryKey: portfolioKeys.lists(),
    queryFn: getPortfolios,
  });
}

export function usePortfolio(id: string) {
  return useQuery({
    queryKey: portfolioKeys.detail(id),
    queryFn: () => getPortfolio(id),
    enabled: !!id,
  });
}

export function useHoldings(portfolioId: string) {
  return useQuery({
    queryKey: portfolioKeys.holdings(portfolioId),
    queryFn: () => getHoldings(portfolioId),
    enabled: !!portfolioId,
  });
}

export function usePerformance(portfolioId: string) {
  return useQuery({
    queryKey: portfolioKeys.performance(portfolioId),
    queryFn: () => getPerformance(portfolioId),
    enabled: !!portfolioId,
  });
}

export function useCreatePortfolio() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (payload: PortfolioCreate) => createPortfolio(payload),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: portfolioKeys.lists() });
    },
  });
}

export function useUpdatePortfolio(id: string) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (payload: PortfolioUpdate) => updatePortfolio(id, payload),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: portfolioKeys.detail(id) });
      queryClient.invalidateQueries({ queryKey: portfolioKeys.lists() });
    },
  });
}

export function useDeletePortfolio() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (id: string) => deletePortfolio(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: portfolioKeys.lists() });
    },
  });
}
