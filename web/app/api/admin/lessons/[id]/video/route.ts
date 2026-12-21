import { API_URL } from "@/lib/api";
import { readToken } from "@/lib/session";

export async function PUT(request: Request, { params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  const origin = request.headers.get("origin");
  const allowed = process.env.FRONTEND_ORIGIN ?? new URL(request.url).origin;
  if (origin !== allowed) return Response.json({ detail: "Foreign origin" }, { status: 403 });
  if (!/^\d+$/.test(id)) return Response.json({ detail: "Lesson not found" }, { status: 404 });
  const token = await readToken();
  if (!token) return Response.json({ detail: "Sign in again" }, { status: 401 });

  try {
    const res = await fetch(`${API_URL}/lessons/${id}/video`, {
      method: "PUT",
      headers: {
        Authorization: `Bearer ${token}`,
        "Content-Type": "application/octet-stream",
        ...(request.headers.get("content-length") ? { "Content-Length": request.headers.get("content-length") as string } : {}),
      },
      body: request.body,
      duplex: "half",
      cache: "no-store",
    } as RequestInit & { duplex: "half" });
    return new Response(res.body, { status: res.status, headers: { "Content-Type": res.headers.get("content-type") ?? "application/json" } });
  } catch {
    return Response.json({ detail: "The server is not available" }, { status: 503 });
  }
}
