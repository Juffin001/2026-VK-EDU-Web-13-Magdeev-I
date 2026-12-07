from smtplib import SMTPException

import requests
from celery import shared_task
from django.conf import settings
from django.core.mail import send_mail

from .models import Answer
from .sidebar import (
    refresh_best_users_cache,
    refresh_popular_tags_cache,
)


@shared_task(ignore_result=True)
def refresh_popular_tags():
    refresh_popular_tags_cache()


@shared_task(ignore_result=True)
def refresh_best_users():
    refresh_best_users_cache()


@shared_task(
    ignore_result=True,
    autoretry_for=(SMTPException, OSError),
    retry_backoff=5,
    retry_kwargs={"max_retries": 3},
)
def send_answer_notification(answer_id):
    answer = (
        Answer.objects
        .select_related("question__author", "author")
        .filter(pk=answer_id)
        .first()
    )

    if answer is None:
        return

    question = answer.question
    recipient = question.author

    if recipient is None or not recipient.email:
        return

    answer_url = (
        f"{settings.SITE_URL.rstrip('/')}"
        f"{answer.get_absolute_url()}"
    )

    title = " ".join(question.title.splitlines())

    message = (
        f"На ваш вопрос «{question.title}» появился новый ответ.\n\n"
        f"Автор ответа: {answer.author.get_username()}\n\n"
        f"{answer.text}\n\n"
        f"Открыть ответ: {answer_url}\n"
    )

    send_mail(
        subject=f"Новый ответ на вопрос: {title}",
        message=message,
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=[recipient.email],
        using="default",
    )

class CentrifugoPublishError(Exception):
    pass


@shared_task(
    ignore_result=True,
    autoretry_for=(
        requests.RequestException,
        CentrifugoPublishError,
    ),
    retry_backoff=5,
    retry_kwargs={"max_retries": 3},
)
def publish_new_answer(answer_id):
    answer = (
        Answer.objects
        .only("id", "question_id")
        .filter(pk=answer_id)
        .first()
    )

    if answer is None:
        return

    payload = {
        "channel": f"questions:{answer.question_id}",
        "data": {
            "type": "answer_created",
            "question_id": answer.question_id,
            "answer_id": answer.pk,
        },
    }

    response = requests.post(
        settings.CENTRIFUGO_API_URL,
        headers={
            "X-API-Key": settings.CENTRIFUGO_API_KEY,
        },
        json=payload,
        timeout=5,
    )

    response.raise_for_status()
    result = response.json()

    if not isinstance(result, dict):
        raise CentrifugoPublishError(
            "Centrifugo вернул неожиданный формат ответа."
        )

    if "error" in result:
        raise CentrifugoPublishError(
            f"Ошибка публикации в Centrifugo: {result['error']}"
        )

    if "result" not in result:
        raise CentrifugoPublishError(
            "Centrifugo не подтвердил публикацию."
        )