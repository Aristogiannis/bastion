/**
 * Transaction API functions.
 */

import apiClient from "@/lib/api-client";
import type {
  Transaction,
  TransactionCreate,
  PaginatedResponse,
} from "@/types/api";

export async function getTransactions(
  portfolioId: string,
  params?: { page?: number; page_size?: number; symbol?: string }
): Promise<PaginatedResponse<Transaction>> {
  const { data } = await apiClient.get<PaginatedResponse<Transaction>>(
    `/v1/portfolios/${portfolioId}/transactions`,
    { params }
  );
  return data;
}

export async function createTransaction(
  portfolioId: string,
  payload: TransactionCreate
): Promise<Transaction> {
  const { data } = await apiClient.post<Transaction>(
    `/v1/portfolios/${portfolioId}/transactions`,
    payload
  );
  return data;
}
