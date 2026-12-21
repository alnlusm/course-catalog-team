import { API_URL } from "@/lib/api";
import { readToken } from "@/lib/session";

const PASS = ["content-type", "content-length", "content-range", "accept-ranges", "cache-control", "x-content-type-options"];

export async function GET(request: Request, { params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  if (!/^\d+$/.test(id)) return new Response("Not found", { status: 404 });
  const token = await readToken();
  if (!token) return new Response("Unauthorized", { status: 401 });

  const headers: Record<string, string> = { Authorization: `Bearer ${token}` };
  const range = request.headers.get("range");
  if (range) headers.Range = range;
  let res: Response;
  try {
    res = await fetch(`${API_URL}/lessons/${id}/video`, { headers, cache: "no-store", signal: request.signal });
  } catch {
    return new Response("The server is not available", { status: 503 });
  }

  const out = new Headers();
  for (const name of PASS) {
    const value = res.headers.get(name);
    if (value) out.set(name, value);
  }
  return new Response(res.body, { status: res.status, headers: out });
}
