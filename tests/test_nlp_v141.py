"""Focused tests for the V1.4.1 local NLP additions."""

import json
from pathlib import Path
import tempfile
import unittest

from chatbot import CollegeFAQChatbot
from nlp_engine import (
    NLPEngine,
    PurePythonTfidfVectorizer,
    _pure_python_cosine_similarity,
)
from nlp_normalizer import TextNormalizer
from evaluation.evaluate_frozen import metric, percentile


PROJECT_FOLDER = Path(__file__).parent.parent
FAQS = json.loads(
    (PROJECT_FOLDER / "data" / "faqs.json").read_text(
        encoding="utf-8"
    )
)["faqs"]


class NLPV141Tests(unittest.TestCase):
    """Test validated normalization and safety behavior."""

    def setUp(self):
        self.chatbot = CollegeFAQChatbot(
            PROJECT_FOLDER / "data" / "faqs.json"
        )

    def test_whole_word_synonym_does_not_match_coffee(self):
        result = self.chatbot.get_diagnostic_result(
            "I want a cup of coffee."
        )
        self.assertEqual("fallback", result.decision_type)

    def test_longest_phrase_precedence_is_deterministic(self):
        result = self.chatbot.get_diagnostic_result(
            "Which certificates should I submit for enrolment"
        )
        self.assertEqual("admission_documents", result.selected_intent)
        self.assertIn(
            "certificates should i submit apply for admission",
            result.diagnostics["applied_phrase_mappings"][0][0],
        )

    def test_context_sensitive_cost_mapping(self):
        normalizer = TextNormalizer(
            PROJECT_FOLDER / "data" / "synonyms.json",
            PROJECT_FOLDER / "data" / "intent_phrases.json",
            {faq["intent"] for faq in FAQS},
            self.chatbot.clean_text,
        )
        self.assertIn(
            "course fee",
            normalizer.normalize("What is the course cost").normalized_text,
        )
        self.assertNotIn(
            "fee",
            normalizer.normalize(
                "I want a cup of coffee"
            ).normalized_text.split(),
        )

    def test_negation_suppresses_only_the_negated_domain(self):
        result = self.chatbot.get_diagnostic_result(
            "I am not asking about admission. What are the hostel charges?"
        )
        self.assertEqual("hostel_fees", result.selected_intent)
        self.assertIn(
            "admission_process",
            result.diagnostics["negative_intents"],
        )

    def test_diagnostics_include_normalization_and_backend(self):
        result = self.chatbot.get_diagnostic_result(
            "How much does studying here cost?"
        )
        diagnostics = result.diagnostics
        self.assertIn("original_question", diagnostics)
        self.assertIn("normalized_question", diagnostics)
        self.assertIn("candidate_intents", diagnostics)
        self.assertIn("active_backend", diagnostics)
        self.assertIn("processing_latency_ms", diagnostics)

    def test_missing_configuration_is_rejected(self):
        with tempfile.TemporaryDirectory() as folder:
            missing = Path(folder) / "missing.json"
            with self.assertRaises(ValueError):
                NLPEngine(
                    FAQS,
                    synonyms_path=missing,
                    intent_phrases_path=(
                        PROJECT_FOLDER
                        / "data"
                        / "intent_phrases.json"
                    ),
                )

    def test_malformed_configuration_is_rejected(self):
        with tempfile.TemporaryDirectory() as folder:
            malformed = Path(folder) / "malformed.json"
            malformed.write_text("{invalid", encoding="utf-8")
            with self.assertRaises(ValueError):
                NLPEngine(
                    FAQS,
                    synonyms_path=malformed,
                    intent_phrases_path=(
                        PROJECT_FOLDER
                        / "data"
                        / "intent_phrases.json"
                    ),
                )

    def test_duplicate_synonym_term_is_rejected(self):
        with tempfile.TemporaryDirectory() as folder:
            duplicate = Path(folder) / "duplicate.json"
            duplicate.write_text(
                json.dumps(
                    {
                        "version": 1,
                        "synonyms": [
                            {
                                "canonical": "admission",
                                "terms": ["joining"],
                            },
                            {
                                "canonical": "college",
                                "terms": ["joining"],
                            },
                        ],
                    }
                ),
                encoding="utf-8",
            )
            with self.assertRaises(ValueError):
                NLPEngine(
                    FAQS,
                    synonyms_path=duplicate,
                    intent_phrases_path=(
                        PROJECT_FOLDER
                        / "data"
                        / "intent_phrases.json"
                    ),
                )

    def test_duplicate_intent_definition_is_rejected(self):
        with tempfile.TemporaryDirectory() as folder:
            duplicate = Path(folder) / "duplicate_intent.json"
            duplicate.write_text(
                (
                    '{"version":1,"intents":{'
                    '"admission_process":{"phrases":[]},'
                    '"admission_process":{"phrases":[]}}}'
                ),
                encoding="utf-8",
            )
            with self.assertRaises(ValueError):
                NLPEngine(
                    FAQS,
                    synonyms_path=(
                        PROJECT_FOLDER
                        / "data"
                        / "synonyms.json"
                    ),
                    intent_phrases_path=duplicate,
                )

    def test_pure_python_tfidf_fallback_is_directly_usable(self):
        vectorizer = PurePythonTfidfVectorizer(
            analyzer="word",
            ngram_range=(1, 1),
            sublinear_tf=True,
        )
        matrix = vectorizer.fit_transform(
            ["course fee", "hostel fee"]
        )
        query = vectorizer.transform(["course fee"])
        scores = _pure_python_cosine_similarity(query, matrix)[0]
        self.assertGreater(scores[0], scores[1])

    def test_frozen_dataset_contains_200_unique_records(self):
        dataset = json.loads(
            (
                PROJECT_FOLDER
                / "evaluation"
                / "v141_frozen_test.json"
            ).read_text(encoding="utf-8")
        )
        questions = dataset["questions"]
        self.assertEqual(200, len(questions))
        self.assertEqual(
            200,
            len({item["id"] for item in questions}),
        )

    def test_evaluation_metric_helpers_are_correct(self):
        self.assertEqual(0.5, metric(1, 2)["percentage"])
        self.assertAlmostEqual(
            3.85,
            percentile([1, 2, 3, 4], 0.95),
        )


if __name__ == "__main__":
    unittest.main()
