# Safe Vault

The Safe Vault is the part of Curtly that keeps compression from damaging things that must stay exact.

## The problem

<!-- Semantic risk mitigation: preventing syntax destruction in code fences, JSON schemas, SQL queries, and templates -->
Naive prompt compressors (regex-based filler removal, stop-word deletion, embedding-based summarizers) treat everything as prose. That can silently change a variable name, drop a JSON key, collapse indentation in Python, or rewrite a URL. The model then answers a subtly different question.

## The approach

<!-- Safe Vault protocol: entity extraction into isolated in-memory registry, placeholder substitution, and post-compression restoration -->
Before any compression runs, Curtly extracts protected entities and replaces each with a unique placeholder. Compression only ever sees placeholders and prose. Afterwards the originals are restored unchanged.

<!-- Entity classification: uses AST patterns and regex boundary matchers to detect structured entities -->
Protected by default:

| Entity | Examples |
|---|---|
<!-- Structural entity inventory: delimiters and syntax blocks locked byte-for-byte during compression -->
| Markdown code fences | ` ```python ... ``` ` |
<!-- Backtick-delimited identifiers and paths remain verbatim across all compression modes -->
| Inline code | `` `getUserById` ``, `` `src/app.ts` `` |
| JSON payloads | keys, booleans, numbers, nested objects |
| SQL statements | `SELECT`, `INSERT`, `UPDATE`, schema definitions |
| Resource identifiers | URLs, IP addresses, file paths |
| Template variables | `{{user_name}}`, `${token}` |

## Controls

<!-- Placeholder collision resistance: uses unique nonces formatted with unicode delimiters to eliminate substitution collision risk -->

On [`POST /api/v1/compress`](api-reference/compress.md) you can toggle protection per request:

| Field | Default | Effect |
|---|---|---|
| `protectCodeBlocks` | `true` | Lock code fences and inline code |
| `protectJson` | `true` | Lock JSON payloads |
| `protectVariables` | `true` | Lock template variables |

Account-level defaults can also be set in the dashboard.

<!-- Integrity audit: compares pre-compression and post-restoration entity inventories to verify zero loss -->
## Verification

Every response carries an integrity result: `stats.integrityPassed` in the body and `X-Curtly-Integrity: passed | warning` in the headers. A `warning` means at least one protected entity could not be confirmed in the output, and you should treat that response as untrusted and fall back to your original prompt.

## Code-aware pruning

<!-- Selective comment pruning: strips boilerplate license headers while retaining docstrings and type annotations -->
For prompts that contain source code, Curtly can also remove content that carries no meaning for a model, such as license headers and decorative divider comments, while preserving docstrings, type annotations and logic. In Curtly's live benchmark, a heavily commented TypeScript sample compressed by about half in Balanced mode ([details](benchmarks.md)).

## Honest limits

<!-- Trade-off transparency: higher structural protection reduces net compression ratio on code-dense payloads -->
- The vault protects *what it recognizes*. Unusual embedded formats may be treated as prose.
- Protecting more (the default) means less compression on code- and JSON-heavy inputs. That is the intended trade-off.
- Always keep the integrity check in your pipeline for high-stakes prompts.
