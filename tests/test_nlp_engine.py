"""Focused tests for the local NLP engine and hybrid matching."""

import json
import tempfile
import unittest
from pathlib import Path

from chatbot import CollegeFAQChatbot
from nlp_engine import NLPEngine, preprocess_text


class NLPPreprocessingTests(unittest.TestCase):
    """Test reusable text preprocessing."""

    def test_uppercase_input_is_lowercased(self):
        self.assertEqual("admission process", preprocess_text("ADMISSION PROCESS"))

    def test_lowercase_input_is_preserved(self):
        self.assertEqual("admission process", preprocess_text("admission process"))

    def test_extra_spaces_are_normalized(self):
        self.assertEqual("admission process", preprocess_text("  admission   process "))

    def test_punctuation_is_replaced_with_spaces(self):
        self.assertEqual("admission process", preprocess_text("Admission!!! process?"))

    def test_unicode_characters_are_normalized(self):
        self.assertEqual("cafe", preprocess_text("Café"))

    def test_empty_input_is_safe(self):
        self.assertEqual("", preprocess_text(""))

    def test_punctuation_only_input_is_safe(self):
        self.assertEqual("", preprocess_text("!!!"))

    def test_abbreviations_are_preserved(self):
        cleaned = preprocess_text("BBA BCA MBA MCA")
        for abbreviation in ["bba", "bca", "mba", "mca"]:
            self.assertIn(abbreviation, cleaned.split())

    def test_negation_is_preserved(self):
        cleaned = preprocess_text("Do not apply without a document")
        self.assertIn("not", cleaned.split())
        self.assertIn("without", cleaned.split())

    def test_singular_and_plural_variations_are_normalized(self):
        self.assertEqual(preprocess_text("fees"), preprocess_text("fee"))

    def test_common_typo_is_corrected(self):
        self.assertEqual("admission", preprocess_text("admision"))

    def test_hyphenated_words_are_split(self):
        self.assertEqual("part time", preprocess_text("part-time"))

    def test_non_string_input_is_safe(self):
        self.assertEqual("", preprocess_text(None))


class NLPMatchingTests(unittest.TestCase):
    """Test TF-IDF, fuzzy matching, and hybrid decisions."""

    def setUp(self):
        project_folder = Path(__file__).parent.parent
        self.chatbot = CollegeFAQChatbot(
            project_folder / "data" / "faqs.json"
        )

    def answer_for_intent(self, intent):
        for faq in self.chatbot.faqs:
            if faq["intent"] == intent:
                return faq["answer"]
        self.fail(f"FAQ intent not found: {intent}")

    def test_exact_stored_example_returns_exact_result(self):
        result = self.chatbot.get_diagnostic_result(
            "What are the course fees?"
        )
        self.assertEqual("exact", result.decision_type)
        self.assertEqual("course_fees", result.selected_intent)

    def test_paraphrased_admission_question_matches(self):
        result = self.chatbot.get_diagnostic_result(
            "Please explain how I can enroll in the college"
        )
        self.assertEqual("admission_process", result.selected_intent)

    def test_relevant_synonym_matches(self):
        result = self.chatbot.get_diagnostic_result(
            "How much is the tuition?"
        )
        self.assertEqual("course_fees", result.selected_intent)

    def test_short_question_matches(self):
        result = self.chatbot.get_diagnostic_result("library timings")
        self.assertEqual("library_hours", result.selected_intent)

    def test_long_question_matches(self):
        result = self.chatbot.get_diagnostic_result(
            "Please tell me when the fictional college library opens "
            "and closes on weekdays"
        )
        self.assertEqual("library_hours", result.selected_intent)

    def test_admission_typo_is_tolerated(self):
        result = self.chatbot.get_diagnostic_result("admision proces")
        self.assertEqual("admission_process", result.selected_intent)

    def test_scholarship_typo_is_tolerated(self):
        result = self.chatbot.get_diagnostic_result("scholership")
        self.assertEqual("scholarships_available", result.selected_intent)

    def test_library_typo_is_tolerated(self):
        result = self.chatbot.get_diagnostic_result("libary timmings")
        self.assertEqual("library_hours", result.selected_intent)

    def test_hostel_typo_is_tolerated(self):
        result = self.chatbot.get_diagnostic_result("hostal facilites")
        self.assertEqual("hostel_available", result.selected_intent)

    def test_placement_typo_is_tolerated(self):
        result = self.chatbot.get_diagnostic_result("placemant support")
        self.assertEqual("placement_training", result.selected_intent)

    def test_multiple_spelling_mistakes_are_tolerated(self):
        result = self.chatbot.get_diagnostic_result(
            "What is the collage feees?"
        )
        self.assertEqual("course_fees", result.selected_intent)

    def test_coffee_does_not_match_fee(self):
        result = self.chatbot.get_diagnostic_result("coffee")
        self.assertEqual("fallback", result.decision_type)

    def test_unrelated_intents_are_clarified(self):
        result = self.chatbot.get_diagnostic_result(
            "What are admission and hostel fees?"
        )
        self.assertEqual("clarification", result.decision_type)

    def test_same_category_intents_are_clarified(self):
        result = self.chatbot.get_diagnostic_result(
            "What is the admission deadline and status?"
        )
        self.assertEqual("clarification", result.decision_type)

    def test_zero_vector_input_falls_back_safely(self):
        result = self.chatbot.get_diagnostic_result("zzzzzz")
        self.assertEqual("fallback", result.decision_type)
        self.assertEqual(0.0, result.best_score)

    def test_low_confidence_input_falls_back(self):
        result = self.chatbot.get_diagnostic_result(
            "Tell me about quantum banana technology"
        )
        self.assertEqual("fallback", result.decision_type)

    def test_near_tied_candidates_are_clarified(self):
        result = self.chatbot.get_diagnostic_result(
            "What is the admission and hostel process?"
        )
        self.assertEqual("clarification", result.decision_type)

    def test_greeting_plus_question_is_not_discarded(self):
        result = self.chatbot.get_diagnostic_result(
            "Hello, how much are the course fees?"
        )
        self.assertEqual("course_fees", result.selected_intent)

    def test_unsupported_course_specific_fee_falls_back(self):
        response = self.chatbot.get_response("What is the BCA fee?")
        self.assertIn("do not have an answer", response)

    def test_scores_are_bounded(self):
        for candidate in self.chatbot.nlp_engine.rank_candidates(
            "library timings"
        ):
            self.assertGreaterEqual(candidate["score"], 0.0)
            self.assertLessEqual(candidate["score"], 1.0)

    def test_vectorizer_is_reused_for_repeated_questions(self):
        first = self.chatbot.nlp_engine.word_vectorizer
        self.chatbot.get_response("What are the course fees?")
        self.chatbot.get_response("What are the course fees?")
        self.assertIs(first, self.chatbot.nlp_engine.word_vectorizer)

    def test_diagnostic_result_contains_runner_up(self):
        result = self.chatbot.get_diagnostic_result(
            "Tell me about the library"
        )
        self.assertIsNotNone(result.runner_up_intent)

    def test_answer_is_from_the_knowledge_base(self):
        result = self.chatbot.get_diagnostic_result(
            "What are the course fees?"
        )
        self.assertEqual(
            self.answer_for_intent("course_fees"),
            result.answer,
        )


class NLPErrorHandlingTests(unittest.TestCase):
    """Test safe handling of invalid knowledge and initialization."""

    def test_missing_json_file_is_handled(self):
        chatbot = CollegeFAQChatbot(Path("missing_faqs.json"))
        self.assertIn("missing", chatbot.get_response("course fees"))

    def test_invalid_json_is_handled(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "invalid.json"
            path.write_text("{invalid", encoding="utf-8")
            chatbot = CollegeFAQChatbot(path)
            self.assertIn("JSON is invalid", chatbot.get_response("fees"))

    def test_empty_faq_list_is_handled(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "empty.json"
            path.write_text(json.dumps({"faqs": []}), encoding="utf-8")
            chatbot = CollegeFAQChatbot(path)
            self.assertIsNotNone(chatbot.nlp_error)

    def test_missing_required_field_is_handled(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "missing_field.json"
            path.write_text(
                json.dumps({"faqs": [{"intent": "test"}]}),
                encoding="utf-8",
            )
            chatbot = CollegeFAQChatbot(path)
            self.assertIn("must contain", chatbot.load_error)

    def test_empty_searchable_corpus_is_handled(self):
        faq = {
            "intent": "empty",
            "examples": [],
            "keywords": [],
            "answer": "No searchable answer.",
        }
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "empty_corpus.json"
            path.write_text(json.dumps({"faqs": [faq]}), encoding="utf-8")
            chatbot = CollegeFAQChatbot(path)
            self.assertIsNotNone(chatbot.nlp_error)

    def test_nlp_initialization_failure_uses_legacy_path(self):
        project_folder = Path(__file__).parent.parent
        chatbot = CollegeFAQChatbot(
            project_folder / "data" / "faqs.json"
        )
        chatbot.nlp_engine = None
        chatbot.nlp_error = "test failure"
        result = chatbot.get_diagnostic_result("What are the course fees?")
        self.assertTrue(result.degraded_mode)
        self.assertEqual("course_fees", result.selected_intent)

    def test_nlp_engine_rejects_invalid_faq_data(self):
        with self.assertRaises(ValueError):
            NLPEngine([{"intent": "bad"}])


if __name__ == "__main__":
    unittest.main()
