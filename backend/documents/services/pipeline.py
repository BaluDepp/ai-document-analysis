from django.conf import settings
from django.db import transaction

from documents.models import Document, DocumentChunk, DocumentContent
from .chunking import split_into_chunks
from .cleaning import clean_text
from .embeddings import embed_chunks
from .extraction import ExtractionError, extract_text

def process_document(document: Document) -> Document:
    """Extract -> clean -> chunk -> store. (Embeddings + AI analysis are added in Module 2.)"""
    document.status = Document.Status.PROCESSING
    document.error_message = ""
    document.save(update_fields=["status", "error_message", "updated_at"])
    try:
        raw, pages = extract_text(document.file.path, document.file_type)
        cleaned = clean_text(raw)
        if len(cleaned) < 20:
            raise ExtractionError("The document contains too little text to analyze.")
        chunks = split_into_chunks(cleaned, settings.CHUNK_SIZE_CHARS, settings.CHUNK_OVERLAP_CHARS)

        vectors, backend = embed_chunks(chunks)

        with transaction.atomic():
            DocumentChunk.objects.filter(document=document).delete()
            DocumentContent.objects.update_or_create(document=document, defaults={
                "raw_text": raw, "cleaned_text": cleaned, "page_count": pages,
                "word_count": len(cleaned.split()), "char_count": len(cleaned)})
            DocumentChunk.objects.bulk_create([
                DocumentChunk(document=document, chunk_index=i, text=t, char_count=len(t), embedding=vectors[i])
                for i, t in enumerate(chunks)])
            document.status = Document.Status.PROCESSED
            document.embedding_model = backend
            document.save(update_fields=["status", "embedding_model", "updated_at"])
    except ExtractionError as e:
        _fail(document, str(e))
    except Exception:
        _fail(document, "Unexpected error while processing the document.")
    return document

def _fail(document, message):
    document.status = Document.Status.FAILED
    document.error_message = message
    document.save(update_fields=["status", "error_message", "updated_at"])
