from rag.generation.ollama_client import (
    OllamaClient,
)


def main():

    client = OllamaClient()

    messages = [
        {
            "role": "system",

            "content": (
                "Answer using only the supplied information. "
                "Return the requested ticker symbol only."
            ),
        },

        {
            "role": "user",

            "content": (
                "Supplied information: "
                "Apple (AAPL) recorded FY2025 "
                "revenue of USD 416.161 billion. "
                "Which company's ticker is described?"
            ),
        },
    ]

    result = client.chat(messages)

    print("=" * 60)
    print("OLLAMA CLIENT INTEGRATION TEST")
    print("=" * 60)

    print(f"Model: {result.model}")

    print(f"Answer: {result.answer}")

    print(
        f"Latency: {result.latency_ms:.2f} ms"
    )

    print(
        f"Prompt tokens: {result.prompt_tokens}"
    )

    print(
        "Completion tokens: "
        f"{result.completion_tokens}"
    )

    print(
        f"Completion reason: {result.done_reason}"
    )

    assert result.answer.strip().upper() == "AAPL"

    assert result.done_reason != "length"

    assert result.latency_ms > 0

    print()
    print("OLLAMA CLIENT TEST PASSED")


if __name__ == "__main__":
    main()