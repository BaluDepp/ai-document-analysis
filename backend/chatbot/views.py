from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from analyzer.services import ai
from documents.models import Document
from .models import ChatMessage, ChatSession
from .services.rag import answer_question, current_time_text

def _msg(m):
    return {"id": m.id, "role": m.role, "content": m.content, "sources": m.sources, "created_at": m.created_at}

class ChatView(APIView):
    """GET history / POST message / DELETE clear history, all scoped to (current user, document)."""

    def _session(self, request, doc_id):
        doc = get_object_or_404(Document.objects.select_related("content"), pk=doc_id, owner=request.user)
        session, _ = ChatSession.objects.get_or_create(user=request.user, document=doc)
        return doc, session

    def get(self, request, doc_id):
        doc, session = self._session(request, doc_id)
        return Response({"document_id": doc.id, "title": doc.title, "messages": [_msg(m) for m in session.messages.all()]})

    def post(self, request, doc_id):
        doc, session = self._session(request, doc_id)
        text = str(request.data.get("message", "")).strip()
        if not text:
            return Response({"error": "Message cannot be empty."}, status=status.HTTP_400_BAD_REQUEST)
        if len(text) > 2000:
            return Response({"error": "Message is too long (max 2000 characters)."}, status=status.HTTP_400_BAD_REQUEST)
        mode = str(request.data.get("mode", "document"))
        if mode not in ("document", "general"):
            return Response({"error": "mode must be 'document' or 'general'."}, status=status.HTTP_400_BAD_REQUEST)
        if doc.status != Document.Status.PROCESSED:
            return Response({"error": "This document has not been processed yet."}, status=status.HTTP_409_CONFLICT)
        history = list(session.messages.all())
        try:
            now_text = current_time_text(request.data.get("client_time"), request.data.get("timezone"))
            answer, sources = answer_question(doc, history, text, mode, now_text=now_text)
        except ai.AIError as e:
            return Response({"error": e.message}, status=e.status)
        user_msg = ChatMessage.objects.create(session=session, role="user", content=text)
        bot_msg = ChatMessage.objects.create(session=session, role="assistant", content=answer, sources=sources)
        return Response({"user_message": _msg(user_msg), "assistant_message": _msg(bot_msg)}, status=status.HTTP_201_CREATED)

    def delete(self, request, doc_id):
        _, session = self._session(request, doc_id)
        session.messages.all().delete()
        return Response(status=status.HTTP_204_NO_CONTENT)
