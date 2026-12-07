from django.urls import path
from . import interactions, realtime, search, views
from .models import Answer, Question

app_name = 'questions'

urlpatterns = [
    path('', views.index, name='index'),
    path('hot/', views.hot, name='hot'),
    path('ask/', views.ask, name='ask'),
    path("question/<int:pk>/", views.question, name="question"),
    path("question/<int:pk>/vote/", interactions.vote, {"model": Question}, name="question_vote"),
    path("answer/<int:pk>/vote/", interactions.vote, {"model": Answer}, name="answer_vote"),
    path("question/<int:pk>/correct-answer/", interactions.correct_answer, name="correct_answer"),
    path('tag/<path:tag_text>/', views.tag, name='tag'),
    path(
    "realtime/token/",
    realtime.connection_token,
    name="connection_token",
    ),
    path(
    "question/<int:question_id>/answer/<int:answer_id>/fragment/",
    realtime.answer_fragment,
    name="answer_fragment",
    ),
    path(
        "search/suggestions/",
        search.search_suggestions,
        name="search_suggestions",
    ),
]
