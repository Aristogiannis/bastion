/**
 * Analytics API functions.
 */

import apiClient from "@/lib/api-client";
import type { RiskMetrics, CorrelationMatrix } from "@/types/api";

export async function getRiskMetrics(
  portfolioId: string
): Promise<RiskMetrics> {
  const { data } = await apiClient.get<RiskMetrics>(
    `/v1/analytics/${portfolioId}/risk`
  );
  return data;
}

export async function getCorrelationMatrix(
  portfolioId: string
): Promise<CorrelationMatrix> {
  const { data } = await apiClient.get<CorrelationMatrix>(
    `/v1/analytics/${portfolioId}/correlation`
  );
  return data;
}
