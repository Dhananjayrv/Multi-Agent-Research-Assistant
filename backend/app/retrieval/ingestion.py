"""
Document ingestion pipeline for RAG.

Handles document parsing, chunking, embedding generation, and vector storage.
"""

import hashlib
import uuid
from typing import List, Dict, Any, Optional
from pathlib import Path

import pypdf
import docx
import openpyxl
from openpyxl.utils import get_column_letter

from app.core.settings import get_settings
from app.core.logging import get_logger
from app.retrieval.vectorstore import get_vector_store
from app.retrieval.embeddings import get_embedding_model

logger = get_logger(__name__)
settings = get_settings()


class DocumentIngestion:
    """Document ingestion pipeline."""

    def __init__(self):
        self.embedding_model = get_embedding_model()
        self.vector_store = get_vector_store()

    async def ingest_document(
        self,
        file_path: str,
        document_id: str,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """
        Ingest a document: parse, chunk, embed, and store.

        Returns ingestion result with chunk count and status.
        """
        logger.info("ingestion_started", document_id=document_id, file_path=file_path)

        try:
            # Parse document based on file type
            file_ext = Path(file_path).suffix.lower()
            text_content = await self._parse_document(file_path, file_ext)

            if not text_content or len(text_content.strip()) < 50:
                return {
                    "status": "failed",
                    "error": "Document content too short or empty",
                    "chunks_count": 0,
                }

            # Chunk the document
            chunks = self._chunk_text(text_content, file_path)

            if not chunks:
                return {
                    "status": "failed",
                    "error": "No chunks generated",
                    "chunks_count": 0,
                }

            # Generate embeddings
            vectors = await self._generate_embeddings(chunks)

            # Store in vector store
            points = []
            for i, (chunk, vector) in enumerate(zip(chunks, vectors)):
                chunk_id = str(uuid.uuid4())
                content_hash = hashlib.sha256(chunk["text"].encode()).hexdigest()

                points.append({
                    "id": chunk_id,
                    "vector": vector,
                    "payload": {
                        "document_id": document_id,
                        "chunk_index": i,
                        "text": chunk["text"],
                        "content_hash": content_hash,
                        "page_number": chunk.get("page_number"),
                        "section_title": chunk.get("section_title"),
                        "metadata": {
                            **chunk.get("metadata", {}),
                            **(metadata or {}),
                        },
                    },
                })

            await self.vector_store.upsert_points(points)

            logger.info(
                "ingestion_completed",
                document_id=document_id,
                chunks_count=len(points),
            )

            return {
                "status": "completed",
                "chunks_count": len(points),
                "content_hash": hashlib.sha256(text_content.encode()).hexdigest(),
            }

        except Exception as e:
            logger.error("ingestion_failed", document_id=document_id, error=str(e))
            return {
                "status": "failed",
                "error": str(e),
                "chunks_count": 0,
            }

    async def _parse_document(self, file_path: str, file_ext: str) -> str:
        """Parse document based on file extension."""
        if file_ext == ".pdf":
            return await self._parse_pdf(file_path)
        elif file_ext == ".docx":
            return await self._parse_docx(file_path)
        elif file_ext in [".xlsx", ".xls"]:
            return await self._parse_xlsx(file_path)
        elif file_ext in [".txt", ".md", ".py", ".js", ".ts", ".json", ".yaml", ".yml"]:
            return await self._parse_text(file_path)
        else:
            # Try as text
            return await self._parse_text(file_path)

    async def _parse_pdf(self, file_path: str) -> str:
        """Parse PDF document."""
        try:
            text_parts = []
            with open(file_path, "rb") as f:
                reader = pypdf.PdfReader(f)
                for page_num, page in enumerate(reader.pages):
                    text = page.extract_text()
                    if text:
                        text_parts.append(f"[Page {page_num + 1}]\n{text}")
            return "\n\n".join(text_parts)
        except Exception as e:
            logger.error("pdf_parse_failed", error=str(e))
            return ""

    async def _parse_docx(self, file_path: str) -> str:
        """Parse DOCX document."""
        try:
            doc = docx.Document(file_path)
            text_parts = []
            for para in doc.paragraphs:
                if para.text.strip():
                    text_parts.append(para.text)
            return "\n".join(text_parts)
        except Exception as e:
            logger.error("docx_parse_failed", error=str(e))
            return ""

    async def _parse_xlsx(self, file_path: str) -> str:
        """Parse XLSX document."""
        try:
            wb = openpyxl.load_workbook(file_path, read_only=True)
            text_parts = []
            for sheet_name in wb.sheetnames:
                ws = wb[sheet_name]
                text_parts.append(f"[Sheet: {sheet_name}]")
                for row in ws.iter_rows(values_only=True):
                    row_text = " | ".join(str(v) if v is not None else "" for v in row)
                    if row_text.strip():
                        text_parts.append(row_text)
            return "\n".join(text_parts)
        except Exception as e:
            logger.error("xlsx_parse_failed", error=str(e))
            return ""

    async def _parse_text(self, file_path: str) -> str:
        """Parse text file."""
        try:
            with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
                return f.read()
        except Exception as e:
            logger.error("text_parse_failed", error=str(e))
            return ""

    def _chunk_text(
        self,
        text: str,
        file_path: str,
        chunk_size: Optional[int] = None,
        chunk_overlap: Optional[int] = None,
    ) -> List[Dict[str, Any]]:
        """Chunk text into overlapping segments."""
        chunk_size = chunk_size or settings.CHUNK_SIZE
        chunk_overlap = chunk_overlap or settings.CHUNK_OVERLAP

        chunks = []
        start = 0
        chunk_index = 0

        while start < len(text):
            end = min(start + chunk_size, len(text))

            # Try to break at sentence boundary
            if end < len(text):
                # Look for sentence end within overlap region
                search_start = max(start + chunk_size - chunk_overlap, start)
                sentence_end = text.rfind(". ", search_start, end)
                if sentence_end != -1:
                    end = sentence_end + 1

            chunk_text = text[start:end].strip()
            if len(chunk_text) > 50:  # Minimum chunk size
                chunks.append({
                    "text": chunk_text,
                    "chunk_index": chunk_index,
                    "metadata": {
                        "source_file": file_path,
                        "char_start": start,
                        "char_end": end,
                    },
                })
                chunk_index += 1

            start = end - chunk_overlap
            if start >= len(text):
                break

        return chunks

    async def _generate_embeddings(self, chunks: List[Dict[str, Any]]) -> List[List[float]]:
        """Generate embeddings for chunks."""
        texts = [chunk["text"] for chunk in chunks]

        # Generate embeddings in batches
        vectors = []
        batch_size = settings.EMBEDDING_BATCH_SIZE

        for i in range(0, len(texts), batch_size):
            batch = texts[i:i + batch_size]
            batch_vectors = self.embedding_model.embed_documents(batch)
            vectors.extend(batch_vectors)

        return vectors

    async def delete_document(self, document_id: str) -> bool:
        """Delete all chunks for a document."""
        # Qdrant doesn't support delete by payload filter easily
        # This would need a scroll + delete approach
        logger.warning("document_deletion_not_implemented", document_id=document_id)
        return False