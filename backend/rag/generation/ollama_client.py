import json
import time

from dataclasses import dataclass
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


OLLAMA_URL = "http://127.0.0.1:11434/api/chat"

DEFAULT_MODEL = "qwen2.5:7b"
DEFAULT_TIMEOUT = 180


@dataclass
class GenerationResult:

    answer: str
    model: str
    latency_ms: float

    prompt_tokens: int
    completion_tokens: int

    done_reason: str


class OllamaClient:

    def __init__(
        self,
        model=DEFAULT_MODEL,
        timeout=DEFAULT_TIMEOUT,
    ):

        self.model = model
        self.timeout = timeout

    def chat(self, messages):

        if not messages:
            raise ValueError("Messages cannot be empty")

        payload = {
            "model": self.model,
            "messages": messages,
            "stream": False,

            "options": {
                "temperature": 0.0,
                "num_ctx": 4096,
                "num_predict": 512,
            },
        }

        request = Request(
            OLLAMA_URL,
            data=json.dumps(payload).encode("utf-8"),

            headers={
                "Content-Type": "application/json",
            },

            method="POST",
        )

        started = time.perf_counter()

        try:

            with urlopen(
                request,
                timeout=self.timeout,
            ) as response:

                result = json.loads(
                    response.read().decode("utf-8")
                )

        except HTTPError as error:

            raise RuntimeError(
                f"Ollama HTTP error: {error.code}"
            ) from error

        except URLError as error:

            raise RuntimeError(
                "Cannot connect to Ollama. "
                "Ensure the local server is running."
            ) from error

        except TimeoutError as error:

            raise RuntimeError(
                "Ollama generation timed out"
            ) from error

        latency_ms = (
            time.perf_counter() - started
        ) * 1000

        if result.get("error"):

            raise RuntimeError(
                result["error"]
            )

        if not result.get("done"):

            raise RuntimeError(
                "Incomplete model response"
            )

        answer = (
            result
            .get("message", {})
            .get("content", "")
            .strip()
        )

        if not answer:

            raise RuntimeError(
                "Model returned an empty response"
            )

        return GenerationResult(
            answer=answer,

            model=result.get(
                "model",
                self.model,
            ),

            latency_ms=latency_ms,

            prompt_tokens=result.get(
                "prompt_eval_count", 0
            ),

            completion_tokens=result.get(
                "eval_count", 0
            ),

            done_reason=result.get(
                "done_reason", "unknown"
            ),
        )