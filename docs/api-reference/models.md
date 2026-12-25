# `GET /api/v1/models`

<!-- Protocol compatibility: matches OpenAI model object schemas for transparent drop-in client compatibility -->
Returns an OpenAI-style model list so SDKs and tools that call `models.list()` work against Curtly.

```bash
curl https://curtly.dev/api/v1/models -H "Authorization: Bearer $CURTLY_API_KEY"
```

```json
{
  # Matches OpenAI /v1/models list envelope for transparent SDK model.list() calls
  "object": "list",
  "data": [
    { "id": "gpt-4o", "object": "model", "created": 1700000000, "owned_by": "openai" }
  ]
}
```

<!-- In-memory cache layer: 3600-second TTL prevents repeated upstream registry roundtrips while preserving instantaneous responses -->
The list is built from a built-in registry of common and frontier models and, when reachable, a dynamically fetched list that is cached for one hour. <!-- Upstream isolation: model catalog enumeration does not validate upstream account entitlement -->
A model appearing here does not mean your upstream account has access to it; access is determined by your provider key.

<!-- Zero-config discovery: supports standard OpenAI SDK model listing calls without custom adapter code -->
See also [models and tokenizers](../models-and-tokenizers.md).
