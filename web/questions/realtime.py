import jwt

from django.conf import settings
from django.http import JsonResponse
from django.shortcuts import get_object_or_404
from django.template.loader import render_to_string
from django.utils import timezone
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET

from .models import ANSWERS_PER_PAGE, Answer
from .utils import paginate


@never_cache
@require_GET
def connection_token(request):
    if request.user.is_authenticated:
        user_id = str(request.user.pk)
    else:
        user_id = ""

    payload = {
        "sub": user_id,
        "exp": (
            int(timezone.now().timestamp())
            + settings.CENTRIFUGO_TOKEN_TTL
        ),
    }

    token = jwt.encode(
        payload,
        settings.CENTRIFUGO_TOKEN_SECRET,
        algorithm="HS256",
    )

    return JsonResponse({"token": token})

@never_cache
@require_GET
def answer_fragment(request, question_id, answer_id):
    answer = get_object_or_404(
        Answer.objects
        .with_user_vote(request.user)
        .select_related("author__profile", "question"),
        pk=answer_id,
        question_id=question_id,
    )

    question = answer.question

    html = render_to_string(
        "questions/partials/answer.html",
        {
            "answer": answer,
            "question": question,
        },
        request=request,
    )

    page_obj = paginate(
        Answer.objects.for_question(question),
        request,
        per_page=ANSWERS_PER_PAGE,
    )

    pagination_html = ""

    if page_obj.has_other_pages():
        pagination_html = render_to_string(
            "questions/partials/footer_with_pagination.html",
            {"page_obj": page_obj},
            request=request,
        )

    return JsonResponse({
        "answer_id": answer.pk,
        "question_id": question.pk,
        "html": html,
        "total_count": page_obj.paginator.count,
        "pagination_html": pagination_html,
    })