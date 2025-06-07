/**
 * Auth API functions.
 */

import apiClient, { setTokens } from "@/lib/api-client";
import type {
  LoginRequest,
  RegisterRequest,
  TokenPair,
  UserResponse,
} from "@/types/api";

export async function login(credentials: LoginRequest): Promise<TokenPair> {
  const { data } = await apiClient.post<TokenPair>(
    "/v1/auth/login",
    credentials
  );
  setTokens(data);
  return data;
}

export async function register(
  payload: RegisterRequest
): Promise<TokenPair> {
  const { data } = await apiClient.post<TokenPair>(
    "/v1/auth/register",
    payload
  );
  setTokens(data);
  return data;
}

export async function refreshToken(
  refresh_token: string
): Promise<TokenPair> {
  const { data } = await apiClient.post<TokenPair>("/v1/auth/refresh", {
    refresh_token,
  });
  setTokens(data);
  return data;
}

export async function getCurrentUser(): Promise<UserResponse> {
  const { data } = await apiClient.get<UserResponse>("/v1/auth/me");
  return data;
}
