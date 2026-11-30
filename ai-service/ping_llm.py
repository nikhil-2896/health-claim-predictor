import sys
import time

import httpx

from app import config

DEFAULT_MODELS = [
    "gemini-3.8-flash",
    "gemini-3.7-flash",
    "gemini-3.6-flash",
    "gemini-3.5-flash",
    "gemini-3.5-flash-lite",
    "gemini-3.1-flash-lite",
]

models = sys.argv[1:] or DEFAULT_MODELS
if not config.GEMINI_API_KEY:
    sys.exit("GEMINI_API_KEY is not set (check your .env file)")

body = {
    "contents": [{"role": "user", "parts": [{"text": 'Return {"ok": true} as JSON.'}]}],
    "generationConfig": {
        "responseMimeType": "application/json",
        "responseJsonSchema": {
            "type": "object",
            "properties": {"ok": {"type": "boolean"}},
            "required": ["ok"],
        },
    },
}

for model in models:
    url = f"{config.GEMINI_BASE_URL.rstrip('/')}/models/{model}:generateContent"
    try:
        response = httpx.post(
            url, json=body, headers={"x-goog-api-key": config.GEMINI_API_KEY}, timeout=60
        )
    except httpx.HTTPError as exc:
        print(f"{model}: network error ({exc.__class__.__name__})")
        continue

    if response.status_code == 200:
        print(f"{model}: OK")
    else:
        detail = " ".join(response.text.split())
        print(f"{model}: HTTP {response.status_code} {detail[:900]}")
    time.sleep(2)