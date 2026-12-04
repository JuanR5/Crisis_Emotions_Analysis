"""One small adapter per LLM provider, all with the same interface.

    adapter = make_adapter(provider, model, api_key_env=None, base_url=None, effort=None, json_mode=False)
    result = adapter.label(system, user, schema)
    # -> {"text": raw JSON answer, "stop_reason": str, "request_id": str|None,
    #     "usage": {"input": int, "output": int, "cache_read": int, "cache_write": int}}
    adapter.is_fatal(exc)  # True for errors that will fail on every item (bad key, unknown model, bad request)

Each SDK is imported only when its provider is used, so install just the one you need.
To add a provider: write a class with label() and is_fatal(), and register it in PROVIDERS.
"""
import os

# Claude models that accept the server-side refusal fallback (beta server-side-fallback-2026-07-01).
ANTHROPIC_FALLBACK_MODELS = {"claude-fable-5-2", "claude-fable-5-1", "claude-opus-5-5", "claude-opus-5",
                             "claude-sonnet-5-5"}


def _need(module, pip_name):
    raise SystemExit(f"provider needs the '{module}' package: pip install {pip_name}")


def _key(env_name, required=True):
    key = os.environ.get(env_name)
    if not key and required:
        raise SystemExit(f"no API key: set {env_name} (in your shell or in llm_test/.env), "
                         f"or pass --api-key-env NAME_OF_YOUR_VARIABLE")
    return key


class AnthropicAdapter:
    default_model = "claude-opus-5-5"
    default_env = "ANTHROPIC_API_KEY"
    default_effort = "low"  # classification rarely needs more; Claude Opus 5.5 would default to medium

    def __init__(self, model, api_key_env=None, base_url=None, effort=None, json_mode=False):
        try:
            import anthropic
        except ImportError:
            _need("anthropic", "anthropic")
        self.sdk, self.model, self.effort = anthropic, model, effort
        # No env var -> the zero-arg client also finds an `ant auth login` profile.
        key = os.environ.get(api_key_env or self.default_env)
        kwargs = {"api_key": key} if key else {}
        if base_url:
            kwargs["base_url"] = base_url
        self.client = anthropic.Anthropic(**kwargs)

    def label(self, system, user, schema):
        output_config = {"format": {"type": "json_schema", "schema": schema}}
        if self.effort:
            output_config["effort"] = self.effort
        params = dict(
            model=self.model,
            max_tokens=8000,
            system=[{"type": "text", "text": system, "cache_control": {"type": "ephemeral"}}],
            messages=[{"role": "user", "content": user}],
            output_config=output_config,
        )
        if self.model in ANTHROPIC_FALLBACK_MODELS:
            # On a policy refusal the API re-runs the request on a fallback model inside the same call.
            msg = self.client.beta.messages.create(**params, betas=["server-side-fallback-2026-07-01"],
                                                   fallbacks="default")
        else:
            msg = self.client.messages.create(**params)
        u = msg.usage
        return {
            "text": next((b.text for b in msg.content if b.type == "text"), ""),
            "stop_reason": msg.stop_reason,
            "request_id": getattr(msg, "_request_id", None),
            "served_by": msg.model,
            "usage": {"input": u.input_tokens or 0, "output": u.output_tokens or 0,
                      "cache_read": getattr(u, "cache_read_input_tokens", 0) or 0,
                      "cache_write": getattr(u, "cache_creation_input_tokens", 0) or 0},
        }

    def is_fatal(self, exc):
        s = self.sdk
        return isinstance(exc, (s.AuthenticationError, s.PermissionDeniedError, s.NotFoundError, s.BadRequestError))


class OpenAIAdapter:
    """OpenAI, and any OpenAI-compatible endpoint via --base-url (Mistral, DeepSeek, Together, Groq,
    OpenRouter, local Ollama / vLLM / LM Studio)."""
    default_model = None  # always pass --model
    default_env = "OPENAI_API_KEY"
    default_effort = None

    def __init__(self, model, api_key_env=None, base_url=None, effort=None, json_mode=False):
        try:
            import openai
        except ImportError:
            _need("openai", "openai")
        # Local servers usually ignore the key, but the SDK wants one.
        key = _key(api_key_env or self.default_env, required=not base_url) or "not-needed"
        self.sdk, self.model, self.effort, self.json_mode = openai, model, effort, json_mode
        self.client = openai.OpenAI(api_key=key, base_url=base_url) if base_url else openai.OpenAI(api_key=key)

    def label(self, system, user, schema):
        if self.json_mode:  # for servers without JSON-schema support; labels are still validated afterwards
            fmt = {"type": "json_object"}
        else:
            fmt = {"type": "json_schema", "json_schema": {"name": "label", "strict": True, "schema": schema}}
        params = dict(model=self.model, response_format=fmt,
                      messages=[{"role": "system", "content": system}, {"role": "user", "content": user}])
        if self.effort:
            params["reasoning_effort"] = self.effort
        resp = self.client.chat.completions.create(**params)
        u, choice = resp.usage, resp.choices[0]
        details = getattr(u, "prompt_tokens_details", None) if u else None
        cached = getattr(details, "cached_tokens", 0) or 0
        return {
            "text": choice.message.content or "",
            "stop_reason": choice.finish_reason,
            "request_id": getattr(resp, "_request_id", None),
            "served_by": resp.model,
            # "input" = uncached input tokens (prompt_tokens includes the cached ones), as on Anthropic
            "usage": {"input": (getattr(u, "prompt_tokens", 0) or 0) - cached,
                      "output": getattr(u, "completion_tokens", 0) or 0, "cache_read": cached, "cache_write": 0},
        }

    def is_fatal(self, exc):
        s = self.sdk
        return isinstance(exc, (s.AuthenticationError, s.PermissionDeniedError, s.NotFoundError, s.BadRequestError))


class GoogleAdapter:
    default_model = None  # always pass --model
    default_env = "GEMINI_API_KEY"
    default_effort = None

    def __init__(self, model, api_key_env=None, base_url=None, effort=None, json_mode=False):
        try:
            from google import genai
            from google.genai import errors, types
        except ImportError:
            _need("google-genai", "google-genai")
        if effort:
            print("note: --effort is not used by the google provider")
        self.types, self.errors, self.model = types, errors, model
        self.client = genai.Client(api_key=_key(api_key_env or self.default_env))

    def label(self, system, user, schema):
        config = self.types.GenerateContentConfig(system_instruction=system, response_mime_type="application/json",
                                                  response_json_schema=schema)
        resp = self.client.models.generate_content(model=self.model, contents=user, config=config)
        u = resp.usage_metadata
        cached = getattr(u, "cached_content_token_count", 0) or 0
        cand = resp.candidates[0] if resp.candidates else None
        return {
            "text": resp.text or "",
            "stop_reason": str(cand.finish_reason) if cand else "no_candidate",
            "request_id": getattr(resp, "response_id", None),
            "served_by": getattr(resp, "model_version", None) or self.model,
            "usage": {"input": (getattr(u, "prompt_token_count", 0) or 0) - cached,
                      "output": (getattr(u, "candidates_token_count", 0) or 0)
                      + (getattr(u, "thoughts_token_count", 0) or 0),
                      "cache_read": cached, "cache_write": 0},
        }

    def is_fatal(self, exc):
        return isinstance(exc, self.errors.ClientError) and getattr(exc, "code", None) in (400, 401, 403, 404)


PROVIDERS = {"anthropic": AnthropicAdapter, "openai": OpenAIAdapter, "google": GoogleAdapter}


def make_adapter(provider, model=None, api_key_env=None, base_url=None, effort=None, json_mode=False):
    cls = PROVIDERS[provider]
    if not (model or cls.default_model):
        raise SystemExit(f"--model is required for --provider {provider} (e.g. the model id from the provider's docs)")
    if effort is None:
        effort = cls.default_effort
    elif effort == "none":
        effort = None
    return cls(model or cls.default_model, api_key_env=api_key_env, base_url=base_url, effort=effort,
               json_mode=json_mode)
