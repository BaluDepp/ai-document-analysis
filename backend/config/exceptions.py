from rest_framework.views import exception_handler

def api_exception_handler(exc, context):
    """Uniform error shape: {"error": "...", "details": {...}}"""
    response = exception_handler(exc, context)
    if response is None:
        return None
    data = response.data
    if isinstance(data, dict) and "detail" in data and len(data) == 1:
        response.data = {"error": str(data["detail"])}
    else:
        response.data = {"error": "Validation failed.", "details": data}
    return response
