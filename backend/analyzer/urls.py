from django.urls import path
from . import views

urlpatterns = [
    path("<int:pk>/analysis/", views.AnalysisView.as_view()),
    path("<int:pk>/analyze/", views.AnalyzeView.as_view()),
    path("<int:pk>/explain/", views.ExplainView.as_view()),
]
