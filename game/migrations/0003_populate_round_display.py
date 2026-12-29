from datetime import timedelta
import random
from django.db import migrations
from django.utils import timezone


def populate_rounds(apps, schema_editor):
    Round = apps.get_model("game", "Round")
    Question = apps.get_model("game", "Question")
    for item in Round.objects.select_related("question").all().iterator():
        question = item.question
        if not question.answers:
            continue
        options = [question.answers[0]]
        for other in Question.objects.filter(category=question.category).exclude(pk=question.pk):
            if other.answers and other.answers[0] not in options:
                options.append(other.answers[0])
        options = options[:4]
        random.shuffle(options)
        item.options = options
        item.deadline = (item.created if item.revealed else timezone.now()) + timedelta(seconds=30)
        item.save(update_fields=["options", "deadline"])


class Migration(migrations.Migration):
    dependencies = [("game", "0002_round_deadline_round_options")]
    operations = [migrations.RunPython(populate_rounds, migrations.RunPython.noop)]
