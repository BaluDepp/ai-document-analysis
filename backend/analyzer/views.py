from datetime import timedelta

from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from documents.models import Document
from .services import ai
from .services.analysis import explain_topic, start_analysis

def _doc(request, pk):
    return get_object_or_404(Document.objects.select_related("content"), pk=pk, owner=request.user)

def analysis_payload(doc):
    a = getattr(doc, "analysis", None)
    qs = list(doc.questions.all())
    return {
        "document_id": doc.id,
        "status": doc.analysis_status,
        "error_message": a.error_message if a else "",
        "summary": a.summary if a else "",
        "topics": a.topics if a else [],
        "key_points": a.key_points if a else [],
        "generated_at": a.generated_at if a else None,
        "study_questions": [{"id": q.id, "question": q.question, "answer": q.explanation} for q in qs if q.kind == "study"],
        "mcqs": [{"id": q.id, "question": q.question, "options": q.options, "correct": q.correct_answer,
                  "explanation": q.explanation} for q in qs if q.kind == "mcq"],
    }

class AnalysisView(APIView):
    def get(self, request, pk):
        return Response(analysis_payload(_doc(request, pk)))

class AnalyzeView(APIView):
    def post(self, request, pk):
        doc = _doc(request, pk)
        if doc.status != Document.Status.PROCESSED:
            return Response({"error": "Process the document before analyzing it."}, status=status.HTTP_409_CONFLICT)
        stale = timezone.now() - doc.updated_at > timedelta(minutes=10)
        if doc.analysis_status == Document.AnalysisStatus.PROCESSING and not stale:
            return Response({"error": "Analysis is already running."}, status=status.HTTP_409_CONFLICT)
        start_analysis(doc)
        doc.refresh_from_db()
        return Response(analysis_payload(doc), status=status.HTTP_202_ACCEPTED)

class ExplainView(APIView):
    def post(self, request, pk):
        doc = _doc(request, pk)
        topic = str(request.data.get("topic", "")).strip()
        if not topic or len(topic) > 200:
            return Response({"error": "Provide a topic (max 200 characters)."}, status=status.HTTP_400_BAD_REQUEST)
        if doc.status != Document.Status.PROCESSED:
            return Response({"error": "Document has not been processed yet."}, status=status.HTTP_409_CONFLICT)
        try:
            text = explain_topic(doc, topic)
        except ai.AIError as e:
            return Response({"error": e.message}, status=e.status)
        return Response({"topic": topic, "explanation": text})
