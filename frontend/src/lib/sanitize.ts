import DOMPurify from "dompurify";

const ALLOWED_HTML_TAGS = [
  "p",
  "br",
  "strong",
  "b",
  "em",
  "i",
  "u",
  "ul",
  "ol",
  "li",
  "h1",
  "h2",
  "h3",
  "h4",
  "blockquote",
  "code",
  "pre",
  "a",
  "span",
];

const ALLOWED_HTML_ATTR = ["href", "target", "rel", "class"];

const FORBIDDEN_HTML_TAGS = [
  "script",
  "style",
  "iframe",
  "object",
  "embed",
  "form",
  "input",
  "textarea",
  "select",
  "button",
];

const FORBIDDEN_HTML_ATTR = [
  "style",
  "onerror",
  "onload",
  "onclick",
  "onmouseover",
  "onfocus",
  "onmouseenter",
];

let anchorHookRegistered = false;

function ensureSafeAnchorHook(): void {
  if (anchorHookRegistered) {
    return;
  }
  DOMPurify.addHook("afterSanitizeAttributes", (node) => {
    if (node.tagName === "A") {
      const rawHref = node.getAttribute("href");
      const safeHref = sanitizeExternalUrl(rawHref);
      if (safeHref) {
        node.setAttribute("href", safeHref);
        node.setAttribute("target", "_blank");
        node.setAttribute("rel", "noopener noreferrer");
      } else {
        node.removeAttribute("href");
        node.removeAttribute("target");
        node.removeAttribute("rel");
      }
    }
  });
  anchorHookRegistered = true;
}

/**
 * Validate an external URL (application link, company career page, PPO evidence URL).
 * Accepts strictly `http:` or `https:` schemes and rejects `javascript:`, `data:`, `file:`, etc.
 */
export function sanitizeExternalUrl(rawUrl: string | null | undefined): string | null {
  if (!rawUrl) {
    return null;
  }
  const trimmed = rawUrl.trim();
  if (!trimmed) {
    return null;
  }
  try {
    const parsed = new URL(trimmed);
    if (parsed.protocol !== "http:" && parsed.protocol !== "https:") {
      return null;
    }
    return parsed.toString();
  } catch {
    return null;
  }
}

/**
 * Sanitize untrusted HTML (e.g., scraped job descriptions or PPO excerpts)
 * using DOMPurify with a strict tag/attribute allowlist and safe anchor attributes.
 */
export function sanitizeHtml(dirtyHtml: string | null | undefined): string {
  if (!dirtyHtml) {
    return "";
  }
  ensureSafeAnchorHook();
  return DOMPurify.sanitize(dirtyHtml, {
    ALLOWED_TAGS: ALLOWED_HTML_TAGS,
    ALLOWED_ATTR: ALLOWED_HTML_ATTR,
    FORBID_TAGS: FORBIDDEN_HTML_TAGS,
    FORBID_ATTR: FORBIDDEN_HTML_ATTR,
    ALLOW_DATA_ATTR: false,
  });
}
