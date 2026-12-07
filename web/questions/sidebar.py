from datetime import timedelta

from dateutil.relativedelta import relativedelta
from django.contrib.auth import get_user_model
from django.db.models import Count, Q, Sum
from django.utils import timezone
from django.core.cache import cache

from .models import Answer, Question, Tag

POPULAR_TAGS_CACHE_KEY = "sidebar:popular_tags"
BEST_USERS_CACHE_KEY = "sidebar:best_users"

def build_popular_tags():
    now = timezone.now()
    period_start = now - relativedelta(months=3)

    tags = (
        Tag.objects.annotate(
            recent_question_count=Count(
                "questions",
                filter=Q(
                    questions__created_at__gte=period_start,
                    questions__created_at__lte=now,
                ),
            )
        )
        .filter(recent_question_count__gt=0)
        .order_by("-recent_question_count", "text")[:10]
    )

    return [
        {
            "text": tag.text,
            "url": tag.get_absolute_url(),
        }
        for tag in tags
    ]

def build_best_users():
    now = timezone.now()
    period_start = now - timedelta(days=7)

    question_scores = (
        Question.objects.filter(
            created_at__gte=period_start,
            created_at__lte=now,
            author__isnull=False,
        )
        .order_by()
        .values("author_id")
        .annotate(total=Sum("votes"))
    )

    answer_scores = (
        Answer.objects.filter(
            created_at__gte=period_start,
            created_at__lte=now,
        )
        .order_by()
        .values("author_id")
        .annotate(total=Sum("votes"))
    )

    scores = {}

    for queryset in (question_scores, answer_scores):
        for row in queryset:
            author_id = row["author_id"]
            scores[author_id] = (
                scores.get(author_id, 0) + row["total"]
            )

    best_user_ids = sorted(
        scores,
        key=lambda user_id: (-scores[user_id], user_id),
    )[:10]

    User = get_user_model()

    usernames = dict(
        User.objects.filter(pk__in=best_user_ids)
        .values_list("pk", "username")
    )

    return [
        usernames[user_id]
        for user_id in best_user_ids
        if user_id in usernames
    ]

def refresh_popular_tags_cache():
    data = build_popular_tags()
    cache.set(POPULAR_TAGS_CACHE_KEY, data)
    return data


def refresh_best_users_cache():
    data = build_best_users()
    cache.set(BEST_USERS_CACHE_KEY, data)
    return data


def get_popular_tags():
    data = cache.get(POPULAR_TAGS_CACHE_KEY)

    if data is None:
        data = refresh_popular_tags_cache()

    return data


def get_best_users():
    data = cache.get(BEST_USERS_CACHE_KEY)

    if data is None:
        data = refresh_best_users_cache()

    return data