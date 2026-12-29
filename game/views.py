import secrets
from django.db import IntegrityError, transaction
from django.shortcuts import render, redirect, get_object_or_404
from .models import Room, Player


def home(request):
    error = ""
    if request.method == "POST":
        name = request.POST.get("name", "").strip()[:40]
        action = request.POST.get("action")
        code = request.POST.get("code", "").strip().upper()
        token = request.session.get("player_token") or secrets.token_urlsafe(32)
        request.session["player_token"] = token
        if not name:
            error = "اكتب اسمك أولًا."
        elif action == "create":
            for _ in range(10):
                try:
                    with transaction.atomic():
                        room = Room.objects.create()
                        Player.objects.create(room=room, token=token, name=name, host=True)
                    return redirect("room", code=room.code)
                except IntegrityError:
                    continue
            error = "تعذر إنشاء الغرفة. حاول مجددًا."
        elif action == "join":
            room = Room.objects.filter(code=code).first()
            if not room:
                error = "كود الغرفة غير صحيح."
            else:
                player, created = Player.objects.get_or_create(room=room, token=token, defaults={"name": name})
                return redirect("room", code=room.code)
    return render(request, "home.html", {"error": error})


def room(request, code):
    room = get_object_or_404(Room, code=code.upper())
    player = Player.objects.filter(room=room, token=request.session.get("player_token", "")).first()
    if not player:
        return redirect("home")
    return render(request, "room.html", {"room": room, "player": player})


def display(request, code=None):
    if code is None:
        entered = request.GET.get("code", "").strip().upper()
        if entered:
            room = Room.objects.filter(code=entered).first()
            if room:
                return redirect("display_room", code=room.code)
            return render(request, "display_entry.html", {"error": "كود الغرفة غير صحيح."})
        return render(request, "display_entry.html")
    room = get_object_or_404(Room, code=code.upper())
    return render(request, "display.html", {"room": room})
