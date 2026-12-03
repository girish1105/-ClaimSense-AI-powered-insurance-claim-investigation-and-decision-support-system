import logging
import os
import time

import httpx
import ollama

from src.models.ai_analysis import StructuredAIAnalysis
from src.services.ai_output_validator import AIOutputValidator


logger = logging.getLogger(__name__)


class OllamaServiceError(RuntimeError):
    pass


class OllamaRateLimitError(OllamaServiceError):
    pass


class OllamaService:

    DEFAULT_MODEL_NAME = "qwen2.5:3b"

    def __init__(
        self,
        client=None,
        sleep=time.sleep,
        ai_validator=None,
    ):
        self.MODEL_NAME = os.getenv(
            "OLLAMA_MODEL",
            self.DEFAULT_MODEL_NAME,
        )
        self.HOST = os.getenv(
            "OLLAMA_HOST",
            "http://localhost:11434",
        )
        self.TEMPERATURE = self._env_float(
            "OLLAMA_TEMPERATURE",
            0.2,
        )
        self.MAX_TOKENS = self._env_int(
            "OLLAMA_MAX_TOKENS",
            512,
        )
        self.TIMEOUT = self._env_float(
            "OLLAMA_TIMEOUT",
            30.0,
        )
        self.MAX_RETRIES = max(
            0,
            self._env_int("OLLAMA_MAX_RETRIES", 2),
        )
        self._sleep = sleep
        self._ai_validator = ai_validator or AIOutputValidator()
        self._client = client or ollama.Client(
            host=self.HOST,
            timeout=self.TIMEOUT,
        )

    def _env_float(self, name: str, default: float) -> float:
        try:
            return float(os.getenv(name, str(default)))
        except ValueError:
            return default

    def _env_int(self, name: str, default: int) -> int:
        try:
            return int(os.getenv(name, str(default)))
        except ValueError:
            return default

    def generate(self, prompt: str) -> str:
        response = self._generate_response(prompt)
        return self._extract_content(response)

    def generate_structured(
        self,
        prompt: str,
        valid_claim_ids: set[str],
    ):
        response = self._generate_response(
            prompt,
            format_schema=(
                StructuredAIAnalysis.model_json_schema()
            ),
        )
        content = self._extract_content(response)
        return self._ai_validator.parse_and_validate(
            content,
            valid_claim_ids,
        )

    def get_usage(self, response) -> dict:
        if isinstance(response, dict):
            return {
                "prompt_tokens": response.get("prompt_eval_count"),
                "completion_tokens": response.get("eval_count"),
                "total_duration_ns": response.get("total_duration"),
            }

        return {
            "prompt_tokens": getattr(
                response,
                "prompt_eval_count",
                None,
            ),
            "completion_tokens": getattr(
                response,
                "eval_count",
                None,
            ),
            "total_duration_ns": getattr(
                response,
                "total_duration",
                None,
            ),
        }

    def _generate_response(
        self,
        prompt: str,
        format_schema=None,
    ):
        last_error = None

        for attempt in range(self.MAX_RETRIES + 1):
            try:
                format_value = (
                    format_schema
                    if format_schema is not None
                    else "json"
                )
                return self._client.chat(
                    model=self.MODEL_NAME,
                    messages=[
                        {"role": "user", "content": prompt}
                    ],
                    format=format_value,
                    options={
                        "temperature": self.TEMPERATURE,
                        "num_predict": self.MAX_TOKENS,
                    },
                )
            except Exception as exc:
                last_error = exc

                if self._is_rate_limit(exc):
                    logger.warning(
                        "Ollama rate limit reached; no retry scheduled"
                    )
                    raise OllamaRateLimitError(
                        "The LLM provider rate limit was reached"
                    ) from exc

                if not self._is_temporary(exc):
                    logger.warning(
                        "Ollama request rejected by the API"
                    )
                    raise OllamaServiceError(
                        "The LLM API request failed"
                    ) from exc

                if attempt < self.MAX_RETRIES:
                    delay = 0.5 * (2**attempt)
                    logger.warning(
                        "Temporary Ollama failure; retrying "
                        "after %.1f seconds",
                        delay,
                    )
                    self._sleep(delay)

        logger.warning(
            "Ollama retries exhausted"
        )
        raise OllamaServiceError(
            "The LLM API remained unavailable"
        ) from last_error

    def _extract_content(self, response) -> str:
        if isinstance(response, dict):
            return response["message"]["content"]

        message = getattr(response, "message", None)
        if message is not None:
            content = getattr(message, "content", None)
            if content is not None:
                return content

        raise OllamaServiceError(
            "The Ollama response did not contain message content"
        )

    def _is_rate_limit(self, exc: Exception) -> bool:
        status_code = getattr(exc, "status_code", None)
        return status_code == 429

    def _is_temporary(self, exc: Exception) -> bool:
        if isinstance(
            exc,
            (
                httpx.TimeoutException,
                httpx.TransportError,
                ollama.ResponseError,
            ),
        ):
            return True

        return isinstance(exc, ConnectionError)
