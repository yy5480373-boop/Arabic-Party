from django.urls import re_path
from .consumers import PartyConsumer, DisplayConsumer

websocket_urlpatterns = [
    re_path(r"^ws/room/(?P<code>[A-Z0-9]{6})/$", PartyConsumer.as_asgi()),
    re_path(r"^ws/display/(?P<code>[A-Z0-9]{6})/$", DisplayConsumer.as_asgi()),
]
