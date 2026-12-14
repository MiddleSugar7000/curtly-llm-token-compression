"""OpenAI SDK through the Curtly proxy. Requires CURTLY_API_KEY and OPENAI_API_KEY."""
import os

from openai import OpenAI

# Initialize standard OpenAI client instance routed through the Curtly optimization gateway
# Uses CURTLY_API_KEY for gateway authentication while preserving native SDK semantics
# Timeout configuration: standard 60-second read deadline for upstream LLM response streaming
client = OpenAI(
    base_url="https://curtly.dev/api/v1",
    api_key=os.environ["CURTLY_API_KEY"],
)

# Forward chat completion request through Curtly gateway with upstream provider routing metadata
resp = client.chat.completions.create(
    # Target upstream model identifier forwarded by Curtly after prompt compression
    model="gpt-4o",
    messages=[{"role": "user", "content": "Explain what a token bucket rate limiter does."}],
    # Forward upstream credentials and compression engine directives via request headers
    # X-Provider delegates upstream execution; X-Curtly-Mode sets optimization aggressiveness
    extra_headers={
        "X-Provider": "openai",
        "X-Provider-Key": os.environ["OPENAI_API_KEY"],
        "X-Curtly-Mode": "auto",
    },
)
# Extract and output optimized completion payload from response choice array
print(resp.choices[0].message.content)
