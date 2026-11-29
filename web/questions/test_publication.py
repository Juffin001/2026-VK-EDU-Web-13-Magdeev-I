from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from .models import Answer, Question, Tag


class PublicationTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.author = get_user_model().objects.create_user("author")
        cls.reader = get_user_model().objects.create_user("reader")
        cls.question = Question.objects.create(author=cls.author, title="Вопрос", text="Текст")

    def test_guest_reads_question_but_must_log_in_to_publish(self):
        detail = self.question.get_absolute_url()
        ask = reverse("questions:ask")
        self.assertEqual(self.client.get(detail).status_code, 200)
        self.assertRedirects(self.client.get(ask), f"/login/?next={ask}")
        self.assertRedirects(self.client.post(ask, {"title": "Тест", "text": "Текст"}), f"/login/?next={ask}")
        self.assertRedirects(self.client.post(detail, {"text": "Ответ"}), f"/login/?next={detail}")
        self.assertEqual(Question.objects.count(), 1)
        self.assertFalse(Answer.objects.exists())

    def test_question_reuses_tags_and_uses_session_author(self):
        self.client.force_login(self.reader)
        existing = Tag.objects.create(text="python")
        response = self.client.post(reverse("questions:ask"), {
            "title": "Как подключить Django?", "text": "Есть вопрос",
            "tags": " python, C#, python, UI/UX, ", "author": self.author.pk, "votes": 100,
        })
        question = Question.objects.get(title="Как подключить Django?")
        self.assertRedirects(response, question.get_absolute_url())
        self.assertEqual(question.author, self.reader)
        self.assertEqual(question.votes, 0)
        self.assertIn(existing, question.tags.all())
        self.assertSetEqual(set(question.tags.values_list("text", flat=True)), {"python", "C#", "UI/UX"})

    def test_invalid_question_preserves_input_and_writes_nothing(self):
        self.client.force_login(self.reader)
        ask = reverse("questions:ask")
        for tags in ("a,b,c,d", "я" * 51):
            with self.subTest(tags=tags):
                response = self.client.post(ask, {"title": "Заголовок", "text": "Содержание", "tags": tags})
                self.assertEqual(response.status_code, 200)
                self.assertIn("tags", response.context["form"].errors)
                self.assertContains(response, "Содержание")
                self.assertContains(response, tags)
        self.assertEqual(Question.objects.count(), 1)
        self.assertFalse(Tag.objects.exists())

    def test_answer_redirects_to_visible_anchor_and_ignores_extra_fields(self):
        self.client.force_login(self.reader)
        Answer.objects.bulk_create([
            Answer(question=self.question, author=self.author, text="Популярный", votes=1)
            for _ in range(30)
        ])
        detail = self.question.get_absolute_url()
        response = self.client.post(detail, {
            "text": "Новый ответ", "author": self.author.pk, "question": 0, "is_correct": True,
        })
        answer = Answer.objects.get(text="Новый ответ")
        self.assertRedirects(response, f"{detail}?page=2#answer-{answer.pk}")
        self.assertEqual(answer.author, self.reader)
        self.assertEqual(answer.question, self.question)
        self.assertFalse(answer.is_correct)
        second_page = self.client.get(detail, {"page": 2})
        self.assertContains(second_page, f'id="answer-{answer.pk}"')
        self.assertEqual(list(second_page.context["page_obj"]), [answer])
        invalid = self.client.post(f"{detail}?page=2", {"text": " "})
        self.assertEqual(invalid.status_code, 200)
        self.assertIn("text", invalid.context["answer_form"].errors)
        self.assertEqual(invalid.context["page_obj"].number, 2)
        self.assertEqual(Answer.objects.count(), 31)

    def test_answer_position_breaks_ties_by_date_then_id(self):
        answers = Answer.objects.bulk_create([
            Answer(question=self.question, author=self.reader, text="Ответ")
            for _ in range(31)
        ])
        oldest, newest = answers[0], answers[-1]
        Answer.objects.filter(question=self.question).update(created_at=oldest.created_at)
        newest.refresh_from_db()
        self.assertIn("?page=2#", oldest.get_absolute_url())
        self.assertIn("?page=1#", newest.get_absolute_url())
