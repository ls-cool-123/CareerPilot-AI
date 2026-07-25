"""PDF 解析服务"""

from PyPDF2 import PdfReader
from io import BytesIO


def extract_pdf_text(file_bytes: bytes) -> str:
    """
    从 PDF 字节流中提取文本

    Args:
        file_bytes: PDF 文件的字节内容

    Returns:
        提取的文本内容
    """
    reader = PdfReader(BytesIO(file_bytes))
    text_parts = []
    for page in reader.pages:
        page_text = page.extract_text()
        if page_text:
            text_parts.append(page_text)

    return "\n\n".join(text_parts)
