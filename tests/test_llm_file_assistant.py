import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

from llm_file_assistant import CohereFileAssistant


class FakeClient:
    def __init__(self, responses):
        self.responses = iter(responses)
        self.calls = []

    def chat(self, **kwargs):
        self.calls.append(
            {
                **kwargs,
                "messages": [dict(message) for message in kwargs["messages"]],
            }
        )
        return SimpleNamespace(message=next(self.responses))


def tool_message(call_id, name, arguments):
    return SimpleNamespace(
        role="assistant",
        content=[],
        tool_calls=[
            SimpleNamespace(
                id=call_id,
                function=SimpleNamespace(name=name, arguments=json.dumps(arguments)),
            )
        ],
    )


class CohereFileAssistantTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.root = Path(self.temp_dir.name)

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_executes_tool_and_returns_cohere_response(self):
        resume = self.root / "resume.txt"
        resume.write_text("Python experience", encoding="utf-8")
        client = FakeClient(
            [
                tool_message("call-1", "read_file", {"filepath": "resume.txt"}),
                SimpleNamespace(
                    role="assistant",
                    tool_calls=[],
                    content=[SimpleNamespace(text="The resume mentions Python experience.")],
                ),
            ]
        )
        assistant = CohereFileAssistant("key", str(self.root), client=client)

        answer = assistant.ask("Read resume.txt")

        self.assertEqual(answer, "The resume mentions Python experience.")
        self.assertEqual(len(client.calls), 2)
        tool_result = next(
            message
            for message in client.calls[1]["messages"]
            if message["role"] == "tool"
        )
        self.assertIn("Python experience", tool_result["content"])

    def test_rejects_paths_outside_workspace(self):
        outside = self.root.parent / "outside.txt"
        client = FakeClient(
            [
                tool_message("call-1", "read_file", {"filepath": str(outside)}),
                SimpleNamespace(
                    role="assistant",
                    tool_calls=[],
                    content=[SimpleNamespace(text="That file is outside the workspace.")],
                ),
            ]
        )
        assistant = CohereFileAssistant("key", str(self.root), client=client)

        assistant.ask("Read this file")

        tool_result = next(
            message
            for message in client.calls[1]["messages"]
            if message["role"] == "tool"
        )
        self.assertIn("limited to the selected workspace", tool_result["content"])


if __name__ == "__main__":
    unittest.main()
