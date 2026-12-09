"""LLM provider selection for trip-planner."""

from __future__ import annotations

import os

# agentic-create: llm-imports:start
from langchain_google_genai import ChatGoogleGenerativeAI
from pydantic import SecretStr

# agentic-create: llm-imports:end
from langchain_core.language_models import BaseChatModel

# agentic-create: llm-builder:start
MODEL = "gemini-2.5-pro"


def build_llm(temperature: float = 0) -> BaseChatModel:
    api_key = os.environ.get("LLM_API_KEY", "")
    if not api_key:
        raise RuntimeError("LLM_API_KEY is missing; add it to .env or project secrets")
    return ChatGoogleGenerativeAI(
        model=MODEL,
        api_key=SecretStr(api_key),
        temperature=temperature,
        max_output_tokens=4096,
    )


# agentic-create: llm-builder:end
