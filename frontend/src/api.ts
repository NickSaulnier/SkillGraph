const SESSION_KEY = "skillgraph_session";

export function getSessionKey(): string | null {
  return localStorage.getItem(SESSION_KEY);
}

export function setSessionKey(key: string) {
  localStorage.setItem(SESSION_KEY, key);
}

export async function apiFetch(path: string, init?: RequestInit): Promise<Response> {
  const headers = new Headers(init?.headers);
  const sk = getSessionKey();
  if (sk) headers.set("X-Session-Key", sk);
  const res = await fetch(path, { ...init, headers });
  const newKey = res.headers.get("X-Session-Key");
  if (newKey) setSessionKey(newKey);
  return res;
}
