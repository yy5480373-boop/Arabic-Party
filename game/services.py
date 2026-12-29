import random
import re
import unicodedata
from datetime import timedelta
from django.utils import timezone
from django.db import transaction
from django.db.models import F, Sum, Value, IntegerField
from django.db.models.functions import Coalesce
from .models import Room, Player, Question, Round, Answer


def normalize(text):
    text = unicodedata.normalize("NFKC", text).lower()
    text = "".join(c for c in text if unicodedata.category(c) != "Mn" and c != "ـ")
    text = text.translate(str.maketrans("أإآٱى", "ااااي"))
    return " ".join(re.sub(r"[^\w\s]", " ", text).split())


def player_id(code, token):
    return Player.objects.filter(room__code=code, token=token).values_list("id", flat=True).first()


def make_options(question):
    correct = question.answers[0]
    excluded = {normalize(a) for a in question.answers}
    distractors = []
    for other in Question.objects.filter(category=question.category).exclude(pk=question.pk):
        for answer in other.answers[:1]:
            key = normalize(answer)
            if key and key not in excluded:
                excluded.add(key)
                distractors.append(answer)
    options = [correct] + random.sample(distractors, min(3, len(distractors)))
    random.shuffle(options)
    return options


def display_snapshot(code):
    room = Room.objects.get(code=code)
    current = room.rounds.select_related("question").order_by("-id").first()
    scores = dict(room.players.annotate(total=Coalesce(Sum("answers__points"), Value(0), output_field=IntegerField())).values_list("id", "total"))
    data = {"code": code, "players": len(scores), "server_now": timezone.now().timestamp(),
            "round": None, "recent": []}
    if current:
        data["round"] = {
            "text": current.question.text, "category": current.question.get_category_display(),
            "deadline": current.deadline.timestamp() if current.deadline else None,
            "revealed": current.revealed,
            "correct": current.question.answers[0] if current.revealed else None,
        }
        data["recent"] = [{"name": a.player.name, "score": scores.get(a.player_id, 0)}
                          for a in current.answers.select_related("player").order_by("-id")[:5]]
    return data


def snapshot(code, player_pk):
    room = Room.objects.get(code=code)
    player = Player.objects.get(pk=player_pk, room=room)
    current = room.rounds.select_related("question").order_by("-id").first()
    scores = list(room.players.annotate(score=Coalesce(Sum("answers__points"), Value(0), output_field=IntegerField())).order_by("-score", "name", "id").values("id", "name", "score", "host"))
    for score in scores:
        score["score"] = score["score"] or 0
    data = {
        "host": player.host, "player_id": player.pk, "scores": scores,
        "round": None, "categories": Question.CATEGORIES, "server_now": timezone.now().timestamp(),
    }
    if current:
        answers = current.answers.select_related("player")
        mine = answers.filter(player=player).first()
        info = {
            "id": current.pk, "options": current.options,
            "deadline": current.deadline.timestamp() if current.deadline else None,
            "category": current.question.get_category_display(),
            "revealed": current.revealed, "count": answers.count(),
            "answered": mine is not None,
            "my_points": mine.points if mine and current.revealed else None,
        }
        if current.revealed:
            info["correct"] = current.question.answers[0]
            if player.host:
                info["answers"] = [
                    {"id": a.pk, "name": a.player.name, "text": a.text,
                     "confidence": a.confidence, "points": a.points}
                    for a in answers
                ]
        data["round"] = info
    return data


@transaction.atomic
def action(code, player_pk, payload):
    # Serialize writes to this room, including on SQLite.
    Room.objects.filter(code=code).update(revision=F("revision") + 1)
    room = Room.objects.get(code=code)
    player = Player.objects.get(pk=player_pk, room=room)
    current = room.rounds.select_related("question").order_by("-id").first()
    kind = payload.get("type")
    if kind in {"open", "reveal", "judge"} and not player.host:
        raise ValueError("التحكم في الأسئلة متاح للهوست فقط.")
    if kind == "open":
        if current and not current.revealed:
            raise ValueError("اكشف الإجابة الحالية أولًا.")
        category = payload.get("category")
        if category not in dict(Question.CATEGORIES):
            raise ValueError("اختر قسمًا صحيحًا.")
        used = room.rounds.values_list("question_id", flat=True)
        options = list(Question.objects.filter(category=category).exclude(pk__in=used))
        if not options:
            raise ValueError("خلصت أسئلة القسم في هذه الغرفة.")
        question = random.choice(options)
        Round.objects.create(room=room, question=question, options=make_options(question),
                             deadline=timezone.now() + timedelta(seconds=30))
    elif kind == "answer":
        if not current or current.revealed or payload.get("round_id") != current.pk:
            raise ValueError("السؤال لم يعد مفتوحًا.")
        if current.deadline and timezone.now() >= current.deadline:
            raise ValueError("انتهى وقت الإجابة.")
        text = str(payload.get("text", "")).strip()
        confidence = payload.get("confidence")
        if not text or len(text) > 200 or type(confidence) is not int or not 1 <= confidence <= 10:
            raise ValueError("اكتب إجابة واختر ثقة من ١ إلى ١٠.")
        if current.options and text not in current.options:
            raise ValueError("اختر إجابة من الأزرار.")
        if current.answers.filter(player=player).exists():
            raise ValueError("إجابتك اتسجلت بالفعل.")
        Answer.objects.create(round=current, player=player, text=text, confidence=confidence)
    elif kind == "reveal":
        if not current or current.revealed:
            raise ValueError("لا يوجد سؤال مفتوح.")
        accepted = {normalize(a) for a in current.question.answers}
        for answer in current.answers.all():
            answer.points = answer.confidence if normalize(answer.text) in accepted else -answer.confidence
            answer.save(update_fields=["points"])
        current.revealed = True
        current.save(update_fields=["revealed"])
    elif kind == "judge":
        if not current or not current.revealed or type(payload.get("correct")) is not bool:
            raise ValueError("لا يمكن تعديل النتيجة الآن.")
        answer = current.answers.filter(pk=payload.get("answer_id")).first()
        if not answer:
            raise ValueError("الإجابة غير موجودة.")
        answer.points = answer.confidence if payload["correct"] else -answer.confidence
        answer.save(update_fields=["points"])
    else:
        raise ValueError("طلب غير معروف.")

