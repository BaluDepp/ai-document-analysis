from django.db import models
from documents.models import Document

class DocumentAnalysis(models.Model):
    document = models.OneToOneField(Document, on_delete=models.CASCADE, related_name="analysis")
    summary = models.TextField(blank=True)
    topics = models.JSONField(default=list)          # [{"name", "description"}]
    key_points = models.JSONField(default=list)      # ["..."]
    explanations = models.JSONField(default=dict)    # cache: topic -> markdown
    error_message = models.TextField(blank=True)
    model_used = models.CharField(max_length=80, blank=True)
    generated_at = models.DateTimeField(null=True, blank=True)

class GeneratedQuestion(models.Model):
    class Kind(models.TextChoices):
        STUDY = "study", "Study question"
        MCQ = "mcq", "Multiple choice"

    document = models.ForeignKey(Document, on_delete=models.CASCADE, related_name="questions")
    kind = models.CharField(max_length=10, choices=Kind.choices)
    question = models.TextField()
    options = models.JSONField(default=list, blank=True)            # MCQ: 4 option strings
    correct_answer = models.CharField(max_length=1, blank=True)     # MCQ: "A".."D"
    explanation = models.TextField(blank=True)                      # study: model answer / MCQ: why
    order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["kind", "order"]
