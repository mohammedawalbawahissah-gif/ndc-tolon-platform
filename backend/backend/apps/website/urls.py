from django.urls import path

from apps.analytics.api import CountView
from apps.core.views import health

from . import views

urlpatterns = [
    path("health/", health, name="health"),
    path("site/", views.SiteView.as_view()),
    path("page-view/", CountView.as_view()),
    path("pages/<slug:key>/", views.PageView.as_view()),
    path("categories/", views.CategoriesView.as_view()),
    path("publications/", views.PublicationsView.as_view()),
    path("publications/<slug:slug>/", views.PublicationView.as_view()),
    path("leaders/", views.LeadersView.as_view()),
    path("leaders/<uuid:pk>/", views.LeaderView.as_view()),
    path("events/", views.EventsView.as_view()),
    path("events/<slug:slug>/", views.EventView.as_view()),
    path("events/<slug:slug>/register/", views.RegisterView.as_view()),
    path("enquiries/", views.EnquiryView.as_view()),
    path("structure/", views.StructureView.as_view()),
    path("structure/areas/<slug:slug>/", views.AreaView.as_view()),
    path("structure/branches/<slug:slug>/", views.BranchView.as_view()),
    path("gallery/", views.GalleryView.as_view()),
    path("files/<uuid:pk>/", views.FileView.as_view(), name="public-file"),
]
