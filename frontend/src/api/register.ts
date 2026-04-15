const API_BASE = import.meta.env.VITE_API_BASE_URL ?? "";

export interface RegisterResponse {
  token: string;
  name: string;
  email: string;
  is_new: boolean;
  checks_remaining: number;
}

export interface UserStatusResponse {
  name: string;
  email: string;
  checks_today: number;
  checks_remaining: number;
  daily_limit: number;
}

export async function registerUser(
  name: string,
  email: string,
  phone: string,
  turnstileToken: string,
): Promise<RegisterResponse> {
  const res = await fetch(`${API_BASE}/api/v1/register`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      name,
      email,
      phone,
      turnstile_token: turnstileToken,
    }),
  });

  if (!res.ok) {
    const body = await res.json().catch(() => ({ detail: "Unknown error" }));
    throw new Error(body.detail ?? `HTTP ${res.status}`);
  }

  return res.json() as Promise<RegisterResponse>;
}

export async function getUserStatus(
  token: string,
): Promise<UserStatusResponse> {
  const res = await fetch(`${API_BASE}/api/v1/user/status`, {
    headers: { Authorization: `Bearer ${token}` },
  });

  if (!res.ok) {
    const body = await res.json().catch(() => ({ detail: "Unknown error" }));
    throw new Error(body.detail ?? `HTTP ${res.status}`);
  }

  return res.json() as Promise<UserStatusResponse>;
}
