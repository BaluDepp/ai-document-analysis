from rest_framework import serializers
from .models import Document, DocumentContent
from .validators import validate_uploaded_file

class DocumentSerializer(serializers.ModelSerializer):
    chunk_count = serializers.IntegerField(source="chunks.count", read_only=True)
    word_count = serializers.SerializerMethodField()
    file_url = None  # files are never exposed by URL

    class Meta:
        model = Document
        fields = ["id", "title", "original_filename", "file_type", "file_size", "status",
                  "analysis_status", "error_message", "created_at", "updated_at", "chunk_count", "word_count"]
        read_only_fields = fields

    def get_word_count(self, obj):
        c = getattr(obj, "content", None)
        return c.word_count if c else 0

class DocumentUploadSerializer(serializers.Serializer):
    file = serializers.FileField()
    title = serializers.CharField(required=False, allow_blank=True, max_length=255)

    def validate_file(self, f):
        self._ext = validate_uploaded_file(f)
        return f

    def create(self, validated):
        f, owner = validated["file"], self.context["request"].user
        title = (validated.get("title") or "").strip() or f.name.rsplit(".", 1)[0][:255]
        return Document.objects.create(owner=owner, title=title, original_filename=f.name[:255],
                                       file=f, file_type=self._ext, file_size=f.size)

class DocumentContentSerializer(serializers.ModelSerializer):
    class Meta:
        model = DocumentContent
        fields = ["cleaned_text", "page_count", "word_count", "char_count"]
