export async function api(path, options) {
  const response = await fetch(path, {
    headers: { "Content-Type": "application/json" },
    ...options,
  });
  const body = await response.json().catch(() => null);
  if (!response.ok) {
    const message = body?.meta?.note || `HTTP ${response.status}`;
    throw new Error(message);
  }
  return body;
}
