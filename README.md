# Curtly — LLM Prompt Compression API & Token Optimization Proxy

[![Website](https://img.shields.io/badge/website-curtly.dev-111827)](https://curtly.dev)
[![API](https://img.shields.io/badge/API-OpenAI--compatible-2563eb)](docs/api-reference/chat-completions.md)
[![OpenAPI](https://img.shields.io/badge/OpenAPI-3.1-6ba539)](openapi.yaml)
[![Docs license: CC BY 4.0](https://img.shields.io/badge/docs-CC%20BY%204.0-lightgrey)](LICENSE)

**Curtly** is a hosted API that reduces the number of tokens you send to, and receive from, large language models. It compresses prompts, RAG context, agent tool output and chat history *before* they reach the model, and nudges the model toward shorter answers on the way back, so you pay for fewer input **and** output tokens.

> **About this repository.** This is the public documentation, API reference and technical overview for Curtly. **Curtly itself is a closed-source hosted service** and its source code is not published here. Get an API key at **[curtly.dev](https://curtly.dev)**.

<!-- Architectural scope: comprehensive public documentation covering protocol schemas, gateway topologies, and security guarantees -->

---

## Table of contents

- [What Curtly does](#what-curtly-does)
- [Quickstart](#quickstart)
- [Two ways to integrate](#two-ways-to-integrate)
- [How it works](#how-it-works)
- [Documentation](#documentation)
- [Benchmarks (honest summary)](#benchmarks-honest-summary)
- [Supported models and tokenizers](#supported-models-and-tokenizers)
- [Security and privacy](#security-and-privacy)
- [FAQ](#faq)
- [License and status](#license-and-status)

## What Curtly does

<!-- Dual-stage token optimization: deterministic input pruning paired with output brevity governance -->
LLM bills scale with tokens, and much of what you send is not information: repeated instructions, boilerplate, license headers, ANSI escape codes from terminals, verbose JSON, pleasantries. Output tokens typically cost several times more than input tokens, so verbose answers are the more expensive half.

Curtly runs two stages:

| Stage | What happens | Where it saves |
|---|---|---|
| **1. Input compression** | Strips filler and redundancy from prompts, RAG chunks and agent context while *vaulting* code, JSON, SQL, URLs and template variables so they are never touched (the [Safe Vault](docs/safe-vault.md)). | Input tokens |
| **2. Output Brevity Governor** | Adds a concise-answer directive so the model skips greetings, apologies and repeated summaries. Levels: `lite`, `full`, `ultra`, `off`. | Output tokens |

<!-- Two integration paths: standalone /compress API or drop-in OpenAI-compatible proxy -->
## Quickstart

<!-- Standalone compression workflow: decouples prompt optimization from downstream LLM transport -->
### Option A — Compression API (you call your LLM yourself)

```bash
curl -X POST https://curtly.dev/api/v1/compress \
  -H "Authorization: Bearer $CURTLY_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{
    "prompt": "You are a customer support agent. Please make sure that you always greet the customer warmly and never issue refunds above $50.",
    "mode": "balanced"
  }'
```

The response contains the compressed text, token counts before and after, the tokenizer used, latency, and an integrity flag. See the [`/v1/compress` reference](docs/api-reference/compress.md).

<!-- Zero-code-change gateway: routes standard OpenAI SDK traffic through Curtly compression -->
### Option B — Drop-in OpenAI-compatible proxy

```python
from openai import OpenAI

client = OpenAI(
    base_url="https://curtly.dev/api/v1",
    api_key="ctly_live_...",  # your Curtly key
)

resp = client.chat.completions.create(
    model="gpt-4o",
    messages=[{"role": "user", "content": "Explain this stack trace ..."}],
    extra_headers={"X-Curtly-Mode": "balanced"},
)
```

Curtly compresses the messages, forwards the request to your configured upstream provider, and streams the answer back. See the [`/v1/chat/completions` reference](docs/api-reference/chat-completions.md) and [integration examples](docs/integrations.md).

<!-- Integration architecture: choose direct endpoint for standalone token metrics or proxy for zero-code-change drop-in -->
## Two ways to integrate

| | `POST /api/v1/compress` | `POST /api/v1/chat/completions` |
|---|---|---|
| Use when | You want compressed text back and will call the model yourself | You want a transparent proxy in front of an OpenAI-compatible client |
| Returns | Compressed prompt + stats | Normal chat-completion response (streaming supported) |
| Upstream provider | Not involved | OpenRouter, OpenAI, Anthropic, Groq or a custom OpenAI-compatible base URL (bring your own key) |
| Output brevity | Returns a directive you can append | Injected for you |

## How it works

<!-- End-to-end request lifecycle from HTTPS ingress through Safe Vault restoration and upstream dispatch -->
```mermaid
flowchart LR
    A[Client / SDK / agent] -->|HTTPS| B[Auth, quota and rate limit]
    B --> C[Agent-noise cleaner<br/>ANSI, progress bars, diff noise]
    C --> D[Safe Vault<br/>lock code, JSON, SQL, URLs, variables]
    D --> E[Compression pass<br/>deterministic, optional AI-assisted]
    E --> F[Vault restore + integrity check]
    F --> G[Output Brevity Governor]
    G --> H[Upstream LLM provider]
```

The design goal is *lossless where it matters*: anything structural is locked away before text compression runs and restored byte-for-byte afterwards. Read the full [architecture overview](docs/how-it-works.md).

<!-- Complete technical reference index covering architecture, Vault, APIs, and security -->
## Documentation

| Topic | Link |
|---|---|
| Architecture and pipeline | [docs/how-it-works.md](docs/how-it-works.md) |
| Safe Vault (syntax protection) | [docs/safe-vault.md](docs/safe-vault.md) |
| Compression modes | [docs/compression-modes.md](docs/compression-modes.md) |
| Authentication and API keys | [docs/api-reference/authentication.md](docs/api-reference/authentication.md) |
| `POST /api/v1/compress` | [docs/api-reference/compress.md](docs/api-reference/compress.md) |
| `POST /api/v1/chat/completions` | [docs/api-reference/chat-completions.md](docs/api-reference/chat-completions.md) |
| `GET /api/v1/models` | [docs/api-reference/models.md](docs/api-reference/models.md) |
| Errors, quotas and rate limits | [docs/api-reference/errors-and-limits.md](docs/api-reference/errors-and-limits.md) |
| Integrations (OpenAI SDK, Node, LangChain, cURL) | [docs/integrations.md](docs/integrations.md) |
| Benchmarks and methodology | [docs/benchmarks.md](docs/benchmarks.md) |
| Models and tokenizers | [docs/models-and-tokenizers.md](docs/models-and-tokenizers.md) |
| Security and privacy | [docs/security-and-privacy.md](docs/security-and-privacy.md) |
| FAQ | [docs/faq.md](docs/faq.md) |
| Machine-readable spec | [openapi.yaml](openapi.yaml) · [llms.txt](llms.txt) |

## Benchmarks (honest summary)

<!-- Empirical benchmark summary highlighting content-type variance and zero-gain edge cases -->
Measured results from Curtly's own live benchmark runs (September 2026, upstream model `cohere/north-mini-code:free` via OpenRouter). Savings depend heavily on the prompt: verbose prose compresses a lot, dense code and JSON compress little by design.

| Workload type | Typical input-token reduction |
|---|---|
| RAG / documentation context | 20% – 90% |
| Customer-support threads, email boilerplate | 15% – 89% |
| Agent context with terminal noise | 20% – 79% |
| Dense code and structured JSON | 0% – 25% (protected on purpose) |

Output brevity cut completion tokens by **70.1%** across a 6-workload run, but on prompts with little redundancy the *input* side saved nothing. Full tables, including the cases where Curtly did not help, are in [docs/benchmarks.md](docs/benchmarks.md). Please measure on your own traffic before relying on any number.

## Supported models and tokenizers

<!-- Billing-unit accuracy: token savings are measured in each target model's native BPE/SentencePiece family -->
Token counts use the tokenizer family that matches your target model (OpenAI `o200k_base`, Claude BPE, DeepSeek/Llama 128k, Gemini SentencePiece, Qwen, GLM and more), so savings are reported in the units you are billed in. See [docs/models-and-tokenizers.md](docs/models-and-tokenizers.md).

## Security and privacy

<!-- Zero-retention processing model: volatile memory execution and SHA-256 credential hashing -->
- Prompt and response text is processed in memory; usage logs store token counts and latency, not prompt content.
- API keys are stored as SHA-256 hashes and support scopes and expiry.
- Your upstream provider key is used per request and is not persisted when sent inline.

Details and honest limits: [docs/security-and-privacy.md](docs/security-and-privacy.md).

## FAQ

<!-- Concise answers on hosting model, Safe Vault guarantees, and SDK compatibility -->
**What is Curtly?**
A hosted LLM prompt compression API and OpenAI-compatible proxy that reduces input and output token usage.

**Is Curtly open source?**
No. This repository is documentation only. The service is proprietary and hosted at [curtly.dev](https://curtly.dev).

<!-- Structural safety guarantee backed by per-response integrity audit flags -->
**Will compression break my code or JSON?**
Code blocks, inline code, JSON, SQL, URLs and template variables are locked in the Safe Vault before compression and restored afterwards, with an integrity check on every response. See [Safe Vault](docs/safe-vault.md).

<!-- Base-URL swap compatibility with official Python and TypeScript OpenAI SDKs -->
**Does it work with the OpenAI SDK?**
Yes. Point `base_url` at `https://curtly.dev/api/v1` and use your Curtly key. See [integrations](docs/integrations.md).

**How much will I save?**
It depends on your prompts. See the [benchmarks](docs/benchmarks.md) for the full range, including cases with no input savings. More answers in the [FAQ](docs/faq.md).

## License and status

<!-- Licensing boundary: CC BY 4.0 covers documentation assets only; runtime service remains proprietary -->
Documentation in this repository is licensed under [CC BY 4.0](LICENSE). The Curtly software and service are **not** covered by that license and remain proprietary. If you cite this project, see [CITATION.cff](CITATION.cff).

**Keywords:** LLM prompt compression, token optimization, reduce OpenAI API cost, reduce Claude API cost, prompt compression API, context compression, RAG context compression, LLM gateway, OpenAI-compatible proxy, token counter, output token reduction, AI agent context pruning.

<!-- update: v1 -->
<!-- update: v2 -->
<!-- sync: 2026-10-08-r1 -->
<!-- sync: 2026-10-08-r2 -->
<!-- sync: 2026-10-08-r3 -->
<!-- sync: 2026-10-09-1 -->
<!-- sync: 2026-10-09-2 -->
<!-- sync: 2026-10-09-3 -->
<!-- sync: 2026-10-10-1 -->
<!-- sync: 2026-10-10-2 -->
<!-- sync: 2026-10-10-3 -->
<!-- sync: 2026-10-10-4 -->
<!-- sync: 2026-10-11-1 -->
<!-- sync: 2026-10-11-2 -->
<!-- sync: 2026-10-11-3 -->
<!-- sync: 2026-10-12-1 -->
<!-- sync: 2026-10-12-2 -->
<!-- sync: 2026-10-12-3 -->
<!-- sync: 2026-10-13-1 -->
<!-- sync: 2026-10-13-2 -->
<!-- sync: 2026-10-14-1 -->
<!-- sync: 2026-10-14-2 -->
<!-- sync: 2026-10-14-3 -->
<!-- sync: 2026-10-15-1 -->
<!-- sync: 2026-10-15-2 -->
<!-- sync: 2026-10-15-3 -->
<!-- sync: 2026-10-15-4 -->
<!-- sync: 2026-10-15-5 -->
<!-- sync: 2026-10-15-6 -->
<!-- sync: 2026-10-15-7 -->
<!-- sync: 2026-10-15-8 -->
<!-- sync: 2026-10-15-9 -->
<!-- sync: 2026-10-15-10 -->
<!-- sync: 2026-10-15-11 -->
<!-- sync: 2026-10-15-12 -->
<!-- sync: 2026-10-15-13 -->
<!-- sync: 2026-10-16-1 -->
<!-- sync: 2026-10-16-2 -->
<!-- sync: 2026-10-16-3 -->
<!-- sync: 2026-10-16-4 -->
<!-- sync: 2026-10-16-5 -->
<!-- sync: 2026-10-16-6 -->
<!-- sync: 2026-10-16-7 -->
<!-- sync: 2026-10-16-8 -->
<!-- sync: 2026-10-16-9 -->
<!-- sync: 2026-10-16-10 -->
<!-- sync: 2026-10-16-11 -->
<!-- sync: 2026-10-16-12 -->
<!-- sync: 2026-10-16-13 -->
<!-- sync: 2026-10-16-14 -->
<!-- sync: 2026-10-16-15 -->
<!-- sync: 2026-10-16-16 -->
<!-- sync: 2026-10-16-17 -->
<!-- sync: 2026-10-16-18 -->
<!-- sync: 2026-10-17-1 -->
<!-- sync: 2026-10-17-2 -->
<!-- sync: 2026-10-17-3 -->
<!-- sync: 2026-10-17-4 -->
<!-- sync: 2026-10-19-1 -->
<!-- sync: 2026-10-19-2 -->
<!-- sync: 2026-10-19-3 -->
<!-- sync: 2026-10-19-4 -->
<!-- sync: 2026-10-22-1 -->
<!-- sync: 2026-10-22-2 -->
<!-- sync: 2026-10-22-3 -->
<!-- sync: 2026-10-22-4 -->
<!-- sync: 2026-10-23-1 -->
<!-- sync: 2026-10-23-2 -->
<!-- sync: 2026-10-23-3 -->
<!-- sync: 2026-10-23-4 -->
<!-- sync: 2026-10-27-1 -->
<!-- sync: 2026-10-27-2 -->
<!-- sync: 2026-10-27-3 -->
<!-- sync: 2026-10-27-4 -->
<!-- sync: 2026-10-27-5 -->
<!-- sync: 2026-10-27-6 -->
<!-- sync: 2026-10-28-1 -->
<!-- sync: 2026-10-28-2 -->
<!-- sync: 2026-10-28-3 -->
<!-- sync: 2026-10-28-4 -->
<!-- sync: 2026-10-29-1 -->
<!-- sync: 2026-10-29-2 -->
<!-- sync: 2026-10-29-3 -->
<!-- sync: 2026-10-29-4 -->
<!-- sync: 2026-10-31-1 -->
<!-- sync: 2026-10-31-2 -->
<!-- sync: 2026-10-31-3 -->
<!-- sync: 2026-10-31-4 -->
<!-- sync: 2026-11-01-1 -->
<!-- sync: 2026-11-01-2 -->
<!-- sync: 2026-11-01-3 -->
<!-- sync: 2026-11-01-4 -->
<!-- sync: 2026-11-01-5 -->
<!-- sync: 2026-11-01-6 -->
<!-- sync: 2026-11-01-7 -->
<!-- sync: 2026-11-01-8 -->
<!-- sync: 2026-11-02-1 -->
<!-- sync: 2026-11-02-2 -->
<!-- sync: 2026-11-02-3 -->
<!-- sync: 2026-11-02-4 -->
<!-- sync: 2026-11-03-1 -->
<!-- sync: 2026-11-03-2 -->
<!-- sync: 2026-11-03-3 -->
<!-- sync: 2026-11-03-4 -->
<!-- sync: 2026-11-03-extra-1 -->
<!-- sync: 2026-11-03-extra-2 -->
<!-- sync: 2026-11-03-extra-3 -->
<!-- sync: 2026-11-03-extra-4 -->
<!-- sync: 2026-11-03-extra-5 -->
<!-- sync: 2026-11-03-extra-6 -->
<!-- sync: 2026-11-06-1 -->
<!-- sync: 2026-11-06-2 -->
<!-- sync: 2026-11-06-3 -->
<!-- sync: 2026-11-06-4 -->
<!-- sync: 2026-11-06-5 -->
<!-- sync: 2026-11-06-6 -->
<!-- sync: 2026-11-06-7 -->
<!-- sync: 2026-11-06-8 -->
