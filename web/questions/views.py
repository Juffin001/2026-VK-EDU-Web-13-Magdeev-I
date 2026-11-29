from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import redirect_to_login
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_http_methods

from .forms import AnswerForm, QuestionForm
from .models import ANSWERS_PER_PAGE, Answer, Question, Tag
from .utils import paginate, paginate_questions

def index(request):
    page = paginate_questions(Question.objects.new(), request)

    return render(request, 'questions/index.html', {
        'questions': page,
        'page_obj': page,
    })

def hot(request):
    page = paginate_questions(Question.objects.hot(), request)

    return render(request, 'questions/index.html', {
        'questions': page,
        'page_obj': page,
    })

@login_required
@require_http_methods(["GET", "HEAD", "POST"])
def ask(request):
    form = QuestionForm(request.POST if request.method == "POST" else None)
    if request.method == "POST" and form.is_valid():
        new_question = form.save(author=request.user)
        messages.success(request, "Вопрос опубликован.")
        return redirect(new_question)
    return render(request, "questions/ask.html", {"form": form})

@require_http_methods(["GET", "HEAD", "POST"])
def question(request, pk):
    current_question = get_object_or_404(
        Question.objects.with_user_vote(request.user).select_related("author__profile"), pk=pk,
    )
    if request.method == "POST" and not request.user.is_authenticated:
        return redirect_to_login(request.get_full_path())

    form = AnswerForm(request.POST if request.method == "POST" else None)
    if request.method == "POST" and form.is_valid():
        answer = form.save(author=request.user, question=current_question)
        messages.success(request, "Ответ опубликован.")
        return redirect(answer)

    answers = Answer.objects.for_question(current_question).with_user_vote(request.user).select_related("author__profile")
    page = paginate(answers, request, per_page=ANSWERS_PER_PAGE)
    return render(request, "questions/question.html", {
        "question": current_question,
        "page_obj": page,
        "answer_form": form,
    })

def tag(request, tag_text):
    current_tag = get_object_or_404(Tag, text=tag_text)
    page = paginate_questions(Question.objects.by_tag(current_tag), request)

    return render(request, "questions/tag.html", {
        "tag": current_tag,
        "questions": page,
        "page_obj": page,
    })
