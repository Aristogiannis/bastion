/**
 * React Query hooks for transaction operations.
 */

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { getTransactions, createTransaction } from "@/lib/api/transactions";
import { portfolioKeys } from "@/hooks/use-portfolios";
import type { TransactionCreate } from "@/types/api";

export const transactionKeys = {
  all: ["transactions"] as const,
  list: (portfolioId: string, params?: Record<string, unknown>) =>
    [...transactionKeys.all, portfolioId, params] as const,
};

export function useTransactions(
  portfolioId: string,
  params?: { page?: number; page_size?: number; symbol?: string }
) {
  return useQuery({
    queryKey: transactionKeys.list(portfolioId, params),
    queryFn: () => getTransactions(portfolioId, params),
    enabled: !!portfolioId,
  });
}

export function useCreateTransaction(portfolioId: string) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (payload: TransactionCreate) =>
      createTransaction(portfolioId, payload),
    onSuccess: () => {
      queryClient.invalidateQueries({
        queryKey: transactionKeys.list(portfolioId),
      });
      queryClient.invalidateQueries({
        queryKey: portfolioKeys.holdings(portfolioId),
      });
      queryClient.invalidateQueries({
        queryKey: portfolioKeys.performance(portfolioId),
      });
      queryClient.invalidateQueries({
        queryKey: portfolioKeys.lists(),
      });
    },
  });
}
