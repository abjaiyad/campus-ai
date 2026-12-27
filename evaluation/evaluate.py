"""Measure V1.3.2 baseline and Campus AI V1.4 on the labelled dataset."""

import argparse
import importlib.util
import json
from pathlib import Path
import sys
import time

PROJECT_FOLDER = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_FOLDER))

from chatbot import CollegeFAQChatbot


DEFAULT_BASELINE_FOLDER = PROJECT_FOLDER.parent / "college_faq_chatbot_v1.3.2_backup_20261226_101506"
DATASET_PATH = PROJECT_FOLDER / "evaluation" / "evaluation_dataset.json"
RESULTS_PATH = PROJECT_FOLDER / "evaluation" / "results.json"


def load_baseline_chatbot(baseline_folder):
    """Load the recoverable V1.3.2 chatbot module."""
    module_path = baseline_folder / "chatbot.py"
    spec = importlib.util.spec_from_file_location(
        "baseline_chatbot", module_path
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.CollegeFAQChatbot(
        baseline_folder / "data" / "faqs.json"
    )


def answer_for_intent(faqs, intent):
    """Return a stored answer for one intent."""
    for faq in faqs:
        if faq["intent"] == intent:
            return faq["answer"]
    return None


def baseline_is_correct(chatbot, question, expected):
    """Compare a V1.3.2 response with the expected label."""
    response = chatbot.get_response(question)
    if expected == "clarification":
        return "more than one possible topic" in response
    if expected == "fallback":
        return "do not have an answer" in response
    return response == answer_for_intent(chatbot.faqs, expected)


def current_is_correct(result, expected):
    """Compare a V1.4 diagnostic result with the expected label."""
    if expected == "clarification":
        return result.decision_type == "clarification"
    if expected == "fallback":
        return result.decision_type == "fallback"
    return result.selected_intent == expected


def current_incorrect_answer(result, expected):
    """Return True only when V1.4 returned a wrong stored answer."""
    if expected in {"clarification", "fallback"}:
        return False
    return (
        result.selected_intent is not None
        and result.selected_intent != expected
    )


def baseline_incorrect_answer(chatbot, question, expected):
    """Return True only when V1.3.2 returned a wrong stored answer."""
    if expected in {"clarification", "fallback"}:
        return False
    response = chatbot.get_response(question)
    expected_answer = answer_for_intent(chatbot.faqs, expected)
    stored_answers = {faq["answer"] for faq in chatbot.faqs}
    return response in stored_answers and response != expected_answer


def evaluate_questions(chatbot, baseline, questions):
    """Evaluate one question set and collect measured metrics."""
    baseline_correct = 0
    current_correct = 0
    baseline_incorrect = 0
    current_incorrect = 0
    baseline_latency = []
    current_latency = []
    category_results = {}
    intent_total = 0
    intent_correct = 0
    paraphrase_total = 0
    paraphrase_correct = 0
    spelling_total = 0
    spelling_correct = 0
    clarification_total = 0
    clarification_correct = 0
    unknown_total = 0
    unknown_correct = 0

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
        current_ok = current_is_correct(current_result, expected)
        current_latency.append(time.perf_counter() - current_start)

        baseline_correct += int(baseline_ok)
        current_correct += int(current_ok)
        baseline_incorrect += int(
            baseline_incorrect_answer(baseline, question, expected)
        )
        current_incorrect += int(
            current_incorrect_answer(current_result, expected)
        )

        category_results.setdefault(
            category, {"total": 0, "baseline": 0, "v1_4": 0}
        )
        category_results[category]["total"] += 1
        category_results[category]["baseline"] += int(baseline_ok)
        category_results[category]["v1_4"] += int(current_ok)

        if expected not in {"clarification", "fallback"}:
            intent_total += 1
            intent_correct += int(current_ok)
        if category == "paraphrase":
            paraphrase_total += 1
            paraphrase_correct += int(current_ok)
        if category == "spelling":
            spelling_total += 1
            spelling_correct += int(current_ok)
        if expected == "clarification":
            clarification_total += 1
            clarification_correct += int(current_ok)
        if expected == "fallback":
            unknown_total += 1
            unknown_correct += int(current_ok)

    total = len(questions)
    return {
        "questions": total,
        "baseline_accuracy": baseline_correct / total,
        "v1_4_accuracy": current_correct / total,
        "v1_4_intent_accuracy": intent_correct / intent_total,
        "paraphrase_accuracy": paraphrase_correct / paraphrase_total,
        "spelling_accuracy": spelling_correct / spelling_total,
        "clarification_accuracy": (
            clarification_correct / clarification_total
        ),
        "unknown_rejection_accuracy": (
            unknown_correct / unknown_total
        ),
        "baseline_incorrect_answer_rate": (
            baseline_incorrect / intent_total
        ),
        "v1_4_incorrect_answer_rate": (
            current_incorrect / intent_total
        ),
        "baseline_average_latency_ms": (
            sum(baseline_latency) / len(baseline_latency) * 1000
        ),
        "v1_4_average_latency_ms": (
            sum(current_latency) / len(current_latency) * 1000
        ),
        "categories": {
            category: {
                "total": values["total"],
                "baseline_accuracy": (
                    values["baseline"] / values["total"]
                ),
                "v1_4_accuracy": values["v1_4"] / values["total"],
            }
            for category, values in category_results.items()
        },
    }


def main():
    """Run the evaluation and write JSON results."""
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--baseline-dir",
        type=Path,
        default=DEFAULT_BASELINE_FOLDER,
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=RESULTS_PATH,
    )
    args = parser.parse_args()
    if not (args.baseline_dir / "chatbot.py").is_file():
        parser.error("Historical baseline not found; pass --baseline-dir with the path to a trusted backup.")

    dataset = json.loads(DATASET_PATH.read_text(encoding="utf-8"))
    baseline_start = time.perf_counter()
    baseline = load_baseline_chatbot(args.baseline_dir)
    baseline_init_ms = (time.perf_counter() - baseline_start) * 1000

    current_start = time.perf_counter()
    chatbot = CollegeFAQChatbot()
    current_init_ms = (time.perf_counter() - current_start) * 1000

    tuning = evaluate_questions(
        chatbot, baseline, dataset["tuning_questions"]
    )
    held_out = evaluate_questions(
        chatbot, baseline, dataset["held_out_questions"]
    )
    all_questions = (
        dataset["tuning_questions"] + dataset["held_out_questions"]
    )
    overall = evaluate_questions(chatbot, baseline, all_questions)

    results = {
        "dataset": {
            "tuning_questions": len(dataset["tuning_questions"]),
            "held_out_questions": len(dataset["held_out_questions"]),
            "total_questions": len(all_questions),
        },
        "initialization": {
            "baseline_ms": baseline_init_ms,
            "v1_4_ms": current_init_ms,
            "v1_4_mode": (
                "pure_python_fallback"
                if chatbot.nlp_engine.degraded_mode
                else "scikit_learn"
            ),
        },
        "tuning": tuning,
        "held_out": held_out,
        "overall": overall,
    }

    args.output.write_text(
        json.dumps(results, indent=2),
        encoding="utf-8",
    )
    print(json.dumps(results, indent=2))


if __name__ == "__main__":
    main()
