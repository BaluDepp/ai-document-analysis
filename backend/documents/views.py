from django.db.models import Count, Q
from rest_framework import mixins, status, viewsets
from rest_framework.decorators import action
from rest_framework.parsers import FormParser, MultiPartParser
from rest_framework.response import Response

from .models import Document
from .serializers import DocumentContentSerializer, DocumentSerializer, DocumentUploadSerializer
from .services.pipeline import process_document

class DocumentViewSet(mixins.ListModelMixin, mixins.RetrieveModelMixin,
                      mixins.DestroyModelMixin, viewsets.GenericViewSet):
    serializer_class = DocumentSerializer
    parser_classes = [MultiPartParser, FormParser]

    def get_queryset(self):
        # Every query is scoped to the requesting user -> other users' IDs return 404.
        return Document.objects.filter(owner=self.request.user).select_related("content")

    def create(self, request):
        s = DocumentUploadSerializer(data=request.data, context={"request": request})
        s.is_valid(raise_exception=True)
        doc = s.save()
        return Response(DocumentSerializer(doc).data, status=status.HTTP_201_CREATED)

    def perform_destroy(self, instance):
        instance.file.delete(save=False)  # remove the file from disk too
        instance.delete()

    @action(detail=True, methods=["post"])
    def process(self, request, pk=None):
        doc = self.get_object()
        if doc.status == Document.Status.PROCESSING:
            return Response({"error": "Document is already being processed."}, status=status.HTTP_409_CONFLICT)
        doc = process_document(doc)
        doc.refresh_from_db()
        code = status.HTTP_200_OK if doc.status == Document.Status.PROCESSED else status.HTTP_422_UNPROCESSABLE_ENTITY
        return Response(DocumentSerializer(doc).data, status=code)

    @action(detail=True, methods=["get"])
    def content(self, request, pk=None):
        doc = self.get_object()
        if not hasattr(doc, "content"):
            return Response({"error": "Document has not been processed yet."}, status=status.HTTP_404_NOT_FOUND)
        return Response(DocumentContentSerializer(doc.content).data)

    @action(detail=False, methods=["get"])
    def stats(self, request):
        qs = self.get_queryset()
        agg = qs.aggregate(
            total=Count("id"),
            processed=Count("id", filter=Q(status="processed")),
            analyzed=Count("id", filter=Q(analysis_status="completed")),
            failed=Count("id", filter=Q(status="failed")))
        by_type = {r["file_type"]: r["n"] for r in qs.values("file_type").annotate(n=Count("id"))}
        recent = DocumentSerializer(qs[:5], many=True).data
        return Response({**agg, "by_type": by_type, "recent": recent})
