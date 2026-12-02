"""Filesystem tools for reading, listing, writing, and searching resume files."""

from __future__ import annotations

import re
from datetime import datetime
from pathlib import Path
from typing import Any
from zipfile import BadZipFile


class _ParserUnavailableError(Exception):
    pass


PdfReader: Any
PdfReadError: type[Exception]
try:
    from pypdf import PdfReader as _PdfReader
    from pypdf.errors import PdfReadError as _PdfReadError
except ImportError as exc:
    PdfReader = None
    PdfReadError = _ParserUnavailableError
    _PDF_IMPORT_ERROR = exc
else:
    PdfReader = _PdfReader
    PdfReadError = _PdfReadError
    _PDF_IMPORT_ERROR = None

Document: Any
PackageNotFoundError: type[Exception]
XMLSyntaxError: type[Exception]
try:
    from docx import Document as _Document
    from docx.opc.exceptions import PackageNotFoundError as _PackageNotFoundError
    from lxml.etree import XMLSyntaxError as _XMLSyntaxError
except ImportError as exc:
    Document = None
    PackageNotFoundError = _ParserUnavailableError
    XMLSyntaxError = _ParserUnavailableError
    _DOCX_IMPORT_ERROR = exc
else:
    Document = _Document
    PackageNotFoundError = _PackageNotFoundError
    XMLSyntaxError = _XMLSyntaxError
    _DOCX_IMPORT_ERROR = None


SUPPORTED_EXTENSIONS = {".pdf", ".txt", ".docx"}


def _metadata(path: Path) -> dict[str, Any]:
    stat = path.stat()
    return {
        "name": path.name,
        "size_bytes": stat.st_size,
        "modified_at": datetime.fromtimestamp(stat.st_mtime).astimezone().isoformat(),
        "extension": path.suffix.lower(),
    }


def _extract_text(path: Path) -> str:
    extension = path.suffix.lower()
    if extension == ".txt":
        return path.read_text(encoding="utf-8-sig")
    if extension == ".pdf":
        if PdfReader is None:
            raise RuntimeError(
                "Reading PDF files requires the 'pypdf' package."
            ) from _PDF_IMPORT_ERROR

        try:
            reader = PdfReader(str(path))
            return "\n".join(page.extract_text() or "" for page in reader.pages)
        except PdfReadError as exc:
            raise ValueError(f"Unable to read PDF file: {exc}") from exc
    if extension == ".docx":
        if Document is None:
            raise RuntimeError(
                "Reading DOCX files requires the 'python-docx' package."
            ) from _DOCX_IMPORT_ERROR

        try:
            document = Document(str(path))
            paragraphs = [paragraph.text for paragraph in document.paragraphs]
            tables = [
                "\n".join("\t".join(cell.text for cell in row.cells) for row in table.rows)
                for table in document.tables
            ]
            return "\n".join(part for part in paragraphs + tables if part)
        except (BadZipFile, PackageNotFoundError, XMLSyntaxError) as exc:
            raise ValueError(f"Unable to read DOCX file: {exc}") from exc
    raise ValueError(f"Unsupported file type '{extension or '(no extension)'}'.")


def read_file(filepath: str) -> dict[str, Any]:
    """Extract text from a PDF, TXT, or DOCX file with basic file metadata."""
    path = Path(filepath).expanduser()
    try:
        metadata = _metadata(path)
        content = _extract_text(path)
        return {
            "success": True,
            "filepath": str(path),
            "content": content,
            "metadata": metadata,
        }
    except (OSError, ValueError, RuntimeError) as exc:
        return {"success": False, "filepath": str(path), "error": str(exc)}


def list_files(directory: str, extension: str | None = None) -> list[dict[str, Any]]:
    """List files directly inside a directory, optionally filtered by extension."""
    path = Path(directory).expanduser()
    normalized_extension = None
    if extension:
        normalized_extension = extension.lower()
        if not normalized_extension.startswith("."):
            normalized_extension = f".{normalized_extension}"

    files = []
    for entry in path.iterdir():
        if entry.is_file() and (
            normalized_extension is None or entry.suffix.lower() == normalized_extension
        ):
            metadata = _metadata(entry)
            metadata["filepath"] = str(entry)
            files.append(metadata)
    return sorted(files, key=lambda item: item["name"].casefold())


def write_file(filepath: str, content: str) -> dict[str, Any]:
    """Write UTF-8 text, creating parent directories when needed."""
    path = Path(filepath).expanduser()
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
        return {
            "success": True,
            "filepath": str(path),
            "bytes_written": path.stat().st_size,
        }
    except (OSError, UnicodeError) as exc:
        return {"success": False, "filepath": str(path), "error": str(exc)}


def search_in_file(filepath: str, keyword: str) -> dict[str, Any]:
    """Find case-insensitive keyword matches and return surrounding text."""
    if not keyword:
        return {"success": False, "filepath": filepath, "error": "Keyword cannot be empty."}

    result = read_file(filepath)
    if not result["success"]:
        return result

    content = result["content"]
    matches = []
    for match in re.finditer(re.escape(keyword), content, flags=re.IGNORECASE):
        start = max(0, match.start() - 80)
        end = min(len(content), match.end() + 80)
        matches.append(
            {
                "match": match.group(),
                "position": match.start(),
                "context": content[start:end],
            }
        )
    return {
        "success": True,
        "filepath": result["filepath"],
        "keyword": keyword,
        "match_count": len(matches),
        "matches": matches,
        "metadata": result["metadata"],
    }
