"""Regression tests for the V1.4 NLP upgrade."""

import unittest
from pathlib import Path

from streamlit.testing.v1 import AppTest

from chatbot import CollegeFAQChatbot


class NLPRegressionTests(unittest.TestCase):
    """Protect existing FAQ answers and frontend behavior."""

    def setUp(self):
        project_folder = Path(__file__).parent.parent
        self.chatbot = CollegeFAQChatbot(
            project_folder / "data" / "faqs.json"
        )

    def test_every_stored_example_maps_to_its_answer(self):
        for faq in self.chatbot.faqs:
            for example in faq["examples"]:
                with self.subTest(intent=faq["intent"], example=example):
                    response = self.chatbot.get_response(example)
                    self.assertEqual(faq["answer"], response)

    def test_all_46_faqs_remain_available(self):
        self.assertEqual(46, len(self.chatbot.faqs))

    def test_all_answers_remain_stored_text(self):
        for faq in self.chatbot.faqs:
            with self.subTest(intent=faq["intent"]):
                self.assertEqual(
                    faq["answer"],
                    self.chatbot.get_diagnostic_result(
                        faq["examples"][0]
                    ).answer,
                )

    def test_normal_ui_does_not_show_internal_scores(self):
        response = self.chatbot.get_response("What are the course fees?")
        self.assertNotIn("best_score", response)
        self.assertNotIn("0.", response)

    def test_repeated_questions_remain_consistent(self):
        question = "What are the library timings?"
        first = self.chatbot.get_response(question)
        second = self.chatbot.get_response(question)
        self.assertEqual(first, second)

    def test_empty_and_unknown_inputs_are_safe(self):
        for question in ["", "!!!", "quantum banana technology"]:
            with self.subTest(question=question):
                response = self.chatbot.get_response(question)
                self.assertIsInstance(response, str)
                self.assertTrue(response)

    def test_greeting_and_goodbye_remain_friendly(self):
        self.assertIn("Hello", self.chatbot.get_response("Hello"))
        self.assertIn("Goodbye", self.chatbot.get_response("Goodbye"))

    def test_multi_intent_safety_remains(self):
        response = self.chatbot.get_response(
            "What are course fees and hostel fees?"
        )
        self.assertIn("more than one possible topic", response)

    def test_knowledge_grounding_uses_only_stored_answers(self):
        for faq in self.chatbot.faqs:
            with self.subTest(intent=faq["intent"]):
                result = self.chatbot.get_diagnostic_result(
                    faq["examples"][0]
                )
                self.assertEqual(faq["answer"], result.answer)

    def test_diagnostic_scores_do_not_change_public_answer(self):
        question = "How do I apply for admission?"
        public_answer = self.chatbot.get_response(question)
        diagnostic_answer = self.chatbot.get_diagnostic_result(
            question
        ).answer
        self.assertEqual(public_answer, diagnostic_answer)


class NLPFrontendRegressionTests(unittest.TestCase):
    """Keep the approved Streamlit interface behavior."""

    def setUp(self):
        project_folder = Path(__file__).parent.parent
        self.app_test = AppTest.from_file(
            str(project_folder / "app.py"),
            default_timeout=10,
        ).run()

    def test_frontend_loads_with_v1_4_1_version(self):
        self.assertEqual(0, len(self.app_test.exception))
        self.assertIn(
            "Campus AI V1.4.1",
            [caption.value for caption in self.app_test.caption],
        )

    def test_manual_input_still_adds_chat(self):
        self.app_test.chat_input[0].set_value(
            "What are the course fees?"
        ).run()
        markdown_values = [
            element.value for element in self.app_test.markdown
        ]
        self.assertTrue(
            any("50,000" in value for value in markdown_values)
        )

    def test_new_chat_still_resets_history(self):
        self.app_test.chat_input[0].set_value(
            "What are the course fees?"
        ).run()
        clear_button = next(
            element
            for element in self.app_test.sidebar.button
            if element.proto.label == "New Chat"
        )
        clear_button.click().run()
        message_values = [
            element.value
            for element in self.app_test.markdown
            if 'class="campus-message' in element.value
        ]
        self.assertEqual(0, len(message_values))


if __name__ == "__main__":
    unittest.main()
