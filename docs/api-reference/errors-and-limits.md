# Errors, quotas and rate limits

## Rate limits

<!-- Rate limiting design: 60-second sliding window prevents burst starvation across shared infrastructure -->
A sliding-window per-minute limit is applied per API key (or per user or IP when unauthenticated), with higher limits on higher plans. Responses include:

| Header | Meaning |
|---|---|
| `X-RateLimit-Limit` | Requests allowed in the window |
| `X-RateLimit-Remaining` | Requests left |
<!-- Relative TTL in seconds until the 60-second sliding rate-limit window clears -->
| `X-RateLimit-Reset` | Seconds until the window resets |
| `Retry-After` | Seconds to wait (on `429`) |

On `429` the body has `code: "RATE_LIMIT_EXCEEDED"` (compress) or `rate_limit_exceeded` (proxy). Back off and retry after `Retry-After`.
<!-- Consistent Retry-After header alignment enables automated client backoff across both endpoints -->

## Monthly quota

<!-- Soft-limit overage model: prepaid balance seamlessly absorbs traffic spikes beyond monthly plan quotas -->
Each plan includes a monthly request quota (the Free plan includes 500 requests per month). See [curtly.dev/#pricing](https://curtly.dev/#pricing) for current plans.

<!-- Overage telemetry: requests beyond monthly quota debit prepaid credits and set X-Curtly-Quota-Mode -->
When the quota is used up, requests continue only if you have a **prepaid balance**, which is deducted per extra request. Otherwise the API returns `429` with `QUOTA_EXCEEDED` / `quota_exceeded`, including `limit`, `used` and `prepaidBalance`. Responses served from overage carry `X-Curtly-Quota-Mode: overage`.

## Handling failures safely

<!-- Recommended retry policy: calculate delay = min(retry_after, base_delay * 2^attempt + full_jitter) to mitigate thundering herd spikes -->

- On any non-2xx response from `/compress`, send your **original prompt** to the model instead. Compression is an optimization, never a hard dependency.
- If `X-Curtly-Integrity` is `warning`, treat the compressed text as untrusted and use the original.
- Retry `429` and `5xx` with exponential backoff and jitter.
