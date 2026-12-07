from django import forms
from django.db import transaction

from .models import Answer, Question, Tag


class QuestionForm(forms.ModelForm):
    tags = forms.CharField(
        label="Теги",
        required=False,
        help_text="До трёх тегов через запятую.",
        widget=forms.TextInput(attrs={"class": "settings-input", "placeholder": "python, django"}),
    )

    class Meta:
        model = Question
        fields = ("title", "text")
        labels = {"title": "Заголовок", "text": "Полный вопрос"}
        widgets = {
            "title": forms.TextInput(attrs={"class": "settings-input"}),
            "text": forms.Textarea(attrs={"class": "settings-input", "rows": 6}),
        }

    def clean_tags(self):
        names = {part.strip() for part in self.cleaned_data["tags"].split(",")}
        names.discard("")
        if len(names) > 3:
            raise forms.ValidationError("Укажите не более трёх разных тегов.")
        max_length = Tag._meta.get_field("text").max_length
        if any(len(name) > max_length for name in names):
            raise forms.ValidationError(f"Каждый тег должен быть не длиннее {max_length} символов.")
        return sorted(names)

    @transaction.atomic
    def save(self, *, author):
        self.instance.author = author
        question = super().save()
        tags = [Tag.objects.get_or_create(text=name)[0] for name in self.cleaned_data["tags"]]
        question.tags.set(tags)
        return question


class AnswerForm(forms.ModelForm):
    class Meta:
        model = Answer
        fields = ("text",)
        labels = {"text": "Ваш ответ"}
        widgets = {
            "text": forms.Textarea(attrs={
                "class": "answer-form-input",
                "rows": 6,
                "placeholder": "Введите свой ответ…",
            }),
        }

    def save(self, *, author, question):
        self.instance.author = author
        self.instance.question = question
        return super().save()

class SearchForm(forms.Form):
    q = forms.CharField(
        label="Поиск",
        required=False,
        max_length=200,
        strip=True,
    )