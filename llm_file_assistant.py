"""Cohere tool-calling assistant for files in a user-selected workspace."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Mapping

import fs_tools


TOOL_DEFINITIONS = [
    {
        "type": "function",
        "function": {
            "name": "list_files",
            "description": "List files directly inside a directory in the selected workspace.",
            "parameters": {
                "type": "object",
                "properties": {
                    "directory": {"type": "string", "description": "Directory path."},
                    "extension": {
                        "type": "string",
                        "description": "Optional extension filter, such as .pdf or txt.",
                    },
                },
                "required": ["directory"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "read_file",
            "description": "Extract text from a PDF, TXT, or DOCX file.",
            "parameters": {
                "type": "object",
                "properties": {"filepath": {"type": "string"}},
                "required": ["filepath"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "search_in_file",
            "description": "Search a PDF, TXT, or DOCX file for a keyword.",
            "parameters": {
                "type": "object",
                "properties": {
                    "filepath": {"type": "string"},
                    "keyword": {"type": "string"},
                },
                "required": ["filepath", "keyword"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "write_file",
            "description": "Write text to a file in the selected workspace.",
            "parameters": {
                "type": "object",
                "properties": {
                    "filepath": {"type": "string"},
                    "content": {"type": "string"},
                },
                "required": ["filepath", "content"],
            },
        },
    },
]


class CohereFileAssistant:
    """Run Cohere chat with filesystem function tools restricted to one folder."""

    def __init__(
        self,
        api_key: str,
        workspace_dir: str,
        model: str = "command-a-03-2025",
        client: Any = None,
    ) -> None:
        self.workspace_dir = Path(workspace_dir).expanduser().resolve()
        self.model = model
        if client is None:
            try:
                import cohere
            except ImportError as exc:
                raise RuntimeError("Install the 'cohere' package to use the assistant.") from exc
            client = cohere.ClientV2(api_key=api_key)
        self.client = client
        self._messages: list[dict[str, Any]] = [
            {
                "role": "system",
                "content": (
                    "You are a helpful resume file assistant. Use the available file tools "
                    "when the user's request needs file access. Only use paths inside the "
                    f"selected workspace: {self.workspace_dir}. Do not claim a file was "
                    "read, searched, or written unless a tool result confirms it. When asked "
                    "to summarize a resume, read it first and write the requested summary "
                    "as a text file in the workspace."
                ),
            }
        ]

    def reset(self) -> None:
        self._messages = self._messages[:1]

    def _resolve_path(self, filepath: str) -> Path:
        supplied = Path(filepath).expanduser()
        candidate = supplied if supplied.is_absolute() else self.workspace_dir / supplied
        resolved = candidate.resolve()
        if resolved != self.workspace_dir and self.workspace_dir not in resolved.parents:
            raise ValueError("File access is limited to the selected workspace.")
        return resolved

    def _run_tool(self, name: str, arguments: Mapping[str, Any]) -> Any:
        if name == "list_files":
            directory = self._resolve_path(str(arguments["directory"]))
            return fs_tools.list_files(str(directory), arguments.get("extension"))
        if name == "read_file":
            return fs_tools.read_file(str(self._resolve_path(str(arguments["filepath"]))))
        if name == "search_in_file":
            return fs_tools.search_in_file(
                str(self._resolve_path(str(arguments["filepath"]))),
                str(arguments["keyword"]),
            )
        if name == "write_file":
            return fs_tools.write_file(
                str(self._resolve_path(str(arguments["filepath"]))),
                str(arguments["content"]),
            )
        raise ValueError(f"Unknown tool requested: {name}")

    @staticmethod
    def _field(value: Any, name: str, default: Any = None) -> Any:
        if isinstance(value, Mapping):
            return value.get(name, default)
        return getattr(value, name, default)

    @classmethod
    def _message_dict(cls, message: Any) -> dict[str, Any]:
        if isinstance(message, Mapping):
            return dict(message)
        if hasattr(message, "model_dump"):
            return message.model_dump(exclude_none=True)
        return {
            "role": cls._field(message, "role", "assistant"),
            "content": cls._field(message, "content", []),
            "tool_calls": cls._field(message, "tool_calls", []),
        }

    def ask(self, query: str) -> str:
        """Ask Cohere a question, executing requested file tools until it responds."""
        self._messages.append({"role": "user", "content": query})
        for _ in range(8):
            response = self.client.chat(
                model=self.model,
                messages=self._messages,
                tools=TOOL_DEFINITIONS,
            )
            message = response.message
            self._messages.append(self._message_dict(message))
            tool_calls = self._field(message, "tool_calls", []) or []
            if not tool_calls:
                content = self._field(message, "content", []) or []
                text = [
                    self._field(block, "text", "")
                    for block in content
                    if self._field(block, "text", "")
                ]
                return "\n".join(text).strip()

            for call in tool_calls:
                call_id = self._field(call, "id")
                function = self._field(call, "function", {})
                name = self._field(function, "name")
                raw_arguments = self._field(function, "arguments", {})
                try:
                    arguments = (
                        json.loads(raw_arguments)
                        if isinstance(raw_arguments, str)
                        else raw_arguments
                    )
                    if not isinstance(arguments, Mapping):
                        raise ValueError("Tool arguments must be a JSON object.")
                    result = self._run_tool(name, arguments)
                except (KeyError, TypeError, ValueError, OSError) as exc:
                    result = {"success": False, "error": str(exc)}
                self._messages.append(
                    {
                        "role": "tool",
                        "tool_call_id": call_id,
                        "content": json.dumps(result, ensure_ascii=False, default=str),
                    }
                )
        raise RuntimeError("Cohere exceeded the maximum number of tool-call rounds.")
