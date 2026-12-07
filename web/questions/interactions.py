from functools import wraps

from django.db import transaction
from django.http import JsonResponse
from django.views.csrf import csrf_failure as default_csrf_failure

from .interaction_forms import CorrectAnswerForm, VoteForm
from .models import Question


def csrf_failure(request, reason=""):
    match = request.resolver_match
    if match and match.func in (vote, correct_answer):
        return JsonResponse({"error": "Не удалось проверить CSRF-токен. Обновите страницу."}, status=403)
    return default_csrf_failure(request, reason=reason)


def authenticated_post(view):
    @wraps(view)
    def wrapper(request, *args, **kwargs):
        if request.method != "POST":
            return JsonResponse({"error": "Требуется запрос POST."}, status=405, headers={"Allow": "POST"})
        if not request.user.is_authenticated:
            return JsonResponse({"error": "Войдите в аккаунт и повторите действие."}, status=401)
        return view(request, *args, **kwargs)

    return wrapper


@authenticated_post
@transaction.atomic
def vote(request, pk, model):
    form = VoteForm(request.POST)
    if not form.is_valid():
        return JsonResponse({"error": "Укажите оценку −1, 0 или 1."}, status=400)

    # Одна блокировка защищает и первый голос, и изменение уже существующего.
    publication = model.objects.select_for_update().filter(pk=pk).first()
    if publication is None:
        return JsonResponse({"error": "Публикация не найдена."}, status=404)
    form.save(publication, request.user)
    return JsonResponse({"rating": publication.votes, "my_vote": form.cleaned_data["value"]})


@authenticated_post
@transaction.atomic
def correct_answer(request, pk):
    question = Question.objects.select_for_update().filter(pk=pk).first()
    if question is None:
        return JsonResponse({"error": "Вопрос не найден."}, status=404)
    if question.author_id != request.user.pk:
        return JsonResponse({"error": "Выбрать правильный ответ может только автор вопроса."}, status=403)

    form = CorrectAnswerForm(request.POST, question=question)
    if not form.is_valid():
        return JsonResponse({"error": form.errors["answer_id"][0]}, status=400)
    answer = form.save()
    return JsonResponse({"correct_answer_id": answer.pk})
