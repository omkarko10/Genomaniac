
import os
import json
import time
import random
import urllib.request
import urllib.error

from pathlib import Path
from dotenv import load_dotenv


# Project configuration
PROJECT_ROOT = Path(__file__).resolve().parent.parent

load_dotenv(PROJECT_ROOT / ".env")


def generate_response(prompt, max_retries=3):
    """Use the local environment for CLI requests."""
    return generate_response_with_key(
        prompt,
        api_key=os.getenv("GEMINI_API_KEY", ""),
        model=os.getenv("LLM_MODEL", ""),
        max_retries=max_retries,
    )


def generate_response_with_key(prompt, *, api_key, model, max_retries=3):
    """Use only the supplied credentials for this request."""
    api_key = api_key.strip() if isinstance(api_key, str) else ""
    model = model.strip() if isinstance(model, str) else ""
    if api_key and not all(33 <= ord(c) <= 126 for c in api_key):
        raise ValueError("Invalid Gemini API key format.")

    # Validate configuration
    if not api_key:
        raise ValueError("Gemini API key is missing.")

    if not model:
        raise ValueError("LLM model is missing.")

    if not isinstance(prompt, str) or not prompt.strip():
        raise ValueError("Prompt cannot be empty.")

    # Construct endpoint
    url = (
        "https://generativelanguage.googleapis.com/"
        f"v1beta/models/{model}:generateContent"
    )

    # Construct request payload
    payload = {
        "contents": [
            {
                "parts": [
                    {"text": prompt}
                ]
            }
        ]
    }

    request = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST"
    )

    request.add_unredirected_header("x-goog-api-key", api_key)

    # Execute request with bounded retries
    for attempt in range(max_retries + 1):

        try:
            with urllib.request.urlopen(
                request, timeout=60
            ) as response:

                result = json.load(response)

                answers = [
                    part["text"]
                    for candidate in result.get("candidates", [])
                    for part in candidate.get(
                        "content", {}
                    ).get("parts", [])
                    if "text" in part
                    and not part.get("thought", False)
                ]

                if not answers:
                    raise RuntimeError(
                        "No generated text returned."
                    )

                usage = result.get("usageMetadata", {})

                return {
                    "provider": "gemini",
                    "model": model,
                    "response": "\n".join(answers),
                    "input_tokens": usage.get("promptTokenCount"),
                    "output_tokens": usage.get(
                        "candidatesTokenCount"
                    ),
                    "total_tokens": usage.get("totalTokenCount")
                }

        except urllib.error.HTTPError as error:

            status = error.code

            if status in (500, 502, 503, 504) \
                    and attempt < max_retries:

                error.close()

                delay = 2 ** (attempt + 1)
                delay += random.uniform(0, 1)

                print(
                    f"HTTP {status}. "
                    f"Retrying in {delay:.1f} seconds..."
                )

                time.sleep(delay)

            else:
                details = error.read().decode(
                    "utf-8", errors="replace"
                )

                error.close()

                details = details.replace(
                    api_key, "[REDACTED]"
                )

                raise RuntimeError(
                    f"Gemini API error {status}: {details}"
                ) from None

        except (urllib.error.URLError, TimeoutError):
            raise RuntimeError(
                "Unable to connect to Gemini API."
            ) from None
