import { describe, expect, it, vi } from "vitest";
import {
  type ApiError,
  apiFetch,
  setApiAuthToken,
  setUnauthorizedHandler,
  type PaginatedResponse,
} from "@/lib/api-client";

describe("apiFetch", () => {
  it("parses typed PaginatedResponse<T> and sends Bearer token when set", async () => {
    setApiAuthToken("test-token");
    const fetchSpy = vi.spyOn(globalThis, "fetch").mockResolvedValueOnce(
      new Response(
        JSON.stringify({
          items: [{ id: "1", name: "Acme" }],
          total: 1,
          page: 1,
          page_size: 20,
          total_pages: 1,
        }),
        { status: 200, headers: { "Content-Type": "application/json" } }
      )
    );

    const result = await apiFetch<PaginatedResponse<{ id: string; name: string }>>(
      "/companies"
    );

    expect(result.items).toHaveLength(1);
    expect(result.total_pages).toBe(1);
    const [, init] = fetchSpy.mock.calls[0];
    const headers = new Headers(init?.headers);
    expect(headers.get("Authorization")).toBe("Bearer test-token");
    setApiAuthToken(null);
  });

  it("parses RFC 7807 ProblemDetail and invokes unauthorized handler on 401", async () => {
    const onUnauthorized = vi.fn();
    setUnauthorizedHandler(onUnauthorized);

    vi.spyOn(globalThis, "fetch").mockResolvedValueOnce(
      new Response(
        JSON.stringify({
          type: "https://careerpilot.local/errors/unauthorized",
          title: "Unauthorized",
          status: 401,
          detail: "Authentication credentials were missing or invalid.",
          errors: [],
          request_id: "req_abc",
        }),
        { status: 401, headers: { "Content-Type": "application/problem+json" } }
      )
    );

    await expect(apiFetch("/candidate/profile")).rejects.toMatchObject({
      name: "ApiError",
      status: 401,
      isUnauthorized: true,
      message: "Authentication credentials were missing or invalid.",
    } satisfies Partial<ApiError>);

    expect(onUnauthorized).toHaveBeenCalledTimes(1);
    setUnauthorizedHandler(null);
  });
});
