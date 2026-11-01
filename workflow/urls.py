from django.urls import path

from . import views

urlpatterns = [
    path('health/', views.health_check, name='health_check'),
    path("", views.dashboard, name="dashboard"),
    path("case/<int:case_id>/", views.case_detail, name="case_detail"),
    path(
        "case/<int:case_id>/task/<int:task_id>/",
        views.toggle_task,
        name="toggle_task",
    ),
    path("case/<int:case_id>/message/", views.send_message, name="send_message"),
    path("case/<int:case_id>/upload/", views.upload_document, name="upload_document"),
    path(
        "case/<int:case_id>/documents/<int:document_id>/download/",
        views.download_document,
        name="download_document",
    ),
    path(
        "case/<int:case_id>/researchyar/",
        views.update_researchyar,
        name="update_researchyar",
    ),
]
