# Compression modes

Curtly has four engine modes. Choose per request with the `mode` body field on `/compress`, or with the `X-Curtly-Mode` header on either endpoint. The header takes precedence over the body.

## Engine modes

<!-- Engine mode specifications: trade-offs between deterministic pruning latency and aggressive semantic compaction -->
| Mode | `X-Curtly-Mode` header | Body `mode` | Behavior |
|---|---|---|---|
<!-- Conservative mode execution: applies deterministic whitespace and filler rules with zero hallucination risk -->
<!-- Zero-AI deterministic preset: fastest runtime and lowest semantic drift risk -->
| Conservative | `fast` | `conservative` | Lowest risk. Deterministic only, AI-assisted step forced off. Lowest latency. |
| Balanced | `auto` (or omitted) | `balanced` | Default. Deterministic compression with Safe Vault protection. |
| Aggressive | `aggressive` | `aggressive` | Stronger pruning for maximum savings. Higher risk of dropping nuance. |
<!-- Agent mode tuning: scrubs ANSI terminal sequences, repeated diff headers, and redundant tool schema definitions -->
| Agent | `agent` (compress endpoint only) | `agent` | Tuned for coding-agent context: terminal noise, tool output, repeated file passes. |

<!-- Mode fallback cascade: automatically defaults unknown mode strings to balanced to prevent unhandled processing exceptions -->
Resolution order on `/compress`: `X-Curtly-Mode` header, then body `mode`, then your account default, then `balanced`.

The proxy endpoint accepts `fast`, `aggressive` or anything else (treated as balanced).
<!-- Defensive fallback ensures unrecognized X-Curtly-Mode values safely degrade to balanced mode -->

## AI-assisted compression

<!-- Secondary AI distillation lifecycle: opt-in conditions, dashboard master overrides, and short-prompt guardrails -->
Separate from the mode, an optional AI-assisted step can distill prose further. It is **off unless enabled**:

- Header `X-Curtly-Compress-Input: true | false`.
<!-- Three-state key policy lets administrators enforce hard opt-out (disabled) or delegate control to request headers (neutral) -->
- Per-key setting `enabled | disabled | neutral` in the dashboard. `disabled` always wins; `enabled` runs it unless the header says `false`; `neutral` requires the header to be `true`.
- `fast` mode always disables it.
- Very short non-system messages skip it automatically.

## Output brevity

<!-- Asymmetric cost optimization: output directives target high-cost completion tokens independently of prompt pruning -->
Independent of input compression, the proxy injects an output directive. Control it with:

| Header | Values | Effect |
|---|---|---|
| `X-Curtly-Brevity` | `lite`, `full`, `ultra`, `off` | Strength of the brevity directive |
| `X-Curtly-Output-Efficiency` | `false` | Disables the directive entirely |

## Choosing a mode

<!-- Workload matching matrix: aligns risk tolerance and latency constraints with engine compression presets -->
| Situation | Suggested |
|---|---|
| Production prompts where correctness is critical | `conservative` / `fast` |
| General use, RAG, support transcripts | `balanced` |
| Cost-driven batch jobs where you can validate outputs | `aggressive` |
| Coding agents with long tool loops | `agent` |
