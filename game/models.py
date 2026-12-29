import secrets
import string
from django.db import models


def make_code():
    return "".join(secrets.choice(string.ascii_uppercase + string.digits) for _ in range(6))


class Question(models.Model):
    CATEGORIES = [
        ("movies", "أفلام"), ("general", "معلومات عامة"), ("football", "كورة"),
        ("religion", "دين"), ("bus", "أتوبيس كومبليت"),
    ]
    category = models.CharField(max_length=20, choices=CATEGORIES)
    text = models.CharField(max_length=400)
    answers = models.JSONField(default=list)


class Room(models.Model):
    code = models.CharField(max_length=6, unique=True, default=make_code)
    revision = models.PositiveIntegerField(default=0)
    created = models.DateTimeField(auto_now_add=True)


class Player(models.Model):
    room = models.ForeignKey(Room, on_delete=models.CASCADE, related_name="players")
    token = models.CharField(max_length=80)
    name = models.CharField(max_length=40)
    host = models.BooleanField(default=False)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["room", "token"], name="unique_room_player")]


class Round(models.Model):
    room = models.ForeignKey(Room, on_delete=models.CASCADE, related_name="rounds")
    question = models.ForeignKey(Question, on_delete=models.PROTECT)
    revealed = models.BooleanField(default=False)
    options = models.JSONField(default=list)
    deadline = models.DateTimeField(null=True, blank=True)
    created = models.DateTimeField(auto_now_add=True)


class Answer(models.Model):
    round = models.ForeignKey(Round, on_delete=models.CASCADE, related_name="answers")
    player = models.ForeignKey(Player, on_delete=models.CASCADE, related_name="answers")
    text = models.CharField(max_length=200)
    confidence = models.PositiveSmallIntegerField()
    points = models.IntegerField(null=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["round", "player"], name="unique_round_answer")]
