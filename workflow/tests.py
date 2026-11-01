from django.contrib.auth.models import User
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase

from .models import Document, Profile, ResearchCase, ResearchyarRecord, Stage, Task


class WorkflowAccessTests(TestCase):
    def setUp(self):
        self.group_user = User.objects.create_user(
            username="group", password="test-password"
        )
        Profile.objects.create(user=self.group_user, role="group")

        self.supervisor = User.objects.create_user(
            username="supervisor", password="test-password"
        )
        Profile.objects.create(user=self.supervisor, role="supervisor")

        self.student = User.objects.create_user(
            username="student-one", password="test-password"
        )
        Profile.objects.create(
            user=self.student, role="student", supervisor=self.supervisor
        )
        self.student_case = ResearchCase.objects.create(
            student=self.student, title="Student one research"
        )

        self.other_student = User.objects.create_user(
            username="student-two", password="test-password"
        )
        Profile.objects.create(
            user=self.other_student, role="student"
        )
        self.other_case = ResearchCase.objects.create(
            student=self.other_student, title="Student two research"
        )

    def test_student_dashboard_only_shows_own_case(self):
        self.client.login(username="student-one", password="test-password")
        response = self.client.get("/")
        self.assertContains(response, "Student one research")
        self.assertNotContains(response, "Student two research")

    def test_student_cannot_open_another_students_case(self):
        self.client.login(username="student-one", password="test-password")
        response = self.client.get(f"/case/{self.other_case.pk}/")
        self.assertEqual(response.status_code, 403)

    def test_supervisor_sees_only_assigned_students(self):
        self.client.login(username="supervisor", password="test-password")
        response = self.client.get("/")
        self.assertContains(response, "Student one research")
        self.assertNotContains(response, "Student two research")

    def test_explicit_group_profile_sees_all_cases(self):
        self.client.login(username="group", password="test-password")
        response = self.client.get("/")
        self.assertContains(response, "Student one research")
        self.assertContains(response, "Student two research")

    def test_staff_without_group_profile_does_not_get_group_access(self):
        staff = User.objects.create_user(
            username="unprofiled-staff",
            password="test-password",
            is_staff=True,
        )
        self.client.login(username=staff.username, password="test-password")
        response = self.client.get("/")
        self.assertNotContains(response, "Student one research")
        self.assertNotContains(response, "Student two research")

    def test_internal_messages_are_hidden_from_students(self):
        from .models import Message

        Message.objects.create(
            case=self.student_case,
            sender=self.group_user,
            body="Internal committee note",
            is_internal=True,
        )
        self.client.login(username="student-one", password="test-password")
        response = self.client.get(f"/case/{self.student_case.pk}/")
        self.assertNotContains(response, "Internal committee note")

    def test_unsupported_document_extension_is_rejected(self):
        self.client.login(username="student-one", password="test-password")
        upload = SimpleUploadedFile("unexpected.exe", b"not an allowed file")
        response = self.client.post(
            f"/case/{self.student_case.pk}/upload/",
            {"title": "Unexpected file", "file": upload},
        )
        self.assertEqual(response.status_code, 302)
        self.assertEqual(Document.objects.count(), 0)

    def test_invalid_researchyar_status_is_rejected(self):
        self.client.login(username="supervisor", password="test-password")
        response = self.client.post(
            f"/case/{self.student_case.pk}/researchyar/",
            {
                "action_title": "Proposal review",
                "status": "made-up-status",
            },
        )
        self.assertEqual(response.status_code, 302)
        self.assertEqual(ResearchyarRecord.objects.count(), 0)

    def test_task_toggle_rejects_get_requests(self):
        stage = Stage.objects.create(order=1, title="Test stage")
        task = Task.objects.create(
            stage=stage,
            title="Student task",
            responsible_role="student",
        )
        self.client.login(username="student-one", password="test-password")
        response = self.client.get(
            f"/case/{self.student_case.pk}/task/{task.pk}/"
        )
        self.assertEqual(response.status_code, 405)
