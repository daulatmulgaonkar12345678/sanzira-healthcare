import { cookies } from "next/headers";

/**
 * Server-side API access.
 *
 * The browser talks to /api/* which Next rewrites to FastAPI (so the httpOnly
 * session cookie stays same-origin). Server components call FastAPI directly and
 * forward the browser's cookie when one is present.
 */
export const API_URL = process.env.API_URL || "http://127.0.0.1:8000";

type FetchOptions = {
  method?: string;
  body?: unknown;
  auth?: boolean;
  cache?: RequestCache;
  revalidate?: number;
  tags?: string[];
};

async function authHeader(): Promise<Record<string, string>> {
  try {
    const store = await cookies();
    const token = store.get(process.env.SESSION_COOKIE || "sanzira_admin")?.value;
    return token ? { cookie: `${process.env.SESSION_COOKIE || "sanzira_admin"}=${token}` } : {};
  } catch {
    return {};
  }
}

export async function apiFetch<T>(path: string, options: FetchOptions = {}): Promise<T | null> {
  const headers: Record<string, string> = { Accept: "application/json" };
  if (options.body !== undefined) headers["Content-Type"] = "application/json";
  if (options.auth) Object.assign(headers, await authHeader());

  try {
    const res = await fetch(`${API_URL}${path}`, {
      method: options.method || "GET",
      headers,
      body: options.body !== undefined ? JSON.stringify(options.body) : undefined,
      cache: options.revalidate === undefined ? "no-store" : undefined,
      next: options.revalidate !== undefined ? { revalidate: options.revalidate, tags: options.tags } : undefined,
    });
    if (!res.ok) return null;
    return (await res.json()) as T;
  } catch {
    return null;
  }
}

export const SITE_URL = process.env.NEXT_PUBLIC_SITE_URL || "http://localhost:3000";

export function absoluteUrl(path: string): string {
  return `${SITE_URL.replace(/\/$/, "")}${path.startsWith("/") ? path : `/${path}`}`;
}

export { formatDate } from "./format";
