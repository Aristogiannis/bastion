/**
 * Portfolio API functions.
 */

import apiClient from "@/lib/api-client";
import type {
  Portfolio,
  PortfolioCreate,
  PortfolioUpdate,
  PortfolioSummary,
  HoldingDetail,
  PerformanceResponse,
} from "@/types/api";

export async function getPortfolios(): Promise<PortfolioSummary[]> {
  const { data } = await apiClient.get<PortfolioSummary[]>("/v1/portfolios");
  return data;
}

export async function getPortfolio(id: string): Promise<Portfolio> {
  const { data } = await apiClient.get<Portfolio>(`/v1/portfolios/${id}`);
  return data;
}

export async function createPortfolio(
  payload: PortfolioCreate
): Promise<Portfolio> {
  const { data } = await apiClient.post<Portfolio>("/v1/portfolios", payload);
  return data;
}

export async function updatePortfolio(
  id: string,
  payload: PortfolioUpdate
): Promise<Portfolio> {
  const { data } = await apiClient.patch<Portfolio>(
    `/v1/portfolios/${id}`,
    payload
  );
  return data;
}

export async function deletePortfolio(id: string): Promise<void> {
  await apiClient.delete(`/v1/portfolios/${id}`);
}

export async function getHoldings(
  portfolioId: string
): Promise<HoldingDetail[]> {
  const { data } = await apiClient.get<HoldingDetail[]>(
    `/v1/portfolios/${portfolioId}/holdings`
  );
  return data;
}

export async function getPerformance(
  portfolioId: string
): Promise<PerformanceResponse> {
  const { data } = await apiClient.get<PerformanceResponse>(
    `/v1/portfolios/${portfolioId}/performance`
  );
  return data;
}
