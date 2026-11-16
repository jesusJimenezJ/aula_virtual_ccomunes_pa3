
# Copyright (c) 2026, FOSS United and Contributors
# See license.txt

"""Course Lesson authoring must be scoped to the actual chapter course."""

import frappe

from lms.lms.test_helpers import BaseTestUtils


class TestCourseLessonAuthoringScope(BaseTestUtils):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        frappe.set_user("Administrator")

        hash = frappe.generate_hash(length=6)

        cls.author = cls._create_user(
            f"cls-author-{hash}@example.com",
            "Ana",
            "Author",
            ["Course Creator"],
        )
        cls.outsider = cls._create_user(
            f"cls-outsider-{hash}@example.com",
            "Otto",
            "Outsider",
            ["Course Creator"],
        )
        cls.moderator = cls._create_user(
            f"cls-moderator-{hash}@example.com",
            "Mia",
            "Moderator",
            ["Moderator"],
        )
        cls.student = cls._create_user(
            f"cls-student-{hash}@example.com",
            "Sam",
            "Student",
            ["LMS Student"],
        )

        # Verify that the actors do not have additional privileged roles.
        for user, role in (
            (cls.author, "Course Creator"),
            (cls.outsider, "Course Creator"),
            (cls.moderator, "Moderator"),
            (cls.student, "LMS Student"),
        ):
            roles = set(frappe.get_roles(user.name))
            assert role in roles

        assert "Moderator" not in set(frappe.get_roles(cls.author.name))
        assert "System Manager" not in set(frappe.get_roles(cls.author.name))
        assert "Moderator" not in set(frappe.get_roles(cls.outsider.name))
        assert "System Manager" not in set(frappe.get_roles(cls.outsider.name))

        cls.author_course = cls._create_course(
            title=f"CLS Author Course {hash}",
            instructor=cls.author.name,
        )
        cls.outsider_course = cls._create_course(
            title=f"CLS Outsider Course {hash}",
            instructor=cls.outsider.name,
        )

        cls.author_chapter = cls._create_chapter(
            f"CLS Author Chapter {hash}",
            cls.author_course.name,
        )
        cls.outsider_chapter = cls._create_chapter(
            f"CLS Outsider Chapter {hash}",
            cls.outsider_course.name,
        )

    def tearDown(self):
        frappe.set_user("Administrator")
        super().tearDown()

    def _as(self, user, fn):
        frappe.set_user(user)
        try:
            return fn()
        finally:
            frappe.set_user("Administrator")

    def _new_lesson(self, chapter, course, title):
        lesson = frappe.new_doc("Course Lesson")
        lesson.update(
            {
                "title": title,
                "chapter": chapter,
                "course": course,
                "content": (
                    '{"time":1765194986690,"blocks":['
                    '{"id":"dkLzbW14ds","type":"markdown",'
                    '"data":{"text":"Security test content."}}],'
                    '"version":"2.29.0"}'
                ),
            }
        )
        return lesson

    def _insert_lesson(self, user, chapter, course, title):
        def insert():
            return self._new_lesson(chapter, course, title).insert()

        return self._as(user, insert)

    def _stored_chapter(self, lesson):
        return frappe.db.get_value("Course Lesson", lesson, "chapter")

    # Controls: legitimate authoring must continue to work.

    def test_author_can_create_a_lesson_in_their_own_course(self):
        lesson = self._insert_lesson(
            self.author.name,
            self.author_chapter.name,
            self.author_course.name,
            f"CLS Own Lesson {frappe.generate_hash(length=6)}",
        )

        self.assertTrue(frappe.db.exists("Course Lesson", lesson.name))
        self.assertEqual(self._stored_chapter(lesson.name), self.author_chapter.name)

    def test_author_can_update_their_own_lesson(self):
        lesson = self._insert_lesson(
            self.author.name,
            self.author_chapter.name,
            self.author_course.name,
            f"CLS Editable Lesson {frappe.generate_hash(length=6)}",
        )

        def update():
            doc = frappe.get_doc("Course Lesson", lesson.name)
            doc.title = "CLS Updated By Author"
            doc.save()

        self._as(self.author.name, update)

        self.assertEqual(
            frappe.db.get_value("Course Lesson", lesson.name, "title"),
            "CLS Updated By Author",
        )

    def test_moderator_can_update_another_authors_lesson(self):
        lesson = self._insert_lesson(
            self.author.name,
            self.author_chapter.name,
            self.author_course.name,
            f"CLS Moderator Lesson {frappe.generate_hash(length=6)}",
        )

        def update():
            doc = frappe.get_doc("Course Lesson", lesson.name)
            doc.title = "CLS Updated By Moderator"
            doc.save()

        self._as(self.moderator.name, update)

        self.assertEqual(
            frappe.db.get_value("Course Lesson", lesson.name, "title"),
            "CLS Updated By Moderator",
        )

    # Negative cases: the same role must not grant access to another course.

    def test_another_course_creator_cannot_create_a_lesson_in_an_authors_chapter(self):
        title = f"CLS Forged Lesson {frappe.generate_hash(length=6)}"

        with self.assertRaises(frappe.PermissionError):
            self._insert_lesson(
                self.outsider.name,
                self.author_chapter.name,
                self.author_course.name,
                title,
            )

        self.assertFalse(
            frappe.db.exists("Course Lesson", {"title": title}),
            "A refused lesson creation must not leave a document behind.",
        )

    def test_author_cannot_move_their_lesson_into_another_authors_chapter(self):
        lesson = self._insert_lesson(
            self.author.name,
            self.author_chapter.name,
            self.author_course.name,
            f"CLS Move Lesson {frappe.generate_hash(length=6)}",
        )

        original_chapter = self._stored_chapter(lesson.name)

        def move():
            doc = frappe.get_doc("Course Lesson", lesson.name)
            doc.chapter = self.outsider_chapter.name
            doc.save()

        with self.assertRaises(frappe.PermissionError):
            self._as(self.author.name, move)

        self.assertEqual(self._stored_chapter(lesson.name), original_chapter)

    def test_student_cannot_update_a_lesson(self):
        lesson = self._insert_lesson(
            self.author.name,
            self.author_chapter.name,
            self.author_course.name,
            f"CLS Student Lesson {frappe.generate_hash(length=6)}",
        )

        original_title = frappe.db.get_value("Course Lesson", lesson.name, "title")

        def update():
            doc = frappe.get_doc("Course Lesson", lesson.name)
            doc.title = "CLS Unauthorized Student Edit"
            doc.save()

        with self.assertRaises(frappe.PermissionError):
            self._as(self.student.name, update)

        self.assertEqual(
            frappe.db.get_value("Course Lesson", lesson.name, "title"),
            original_title,
        )
