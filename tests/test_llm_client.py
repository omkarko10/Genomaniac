
import io
import json
import unittest
import urllib.error

from unittest.mock import patch, MagicMock

from modules.llm_client import generate_response


TEST_ENV = {
    "GEMINI_API_KEY": "fake-test-key",
    "LLM_MODEL": "gemini-test-model"
}


def mock_response(payload):
    """Create a simulated HTTP response."""

    response = MagicMock()

    response.read.return_value = json.dumps(payload).encode(
        "utf-8"
    )

    response.__enter__.return_value = response

    return response


def mock_503():
    """Create a simulated server overload error."""

    return urllib.error.HTTPError(
        url="https://example.com",
        code=503,
        msg="Service unavailable",
        hdrs=None,
        fp=io.BytesIO(b"Temporary server overload")
    )


SUCCESS_PAYLOAD = {
    "candidates": [
        {
            "content": {
                "parts": [
                    {"text": "FastQC checks sequencing quality."}
                ]
            }
        }
    ],
    "usageMetadata": {
        "promptTokenCount": 5,
        "candidatesTokenCount": 7,
        "totalTokenCount": 12
    }
}


class TestLLMClient(unittest.TestCase):

    @patch.dict("os.environ", TEST_ENV, clear=True)
    def test_missing_api_key(self):

        with patch.dict(
            "os.environ",
            {"GEMINI_API_KEY": ""}
        ):
            with self.assertRaises(ValueError):
                generate_response("Explain FastQC")


    @patch.dict("os.environ", TEST_ENV, clear=True)
    def test_missing_model(self):

        with patch.dict(
            "os.environ",
            {"LLM_MODEL": ""}
        ):
            with self.assertRaises(ValueError):
                generate_response("Explain FastQC")


    @patch.dict("os.environ", TEST_ENV, clear=True)
    def test_empty_prompt(self):

        with self.assertRaises(ValueError):
            generate_response("   ")


    @patch.dict("os.environ", TEST_ENV, clear=True)
    def test_invalid_prompt_type(self):

        with self.assertRaises(ValueError):
            generate_response(123)


    @patch.dict("os.environ", TEST_ENV, clear=True)
    @patch("modules.llm_client.urllib.request.urlopen")
    def test_successful_response(self, mock_urlopen):

        mock_urlopen.return_value = mock_response(
            SUCCESS_PAYLOAD
        )

        result = generate_response("Explain FastQC")

        self.assertEqual(
            result["response"],
            "FastQC checks sequencing quality."
        )

        self.assertEqual(result["provider"], "gemini")
        self.assertEqual(result["total_tokens"], 12)

        mock_urlopen.assert_called_once()


    @patch.dict("os.environ", TEST_ENV, clear=True)
    @patch("modules.llm_client.urllib.request.urlopen")
    def test_empty_response(self, mock_urlopen):

        mock_urlopen.return_value = mock_response(
            {"candidates": []}
        )

        with self.assertRaises(RuntimeError):
            generate_response("Explain FastQC")


    @patch.dict("os.environ", TEST_ENV, clear=True)
    @patch("modules.llm_client.time.sleep")
    @patch("modules.llm_client.urllib.request.urlopen")
    def test_retry_then_success(
        self, mock_urlopen, mock_sleep
    ):

        mock_urlopen.side_effect = [
            mock_503(),
            mock_response(SUCCESS_PAYLOAD)
        ]

        result = generate_response("Explain FastQC")

        self.assertEqual(result["total_tokens"], 12)
        self.assertEqual(mock_urlopen.call_count, 2)

        mock_sleep.assert_called_once()


    @patch.dict("os.environ", TEST_ENV, clear=True)
    @patch("modules.llm_client.time.sleep")
    @patch("modules.llm_client.urllib.request.urlopen")
    def test_retry_limit(
        self, mock_urlopen, mock_sleep
    ):

        mock_urlopen.side_effect = [
            mock_503(),
            mock_503(),
            mock_503(),
            mock_503()
        ]

        with self.assertRaises(RuntimeError):
            generate_response(
                "Explain FastQC",
                max_retries=3
            )

        self.assertEqual(mock_urlopen.call_count, 4)
        self.assertEqual(mock_sleep.call_count, 3)


if __name__ == "__main__":
    unittest.main()
