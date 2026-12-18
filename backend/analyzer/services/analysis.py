import logging
import threading
from django.conf import settings
from django.db import connection, transaction
from django.utils import timezone

from documents.models import Document
from documents.services.retrieval import top_chunks
from . import ai
from ..models import DocumentAnalysis, GeneratedQuestion

logger = logging.getLogger(__name__)

SYSTEM = ("You are an expert tutor who helps students understand study material. "
          "Base everything strictly on the document provided; never add facts that are not in it. "
          "Write in clear, simple English. Respond with a single valid JSON object and nothing else.")

PROMPT = """Analyze the document below and return a JSON object with exactly these keys:

"summary": string, a clear summary of 120-200 words (short paragraphs separated by \\n\\n),
"topics": array of 5-8 objects {{"name": short topic name, "description": one sentence}},
"key_points": array of 6-10 strings, each one important fact or idea,
"study_questions": array of 6-8 objects {{"question": string, "answer": a concise model answer}},
"mcqs": array of 6-8 objects {{"question": string, "options": [exactly 4 option texts, no letter prefixes],
         "correct": "A" or "B" or "C" or "D", "explanation": one or two sentences}}.

Vary the position of the correct answer across MCQs. Make wrong options plausible.

DOCUMENT TITLE: {title}

DOCUMENT TEXT:
\"\"\"
{text}
\"\"\"
"""

def build_context(document, max_chars=None):
    """Whole text if it fits; otherwise evenly sampled chunks, kept in reading order."""
    max_chars = max_chars or settings.AI_MAX_CONTEXT_CHARS
    full = document.content.cleaned_text
    if len(full) <= max_chars:
        return full
    chunks = list(document.chunks.all())
    per = max(1, max_chars // max(1, len(chunks[0].text)))
    step = len(chunks) / per
    picked = [chunks[int(i * step)] for i in range(per)]
    return "\n\n[...]\n\n".join(c.text for c in picked)

def _clean_str(v):
    return v.strip() if isinstance(v, str) else ""

def normalize(data):
    topics = [{"name": _clean_str(t.get("name")), "description": _clean_str(t.get("description"))}
              for t in data.get("topics", []) if isinstance(t, dict) and _clean_str(t.get("name"))]
    key_points = [_clean_str(k) for k in data.get("key_points", []) if _clean_str(k)]
    study = [{"question": _clean_str(q.get("question")), "answer": _clean_str(q.get("answer"))}
             for q in data.get("study_questions", []) if isinstance(q, dict) and _clean_str(q.get("question"))]
    mcqs = []
    for q in data.get("mcqs", []):
        if not isinstance(q, dict):
            continue
        opts = [_clean_str(o) for o in q.get("options", [])]
        correct = _clean_str(q.get("correct")).upper()[:1]
        if _clean_str(q.get("question")) and len(opts) == 4 and all(opts) and correct in "ABCD" and correct:
            mcqs.append({"question": _clean_str(q["question"]), "options": opts, "correct": correct,
                         "explanation": _clean_str(q.get("explanation"))})
    if not _clean_str(data.get("summary")):
        raise ai.AIError("The AI did not return a summary. Please try again.")
    return {"summary": _clean_str(data["summary"]), "topics": topics, "key_points": key_points,
            "study_questions": study, "mcqs": mcqs}

def run_analysis(document_id):
    doc = Document.objects.select_related("content").get(pk=document_id)
    analysis, _ = DocumentAnalysis.objects.get_or_create(document=doc)
    try:
        data = ai.complete_json(SYSTEM, PROMPT.format(title=doc.title, text=build_context(doc)))
        result = normalize(data)
        with transaction.atomic():
            analysis.summary, analysis.topics, analysis.key_points = result["summary"], result["topics"], result["key_points"]
            analysis.error_message, analysis.model_used, analysis.generated_at = "", settings.AI_MODEL, timezone.now()
            analysis.explanations = {}
            analysis.save()
            doc.questions.all().delete()
            rows = [GeneratedQuestion(document=doc, kind="study", question=q["question"], explanation=q["answer"], order=i)
                    for i, q in enumerate(result["study_questions"])]
            rows += [GeneratedQuestion(document=doc, kind="mcq", question=q["question"], options=q["options"],
                                       correct_answer=q["correct"], explanation=q["explanation"], order=i)
                     for i, q in enumerate(result["mcqs"])]
            GeneratedQuestion.objects.bulk_create(rows)
            doc.analysis_status = Document.AnalysisStatus.COMPLETED
            doc.save(update_fields=["analysis_status", "updated_at"])
    except ai.AIError as e:
        _fail(doc, analysis, e.message)
    except Exception:
        logger.exception("Analysis failed for document %s", document_id)
        _fail(doc, analysis, "Unexpected error while analyzing the document.")

def _fail(doc, analysis, message):
    analysis.error_message = message
    analysis.save(update_fields=["error_message"])
    doc.analysis_status = Document.AnalysisStatus.FAILED
    doc.save(update_fields=["analysis_status", "updated_at"])

def start_analysis(document):
    document.analysis_status = Document.AnalysisStatus.PROCESSING
    document.save(update_fields=["analysis_status", "updated_at"])
    if settings.ANALYSIS_RUN_SYNC:
        run_analysis(document.id)
        return

    def runner():
        try:
            run_analysis(document.id)
        finally:
            connection.close()
    threading.Thread(target=runner, daemon=True).start()

EXPLAIN_SYSTEM = ("You are a patient tutor. Explain the requested topic in simple English for a student, "
                  "using the document excerpts as your source. Structure: a one-line definition, a clear explanation, "
                  "then 'Key takeaways' bullets. If a helpful analogy or example is not in the document, label it "
                  "'Example (not from the document)'. If the excerpts barely cover the topic, say so honestly. Use Markdown.")

def explain_topic(document, topic):
    cached = (getattr(document, "analysis", None) and document.analysis.explanations.get(topic.lower()))
    if cached:
        return cached
    excerpts = "\n\n".join(f"[{i+1}] {c.text}" for i, (c, _) in enumerate(top_chunks(document, topic, k=6)))
    prompt = f"Document: {document.title}\n\nExcerpts:\n{excerpts}\n\nExplain this topic: {topic}"
    text = ai.complete(EXPLAIN_SYSTEM, [{"role": "user", "content": prompt}], max_tokens=1200)
    analysis, _ = DocumentAnalysis.objects.get_or_create(document=document)
    analysis.explanations = {**analysis.explanations, topic.lower(): text}
    analysis.save(update_fields=["explanations"])
    return text
