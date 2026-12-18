from django.conf import settings
from rest_framework import serializers

PDF_MAGIC = b"%PDF"
ZIP_MAGIC = b"PK\x03\x04"  # DOCX is a zip container

def validate_uploaded_file(f):
    """Validate extension, size, emptiness, and that content matches the extension."""
    name = f.name or ""
    ext = name.rsplit(".", 1)[-1].lower() if "." in name else ""
    if ext not in settings.ALLOWED_DOCUMENT_EXTENSIONS:
        raise serializers.ValidationError(
            f"Unsupported file type '.{ext}'. Allowed: {', '.join(settings.ALLOWED_DOCUMENT_EXTENSIONS).upper()}.")
    max_bytes = settings.MAX_UPLOAD_SIZE_MB * 1024 * 1024
    if f.size == 0:
        raise serializers.ValidationError("The file is empty.")
    if f.size > max_bytes:
        raise serializers.ValidationError(f"File too large. Maximum size is {settings.MAX_UPLOAD_SIZE_MB} MB.")

    head = f.read(8)
    f.seek(0)
    if ext == "pdf" and not head.startswith(PDF_MAGIC):
        raise serializers.ValidationError("This file does not appear to be a valid PDF.")
    if ext == "docx" and not head.startswith(ZIP_MAGIC):
        raise serializers.ValidationError("This file does not appear to be a valid DOCX.")
    if ext == "txt":
        sample = f.read(4096)
        f.seek(0)
        is_utf16 = sample.startswith((b"\xff\xfe", b"\xfe\xff"))
        if not is_utf16 and b"\x00" in sample:
            raise serializers.ValidationError("This file does not appear to be plain text.")
    f.seek(0)
    return ext
