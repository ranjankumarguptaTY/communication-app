"""Resume text extraction: PDF, DOCX or plain text, with hard limits.

Only the text is kept; the uploaded file is never stored. The type comes
from the bytes, not the file name. DOCX text is pulled from the document's
XML with a regex, so no XML parser ever runs on the upload (no entity
expansion attacks), and the zip entry is size-checked before it is read.
"""

import io
import re
import zipfile

from pypdf import PdfReader
from pypdf.errors import PdfReadError

from app.core.errors import ValidationAppError

MAX_FILE_BYTES = 2 * 1024 * 1024
MAX_PDF_PAGES = 6
MAX_DOCX_XML_BYTES = 5 * 1024 * 1024
MAX_TEXT_CHARS = 12_000
MIN_TEXT_CHARS = 150

_RUN = re.compile(r"<w:t(?:\s[^>]*)?>([^<]*)</w:t>")
_PARAGRAPH_END = re.compile(r"</w:p>|<w:br\s*/>|<w:tab\s*/>")
_XML_ESCAPES = {"&amp;": "&", "&lt;": "<", "&gt;": ">", "&quot;": '"', "&apos;": "'"}


def clean(text: str) -> str:
    """Collapse whitespace, drop control characters, cap the length."""
    text = "".join(ch for ch in text if ch == "\n" or ch == "\t" or ch.isprintable())
    lines = [re.sub(r"[ \t]+", " ", line).strip() for line in text.splitlines()]
    joined = "\n".join(line for line in lines if line)
    return re.sub(r"\n{3,}", "\n\n", joined)[:MAX_TEXT_CHARS]


def _pdf(data: bytes) -> str:
    try:
        reader = PdfReader(io.BytesIO(data))
        if reader.is_encrypted:
            raise ValidationAppError("This PDF is password-protected. Upload one without a password.")
        return "\n".join((page.extract_text() or "") for page in reader.pages[:MAX_PDF_PAGES])
    except ValidationAppError:
        raise
    except (PdfReadError, ValueError, KeyError, TypeError, OSError) as exc:
        raise ValidationAppError("We could not read this PDF. Try saving it again, or paste the text.") from exc


def _docx(data: bytes) -> str:
    try:
        with zipfile.ZipFile(io.BytesIO(data)) as archive:
            info = archive.getinfo("word/document.xml")
            if info.file_size > MAX_DOCX_XML_BYTES:
                raise ValidationAppError("This document is too large.")
            xml = archive.read(info).decode("utf-8", errors="ignore")
    except KeyError as exc:
        raise ValidationAppError("This is not a Word document (.docx).") from exc
    except zipfile.BadZipFile as exc:
        raise ValidationAppError("We could not open this document.") from exc
    xml = _PARAGRAPH_END.sub("<w:t>\n</w:t>", xml)
    text = "".join(_RUN.findall(xml))
    for escaped, char in _XML_ESCAPES.items():
        text = text.replace(escaped, char)
    return text


def extract(data: bytes) -> tuple[str, str]:
    """(text, source) from an uploaded file; raises a friendly error when it can't."""
    if len(data) > MAX_FILE_BYTES:
        raise ValidationAppError("A resume file can be at most 2 MB.")
    if data.startswith(b"%PDF-"):
        text, source = _pdf(data), "pdf"
    elif data.startswith(b"PK\x03\x04"):
        text, source = _docx(data), "docx"
    else:
        try:
            text, source = data.decode("utf-8"), "text"
        except UnicodeDecodeError as exc:
            raise ValidationAppError("Upload a PDF, a Word (.docx) file or plain text.") from exc
    return checked(text), source


def checked(raw: str) -> str:
    text = clean(raw)
    if len(text) < MIN_TEXT_CHARS:
        raise ValidationAppError(
            "We found very little text in this resume. If it is a scanned image, paste the text instead."
        )
    return text
