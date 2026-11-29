from django.contrib.auth import get_user_model
from django.test import Client, TestCase
from django.urls import reverse

from core.models import Profile
from .models import Answer, AnswerLike, Question, QuestionLike


class InteractionTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.author = get_user_model().objects.create_user("author")
        cls.reader = get_user_model().objects.create_user("reader")
        cls.question = Question.objects.create(author=cls.author, title="Вопрос", text="Текст")
        cls.answer = Answer.objects.create(question=cls.question, author=cls.reader, text="Ответ")

    def test_change_cancel_and_repeat_vote(self):
        self.client.force_login(self.reader)
        url = reverse("questions:question_vote", args=[self.question.pk])
        for value, rating in [(1, 1), (1, 1), (-1, -1), (0, 0), (0, 0)]:
            with self.subTest(value=value, rating=rating):
                self.assertEqual(self.client.post(url, {"value": value}).json(), {"rating": rating, "my_vote": value})
                self.question.refresh_from_db()
                self.assertEqual(self.question.votes, rating)
                self.assertEqual(Profile.objects.get(user=self.author).rating, rating)
                self.assertEqual(QuestionLike.objects.count(), int(value != 0))

    def test_answer_votes_from_two_readers_are_independent(self):
        url = reverse("questions:answer_vote", args=[self.answer.pk])
        self.client.force_login(self.author)
        self.assertEqual(self.client.post(url, {"value": 1}).json()["rating"], 1)
        self.client.force_login(self.reader)
        self.assertEqual(self.client.post(url, {"value": -1}).json()["rating"], 0)
        self.assertEqual(AnswerLike.objects.count(), 2)
        self.client.post(url, {"value": 0})
        self.answer.refresh_from_db()
        self.assertEqual(self.answer.votes, 1)
        self.assertEqual(Profile.objects.get(user=self.reader).rating, 1)

    def test_only_owner_can_move_the_mark_within_the_question(self):
        url = reverse("questions:correct_answer", args=[self.question.pk])
        alt = Answer.objects.create(question=self.question, author=self.reader, text="Ещё один ответ")
        unrelated = Question.objects.create(author=self.author, title="Другая тема", text="Текст")
        outsider = Answer.objects.create(question=unrelated, author=self.reader, text="Ответ на другую тему")
        self.client.force_login(self.reader)
        self.assertEqual(self.client.post(url, {"answer_id": self.answer.pk}).status_code, 403)
        self.client.force_login(self.author)
        for answer in (self.answer, alt, alt):
            self.assertEqual(self.client.post(url, {"answer_id": answer.pk}).json(), {"correct_answer_id": answer.pk})
            self.assertEqual(list(Answer.objects.filter(is_correct=True)), [answer])
        self.assertEqual(self.client.post(url, {"answer_id": outsider.pk}).status_code, 400)
        self.assertEqual(list(Answer.objects.filter(is_correct=True)), [alt])

    def test_json_errors_leave_database_unchanged(self):
        vote = reverse("questions:question_vote", args=[self.question.pk])
        correct = reverse("questions:correct_answer", args=[self.question.pk])
        csrf_client = Client(enforce_csrf_checks=True)
        csrf_client.force_login(self.author)
        for url in [vote, correct]:
            response = self.client.get(url)
            self.assertEqual(response.status_code, 405)
            self.assertIn("error", response.json())
            self.assertEqual(self.client.post(url).status_code, 401)
            response = csrf_client.post(url)
            self.assertEqual(response.status_code, 403)
            self.assertIn("error", response.json())
        self.client.force_login(self.author)
        self.assertEqual(self.client.post(vote, {"value": 7}).status_code, 400)
        self.assertEqual(self.client.post(correct, {"answer_id": "abc"}).status_code, 400)
        missing = reverse("questions:answer_vote", args=[self.answer.pk + 100])
        self.assertEqual(self.client.post(missing, {"value": -1}).status_code, 404)
        self.assertFalse(QuestionLike.objects.exists())
        self.assertFalse(Answer.objects.filter(is_correct=True).exists())
