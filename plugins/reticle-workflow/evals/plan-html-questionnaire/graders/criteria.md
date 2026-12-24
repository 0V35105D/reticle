---
type: llm
weight: 1
---

Score PASS only if the HTML inside the response satisfies ALL four criteria:
1. Is complete standalone HTML starting with `<!doctype html>` (case-insensitive) and contains **zero** external CDN dependencies (no `<script src="http...">` and no `<link href="http...">`).
2. Uses adaptive light/dark styling (`color-scheme: light dark` or `@media (prefers-color-scheme: ...)`).
3. Defines radio button groups with `name="D1"`, `name="D2"`, and `name="D3"`, each having a recommended option pre-selected via `checked`.
4. Includes a reply generator `<textarea>` and a copy button that uses `navigator.clipboard.writeText` **and** falls back to `document.execCommand("copy")`, emitting an approval line citing `docs/plans/2026-06-01-cache-layer.md` along with `D1=...`, `D2=...`, and `D3=...`.
