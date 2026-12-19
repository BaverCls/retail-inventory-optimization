"""Shared Gemini structured-output provider."""

import os
import re
import time


class GeminiLLM:
    """Gemini through the google-genai SDK. Needs GEMINI_API_KEY (or GOOGLE_API_KEY)."""

    def __init__(self, model=None, *, attempts=5, timeout=None):
        from google import genai
        key = os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")
        if not key:
            raise RuntimeError("Set GEMINI_API_KEY first (Google AI Studio -> Get API key).")
        from google.genai import types
        self.attempts = attempts
        timeout_s = timeout or float(os.environ.get("GEMINI_TIMEOUT_S", "60"))      # a hung request is cut and retried
        self.client = genai.Client(api_key=key, http_options=types.HttpOptions(timeout=int(timeout_s * 1000)))
        self.model = model or os.environ.get("GEMINI_MODEL") or self.pick_model()
        self.thinking = os.environ.get("GEMINI_THINKING", "low").strip().lower() or None   # minimal/low/medium/high
        if self.thinking in ("none", "off", "default"):
            self.thinking = None
        self.calls = 0

    def pick_model(self):
        names = []
        for m in self.client.models.list():
            n = m.name.split("/")[-1]
            actions = getattr(m, "supported_actions", None) or []
            if "generateContent" in actions and "flash" in n and not re.search(r"image|tts|audio|live|embed", n):
                names.append(n)
        if not names:
            raise RuntimeError("No Gemini flash model found; set GEMINI_MODEL to a model name from Google AI Studio.")
        stable = [n for n in names if "preview" not in n and "exp" not in n] or names
        return sorted(stable, key=lambda n: [int(x) if x.isdigit() else 0 for x in re.findall(r"\d+", n)])[-1]

    def config(self, system, schema):
        from google.genai import types
        kw = dict(system_instruction=system, temperature=0.0, response_mime_type="application/json",
                  response_json_schema=schema.model_json_schema())
        if self.thinking:                                # short reasoning is enough for one SQL query: faster
            kw["thinking_config"] = types.ThinkingConfig(thinking_level=self.thinking.upper())
        return types.GenerateContentConfig(**kw)

    def json(self, system, user, schema):
        # A rejected thinking setting is retried without using up an attempt.
        for attempt in range(self.attempts + bool(self.thinking)):
            try:
                self.calls += 1
                r = self.client.models.generate_content(model=self.model, contents=user,
                                                        config=self.config(system, schema))
                return r.text
            except Exception as e:
                if self.thinking and re.search(r"thinking", str(e), re.I):   # model without thinking levels
                    self.thinking = None
                    continue
                msg = f"{type(e).__name__} {e}"
                if re.search(r"per ?day|PerDay", msg):              # daily quota: retrying today is useless
                    raise RuntimeError("Daily free-tier quota of this model is used up. Run again tomorrow with "
                                       "--resume, or set GEMINI_MODEL to another model.") from e
                transient = (r"429|RESOURCE_EXHAUSTED|500|502|503|504|UNAVAILABLE|INTERNAL|getaddrinfo|connect|"
                             r"timeout|timed out|disconnect|RemoteProtocol|ReadError|WriteError|reset")
                if attempt >= self.attempts - 1 or not re.search(transient, msg, re.I):
                    raise
                wait = 10 * (attempt + 1)
                print(f"   (temporary error: {type(e).__name__}; retrying in {wait} s)")
                time.sleep(wait)                         # rate limit or network error: wait and retry
