import type { CheckResponse } from "../types/adCheck";

const API_BASE = import.meta.env.VITE_API_BASE_URL ?? "";

export async function runAdCheck(
  params: {
    pdf: File;
    aircraftType: string;
    msns: string;
    provider: string;
  },
  token: string,
  signal?: AbortSignal,
): Promise<CheckResponse> {
  const form = new FormData();
  form.append("pdf", params.pdf);
  form.append("aircraft_type", params.aircraftType);
  form.append("msns", params.msns);
  form.append("provider", params.provider);

  const res = await fetch(`${API_BASE}/api/v1/check`, {
    method: "POST",
    headers: { Authorization: `Bearer ${token}` },
    body: form,
    signal,
  });

  if (!res.ok) {
    const body = await res.json().catch(() => ({ detail: "Unknown error" }));
    if (res.status === 429) {
      throw new Error("Daily limit reached (10 checks). Try again tomorrow.");
    }
    throw new Error(body.detail ?? `HTTP ${res.status}`);
  }

  return res.json() as Promise<CheckResponse>;
}
