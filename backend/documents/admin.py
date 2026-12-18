from django.contrib import admin
from .models import Document, DocumentChunk, DocumentContent
admin.site.register(Document)
admin.site.register(DocumentContent)
admin.site.register(DocumentChunk)
