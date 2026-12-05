// src/api/axios.ts
import axios, { type AxiosError, type InternalAxiosRequestConfig } from "axios";
import { notifySessionExpired, refreshAccessToken } from "./session";
import { getAccessToken } from "./token";

const url = import.meta.env.VITE_API_BASE_URL || "http://localhost:1313";

// Base URL of the nginx gateway.
export const api = axios.create({
  baseURL: url,
  withCredentials: true, // send the httpOnly refresh cookie to /auth/*
  headers: {
    "Content-Type": "application/json",
  },
});

api.interceptors.request.use((config) => {
  const token = getAccessToken();
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

type RetriableConfig = InternalAxiosRequestConfig & { _retried?: boolean };

// A 401 on these means "wrong credentials / no session", not "expired token".
const NO_REFRESH_URLS = [
  "/auth/token",
  "/auth/register",
  "/auth/refresh",
  "/auth/logout",
];

api.interceptors.response.use(
  (response) => response,
  async (error: AxiosError) => {
    const original = error.config as RetriableConfig | undefined;

    if (
      error.response?.status !== 401 ||
      !original ||
      original._retried ||
      NO_REFRESH_URLS.some((prefix) => original.url?.startsWith(prefix))
    ) {
      return Promise.reject(error);
    }

    original._retried = true; // never loop: one refresh attempt per request
    try {
      const token = await refreshAccessToken();
      original.headers.Authorization = `Bearer ${token}`;
      return api(original);
    } catch {
      notifySessionExpired();
      return Promise.reject(error);
    }
  },
);
