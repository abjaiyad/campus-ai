"""Validate the separate labelled NLP evaluation dataset."""

import json
import unittest
from pathlib import Path

from chatbot import CollegeFAQChatbot


class EvaluationDatasetTests(unittest.TestCase):
    """Keep the evaluation dataset separate and structurally valid."""

    def setUp(self):
        project_folder = Path(__file__).parent.parent
        self.dataset = json.loads(
            (
                project_folder
                / "evaluation"
                / "evaluation_dataset.json"
            ).read_text(encoding="utf-8")
        )
        self.chatbot = CollegeFAQChatbot(
            project_folder / "data" / "faqs.json"
        )

    def test_dataset_contains_at_least_100_questions(self):
        total = (
            len(self.dataset["tuning_questions"])
            + len(self.dataset["held_out_questions"])
        )
        self.assertGreaterEqual(total, 100)

    def test_tuning_and_held_out_sets_are_separate(self):
        tuning = {
            item["question"]
            for item in self.dataset["tuning_questions"]
        }
        held_out = {
            item["question"]
            for item in self.dataset["held_out_questions"]
        }
        self.assertEqual(0, len(tuning.intersection(held_out)))

    def test_questions_are_not_exact_searchable_examples(self):
        examples = {
            self.chatbot.clean_text(example)
            for faq in self.chatbot.faqs
            for example in faq["examples"]
        }
        for group in ["tuning_questions", "held_out_questions"]:
            for item in self.dataset[group]:
                with self.subTest(group=group, question=item["question"]):
                    self.assertNotIn(
                        self.chatbot.clean_text(item["question"]),
                        examples,
                    )

    def test_all_labels_are_known(self):
        known_intents = {
            faq["intent"] for faq in self.chatbot.faqs
        }
        known_labels = known_intents.union(
            {"clarification", "fallback"}
        )
        for group in ["tuning_questions", "held_out_questions"]:
            for item in self.dataset[group]:
                with self.subTest(group=group, label=item["expected"]):
                    self.assertIn(item["expected"], known_labels)

    def test_each_question_has_a_category(self):
        for group in ["tuning_questions", "held_out_questions"]:
            for item in self.dataset[group]:
                with self.subTest(group=group, question=item["question"]):
                    self.assertTrue(item["category"])


if __name__ == "__main__":
    unittest.main()
