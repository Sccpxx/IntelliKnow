"""文档解析器：支持 PDF、Markdown、Word 格式的文本提取"""

import io
from pathlib import Path

import PyPDF2
from docx import Document as DocxDocument


class DocumentParser:
    """根据文件类型提取纯文本"""

    async def parse(self, file_path: str, file_type: str) -> str:
        ft = file_type.lower()
        if ft == "pdf":
            return self._parse_pdf(file_path)
        elif ft in ("md", "markdown", "txt"):
            return self._parse_text(file_path)
        elif ft in ("docx", "doc"):
            return self._parse_docx(file_path)
        raise ValueError(f"不支持的文件类型: {file_type}")

    def _parse_pdf(self, file_path: str) -> str:
        texts: list[str] = []
        with open(file_path, "rb") as f:
            reader = PyPDF2.PdfReader(f)
            for page in reader.pages:
                text = page.extract_text()
                if text:
                    texts.append(text)
        return "\n\n".join(texts)

    def _parse_docx(self, file_path: str) -> str:
        doc = DocxDocument(file_path)
        paragraphs = [p.text for p in doc.paragraphs if p.text.strip()]
        return "\n".join(paragraphs)

    def _parse_text(self, file_path: str) -> str:
        return Path(file_path).read_text(encoding="utf-8")
