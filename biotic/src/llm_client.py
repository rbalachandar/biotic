"""
LLM Client for Bio-LLM

Supports multiple LLM backends:
- GLM-Flash (Zhipu AI) - Fast, cost-effective, concurrency=1
- OpenAI (GPT-4, etc.)
- Any OpenAI-compatible API

NOTE: GLM-4.7-Flash has concurrency limit of 1 - all requests are serial.
"""

import os
import sys
import time
import threading
import atexit
import httpx
from typing import Optional, List, Dict
from dataclasses import dataclass


@dataclass
class LLMMessage:
    """LLM message"""
    role: str
    content: str


@dataclass
class LLMResponse:
    """LLM response"""
    content: str
    model: str
    usage: Dict[str, int]


class LLMClient:
    """
    Unified LLM client supporting multiple backends.

    Supports GLM-Flash (Zhipu AI) with rate limiting for concurrency=1,
    OpenAI (GPT-4, etc.), and any OpenAI-compatible API.
    """

    # Class-level lock for GLM (concurrency=1)
    _glm_lock = threading.Lock()
    _last_glm_call = 0

    # Rate limit delay (configurable via GLM_RATE_LIMIT_DELAY env var)
    # Default: 3 seconds between calls
    # - Rate limit 1/sec: set GLM_RATE_LIMIT_DELAY=1.0
    # - Rate limit 1/min: set GLM_RATE_LIMIT_DELAY=60.0
    _glm_min_delay = float(os.getenv("GLM_RATE_LIMIT_DELAY", "3.0"))

    # Rate limit: 1 request per second for GLM-Flash
    # Increase this if you still get 429 errors: 5.0 = 1 req/5sec, 60.0 = 1 req/min

    def __init__(
        self,
        provider: str = None,
        api_key: str = None,
        model: str = None,
        base_url: str = None
    ):
        """
        Initialize LLM client.

        Args:
            provider: 'glm' (Zhipu), 'openai', or custom
            api_key: API key (reads from env if not provided)
            model: Model name
            base_url: Custom base URL for OpenAI-compatible APIs
        """
        self.provider = provider or os.getenv("LLM_PROVIDER", "glm")
        self.api_key = api_key or self._get_default_api_key()
        self.model = model or self._get_default_model()
        self.base_url = base_url or self._get_default_base_url()

        # Longer timeout for API calls
        self.client = httpx.Client(timeout=60.0)

        # Register cleanup on exit
        atexit.register(self.close)

    def _get_default_api_key(self) -> str:
        """Get default API key from environment"""
        if self.provider == "glm":
            return os.getenv("ZHIPU_API_KEY", "")
        elif self.provider == "openai":
            return os.getenv("OPENAI_API_KEY", "")
        return os.getenv("LLM_API_KEY", "")

    def _get_default_model(self) -> str:
        """Get default model for provider"""
        if self.provider == "glm":
            return os.getenv("GLM_MODEL", "glm-4.7-flash")
        elif self.provider == "openai":
            return os.getenv("OPENAI_MODEL", "gpt-4o-mini")
        return os.getenv("LLM_MODEL", "gpt-4o-mini")

    def _get_default_base_url(self) -> Optional[str]:
        """Get default base URL for provider"""
        if self.provider == "glm":
            return "https://api.z.ai/api/paas/v4"  # No trailing slash
        elif self.provider == "openai":
            return "https://api.openai.com/v1"
        return os.getenv("LLM_BASE_URL")

    def chat(
        self,
        messages: List[LLMMessage],
        temperature: float = 0.7,
        max_tokens: int = 2000,
        **kwargs
    ) -> LLMResponse:
        """
        Send chat completion request.

        Args:
            messages: List of message objects
            temperature: Sampling temperature
            max_tokens: Maximum tokens to generate
            **kwargs: Additional parameters

        Returns:
            LLMResponse with content and metadata
        """
        # Convert messages to dicts
        message_dicts = [
            {"role": m.role, "content": m.content}
            for m in messages
        ]

        if self.provider == "glm":
            return self._chat_glm(message_dicts, temperature, max_tokens, **kwargs)
        else:
            return self._chat_openai_compat(message_dicts, temperature, max_tokens, **kwargs)

    def _chat_glm(
        self,
        messages: List[Dict],
        temperature: float,
        max_tokens: int,
        **kwargs
    ) -> LLMResponse:
        """Chat with GLM (Zhipu AI) - with rate limiting and exponential backoff for 429 errors"""
        # Rate limiting: ensure serial processing with delays
        with LLMClient._glm_lock:
            max_retries = 3
            base_delay = 5.0  # Starting delay for 429 errors

            for attempt in range(max_retries):
                # Wait for minimum delay since last call
                now = time.time()
                time_since_last = now - LLMClient._last_glm_call
                if time_since_last < LLMClient._glm_min_delay:
                    time.sleep(LLMClient._glm_min_delay - time_since_last)

                url = f"{self.base_url}/chat/completions"

                headers = {
                    "Authorization": f"Bearer {self.api_key}",
                    "Content-Type": "application/json"
                }

                payload = {
                    "model": self.model,
                    "messages": messages,
                    "temperature": temperature,
                    "max_tokens": max_tokens,
                    **kwargs
                }

                response = self.client.post(url, headers=headers, json=payload)

                # Handle rate limiting (429) with exponential backoff
                if response.status_code == 429:
                    if attempt < max_retries - 1:
                        # Exponential backoff: 5s, 10s, 20s
                        delay = base_delay * (2 ** attempt)
                        print(f"[Rate Limit] 429 error - waiting {delay}s before retry...")
                        time.sleep(delay)
                        continue
                    else:
                        raise Exception(f"Rate limit exceeded after {max_retries} retries")

                response.raise_for_status()
                data = response.json()

                # Update last call time only on success
                LLMClient._last_glm_call = time.time()

                return LLMResponse(
                    content=data["choices"][0]["message"]["content"],
                    model=data.get("model", self.model),
                    usage=data.get("usage", {})
                )

    def _chat_openai_compat(
        self,
        messages: List[Dict],
        temperature: float,
        max_tokens: int,
        **kwargs
    ) -> LLMResponse:
        """Chat with OpenAI-compatible API"""
        url = f"{self.base_url}/chat/completions"

        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }

        payload = {
            "model": self.model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
            **kwargs
        }

        response = self.client.post(url, headers=headers, json=payload)
        response.raise_for_status()

        data = response.json()

        return LLMResponse(
            content=data["choices"][0]["message"]["content"],
            model=data.get("model", self.model),
            usage=data.get("usage", {})
        )

    def query(self, prompt: str, context: str = "", system_prompt: str = "") -> str:
        """
        Simple query interface.

        Args:
            prompt: The user question/prompt
            context: Optional context (as system message)
            system_prompt: Optional system prompt (overrides context)

        Returns:
            Response text
        """
        messages = []

        # Use explicit system_prompt if provided, otherwise use context
        sys_msg = system_prompt if system_prompt else (f"Context: {context}" if context else "")
        if sys_msg:
            messages.append(LLMMessage(role="system", content=sys_msg))

        messages.append(LLMMessage(role="user", content=prompt))

        response = self.chat(messages)
        return response.content

    def query_with_system(self, user_prompt: str, system_prompt: str) -> str:
        """
        Query with explicit system and user prompts.

        Args:
            user_prompt: The user message
            system_prompt: The system message (persists across calls)

        Returns:
            Response text
        """
        messages = [
            LLMMessage(role="system", content=system_prompt),
            LLMMessage(role="user", content=user_prompt)
        ]

        response = self.chat(messages)
        return response.content

    def close(self):
        """Close the HTTP client"""
        self.client.close()

    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.close()


def create_llm_client(**kwargs) -> LLMClient:
    """
    Factory function to create LLM client.

    Reads configuration from environment variables:
    - LLM_PROVIDER: glm, openai, or custom
    - ZHIPU_API_KEY: API key for Zhipu AI
    - OPENAI_API_KEY: API key for OpenAI
    - GLM_MODEL: Model name (default: glm-4-flash)
    - LLM_MODEL: Default model name
    - LLM_BASE_URL: Custom base URL

    Returns:
        Configured LLMClient instance
    """
    return LLMClient(**kwargs)


if __name__ == "__main__":
    # Test the LLM client
    import sys

    print("Testing LLM Client...")
    print(f"Provider: {os.getenv('LLM_PROVIDER', 'glm')}")
    print(f"Model: {os.getenv('GLM_MODEL', 'glm-4-flash')}")

    client = create_llm_client()

    # Test simple query
    print("\n--- Test Query ---")
    response = client.query("What is quantum computing?")
    print(f"Response: {response[:200]}...")

    client.close()
