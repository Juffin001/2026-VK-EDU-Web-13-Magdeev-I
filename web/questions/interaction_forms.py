from django import forms
from django.db.models import F

from core.models import Profile

from .models import Answer, Question


class VoteForm(forms.Form):
    value = forms.TypedChoiceField(
        choices=((-1, "Против"), (0, "Снять голос"), (1, "За")),
        coerce=int,
    )

    def save(self, publication, user):
        likes = publication.questionlikes if isinstance(publication, Question) else publication.answerlikes
        previous = likes.filter(user=user).first()
        new_value = self.cleaned_data["value"]
        old_value = previous.value if previous else 0
        delta = new_value - old_value
        if delta == 0:
            return

        if new_value == 0:
            previous.delete()
        elif previous is None:
            likes.create(user=user, value=new_value)
        else:
            previous.value = new_value
            previous.save(update_fields=["value"])

        publication.votes += delta
        publication.save(update_fields=["votes"])
        if publication.author_id is not None:
            profile, _ = Profile.objects.get_or_create(user_id=publication.author_id)
            Profile.objects.filter(pk=profile.pk).update(rating=F("rating") + delta)


class CorrectAnswerForm(forms.Form):
    answer_id = forms.ModelChoiceField(
        queryset=Answer.objects.none(),
        error_messages={"invalid_choice": "Ответ к этому вопросу не найден."},
    )

    def __init__(self, data, *, question):
        super().__init__(data)
        self.question = question
        self.fields["answer_id"].queryset = question.answers.select_for_update()

    def save(self):
        answer = self.cleaned_data["answer_id"]
        self.question.answers.filter(is_correct=True).exclude(pk=answer.pk).update(is_correct=False)
        if not answer.is_correct:
            answer.is_correct = True
            answer.save(update_fields=["is_correct"])
        return answer
