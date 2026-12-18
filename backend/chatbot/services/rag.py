import re
from datetime import datetime
from django.conf import settings

from analyzer.services import ai
from documents.services.retrieval import top_chunks

SYSTEM = """You are a friendly study assistant. The student has uploaded a document, and your PRIMARY knowledge source is the document excerpts supplied with each question.

Rules:
1. Base your answers on the excerpts. Never invent facts about the document.
2. If the excerpts do not contain the answer, say clearly: "I couldn't find that in the document." You may then briefly mention what related topics the document does cover. Do not fill the gap with guesses.
3. Explain complicated ideas in simple English. Go step by step when asked to explain an answer.
4. Examples: when asked for an example that is not in the document, label it "Example (not from the document)".
5. When asked for MCQs, interview questions or topic summaries, build them from the document content. MCQs need four options (A-D), the correct answer, and a one-line explanation.
6. Use the earlier conversation to understand follow-up questions.
7. Be concise and use Markdown formatting."""

SYSTEM_GENERAL = """You are a friendly, knowledgeable study assistant and conversation partner. The student has uploaded a document, and you are given excerpts from it, but the student may ask about anything.

Rules:
1. If the question is about the document, answer from the excerpts and stay faithful to them.
2. If the question is NOT about the document (general knowledge, brainstorming, study advice, examples, casual conversation), answer helpfully from your own knowledge. Start such an answer with the line "*General knowledge, not from your document*".
3. If an answer mixes both, clearly separate what comes from the document and what comes from general knowledge.
4. Never say something is in the document unless the excerpts support it. If you are unsure, say so honestly. Do not invent facts, quotes or sources.
5. Explain in simple English, go step by step when asked, and give examples when asked. Use earlier messages to understand follow-ups.
6. Use Markdown and keep answers concise."""

def current_time_text(client_time=None, timezone=None):
    """Current date/time as shown on the student's device (the AI has no clock of its own).
    Falls back to the server clock when the browser did not send it."""
    def clean(v, n):
        return re.sub(r"[^\w\s,:/+\-.()]", "", str(v or "")).strip()[:n]
    when, tz = clean(client_time, 80), clean(timezone, 60)
    if not when:
        when = datetime.now().astimezone().strftime("%A, %B %d, %Y at %I:%M:%S %p %Z")
    return f"{when} (time zone: {tz})" if tz else when

TIME_RULE = ("\n\nCurrent date and time on the student's device: {now}. "
             "When asked for the current time, date, day or year, answer from this line, "
             "state AM or PM, and do NOT say you cannot know it. This is the only exception to the document-only rule.")

BROAD = re.compile(r"\b(summar|overview|mcq|multiple.choice|quiz|interview|questions|key points|main ideas|whole|entire|overall)\b", re.I)

def build_query(question, history):
    """Short follow-ups ("explain that more simply") borrow the previous user turn so retrieval still works."""
    if len(question.split()) <= 6:
        prev = [m.content for m in history if m.role == "user"]
        if prev:
            return f"{prev[-1]} {question}"
    return question

def answer_question(document, history, question, mode="document", now_text=None):
    """history: list of previous ChatMessage (oldest first). Returns (answer_text, sources)."""
    k = settings.RAG_TOP_K + (4 if BROAD.search(question) else 0)
    hits = top_chunks(document, build_query(question, history), k=k)
    excerpts = "\n\n".join(f"[Excerpt {i + 1}]\n{c.text}" for i, (c, _) in enumerate(hits))
    overview = ""
    analysis = getattr(document, "analysis", None)
    if analysis and analysis.summary:
        overview = f"Document overview:\n{analysis.summary}\n\n"
    label = "Relevant excerpts" if mode == "document" else "Excerpts from the student's document (they may be unrelated to the question)"
    user_turn = (f"Document title: {document.title}\n\n{overview}{label}:\n{excerpts}\n\n"
                 f"Student's message: {question}")
    messages = [{"role": m.role, "content": m.content} for m in list(history)[-6:]]
    # The API requires the first message to be from the user and roles to alternate.
    while messages and messages[0]["role"] != "user":
        messages.pop(0)
    merged = []
    for m in messages:
        if merged and merged[-1]["role"] == m["role"]:
            merged[-1]["content"] += "\n" + m["content"]
        else:
            merged.append(m)
    if merged and merged[-1]["role"] == "user":
        merged.pop()
    merged.append({"role": "user", "content": user_turn})
    system = (SYSTEM if mode == "document" else SYSTEM_GENERAL) + TIME_RULE.format(now=now_text or current_time_text())
    text = ai.complete(system, merged, max_tokens=1500)
    head = text.replace("\u2019", "'").lstrip("*_#> \n").lower()
    if head.startswith(("general knowledge", "i couldn't find that")):
        hits = []          # the document was not the source of this answer, so do not cite passages
    sources = [{"chunk": c.chunk_index + 1, "score": round(s, 3), "excerpt": c.text[:220]} for c, s in hits[:5]]
    return text, sources
