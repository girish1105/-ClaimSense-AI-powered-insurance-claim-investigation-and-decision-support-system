import unittest
from unittest.mock import Mock

import httpx

from src.services.ollama_service import (
    OllamaRateLimitError,
    OllamaService,
    OllamaServiceError,
)


class HTTPStatusError(RuntimeError):

    def __init__(self, status_code):
        super().__init__(f"HTTP {status_code}")
        self.status_code = status_code


class OllamaServiceTests(unittest.TestCase):

    def make_response(self, content):
        return {
            "message": {"content": content},
            "prompt_eval_count": 10,
            "eval_count": 5,
            "total_duration": 123,
        }

    def test_generate_extracts_message_content(self):
        client = Mock()
        client.chat.return_value = self.make_response("WATER_DAMAGE")
        service = OllamaService(
            client=client,
            sleep=lambda _: None,
        )

        result = service.generate("Classify this claim")

        self.assertEqual(result, "WATER_DAMAGE")
        self.assertEqual(client.chat.call_count, 1)

    def test_temporary_failure_is_retried(self):
        client = Mock()
        client.chat.side_effect = [
            httpx.ConnectError("temporary"),
            self.make_response("WATER_DAMAGE"),
        ]
        service = OllamaService(
            client=client,
            sleep=lambda _: None,
        )
        service.MAX_RETRIES = 1

        result = service.generate("Classify this claim")

        self.assertEqual(result, "WATER_DAMAGE")
        self.assertEqual(client.chat.call_count, 2)

    def test_retries_exhausted_raise_service_error(self):
        client = Mock()
        client.chat.side_effect = httpx.ConnectError("offline")
        service = OllamaService(
            client=client,
            sleep=lambda _: None,
        )
        service.MAX_RETRIES = 1

        with self.assertRaises(OllamaServiceError):
            service.generate("Classify this claim")

    def test_rate_limit_is_not_retried(self):
        client = Mock()
        client.chat.side_effect = HTTPStatusError(429)
        service = OllamaService(
            client=client,
            sleep=lambda _: None,
        )
        service.MAX_RETRIES = 3

        with self.assertRaises(OllamaRateLimitError):
            service.generate("Classify this claim")

        self.assertEqual(client.chat.call_count, 1)

    def test_usage_metadata_is_available(self):
        client = Mock()
        response = self.make_response("WATER_DAMAGE")
        client.chat.return_value = response
        service = OllamaService(
            client=client,
            sleep=lambda _: None,
        )

        content = service.generate("Classify this claim")

        self.assertEqual(content, "WATER_DAMAGE")
        self.assertEqual(
            service.get_usage(response),
            {
                "prompt_tokens": 10,
                "completion_tokens": 5,
                "total_duration_ns": 123,
            },
        )

    def test_structured_generation_passes_json_schema_format(self):
        client = Mock()
        client.chat.return_value = self.make_response(
            '{"claim_id":"CLM1006","claim_category":"WATER_DAMAGE",'
            '"risk_level":"HIGH","confidence":0.86,'
            '"missing_information":[],"policy_check_required":true,'
            '"recommended_action":"MANUAL_INVESTIGATION",'
            '"explanation":"Water damage requires review.",'
            '"policy_references":[]}'
        )
        service = OllamaService(
            client=client,
            sleep=lambda _: None,
        )

        result = service.generate_structured(
            "Analyse CLM1006",
            {"CLM1006"},
        )

        call_kwargs = client.chat.call_args.kwargs
        self.assertIsInstance(call_kwargs["format"], dict)
        self.assertEqual(
            result.claim_category,
            "WATER_DAMAGE",
        )


if __name__ == "__main__":
    unittest.main()
