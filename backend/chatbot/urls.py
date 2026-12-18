from django.urls import path
from .views import ChatView

urlpatterns = [path("<int:doc_id>/", ChatView.as_view())]
