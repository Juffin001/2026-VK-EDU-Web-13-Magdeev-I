import re

from django.contrib.postgres.search import Lexeme, SearchQuery, SearchRank, SearchVector
from django.http import JsonResponse
from django.views.decorators.http import require_GET

from .forms import SearchForm
from .models import Question


def build_search_query(text):
    words = re.findall(r"[^\W_]+", text)

    if not words:
        return None

    # Последнее слово может быть ещё не допечатано.
    expression = Lexeme(words[-1], prefix=True)

    # Остальные слова тоже должны присутствовать в вопросе.
    for word in words[:-1]:
        expression = expression & Lexeme(word)

    return SearchQuery(expression, config="russian")


@require_GET
def search_suggestions(request):
    form = SearchForm(request.GET)

    if not form.is_valid():
        return JsonResponse(
            {
                "results": [],
                "error": form.errors["q"][0],
            },
            status=400,
        )

    text = form.cleaned_data["q"]

    if len(text) < 2:
        return JsonResponse({"results": []})

    query = build_search_query(text)

    if query is None:
        return JsonResponse({"results": []})

    vector = SearchVector(
        "title",
        "text",
        config="russian",
    )

    questions = (
        Question.objects
        .alias(search=vector)
        .filter(search=query)
        .annotate(rank=SearchRank(vector, query))
        .order_by("-rank", "-pk")
        .only("id", "title")[:8]
    )

    results = [
        {
            "id": question.pk,
            "title": question.title,
            "url": question.get_absolute_url(),
        }
        for question in questions
    ]

    return JsonResponse({"results": results})