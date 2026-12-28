import { apiUrl } from "@/lib/api";

const UUID = /^[0-9a-f]{8}(-[0-9a-f]{4}){3}-[0-9a-f]{12}$/i;

/** Forwards a photo from the API, which the browser cannot reach itself. */
export async function GET(_request: Request, { params }: RouteContext<"/photos/[analysisId]">) {
  const { analysisId } = await params;
  // Without this check, an ID such as ".." could reach other parts of the API.
  if (!UUID.test(analysisId)) return new Response(null, { status: 404 });

  const photo = await fetch(`${apiUrl()}/analyses/${analysisId}/image`).catch(() => null);
  if (!photo?.ok) return new Response(null, { status: photo?.status === 404 ? 404 : 502 });

  return new Response(photo.body, {
    headers: {
      "Content-Type": photo.headers.get("Content-Type") ?? "application/octet-stream",
      "X-Content-Type-Options": "nosniff",
      // A photo never changes once it is uploaded.
      "Cache-Control": "private, max-age=31536000, immutable",
    },
  });
}
