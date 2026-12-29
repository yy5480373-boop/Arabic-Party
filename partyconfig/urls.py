from django.urls import path
from game import views

urlpatterns = [
    path("", views.home, name="home"),
    path("room/<str:code>/", views.room, name="room"),
    path("display/", views.display, name="display"),
    path("display/<str:code>/", views.display, name="display_room"),
]
