from django.urls import path

from . import views


app_name = "companies"
urlpatterns = [
    path("new", view=views.CompanyAppView.as_view(), name="create"),
    path("<uuid:pk>/", view=views.CompanyDetailView.as_view(), name="detail"),
    path("<uuid:pk>/edit", view=views.CompanyAppView.as_view(), name="update"),
    path("<uuid:pk>/delete", view=views.CompanyDeleteView.as_view(), name="delete"),
    path(
        "<uuid:company_pk>/email-texts/new",
        view=views.EmailTemplateCreateView.as_view(),
        name="email-template-create",
    ),
    path(
        "email-texts/<uuid:pk>/edit",
        view=views.EmailTemplateUpdateView.as_view(),
        name="email-template-update",
    ),
    path(
        "email-texts/<uuid:pk>/delete",
        view=views.EmailTemplateDeleteView.as_view(),
        name="email-template-delete",
    ),
]
