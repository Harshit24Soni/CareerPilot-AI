import { describe, expect, it } from "vitest";
import { sanitizeExternalUrl, sanitizeHtml } from "@/lib/sanitize";

describe("sanitizeHtml", () => {
  it("strips script, iframe, and inline event handlers", () => {
    const dirty =
      '<p>Backend Intern</p><script>alert(1)</script><iframe src="https://evil.example"></iframe><img src="x" onerror="alert(2)" /><span onclick="steal()">Click</span>';

    const clean = sanitizeHtml(dirty);

    expect(clean).toContain("<p>Backend Intern</p>");
    expect(clean).not.toContain("<script");
    expect(clean).not.toContain("alert(1)");
    expect(clean).not.toContain("<iframe");
    expect(clean).not.toContain("onerror");
    expect(clean).not.toContain("onclick");
  });

  it("strips unsafe javascript: hrefs while hardening safe https links", () => {
    const dirty =
      '<a href="javascript:alert(1)">Bad</a><a href="https://boards.greenhouse.io/acme/jobs/123">Apply</a>';

    const clean = sanitizeHtml(dirty);

    expect(clean).not.toContain("javascript:");
    expect(clean).toContain("<a>Bad</a>");
    expect(clean).toContain('href="https://boards.greenhouse.io/acme/jobs/123"');
    expect(clean).toContain('target="_blank"');
    expect(clean).toContain('rel="noopener noreferrer"');
  });
});

describe("sanitizeExternalUrl", () => {
  it("accepts valid http and https URLs", () => {
    expect(sanitizeExternalUrl("https://jobs.lever.co/acme/123")).toBe(
      "https://jobs.lever.co/acme/123"
    );
    expect(sanitizeExternalUrl("  http://localhost:8000/docs  ")).toBe(
      "http://localhost:8000/docs"
    );
  });

  it("rejects javascript:, data:, file:, and invalid URLs", () => {
    expect(sanitizeExternalUrl("javascript:alert(1)")).toBeNull();
    expect(sanitizeExternalUrl("data:text/html,<script>alert(1)</script>")).toBeNull();
    expect(sanitizeExternalUrl("file:///C:/Windows/win.ini")).toBeNull();
    expect(sanitizeExternalUrl("/relative/path")).toBeNull();
    expect(sanitizeExternalUrl("   ")).toBeNull();
    expect(sanitizeExternalUrl(null)).toBeNull();
  });
});
