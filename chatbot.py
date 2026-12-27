"""Simple rule-based chatbot for the College FAQ project."""

import json
import re
from pathlib import Path

from nlp_engine import MatchResult, NLPEngine, preprocess_text

ALTERNATIVE_REQUIRED_INTENTS = {
    "transportation_routes",
    "transportation_available",
    "weekend_classes",
}

INTENT_RULES = [
    ("admission_documents", {"admission"}, {"document", "paper", "certificate"}),
    ("admission_deadline", {"admission"}, {"deadline", "last date", "closing"}),
    ("admission_status", {"admission"}, {"status", "result"}),
    ("admission_contact", {"admission"}, {"contact", "help"}),
    ("admission_process", {"admission"}, {"process", "apply", "enroll"}),
    ("admission_process", set(), {"enroll"}),
    ("undergraduate_eligibility", set(), {"undergraduate", "bachelor"}),
    ("postgraduate_eligibility", set(), {"postgraduate", "master"}),
    ("diploma_eligibility", set(), {"diploma"}),
    ("age_eligibility", {"age"}, {"eligibility", "required", "limit"}),
    ("computer_science_course", set(), {"computer science"}),
    ("business_course", set(), {"business administration"}),
    ("design_course", set(), {"design", "graphic"}),
    ("course_selection", set(), {"choose", "selection", "right course"}),
    ("course_fees", {"course"}, {"fee", "cost", "price", "tuition"}),
    ("course_fees", set(), {"college fee"}),
    ("course_fees", set(), {"price"}),
    ("course_fees", set(), {"tuition"}),
    ("fee_payment", {"fee"}, {"pay", "payment", "online"}),
    ("fee_refund", {"fee"}, {"refund", "return", "cancel"}),
    ("installment_fees", set(), {"installment", "part payment", "two parts", "divide"}),
    ("course_duration", {"course"}, {"duration", "how long", "long", "years"}),
    ("part_time_duration", {"part time"}, {"duration", "long"}),
    ("scholarship_eligibility", {"scholarship"}, {"who", "eligibility", "merit", "income"}),
    ("scholarship_application", {"scholarship"}, {"apply", "application", "form", "upload", "request"}),
    ("scholarships_available", {"scholarship"}, {"available"}),
    ("scholarships_available", set(), {"scholarship"}),
    ("library_hours", {"library"}, {"hour", "timing", "open", "opens", "closes"}),
    ("library_membership", {"library"}, {"member", "membership", "card"}),
    ("library_books", {"library"}, {"borrow", "book", "limit"}),
    ("hostel_fees", {"hostel"}, {"fee", "cost", "rent"}),
    ("hostel_application", {"hostel"}, {"apply", "application", "room"}),
    ("hostel_rules", {"hostel"}, {"rule", "visitor", "curfew"}),
    ("hostel_available", {"hostel"}, {"available", "have", "facility"}),
    ("placement_record", {"placement"}, {"record", "placed", "job"}),
    ("placement_companies", {"placement"}, {"company", "recruiter", "visit"}),
    ("placement_training", {"placement"}, {"training", "interview", "resume", "support"}),
    ("exam_revaluation", {"exam"}, {"revaluation", "recheck", "answer sheet"}),
    ("exam_results", {"exam"}, {"result", "mark", "grade"}),
    ("exam_schedule", {"exam"}, {"schedule", "timetable"}),
    ("attendance_shortage", {"attendance"}, {"shortage", "low"}),
    ("attendance_requirement", {"attendance"}, {"required", "percentage", "present"}),
    ("college_timings", {"college"}, {"timing", "hour", "start"}),
    ("weekend_classes", {"weekend", "saturday", "sunday"}, {"class", "open"}),
    ("transportation_routes", {"transportation", "bus"}, {"route", "stop"}),
    ("transportation_available", {"transportation", "bus"}, {"available", "have"}),
    ("campus_facilities", set(), {"campus", "facility", "amenity", "ground"}),
    ("cafeteria", set(), {"cafeteria", "canteen", "food", "eat", "lunch"}),
    ("office_hours", {"office"}, {"hour", "timing", "open"}),
    ("contact_information", {"contact"}, {"phone", "email", "address"}),
    ("contact_information", set(), {"email", "address"}),
    ("courses_available", {"course"}, {"available", "offer", "which"}),
]


class CollegeFAQChatbot:
    """Load FAQs from JSON and answer student questions."""

    def __init__(self, knowledge_base_path=None):
        """Create a chatbot and load its knowledge base."""
        if knowledge_base_path is None:
            knowledge_base_path = Path(__file__).parent / "data" / "faqs.json"

        self.knowledge_base_path = Path(knowledge_base_path)
        self.faqs = []
        self.load_error = None
        self.nlp_engine = None
        self.nlp_error = None
        self._load_knowledge_base()
        self._initialize_nlp_engine()

    def _load_knowledge_base(self):
        """Read and validate the JSON file without crashing the application."""
        try:
            with self.knowledge_base_path.open("r", encoding="utf-8") as file:
                data = json.load(file)
        except FileNotFoundError:
            self.load_error = (
                "The knowledge base file is missing. "
                f"Please check {self.knowledge_base_path}."
            )
            return
        except json.JSONDecodeError:
            self.load_error = (
                "The knowledge base JSON is invalid. "
                "Please check the file for missing commas or brackets."
            )
            return
        except OSError as error:
            self.load_error = (
                "The knowledge base file could not be read. "
                f"Error: {error}"
            )
            return

        if not isinstance(data, dict) or not isinstance(data.get("faqs"), list):
            self.load_error = (
                "The knowledge base must contain a JSON list named 'faqs'."
            )
            return

        required_fields = {"intent", "examples", "keywords", "answer"}
        valid_faqs = []

        for faq in data["faqs"]:
            if not isinstance(faq, dict):
                self.load_error = "Every FAQ entry must be a JSON object."
                return

            if not required_fields.issubset(faq):
                self.load_error = (
                    "Every FAQ entry must contain intent, examples, keywords, "
                    "and answer."
                )
                return

            if (
                not isinstance(faq["intent"], str)
                or not isinstance(faq["examples"], list)
                or not isinstance(faq["keywords"], list)
                or not isinstance(faq["answer"], str)
            ):
                self.load_error = (
                    "FAQ intent and answer must be text, while examples and "
                    "keywords must be lists."
                )
                return

            if not all(isinstance(keyword, str) for keyword in faq["keywords"]):
                self.load_error = "Every keyword must be text."
                return

            if not all(
                isinstance(example, str) for example in faq["examples"]
            ):
                self.load_error = "Every example must be text."
                return

            if not faq["intent"].strip() or not faq["answer"].strip():
                self.load_error = (
                    "FAQ intent and answer must not be empty."
                )
                return

            valid_faqs.append(faq)

        self.faqs = valid_faqs

    def _initialize_nlp_engine(self):
        """Fit the local NLP index once, or retain a safe legacy path."""
        if self.load_error:
            return

        try:
            self.nlp_engine = NLPEngine(self.faqs)
        except (ImportError, RuntimeError, TypeError, ValueError) as error:
            self.nlp_error = str(error)

    def clean_text(self, text):
        """Normalize text using the reusable local NLP preprocessing."""
        return preprocess_text(text)

    def _has_whole_word_match(self, cleaned_text, cleaned_keyword):
        """Return True only when a keyword appears as a complete word or phrase."""
        pattern = rf"(?<!\w){re.escape(cleaned_keyword)}(?!\w)"
        return re.search(pattern, cleaned_text) is not None

    def find_matching_intents(self, question):
        """Return FAQs that match keywords, ordered by their match score."""
        cleaned_question = self.clean_text(question)
        matches = []

        for faq in self.faqs:
            score = 0
            matched_keywords = []

            for keyword in faq["keywords"]:
                cleaned_keyword = self.clean_text(keyword)
                if not cleaned_keyword:
                    continue

                if self._has_whole_word_match(
                    cleaned_question, cleaned_keyword
                ):
                    score += len(cleaned_keyword.split())
                    matched_keywords.append(keyword)

            cleaned_examples = [
                self.clean_text(example) for example in faq["examples"]
            ]
            if cleaned_question in cleaned_examples:
                score += 100

            if score > 0:
                matches.append(
                    {
                        "faq": faq,
                        "score": score,
                        "matched_keywords": matched_keywords,
                    }
                )

        matches.sort(key=lambda match: match["score"], reverse=True)
        return matches

    def _find_rule_intents(self, cleaned_question):
        """Return all specific intents matched by common question patterns."""
        matched_intents = []
        for intent, required_words, trigger_words in INTENT_RULES:
            if intent in ALTERNATIVE_REQUIRED_INTENTS:
                has_required_words = any(
                    self._has_whole_word_match(cleaned_question, word)
                    for word in required_words
                )
            else:
                has_required_words = all(
                    self._has_whole_word_match(cleaned_question, word)
                    for word in required_words
                )
            has_trigger_word = any(
                self._has_whole_word_match(cleaned_question, word)
                for word in trigger_words
            )

            if has_required_words and has_trigger_word:
                if intent not in matched_intents:
                    matched_intents.append(intent)

        return matched_intents

    def _find_rule_intent(self, cleaned_question):
        """Return the first specific intent for a common question pattern."""
        words = cleaned_question.split()
        if {
            "certificate",
            "document",
            "paper",
            "records",
        }.intersection(words) and "admission" in words:
            return "admission_documents"
        if (
            "admission" in words
            and {"call", "contact", "help", "questions"}.intersection(words)
        ):
            return "admission_contact"
        if "hostel" in words:
            if {"cost", "fee", "rent"}.intersection(words):
                return "hostel_fees"
            if {"apply", "application", "room", "admission"}.intersection(words):
                return "hostel_application"
            if {"rule", "visitor", "curfew"}.intersection(words):
                return "hostel_rules"
            if {"available", "facility", "have"}.intersection(words):
                return "hostel_available"
        if {
            "divide",
            "installment",
            "split",
        }.intersection(words):
            return "installment_fees"
        if "two parts" in cleaned_question:
            return "installment_fees"
        if "refund" in words or "cancel" in words:
            return "fee_refund"
        if {"pay", "payment"}.intersection(words) and "fee" in words:
            return "fee_payment"
        if {"cost", "fee", "price", "tuition"}.intersection(words):
            return "course_fees"
        if "years" in words and "degree" in words:
            return "course_duration"
        if "evening" in words and {
            "course",
            "program",
            "class",
        }.intersection(words):
            return "part_time_duration"
        if "master" in words and "bachelor" in words:
            return "postgraduate_eligibility"
        if {"choose", "pick", "decide", "select"}.intersection(words) and {
            "course",
            "study",
            "subject",
            "program",
        }.intersection(words):
            return "course_selection"
        if "scholarship" in words and {
            "request",
            "upload",
        }.intersection(words):
            return "scholarship_application"

        matched_intents = self._find_rule_intents(cleaned_question)
        if matched_intents:
            return matched_intents[0]
        return None

    def _has_multiple_topics(self, cleaned_question, matches):
        """Check whether an 'and' question clearly names two topics."""
        if "and" not in cleaned_question.split():
            return False

        if len(self._find_rule_intents(cleaned_question)) > 1:
            return True

        topic_markers = {
            "admission",
            "attendance",
            "cafeteria",
            "contact",
            "course",
            "exam",
            "hostel",
            "library",
            "office",
            "placement",
            "scholarship",
            "transportation",
        }
        named_topics = {
            marker
            for marker in topic_markers
            if self._has_whole_word_match(cleaned_question, marker)
        }
        return len(named_topics) > 1

    def _clarification_response(self, matches):
        """Create a clarification message from the matched categories."""
        topic_names = []
        for match in matches:
            topic = match["faq"].get(
                "category",
                match["faq"]["intent"].replace("_", " "),
            )
            if topic not in topic_names:
                topic_names.append(topic)

        topics = ", ".join(topic_names)
        return (
            "I found more than one possible topic: "
            f"{topics}. Please add more detail to your question."
        )

    def _is_greeting(self, cleaned_question):
        """Check for a standalone greeting, not a greeting plus a question."""
        return cleaned_question in {
            "hello",
            "hello there",
            "hey",
            "hey there",
            "hi",
            "hi there",
        }

    def _is_goodbye(self, cleaned_question):
        """Check for a standalone goodbye."""
        return cleaned_question in {
            "bye",
            "exit",
            "goodbye",
            "quit",
        }

    def _answer_for_intent(self, intent):
        """Return the stored answer for one intent."""
        for faq in self.faqs:
            if faq["intent"] == intent:
                return faq["answer"]
        return None

    def _is_specific_course_question(self, cleaned_question):
        """Check for a course acronym that needs course-specific facts."""
        course_markers = {"bba", "bca", "cse", "mba", "mca"}
        return bool(course_markers.intersection(cleaned_question.split()))

    def _is_unsupported_course_fee(self, cleaned_question):
        """Check whether a course acronym asks for an unsupported fee."""
        fee_words = {"cost", "fee", "price", "tuition"}
        return (
            self._is_specific_course_question(cleaned_question)
            and bool(fee_words.intersection(cleaned_question.split()))
        )

    def _unsupported_course_fee_result(self, nlp_result):
        """Return a safe fallback for unsupported course-specific fees."""
        return MatchResult(
            selected_intent=None,
            best_score=nlp_result.best_score,
            runner_up_intent=nlp_result.runner_up_intent,
            runner_up_score=nlp_result.runner_up_score,
            matching_method="course_specific_safety",
            decision_type="fallback",
            answer=(
                "Sorry, I do not have an answer in this demo. "
                "The knowledge base contains only general tuition information, "
                "not verified fees for that particular course."
            ),
        )

    def _clarification_from_options(self, options, nlp_result=None):
        """Create a clarification result from intent names."""
        topic_names = []
        for intent in options:
            faq = next(
                (
                    faq
                    for faq in self.faqs
                    if faq["intent"] == intent
                ),
                None,
            )
            topic_name = (
                faq.get("category", intent.replace("_", " "))
                if faq
                else intent.replace("_", " ")
            )
            if topic_name not in topic_names:
                topic_names.append(topic_name)

        topics = ", ".join(topic_names)
        return MatchResult(
            selected_intent=None,
            best_score=nlp_result.best_score if nlp_result else 0.0,
            runner_up_intent=(
                nlp_result.runner_up_intent if nlp_result else None
            ),
            runner_up_score=(
                nlp_result.runner_up_score if nlp_result else 0.0
            ),
            matching_method="tfidf_word_char_fuzzy",
            decision_type="clarification",
            answer=(
                "I found more than one possible topic: "
                f"{topics}. Please add more detail to your question."
            ),
            clarification_options=tuple(options),
            diagnostics=nlp_result.diagnostics if nlp_result else None,
            decision_reason=(
                nlp_result.decision_reason if nlp_result else ""
            ),
        )

    def _legacy_diagnostic_result(self, cleaned_question):
        """Preserve the V1.3.2 matching path if NLP initialization fails."""
        matches = self.find_matching_intents(cleaned_question)

        if not matches:
            return MatchResult(
                selected_intent=None,
                best_score=0.0,
                runner_up_intent=None,
                runner_up_score=0.0,
                matching_method="legacy_keywords",
                decision_type="fallback",
                answer=(
                    "Sorry, I do not have an answer in this demo. "
                    "Try admission, fees, hostel, library, or another "
                    "college topic."
                ),
                degraded_mode=True,
            )

        if self._has_multiple_topics(cleaned_question, matches):
            return MatchResult(
                selected_intent=None,
                best_score=0.0,
                runner_up_intent=None,
                runner_up_score=0.0,
                matching_method="legacy_keywords",
                decision_type="clarification",
                answer=self._clarification_response(matches),
                degraded_mode=True,
            )

        top_score = matches[0]["score"]
        top_matches = [
            match for match in matches if match["score"] == top_score
        ]

        rule_intent = self._find_rule_intent(cleaned_question)
        if rule_intent:
            for match in top_matches:
                if match["faq"]["intent"] == rule_intent:
                    return MatchResult(
                        selected_intent=rule_intent,
                        best_score=float(top_score),
                        runner_up_intent=None,
                        runner_up_score=0.0,
                        matching_method="legacy_rule",
                        decision_type="rule",
                        answer=match["faq"]["answer"],
                        degraded_mode=True,
                    )

        top_categories = {
            match["faq"].get("category")
            for match in top_matches
            if match["faq"].get("category")
        }
        if len(top_categories) > 1 or len(top_matches) > 1:
            return MatchResult(
                selected_intent=None,
                best_score=float(top_score),
                runner_up_intent=None,
                runner_up_score=0.0,
                matching_method="legacy_keywords",
                decision_type="clarification",
                answer=self._clarification_response(top_matches),
                degraded_mode=True,
            )

        return MatchResult(
            selected_intent=top_matches[0]["faq"]["intent"],
            best_score=float(top_score),
            runner_up_intent=None,
            runner_up_score=0.0,
            matching_method="legacy_keywords",
            decision_type="rule",
            answer=top_matches[0]["faq"]["answer"],
            degraded_mode=True,
        )

    def get_diagnostic_result(self, question):
        """Return a structured result for tests and local diagnostics."""
        cleaned_question = self.clean_text(question)

        if not cleaned_question:
            return MatchResult(
                selected_intent=None,
                best_score=0.0,
                runner_up_intent=None,
                runner_up_score=0.0,
                matching_method="validation",
                decision_type="fallback",
                answer="Please type a question so I can help you.",
            )

        if self._is_greeting(cleaned_question):
            return MatchResult(
                selected_intent=None,
                best_score=0.0,
                runner_up_intent=None,
                runner_up_score=0.0,
                matching_method="greeting",
                decision_type="rule",
                answer=(
                    "Hello! I can answer demonstration FAQs about admission, "
                    "courses, fees, scholarships, library, hostel, placements, "
                    "examinations, attendance, timings, transportation, "
                    "facilities, and contact information."
                ),
            )

        if self._is_goodbye(cleaned_question):
            return MatchResult(
                selected_intent=None,
                best_score=0.0,
                runner_up_intent=None,
                runner_up_score=0.0,
                matching_method="goodbye",
                decision_type="rule",
                answer=(
                    "Goodbye! Feel free to ask another college FAQ anytime."
                ),
            )

        if self.load_error:
            return MatchResult(
                selected_intent=None,
                best_score=0.0,
                runner_up_intent=None,
                runner_up_score=0.0,
                matching_method="knowledge_base",
                decision_type="fallback",
                answer=(
                    "I cannot answer right now because the knowledge base has "
                    f"a problem: {self.load_error}"
                ),
            )

        if self.nlp_engine is None:
            return self._legacy_diagnostic_result(cleaned_question)

        legacy_matches = self.find_matching_intents(cleaned_question)
        if self._has_multiple_topics(cleaned_question, legacy_matches):
            return MatchResult(
                selected_intent=None,
                best_score=0.0,
                runner_up_intent=None,
                runner_up_score=0.0,
                matching_method="multi_intent",
                decision_type="clarification",
                answer=self._clarification_response(legacy_matches),
            )

        exact_intents = self.nlp_engine.find_exact_intents(
            cleaned_question
        )
        if len(exact_intents) == 1:
            intent = exact_intents[0]
            return MatchResult(
                selected_intent=intent,
                best_score=1.0,
                runner_up_intent=None,
                runner_up_score=0.0,
                matching_method="exact_example",
                decision_type="exact",
                answer=self._answer_for_intent(intent),
            )
        if len(exact_intents) > 1:
            return self._clarification_from_options(exact_intents)

        specific_course = self._is_specific_course_question(
            cleaned_question
        )
        nlp_result = self.nlp_engine.match_question(cleaned_question)
        if self._is_unsupported_course_fee(cleaned_question):
            return self._unsupported_course_fee_result(
                MatchResult(
                    selected_intent=None,
                    best_score=1.0,
                    runner_up_intent=None,
                    runner_up_score=0.0,
                    matching_method="course_specific_safety",
                    decision_type="fallback",
                    answer="",
                )
            )
        if (
            specific_course
            and nlp_result.selected_intent == "course_fees"
        ):
            return self._unsupported_course_fee_result(nlp_result)
        if nlp_result.decision_type == "nlp":
            return nlp_result

        rule_intent = self._find_rule_intent(cleaned_question)
        negative_intents = (
            nlp_result.diagnostics.get("negative_intents", ())
            if nlp_result.diagnostics
            else ()
        )
        if rule_intent and rule_intent not in negative_intents:
            answer = self._answer_for_intent(rule_intent)
            if answer:
                return MatchResult(
                    selected_intent=rule_intent,
                    best_score=1.0,
                    runner_up_intent=None,
                    runner_up_score=0.0,
                    matching_method="high_precision_rule",
                    decision_type="rule",
                    answer=answer,
                    diagnostics=nlp_result.diagnostics,
                    decision_reason="A high-precision rule matched.",
                )

        if nlp_result.decision_type == "clarification":
            return self._clarification_from_options(
                nlp_result.clarification_options,
                nlp_result,
            )

        return MatchResult(
            selected_intent=None,
            best_score=nlp_result.best_score,
            runner_up_intent=nlp_result.runner_up_intent,
            runner_up_score=nlp_result.runner_up_score,
            matching_method="tfidf_word_char_fuzzy",
            decision_type="fallback",
            degraded_mode=nlp_result.degraded_mode,
            diagnostics=nlp_result.diagnostics,
            decision_reason=nlp_result.decision_reason,
            answer=(
                "Sorry, I do not have an answer in this demo. "
                "Try admission, fees, hostel, library, or another "
                "college topic."
            ),
        )

    def get_response(self, question):
        """Return a chatbot answer for one student question."""
        return self.get_diagnostic_result(question).answer
