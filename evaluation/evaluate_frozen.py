"""Evaluate the frozen V1.4.1 set against the recoverable V1.4 backup."""

import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import statistics
import sys
import time


PROJECT_FOLDER = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_FOLDER))

from chatbot import CollegeFAQChatbot


DEFAULT_BASELINE_FOLDER = PROJECT_FOLDER.parent / "college_faq_chatbot_v1.4_backup_20261227_180250"
DATASET_PATH = PROJECT_FOLDER / "evaluation" / "v141_frozen_test.json"
RESULTS_PATH = PROJECT_FOLDER / "evaluation" / "v141_frozen_results.json"


def load_baseline_chatbot(baseline_folder):
    """Load the recoverable V1.4 modules without replacing current modules."""
    current_nlp_engine = sys.modules.get("nlp_engine")
    baseline_nlp_spec = importlib.util.spec_from_file_location(
        "baseline_nlp_engine", baseline_folder / "nlp_engine.py"
    )
    baseline_nlp = importlib.util.module_from_spec(baseline_nlp_spec)
    sys.modules["nlp_engine"] = baseline_nlp
    baseline_nlp_spec.loader.exec_module(baseline_nlp)

    baseline_chatbot_spec = importlib.util.spec_from_file_location(
        "baseline_chatbot", baseline_folder / "chatbot.py"
    )
    baseline_chatbot = importlib.util.module_from_spec(
        baseline_chatbot_spec
    )
    baseline_chatbot_spec.loader.exec_module(baseline_chatbot)

    if current_nlp_engine is None:
        del sys.modules["nlp_engine"]
    else:
        sys.modules["nlp_engine"] = current_nlp_engine
    return baseline_chatbot.CollegeFAQChatbot(
        baseline_folder / "data" / "faqs.json"
    )


def answer_for_intent(faqs, intent):
    """Return the stored answer for an intent."""
    for faq in faqs:
        if faq["intent"] == intent:
            return faq["answer"]
    return None


def baseline_is_correct(chatbot, question, expected):
    """Compare a V1.4 public response with the expected label."""
    response = chatbot.get_response(question)
    if expected == "clarification":
        return "more than one possible topic" in response
    if expected == "fallback":
        return "do not have an answer" in response
    return response == answer_for_intent(chatbot.faqs, expected)


def current_is_correct(result, expected):
    """Compare a V1.4.1 diagnostic result with the expected label."""
    if expected == "clarification":
        return result.decision_type == "clarification"
    if expected == "fallback":
        return result.decision_type == "fallback"
    return result.selected_intent == expected


def current_incorrect_answer(result, expected):
    """Return True for a wrong stored answer."""
    return (
        expected not in {"clarification", "fallback"}
        and result.selected_intent is not None
        and result.selected_intent != expected
    )


def current_false_positive(result, expected):
    """Return True for a stored answer on a fallback question."""
    return expected == "fallback" and result.selected_intent is not None


def percentile(values, percentile_value):
    """Return a linear-interpolated percentile."""
    if not values:
        return 0.0
    ordered = sorted(values)
    position = (len(ordered) - 1) * percentile_value
    lower = int(position)
    upper = min(lower + 1, len(ordered) - 1)
    fraction = position - lower
    return ordered[lower] + (ordered[upper] - ordered[lower]) * fraction


def metric(correct, total):
    """Return a count and percentage for one metric."""
    return {
        "count": correct,
        "total": total,
        "percentage": correct / total if total else 0.0,
    }


def evaluate_questions(chatbot, baseline, questions):
    """Evaluate both implementations on the same frozen questions."""
    baseline_correct = 0
    current_correct = 0
    baseline_incorrect = 0
    current_incorrect = 0
    current_false_positives = 0
    current_answered = 0
    current_answered_correct = 0
    predictions = []
    baseline_latency = []
    current_latency = []
    category_results = {}

    for item in questions:
        question = item["question"]
        expected = item["expected"]
        category = item["category"]

        baseline_start = time.perf_counter()
        baseline_ok = baseline_is_correct(
            baseline, question, expected
        )
        baseline_latency.append(time.perf_counter() - baseline_start)

        current_start = time.perf_counter()
        current_result = chatbot.get_diagnostic_result(question)
        current_latency.append(time.perf_counter() - current_start)
        current_ok = current_is_correct(current_result, expected)
        predicted = (
            current_result.selected_intent
            or current_result.decision_type
        )
        predictions.append((expected, predicted))

        baseline_correct += int(baseline_ok)
        current_correct += int(current_ok)
        baseline_incorrect += int(
            expected not in {"clarification", "fallback"}
            and baseline.get_response(question)
            in {
                faq["answer"]
                for faq in baseline.faqs
            }
            and baseline.get_response(question)
            != answer_for_intent(baseline.faqs, expected)
        )
        current_incorrect += int(
            current_incorrect_answer(current_result, expected)
        )
        current_false_positives += int(
            current_false_positive(current_result, expected)
        )
        if current_result.selected_intent is not None:
            current_answered += 1
            current_answered_correct += int(current_ok)

        category_results.setdefault(
            category,
            {"total": 0, "baseline": 0, "current": 0},
        )
        category_results[category]["total"] += 1
        category_results[category]["baseline"] += int(baseline_ok)
        category_results[category]["current"] += int(current_ok)

    total = len(questions)
    intent_questions = [
        item for item in questions
        if item["expected"] not in {"clarification", "fallback"}
    ]
    paraphrase_questions = [
        item for item in questions if item["category"] == "paraphrase"
    ]
    spelling_questions = [
        item for item in questions if item["category"] == "spelling"
    ]
    synonym_questions = [
        item for item in questions if item["category"] == "synonym"
    ]
    clarification_questions = [
        item for item in questions
        if item["expected"] == "clarification"
    ]
    multiple_topic_questions = [
        item for item in questions
        if item["category"] == "multiple_topic"
    ]
    fallback_questions = [
        item for item in questions if item["expected"] == "fallback"
    ]

    def subset_accuracy(subset):
        correct = 0
        for item in subset:
            result = chatbot.get_diagnostic_result(item["question"])
            correct += int(
                current_is_correct(result, item["expected"])
            )
        return metric(correct, len(subset))

    latency_ms = [value * 1000 for value in current_latency]
    labels = sorted(
        {expected for expected, _ in predictions}
        | {predicted for _, predicted in predictions}
    )
    confusion_matrix = {
        expected: {
            predicted: sum(
                1
                for actual, actual_predicted in predictions
                if actual == expected
                and actual_predicted == predicted
            )
            for predicted in labels
        }
        for expected in labels
    }
    per_label_metrics = {}
    for label in labels:
        true_positive = confusion_matrix[label][label]
        false_positive = sum(
            confusion_matrix[actual][label]
            for actual in labels
            if actual != label
        )
        false_negative = sum(
            confusion_matrix[label][predicted]
            for predicted in labels
            if predicted != label
        )
        precision = (
            true_positive / (true_positive + false_positive)
            if true_positive + false_positive
            else 0.0
        )
        recall = (
            true_positive / (true_positive + false_negative)
            if true_positive + false_negative
            else 0.0
        )
        f1 = (
            2 * precision * recall / (precision + recall)
            if precision + recall
            else 0.0
        )
        per_label_metrics[label] = {
            "precision": precision,
            "recall": recall,
            "f1": f1,
            "support": sum(
                confusion_matrix[label].values()
            ),
        }

    return {
        "questions": total,
        "baseline": {
            "decision_accuracy": metric(baseline_correct, total),
            "incorrect_answer_rate": metric(
                baseline_incorrect, len(intent_questions)
            ),
            "average_latency_ms": (
                sum(baseline_latency) / len(baseline_latency) * 1000
            ),
        },
        "current": {
            "decision_accuracy": metric(current_correct, total),
            "intent_accuracy": subset_accuracy(intent_questions),
            "paraphrase_accuracy": subset_accuracy(paraphrase_questions),
            "spelling_accuracy": subset_accuracy(spelling_questions),
            "synonym_accuracy": subset_accuracy(synonym_questions),
            "clarification_accuracy": subset_accuracy(
                clarification_questions
            ),
            "multiple_topic_accuracy": subset_accuracy(
                multiple_topic_questions
            ),
            "unknown_rejection_rate": subset_accuracy(fallback_questions),
            "incorrect_answer_rate": metric(
                current_incorrect, len(intent_questions)
            ),
            "false_positive_rate": metric(
                current_false_positives, len(fallback_questions)
            ),
            "answer_coverage": metric(current_answered, total),
            "accuracy_among_answered": metric(
                current_answered_correct, current_answered
            ),
            "average_latency_ms": sum(latency_ms) / len(latency_ms),
            "median_latency_ms": statistics.median(latency_ms),
            "p95_latency_ms": percentile(latency_ms, 0.95),
        },
        "categories": {
            category: {
                "total": values["total"],
                "baseline_accuracy": (
                    values["baseline"] / values["total"]
                ),
                "current_accuracy": (
                    values["current"] / values["total"]
                ),
            }
            for category, values in category_results.items()
        },
        "confusion_matrix": confusion_matrix,
        "per_label_metrics": per_label_metrics,
    }


def file_hash(path):
    """Return a SHA-256 hash for one file."""
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    """Run the frozen evaluation and write measured results."""
    parser = argparse.ArgumentParser()
    parser.add_argument("--baseline-dir", type=Path, default=DEFAULT_BASELINE_FOLDER)
    parser.add_argument("--dataset", type=Path, default=DATASET_PATH)
    parser.add_argument("--output", type=Path, default=RESULTS_PATH)
    args = parser.parse_args()
    if not (args.baseline_dir / "chatbot.py").is_file():
        parser.error("Historical baseline not found; pass --baseline-dir with the path to a trusted backup.")

    dataset = json.loads(args.dataset.read_text(encoding="utf-8"))
    questions = dataset["questions"]

    baseline_start = time.perf_counter()
    baseline = load_baseline_chatbot(args.baseline_dir)
    baseline_init_ms = (time.perf_counter() - baseline_start) * 1000

    current_start = time.perf_counter()
    chatbot = CollegeFAQChatbot()
    current_init_ms = (time.perf_counter() - current_start) * 1000

    results = evaluate_questions(chatbot, baseline, questions)
    results["initialization"] = {
        "baseline_ms": baseline_init_ms,
        "current_ms": current_init_ms,
        "current_mode": (
            "pure_python_fallback"
            if chatbot.nlp_engine.degraded_mode
            else "scikit_learn"
        ),
    }
    results["freeze"] = {
        "dataset_sha256": file_hash(args.dataset),
        "configuration_sha256": hashlib.sha256(
            (
                file_hash(PROJECT_FOLDER / "data" / "synonyms.json")
                + file_hash(PROJECT_FOLDER / "data" / "intent_phrases.json")
                + file_hash(PROJECT_FOLDER / "nlp_engine.py")
                + file_hash(PROJECT_FOLDER / "nlp_normalizer.py")
            ).encode("utf-8")
        ).hexdigest(),
    }

    args.output.write_text(
        json.dumps(results, indent=2),
        encoding="utf-8",
    )
    print(json.dumps(results, indent=2))


if __name__ == "__main__":
    main()
