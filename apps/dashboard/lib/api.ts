import type {
  Deal,
  DealListResponse,
  LeadScore,
  RevenueSnapshot,
  Supplier,
} from "./types";

const BASE = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";
const V1 = `${BASE}/api/v1`;

async function request<T>(url: string, init?: RequestInit): Promise<T> {
  const res = await fetch(url, {
    ...init,
    headers: { "Content-Type": "application/json", ...(init?.headers ?? {}) },
  });
  if (!res.ok) {
    const err = await res.text();
    throw new Error(`API ${res.status}: ${err}`);
  }
  return res.json() as Promise<T>;
}

// ── Deals ─────────────────────────────────────

export const dealsApi = {
  list: (params?: { stage?: string; page?: number; page_size?: number }) => {
    const q = new URLSearchParams();
    if (params?.stage) q.set("stage", params.stage);
    if (params?.page) q.set("page", String(params.page));
    if (params?.page_size) q.set("page_size", String(params.page_size));
    return request<DealListResponse>(`${V1}/deals?${q}`);
  },

  get: (id: string) => request<Deal>(`${V1}/deals/${id}`),

  create: (body: Record<string, unknown>) =>
    request<Deal>(`${V1}/deals`, { method: "POST", body: JSON.stringify(body) }),

  qualify: (id: string, actor = "qualification-agent") =>
    request<Deal>(`${V1}/deals/${id}/qualify`, {
      method: "POST",
      body: JSON.stringify({ actor }),
    }),

  matchSuppliers: (id: string) =>
    request(`${V1}/deals/${id}/match-suppliers`, { method: "POST" }),

  beginNegotiation: (id: string, supplier_id: string) =>
    request<Deal>(`${V1}/deals/${id}/begin-negotiation`, {
      method: "POST",
      body: JSON.stringify({ supplier_id }),
    }),

  addNote: (id: string, note: string, actor = "") =>
    request<Deal>(`${V1}/deals/${id}/notes`, {
      method: "POST",
      body: JSON.stringify({ note, actor }),
    }),

  sendProposal: (
    id: string,
    body: { unit_price_usd: number; quantity: number; supplier_cost_usd: number }
  ) =>
    request<Deal>(`${V1}/deals/${id}/proposal`, {
      method: "POST",
      body: JSON.stringify(body),
    }),

  closeWon: (id: string, revenue_usd?: number) =>
    request<Deal>(`${V1}/deals/${id}/close-won`, {
      method: "POST",
      body: JSON.stringify({ revenue_usd }),
    }),

  closeLost: (id: string, reason: string) =>
    request<Deal>(`${V1}/deals/${id}/close-lost`, {
      method: "POST",
      body: JSON.stringify({ reason }),
    }),

  snapshot: (params?: { team_name?: string; period?: string }) => {
    const q = new URLSearchParams();
    if (params?.team_name) q.set("team_name", params.team_name);
    if (params?.period) q.set("period", params.period);
    return request<RevenueSnapshot>(`${V1}/deals/snapshot?${q}`);
  },
};

// ── Leads ─────────────────────────────────────

export const leadsApi = {
  score: (body: Record<string, unknown>) =>
    request<LeadScore>(`${V1}/leads/score`, {
      method: "POST",
      body: JSON.stringify(body),
    }),
};

// ── Suppliers ─────────────────────────────────

export const suppliersApi = {
  list: () => request<Supplier[]>(`${V1}/suppliers`),
  get: (id: string) => request<Supplier>(`${V1}/suppliers/${id}`),
  upsert: (body: Record<string, unknown>) =>
    request<Supplier>(`${V1}/suppliers`, { method: "POST", body: JSON.stringify(body) }),
  deactivate: (id: string) =>
    fetch(`${V1}/suppliers/${id}`, { method: "DELETE" }),
};

// ── WebSocket feed ────────────────────────────

export function createFeedSocket(
  onMessage: (event: Record<string, unknown>) => void
): WebSocket {
  const wsBase = process.env.NEXT_PUBLIC_WS_URL ?? "ws://localhost:8000";
  const ws = new WebSocket(`${wsBase}/ws/feed`);
  ws.onmessage = (e) => {
    try {
      onMessage(JSON.parse(e.data));
    } catch {
      // ignore malformed
    }
  };
  return ws;
}
