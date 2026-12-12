"""
models - One place that decides which model we talk to

Every lab imports get_model() from here, so no lab hard-codes a provider.

  GROQ_API_KEY in .env      ->  Groq answers
  GROQ_API_KEY left empty   ->  DeepSeek answers (needs DEEPSEEK_API_KEY)

To switch provider you only edit .env. You do not touch any code.
To change the model, edit the two names below.

You do not run this file. The labs import it.
"""

import os

from dotenv import load_dotenv

# override=True: the .env file in this folder always wins over keys saved in Windows settings.
load_dotenv(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env"), override=True)

GROQ_MODEL = "openai/gpt-oss-120b"      # an open model, hosted by Groq
DEEPSEEK_MODEL = "deepseek-chat"


def _find_secret_recursive(mapping, target_upper: str) -> str:
    """Search top-level and nested Streamlit secret tables case-insensitively."""
    for key, val in mapping.items():
        if isinstance(val, dict):
            nested = _find_secret_recursive(val, target_upper)
            if nested:
                return nested
        elif str(key).strip().upper() == target_upper and str(val).strip():
            return str(val).strip()
    return ""


def _get_secret_or_env(name: str) -> str:
    """Read a key from environment variables first, falling back to Streamlit secrets."""
    val = os.getenv(name, "").strip()
    if val:
        return val
    try:
        import streamlit as st
        secrets_dict = st.secrets.to_dict()
        return _find_secret_recursive(secrets_dict, name.upper())
    except Exception:
        pass
    return ""


def groq_key():
    return _get_secret_or_env("GROQ_API_KEY")


def deepseek_key():
    return _get_secret_or_env("DEEPSEEK_API_KEY")


def which_provider():
    """Return the name of the provider we will actually use."""
    if groq_key() != "":
        return "Groq"
    if deepseek_key() != "":
        return "DeepSeek"
    return "none"


def available_providers():
    """Return all configured providers in priority order."""
    providers = []
    if groq_key() != "":
        providers.append("Groq")
    if deepseek_key() != "":
        providers.append("DeepSeek")
    return providers


def get_model(temperature=0.0, max_tokens=500, provider=None, reasoning_room=700):
    """Return a chat model. Uses explicit provider if given, else Groq then DeepSeek."""
    chosen = provider or which_provider()
    if chosen == "Groq":
        from langchain_groq import ChatGroq
        # This model thinks before it answers, and the thinking counts towards max_tokens.
        # So we keep the thinking short and leave extra room, or the answer can come back empty.
        return ChatGroq(model=GROQ_MODEL, temperature=temperature, max_tokens=max_tokens + reasoning_room,
                        reasoning_effort="low", max_retries=8)
    if chosen == "DeepSeek":
        from langchain_deepseek import ChatDeepSeek
        return ChatDeepSeek(model=DEEPSEEK_MODEL, temperature=temperature, max_tokens=max_tokens)
    print("No model key found. Put GROQ_API_KEY in the .env file, then run 00_setup_check.py.")
    raise SystemExit()
