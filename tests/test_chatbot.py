"""Automated tests for the College FAQ chatbot."""

import json
import re
import tempfile
import unittest
from pathlib import Path

from streamlit.testing.v1 import AppTest

from chatbot import CollegeFAQChatbot


class CollegeFAQChatbotTests(unittest.TestCase):
    """Test the chatbot's most important behaviors."""

    def setUp(self):
        """Create one chatbot for each test."""
        project_folder = Path(__file__).parent.parent
        knowledge_base = project_folder / "data" / "faqs.json"
        self.chatbot = CollegeFAQChatbot(knowledge_base)

    def answer_for_intent(self, intent):
        """Return the stored answer for one FAQ intent."""
        for faq in self.chatbot.faqs:
            if faq["intent"] == intent:
                return faq["answer"]
        self.fail(f"FAQ intent not found: {intent}")

    def test_normal_question_returns_stored_answer(self):
        """A normal question should retrieve the matching stored answer."""
        response = self.chatbot.get_response("What are the course fees?")

        self.assertIn("50,000", response)
        self.assertIn("Demo information", response)

    def test_uppercase_and_lowercase_inputs_match(self):
        """Casing should not change the answer."""
        uppercase_answer = self.chatbot.get_response(
            "WHAT ARE THE COURSE FEES?"
        )
        lowercase_answer = self.chatbot.get_response(
            "what are the course fees?"
        )

        self.assertEqual(uppercase_answer, lowercase_answer)

    def test_punctuation_does_not_change_the_answer(self):
        """Punctuation should be removed before matching."""
        clean_answer = self.chatbot.get_response("What are the course fees?")
        punctuated_answer = self.chatbot.get_response(
            "WHAT... are the course fees!!!"
        )

        self.assertEqual(clean_answer, punctuated_answer)

    def test_empty_messages_are_handled(self):
        """Empty text and punctuation-only text should ask for a question."""
        for empty_message in ["", "   ", "!!!"]:
            with self.subTest(message=empty_message):
                response = self.chatbot.get_response(empty_message)
                self.assertIn("Please type a question", response)

    def test_unknown_question_returns_polite_fallback(self):
        """A question with no keyword match should use the fallback."""
        response = self.chatbot.get_response(
            "Tell me about quantum banana technology"
        )

        self.assertIn("do not have an answer", response)

    def test_multiple_intents_ask_for_clarification(self):
        """A question with two topics should ask the student to clarify."""
        response = self.chatbot.get_response(
            "What is the admission and hostel process?"
        )

        self.assertIn("more than one possible topic", response)
        self.assertIn("Admission", response)
        self.assertIn("Hostel", response)

    def test_keyword_substring_is_not_a_false_positive(self):
        """A keyword must match a whole word, not only part of a word."""
        response = self.chatbot.get_response("What is admissible?")

        self.assertIn("do not have an answer", response)

    def test_greeting_and_goodbye_are_handled(self):
        """Greeting and goodbye messages should receive friendly replies."""
        greeting = self.chatbot.get_response("Hello")
        goodbye = self.chatbot.get_response("Goodbye")

        self.assertIn("Hello", greeting)
        self.assertIn("Goodbye", goodbye)

    def test_missing_knowledge_base_file_is_handled(self):
        """A missing JSON file should produce a clear error response."""
        missing_file = Path("data") / "missing_faqs.json"
        chatbot = CollegeFAQChatbot(missing_file)

        response = chatbot.get_response("What are the course fees?")

        self.assertIn("knowledge base file is missing", response)

    def test_invalid_knowledge_base_json_is_handled(self):
        """Broken JSON should produce a clear error response."""
        with tempfile.TemporaryDirectory() as temporary_folder:
            invalid_file = Path(temporary_folder) / "invalid.json"
            invalid_file.write_text("{invalid json", encoding="utf-8")
            chatbot = CollegeFAQChatbot(invalid_file)

            response = chatbot.get_response("What are the course fees?")

        self.assertIn("JSON is invalid", response)

    def test_invalid_knowledge_base_structure_is_handled(self):
        """Valid JSON with the wrong structure should be rejected."""
        with tempfile.TemporaryDirectory() as temporary_folder:
            invalid_file = Path(temporary_folder) / "wrong_structure.json"
            invalid_file.write_text(
                json.dumps({"faqs": "not a list"}),
                encoding="utf-8",
            )
            chatbot = CollegeFAQChatbot(invalid_file)

            response = chatbot.get_response("What are the course fees?")

        self.assertIn("JSON list named 'faqs'", response)

    def test_all_46_faqs_are_preserved(self):
        """The V1.1 upgrade must keep every demonstration FAQ."""
        self.assertEqual(46, len(self.chatbot.faqs))

    def test_every_stored_example_returns_its_stored_answer(self):
        """Every example question should map to its own FAQ answer."""
        for faq in self.chatbot.faqs:
            for example in faq["examples"]:
                with self.subTest(intent=faq["intent"], question=example):
                    response = self.chatbot.get_response(example)
                    self.assertEqual(faq["answer"], response)

    def test_common_admission_variations(self):
        """Common admission wording should select the correct FAQ."""
        questions = {
            "What is the admission deadline?": "admission_deadline",
            "What papers do I need to apply?": "admission_documents",
            "Who can help me with admission?": "admission_contact",
            "How can I check admission status?": "admission_status",
        }
        for question, intent in questions.items():
            with self.subTest(question=question):
                self.assertEqual(
                    self.answer_for_intent(intent),
                    self.chatbot.get_response(question),
                )

    def test_common_course_variations(self):
        """Course wording should not be confused by generic keywords."""
        questions = {
            "Does the college offer CSE?": "computer_science_course",
            "Is BBA available?": "business_course",
            "Tell me about graphic design": "design_course",
            "How do I choose a course?": "course_selection",
        }
        for question, intent in questions.items():
            with self.subTest(question=question):
                self.assertEqual(
                    self.answer_for_intent(intent),
                    self.chatbot.get_response(question),
                )

    def test_common_fee_variations(self):
        """Fee questions should distinguish price, payment, and refund."""
        questions = {
            "How much is tuition?": "course_fees",
            "Can I pay the fee online?": "fee_payment",
            "Can I request a fee refund?": "fee_refund",
            "Can I pay in installments?": "installment_fees",
        }
        for question, intent in questions.items():
            with self.subTest(question=question):
                self.assertEqual(
                    self.answer_for_intent(intent),
                    self.chatbot.get_response(question),
                )

    def test_common_scholarship_variations(self):
        """Scholarship eligibility and application should stay separate."""
        questions = {
            "Who can apply for a scholarship?": "scholarship_eligibility",
            "How do I apply for a scholarship?": "scholarship_application",
            "Are scholarships available?": "scholarships_available",
        }
        for question, intent in questions.items():
            with self.subTest(question=question):
                self.assertEqual(
                    self.answer_for_intent(intent),
                    self.chatbot.get_response(question),
                )

    def test_common_library_variations(self):
        """Library hours, membership, and borrowing should be distinct."""
        questions = {
            "When is the library open?": "library_hours",
            "Do I need a library card?": "library_membership",
            "How many books can I borrow?": "library_books",
        }
        for question, intent in questions.items():
            with self.subTest(question=question):
                self.assertEqual(
                    self.answer_for_intent(intent),
                    self.chatbot.get_response(question),
                )

    def test_common_hostel_variations(self):
        """Hostel availability, fees, application, and rules should differ."""
        questions = {
            "Does the college have hostels?": "hostel_available",
            "How much does hostel accommodation cost?": "hostel_fees",
            "How do I apply for a hostel room?": "hostel_application",
            "Are visitors allowed in the hostel?": "hostel_rules",
        }
        for question, intent in questions.items():
            with self.subTest(question=question):
                self.assertEqual(
                    self.answer_for_intent(intent),
                    self.chatbot.get_response(question),
                )

    def test_common_placement_exam_and_attendance_variations(self):
        """Related wording should select the intended specialist FAQ."""
        questions = {
            "Which companies visit for placements?": "placement_companies",
            "How do I apply for a recheck?": "exam_revaluation",
            "Where can I check exam results?": "exam_results",
            "What happens if attendance is low?": "attendance_shortage",
        }
        for question, intent in questions.items():
            with self.subTest(question=question):
                self.assertEqual(
                    self.answer_for_intent(intent),
                    self.chatbot.get_response(question),
                )

    def test_common_transportation_and_weekend_variations(self):
        """Bus and weekend questions should use the specific FAQ."""
        questions = {
            "Are buses available?": "transportation_available",
            "What bus routes are available?": "transportation_routes",
            "Are classes on Saturday?": "weekend_classes",
            "Is college open on Sunday?": "weekend_classes",
        }
        for question, intent in questions.items():
            with self.subTest(question=question):
                self.assertEqual(
                    self.answer_for_intent(intent),
                    self.chatbot.get_response(question),
                )

    def test_spelling_mistakes_are_corrected_by_simple_rules(self):
        """A small local typo dictionary should help common mistakes."""
        questions = {
            "I need help with admision": "admission_contact",
            "What are the libary timings?": "library_hours",
            "What is the attendence requirement?": "attendance_requirement",
            "Who can apply for a scholarhip?": "scholarship_eligibility",
        }
        for question, intent in questions.items():
            with self.subTest(question=question):
                self.assertEqual(
                    self.answer_for_intent(intent),
                    self.chatbot.get_response(question),
                )

    def test_repeated_questions_return_the_same_answer(self):
        """Repeating a question should not change the stored answer."""
        question = "What are the course fees?"
        first_response = self.chatbot.get_response(question)
        second_response = self.chatbot.get_response(question)

        self.assertEqual(first_response, second_response)

    def test_punctuation_and_extra_spaces_are_normalized(self):
        """Punctuation and spacing should not change a known answer."""
        expected = self.answer_for_intent("course_fees")
        response = self.chatbot.get_response(
            "  What?? are---the course fees!!!  "
        )

        self.assertEqual(expected, response)

    def test_multiple_topics_are_ambiguous(self):
        """Questions naming two topics should ask for clarification."""
        for question in [
            "What are admission and hostel fees?",
            "What are course fees and library timings?",
            "What is the admission deadline and status?",
        ]:
            with self.subTest(question=question):
                response = self.chatbot.get_response(question)
                self.assertIn("more than one possible topic", response)

    def test_unrelated_question_has_short_friendly_fallback(self):
        """Unknown questions should receive a short, friendly response."""
        response = self.chatbot.get_response(
            "Tell me about quantum banana technology"
        )

        self.assertIn("do not have an answer", response)
        self.assertIn("Try", response)
        self.assertLess(len(response), 150)

    def test_non_string_question_uses_empty_input_message(self):
        """Non-text input should be handled without crashing."""
        response = self.chatbot.get_response(None)

        self.assertIn("Please type a question", response)

    def test_keyword_substring_still_is_not_a_false_positive(self):
        """Corrected matching must still reject a keyword substring."""
        response = self.chatbot.get_response("What is admissible?")

        self.assertIn("do not have an answer", response)

    def test_ambiguous_same_category_question_is_not_guessed(self):
        """Two admission intents should ask rather than guess."""
        response = self.chatbot.get_response(
            "What is the admission deadline and status?"
        )

        self.assertIn("more than one possible topic", response)
        self.assertIn("Admission", response)


class CollegeFAQFrontendTests(unittest.TestCase):
    """Test the Streamlit frontend interactions."""

    def setUp(self):
        """Create a fresh Streamlit app test session."""
        project_folder = Path(__file__).parent.parent
        self.app_test = AppTest.from_file(
            str(project_folder / "app.py"),
            default_timeout=10,
        ).run()

    def test_frontend_loads_without_errors(self):
        """The Campus AI page should load with its version and disclaimer."""
        self.assertEqual(0, len(self.app_test.exception))
        self.assertIn(
            "Campus AI V1.4.1",
            [caption.value for caption in self.app_test.caption],
        )
        self.assertTrue(
            any(
                "Demo only" in caption.value
                for caption in self.app_test.caption
            )
        )

    def test_sidebar_categories_are_available(self):
        """The sidebar should expose every Campus AI category."""
        sidebar_labels = [
            element.proto.label
            for element in self.app_test.sidebar.button
        ]

        for category in [
            "Admissions",
            "Courses and Fees",
            "Scholarships",
            "Library",
            "Hostel and Campus Life",
            "Placements",
            "Contact Information",
        ]:
            with self.subTest(category=category):
                self.assertIn(category, sidebar_labels)

    def test_all_sidebar_categories_show_relevant_questions(self):
        """Every category button should reveal relevant suggestions."""
        category_questions = {
            "Admissions": "How do I apply for admission?",
            "Courses and Fees": "What are the course fees?",
            "Scholarships": "How do I apply for a scholarship?",
            "Library": "What are the library timings?",
            "Hostel and Campus Life": "Does the college have hostels?",
            "Placements": "What is the placement record?",
            "Contact Information": "What is the college contact information?",
        }

        for category, question in category_questions.items():
            with self.subTest(category=category):
                category_button = next(
                    element
                    for element in self.app_test.sidebar.button
                    if element.proto.label == category
                )
                category_button.click().run()
                labels = [
                    element.proto.label
                    for element in self.app_test.sidebar.button
                ]
                self.assertIn(question, labels)

    def test_suggested_question_button_adds_chat(self):
        """A sidebar suggestion should add the question and answer."""
        category_button = next(
            element
            for element in self.app_test.sidebar.button
            if element.proto.label == "Courses and Fees"
        )
        category_button.click().run()
        button = next(
            element
            for element in self.app_test.sidebar.button
            if element.proto.label == "What are the course fees?"
        )
        button.click().run()

        markdown_values = [
            element.value for element in self.app_test.markdown
        ]
        self.assertTrue(
            any("50,000" in value for value in markdown_values)
        )

    def test_manual_input_adds_chat(self):
        """Typing in the chat input should add a question and answer."""
        self.app_test.chat_input[0].set_value(
            "What are the course fees?"
        ).run()

        markdown_values = [
            element.value for element in self.app_test.markdown
        ]
        self.assertTrue(
            any("50,000" in value for value in markdown_values)
        )

    def test_clear_chat_resets_conversation_history(self):
        """Clear chat should remove user and chatbot replies."""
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
        self.assertTrue(
            any(
                "How can I help you?" in element.value
                for element in self.app_test.markdown
            )
        )

    def test_frontend_unknown_question_uses_friendly_fallback(self):
        """An unrelated manual question should use the friendly fallback."""
        self.app_test.chat_input[0].set_value(
            "What is the weather?"
        ).run()

        markdown_values = [
            element.value for element in self.app_test.markdown
        ]
        self.assertTrue(
            any(
                "do not have an answer" in value
                and "Try admission" in value
                for value in markdown_values
            )
        )


class CampusAIQualityTests(unittest.TestCase):
    """Test the Campus AI palette and responsive message styles."""

    def test_palette_contrast_meets_wcag_aa(self):
        """Normal text colors should meet WCAG AA contrast."""
        project_folder = Path(__file__).parent.parent
        config_text = (
            project_folder / ".streamlit" / "config.toml"
        ).read_text(encoding="utf-8")
        colors = {
            name: re.search(
                rf"{name}\s*=\s*\"([#A-Fa-f0-9]+)\"", config_text
            ).group(1)
            for name in [
                "primaryColor",
                "backgroundColor",
                "secondaryBackgroundColor",
                "textColor",
            ]
        }

        def relative_luminance(hex_color):
            rgb = [
                int(hex_color[index:index + 2], 16) / 255
                for index in (1, 3, 5)
            ]
            values = [
                value / 12.92
                if value <= 0.04045
                else ((value + 0.055) / 1.055) ** 2.4
                for value in rgb
            ]
            return (
                0.2126 * values[0]
                + 0.7152 * values[1]
                + 0.0722 * values[2]
            )

        def contrast(first, second):
            first_luminance = relative_luminance(first)
            second_luminance = relative_luminance(second)
            lighter = max(first_luminance, second_luminance)
            darker = min(first_luminance, second_luminance)
            return (lighter + 0.05) / (darker + 0.05)

        for background in [
            colors["backgroundColor"],
            colors["secondaryBackgroundColor"],
            colors["primaryColor"],
        ]:
            with self.subTest(background=background):
                self.assertGreaterEqual(
                    contrast(colors["textColor"], background),
                    4.5,
                )

    def test_long_messages_have_wrapping_styles(self):
        """Long message text should wrap instead of overflowing."""
        project_folder = Path(__file__).parent.parent
        app_text = (project_folder / "app.py").read_text(
            encoding="utf-8"
        )

        self.assertIn("overflow-wrap: anywhere", app_text)
        self.assertIn("max-width: 92%", app_text)

    def test_layout_uses_native_streamlit_spacing(self):
        """The layout should avoid scroll-container positioning hacks."""
        project_folder = Path(__file__).parent.parent
        app_text = (project_folder / "app.py").read_text(
            encoding="utf-8"
        )

        self.assertIn("padding-top: 60px", app_text)
        self.assertIn("padding-bottom: 0.5rem", app_text)
        self.assertIn("padding: 0 0 0.5rem", app_text)
        self.assertNotIn(
            'main[data-testid="stAppScrollToBottomContainer"]',
            app_text,
        )

    def test_quick_action_cards_do_not_use_position_hacks(self):
        """Quick-action cards should rely on native Streamlit layout."""
        project_folder = Path(__file__).parent.parent
        app_text = (project_folder / "app.py").read_text(
            encoding="utf-8"
        )
        quick_action_styles = app_text.split(
            "main [data-testid=\"stVerticalBlock\"]"
            "[data-test-wrap=\"false\"]:has(.quick-action-card) {",
            1,
        )[1].split("}", 1)[0]

        self.assertNotIn("position:", quick_action_styles)
        self.assertNotIn("z-index:", quick_action_styles)

    def test_welcome_layout_does_not_force_scroll(self):
        """The welcome screen should rely on native scroll behavior."""
        project_folder = Path(__file__).parent.parent
        app_text = (project_folder / "app.py").read_text(
            encoding="utf-8"
        )

        for forbidden in [
            "scrollTop",
            "scrollTo",
            "scrollIntoView",
            "autofocus",
            "position: fixed",
            "position: absolute",
        ]:
            with self.subTest(forbidden=forbidden):
                self.assertNotIn(forbidden, app_text)

        self.assertIn("width: 3rem", app_text)
        self.assertIn(
            "font-size: clamp(2rem, 3vw, 2.25rem)",
            app_text,
        )
        self.assertIn("min-height: 4.25rem", app_text)
        self.assertIn(
            "padding: 16px 16px 16px !important",
            app_text,
        )

    def test_mobile_sidebar_expand_button_remains_available(self):
        """The mobile sidebar control should not be hidden by the toolbar."""
        project_folder = Path(__file__).parent.parent
        app_text = (project_folder / "app.py").read_text(
            encoding="utf-8"
        )
        desktop_toolbar_styles = app_text.split(
            "@media (min-width: 761px) {",
            1,
        )[1].split("}", 1)[0]

        self.assertIn(
            '[data-testid="stToolbar"]',
            desktop_toolbar_styles,
        )
        self.assertIn("display: none !important", desktop_toolbar_styles)

        mobile_toolbar_styles = app_text.split(
            "@media (max-width: 760px) {",
            1,
        )[1]
        self.assertIn(
            '[data-testid="stHeader"]',
            mobile_toolbar_styles,
        )
        self.assertIn(
            '[data-testid="stToolbar"]',
            mobile_toolbar_styles,
        )
        self.assertIn("pointer-events: none", mobile_toolbar_styles)


if __name__ == "__main__":
    unittest.main()
