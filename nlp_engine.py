"""Local NLP matching for the Campus AI FAQ chatbot."""

from dataclasses import dataclass
from pathlib import Path
import re
import time
import unicodedata
from math import log, sqrt

from rapidfuzz import fuzz

from nlp_normalizer import TextNormalizer

try:
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.metrics.pairwise import cosine_similarity

    SKLEARN_AVAILABLE = True
except ImportError:
    TfidfVectorizer = None
    cosine_similarity = None
    SKLEARN_AVAILABLE = False


TYPO_CORRECTIONS = {
    "admision": "admission",
    "admisison": "admission",
    "aplication": "application",
    "attendence": "attendance",
    "collage": "college",
    "compnay": "company",
    "eligibilty": "eligibility",
    "facilites": "facilities",
    "fasilities": "facilities",
    "feees": "fee",
    "foood": "food",
    "hostal": "hostel",
    "libary": "library",
    "placemant": "placement",
    "placment": "placement",
    "requirment": "requirement",
    "revalution": "revaluation",
    "routs": "routes",
    "scolarship": "scholarship",
    "scholarhip": "scholarship",
    "scholership": "scholarship",
    "shedule": "schedule",
    "timmings": "timings",
    "transporation": "transportation",
    "tution": "tuition",
}

WORD_NORMALIZATION = {
    "applications": "application",
    "books": "book",
    "buses": "bus",
    "classes": "class",
    "companies": "company",
    "courses": "course",
    "documents": "document",
    "examinations": "examination",
    "facilities": "facility",
    "fees": "fee",
    "hostels": "hostel",
    "installments": "installment",
    "masters": "master",
    "programs": "program",
    "routes": "route",
    "saturdays": "saturday",
    "scholarships": "scholarship",
    "sundays": "sunday",
    "timings": "timing",
    "amenities": "amenity",
}

WORD_ALIASES = {
    "bba": "bba business administration",
    "bca": "bca bachelor computer applications",
    "cse": "cse computer science",
    "mba": "mba master business administration",
    "mca": "mca master computer applications",
    "accommodation": "accommodation hostel",
    "address": "address contact",
    "aid": "aid scholarship",
    "amenities": "amenities facility",
    "bill": "bill fee",
    "businesses": "businesses company",
    "cancel": "cancel refund",
    "calendar": "calendar schedule",
    "charge": "charge fee cost",
    "desk": "desk office",
    "divide": "divide installment",
    "enrolment": "enrolment admission application",
    "financial": "financial scholarship",
    "joining": "joining admission apply",
    "learners": "learners student",
    "lunch": "lunch cafeteria",
    "marks": "marks result",
    "offers": "offers placement",
    "presence": "presence attendance",
    "price": "price fee cost",
    "program": "program course",
    "qualifies": "qualifies eligibility",
    "recruit": "recruit company",
    "request": "request apply",
    "residence": "residence hostel",
    "residential": "residential hostel",
    "school": "school college",
    "settle": "settle pay",
    "shuttle": "shuttle transportation bus",
    "split": "split installment",
    "stops": "stops route",
    "study": "study course",
    "subject": "subject course",
    "subjects": "subjects course",
    "submit": "submit apply",
    "teach": "teach course",
    "test": "test exam",
    "upload": "upload apply",
    "volumes": "volumes book",
}

QUESTION_FILLERS = {
    "a",
    "an",
    "at",
    "about",
    "are",
    "can",
    "do",
    "does",
    "for",
    "how",
    "i",
    "in",
    "is",
    "me",
    "my",
    "of",
    "on",
    "please",
    "tell",
    "the",
    "to",
    "what",
    "when",
    "where",
    "which",
    "who",
    "you",
}


class PurePythonTfidfVectorizer:
    """Small TF-IDF implementation used only when scikit-learn is blocked."""

    def __init__(
        self,
        analyzer="word",
        ngram_range=(1, 1),
        lowercase=False,
        token_pattern=None,
        sublinear_tf=False,
    ):
        del lowercase, token_pattern
        self.analyzer = analyzer
        self.ngram_range = ngram_range
        self.sublinear_tf = sublinear_tf
        self.vocabulary_ = {}
        self.idf_ = {}

    def _features(self, text):
        """Create word or character n-grams from one text."""
        if self.analyzer == "word":
            units = re.findall(r"[\w]+", text)
        else:
            units = list(text)

        features = []
        for size in range(self.ngram_range[0], self.ngram_range[1] + 1):
            for index in range(len(units) - size + 1):
                features.append(" ".join(units[index:index + size]))
        return features

    def fit(self, corpus):
        """Learn the vocabulary and inverse document frequency."""
        feature_documents = {}
        document_count = len(corpus)

        for text in corpus:
            features = set(self._features(text))
            for feature in features:
                feature_documents.setdefault(feature, 0)
                feature_documents[feature] += 1

        self.vocabulary_ = {
            feature: index
            for index, feature in enumerate(sorted(feature_documents))
        }
        self.idf_ = {
            feature: log(
                (document_count + 1) / (document_frequency + 1)
            ) + 1.0
            for feature, document_frequency in feature_documents.items()
        }
        return self

    def transform(self, corpus):
        """Convert texts to normalized TF-IDF rows."""
        rows = []
        for text in corpus:
            counts = {}
            for feature in self._features(text):
                counts[feature] = counts.get(feature, 0) + 1

            row = {}
            for feature, count in counts.items():
                if feature not in self.idf_:
                    continue
                term_frequency = (
                    1.0 + log(count)
                    if self.sublinear_tf
                    else float(count)
                )
                row[feature] = term_frequency * self.idf_[feature]

            norm = sqrt(sum(value * value for value in row.values()))
            if norm:
                row = {
                    feature: value / norm
                    for feature, value in row.items()
                }
            rows.append(row)
        return rows

    def fit_transform(self, corpus):
        """Fit the vectorizer and transform the corpus."""
        return self.fit(corpus).transform(corpus)


def _pure_python_cosine_similarity(query_rows, matrix_rows):
    """Return cosine scores without NumPy or scikit-learn."""
    scores = []
    query_row = query_rows[0]
    query_norm = sqrt(
        sum(value * value for value in query_row.values())
    )
    for matrix_row in matrix_rows:
        matrix_norm = sqrt(
            sum(value * value for value in matrix_row.values())
        )
        if not query_norm or not matrix_norm:
            scores.append(0.0)
            continue
        dot_product = sum(
            value * matrix_row.get(feature, 0.0)
            for feature, value in query_row.items()
        )
        scores.append(dot_product / (query_norm * matrix_norm))
    return [scores]


if not SKLEARN_AVAILABLE:
    TfidfVectorizer = PurePythonTfidfVectorizer
    cosine_similarity = _pure_python_cosine_similarity


@dataclass
class MatchResult:
    """A safe, structured result from the matching pipeline."""

    selected_intent: str | None
    best_score: float
    runner_up_intent: str | None
    runner_up_score: float
    matching_method: str
    decision_type: str
    answer: str
    clarification_options: tuple[str, ...] = ()
    degraded_mode: bool = False
    diagnostics: dict | None = None
    decision_reason: str = ""


def preprocess_text(text):
    """Normalize a question while preserving meaningful words."""
    if not isinstance(text, str):
        return ""

    normalized = unicodedata.normalize("NFKD", text).casefold()
    normalized = "".join(
        character
        for character in normalized
        if not unicodedata.combining(character)
    )
    normalized = re.sub(r"[-_/]+", " ", normalized)
    normalized = re.sub(r"[^\w\s]", " ", normalized)
    words = normalized.split()

    corrected_words = []
    original_words = words
    original_text = " ".join(original_words)
    for word in words:
        word = TYPO_CORRECTIONS.get(word, word)
        word = WORD_NORMALIZATION.get(word, word)
        alias = WORD_ALIASES.get(word)
        if alias and alias not in original_text:
            corrected_words.extend(alias.split())
        else:
            corrected_words.append(word)

    return " ".join(corrected_words)


def preprocess_for_vector(text):
    """Remove question fillers before TF-IDF while preserving meaning."""
    cleaned = preprocess_text(text)
    return " ".join(
        word for word in cleaned.split() if word not in QUESTION_FILLERS
    )


class NLPEngine:
    """Build and reuse a local TF-IDF and fuzzy matching index."""

    def __init__(
        self,
        faqs,
        word_weight=0.55,
        char_weight=0.30,
        fuzzy_weight=0.15,
        high_threshold=0.70,
        medium_threshold=0.65,
        minimum_margin=0.10,
        synonyms_path=None,
        intent_phrases_path=None,
    ):
        """Validate FAQs and fit one reusable NLP index."""
        if not isinstance(faqs, list) or not faqs:
            raise ValueError("The FAQ list is empty.")

        weights = (word_weight, char_weight, fuzzy_weight)
        if any(weight < 0 for weight in weights):
            raise ValueError("Matching weights cannot be negative.")
        if abs(sum(weights) - 1.0) > 1e-9:
            raise ValueError("Matching weights must total 1.0.")

        self.word_weight = word_weight
        self.char_weight = char_weight
        self.fuzzy_weight = fuzzy_weight
        self.high_threshold = high_threshold
        self.medium_threshold = medium_threshold
        self.minimum_margin = minimum_margin
        self.faqs = faqs
        project_folder = Path(__file__).parent
        if synonyms_path is None:
            synonyms_path = project_folder / "data" / "synonyms.json"
        if intent_phrases_path is None:
            intent_phrases_path = (
                project_folder / "data" / "intent_phrases.json"
            )
        known_intents = {
            faq.get("intent")
            for faq in faqs
            if isinstance(faq, dict)
            and isinstance(faq.get("intent"), str)
        }
        self.normalizer = TextNormalizer(
            synonyms_path,
            intent_phrases_path,
            known_intents,
            preprocess_text,
        )
        self.faq_by_intent = {}
        self.intent_documents = {}
        self.document_intents = []
        self.document_texts = []
        self.word_document_texts = []
        self.word_vectorizer = None
        self.char_vectorizer = None
        self.word_matrix = None
        self.char_matrix = None
        self.degraded_mode = not SKLEARN_AVAILABLE
        self._build_index()

    def _build_index(self):
        """Create one word and character corpus for all FAQ intents."""
        for faq in self.faqs:
            intent = faq.get("intent")
            examples = faq.get("examples")
            keywords = faq.get("keywords")
            if (
                not isinstance(intent, str)
                or not intent
                or not isinstance(examples, list)
                or not isinstance(keywords, list)
            ):
                raise ValueError("Every FAQ must contain valid intent data.")

            if intent in self.faq_by_intent:
                raise ValueError(f"Duplicate FAQ intent: {intent}")

            self.faq_by_intent[intent] = faq
            intent_documents = []

            searchable_texts = list(examples) + list(keywords)
            if searchable_texts:
                searchable_texts.append(intent.replace("_", " "))
                if faq.get("category"):
                    searchable_texts.append(faq["category"])

            for text in searchable_texts:
                cleaned = preprocess_text(text)
                if cleaned:
                    document_index = len(self.document_texts)
                    self.document_texts.append(cleaned)
                    self.word_document_texts.append(
                        preprocess_for_vector(cleaned)
                    )
                    self.document_intents.append(intent)
                    intent_documents.append(document_index)

            if not intent_documents:
                raise ValueError(
                    f"FAQ intent {intent} has no searchable text."
                )
            self.intent_documents[intent] = intent_documents

        if not self.document_texts:
            raise ValueError("The searchable FAQ corpus is empty.")

        self.word_vectorizer = TfidfVectorizer(
            analyzer="word",
            ngram_range=(1, 2),
            lowercase=False,
            token_pattern=r"(?u)\b[\w]+\b",
            sublinear_tf=True,
        )
        self.char_vectorizer = TfidfVectorizer(
            analyzer="char",
            ngram_range=(3, 5),
            lowercase=False,
            sublinear_tf=True,
        )
        self.word_matrix = self.word_vectorizer.fit_transform(
            self.word_document_texts
        )
        self.char_matrix = self.char_vectorizer.fit_transform(
            self.document_texts
        )

    def find_exact_intents(self, question):
        """Return intents whose cleaned stored example exactly matches."""
        cleaned_question = preprocess_text(question)
        if not cleaned_question:
            return []

        matches = []
        for faq in self.faqs:
            for example in faq["examples"]:
                if preprocess_text(example) == cleaned_question:
                    if faq["intent"] not in matches:
                        matches.append(faq["intent"])
                    break
        return matches

    def rank_candidates(self, question, normalization=None):
        """Rank FAQ intents using word TF-IDF, character TF-IDF and fuzzy evidence."""
        if normalization is None:
            normalization = self.normalizer.normalize(question)
        cleaned_question = normalization.normalized_text
        if not cleaned_question:
            return []

        word_query = self.word_vectorizer.transform(
            [preprocess_for_vector(cleaned_question)]
        )
        char_query = self.char_vectorizer.transform([cleaned_question])
        word_scores = cosine_similarity(
            word_query, self.word_matrix
        )[0]
        char_scores = cosine_similarity(
            char_query, self.char_matrix
        )[0]

        candidates = []
        for intent, document_indexes in self.intent_documents.items():
            word_score = max(
                word_scores[index] for index in document_indexes
            )
            char_score = max(
                char_scores[index] for index in document_indexes
            )
            fuzzy_score = self._fuzzy_score(
                cleaned_question, intent, document_indexes
            )
            phrase_score = (
                1.0 if intent in normalization.phrase_evidence else 0.0
            )
            keyword_score = self._keyword_score(
                cleaned_question, self.faq_by_intent[intent]
            )
            negative_evidence = intent in normalization.negative_intents
            combined_score = (
                self.word_weight * float(word_score)
                + self.char_weight * float(char_score)
                + self.fuzzy_weight * fuzzy_score
                + 0.30 * phrase_score
                + 0.10 * keyword_score
            )
            if negative_evidence:
                combined_score -= 0.35
            combined_score = max(0.0, min(1.0, combined_score))
            candidates.append(
                {
                    "intent": intent,
                    "word_score": float(word_score),
                    "char_score": float(char_score),
                    "fuzzy_score": fuzzy_score,
                    "phrase_score": phrase_score,
                    "phrase_matches": normalization.phrase_evidence.get(
                        intent, ()
                    ),
                    "keyword_score": keyword_score,
                    "negative_evidence": negative_evidence,
                    "score": combined_score,
                }
            )

        candidates.sort(
            key=lambda candidate: (
                -candidate["score"],
                candidate["intent"],
            )
        )
        return candidates

    def _keyword_score(self, cleaned_question, faq):
        """Measure whole-word evidence from the FAQ's verified keywords."""
        matched = 0
        keywords = faq.get("keywords", [])
        for keyword in keywords:
            cleaned_keyword = preprocess_text(keyword)
            if not cleaned_keyword:
                continue
            pattern = rf"(?<!\w){re.escape(cleaned_keyword)}(?!\w)"
            if re.search(pattern, cleaned_question):
                matched += 1
        if not keywords:
            return 0.0
        return min(1.0, matched / len(keywords))

    def _fuzzy_score(self, cleaned_question, intent, document_indexes):
        """Return bounded fuzzy evidence for one intent."""
        del intent
        if len(cleaned_question) < 4:
            return 0.0

        scores = [
            fuzz.ratio(cleaned_question, self.document_texts[index]) / 100.0
            for index in document_indexes
        ]
        qualifying_scores = [
            score for score in scores if score >= 0.82
        ]
        return max(qualifying_scores, default=0.0)

    def match_question(self, question):
        """Apply score thresholds and return a structured result."""
        started = time.perf_counter()
        normalization = self.normalizer.normalize(question)
        candidates = self.rank_candidates(question, normalization)
        latency_ms = (time.perf_counter() - started) * 1000
        active_backend = (
            "pure_python_fallback"
            if self.degraded_mode
            else "scikit_learn"
        )

        def diagnostics(decision_type, reason, confidence):
            """Build one consistent diagnostic payload."""
            return {
                "original_question": question,
                "normalized_question": normalization.normalized_text,
                "applied_synonym_mappings": list(
                    normalization.synonym_mappings
                ),
                "applied_phrase_mappings": list(
                    normalization.phrase_mappings
                ),
                "negative_intents": list(
                    normalization.negative_intents
                ),
                "candidate_intents": candidates,
                "best_intent": candidates[0]["intent"] if candidates else None,
                "second_best_intent": (
                    candidates[1]["intent"] if len(candidates) > 1 else None
                ),
                "score_margin": (
                    candidates[0]["score"] - candidates[1]["score"]
                    if len(candidates) > 1
                    else candidates[0]["score"] if candidates else 0.0
                ),
                "confidence_category": confidence,
                "decision_type": decision_type,
                "decision_reason": reason,
                "active_backend": active_backend,
                "processing_latency_ms": latency_ms,
            }

        if not candidates:
            return MatchResult(
                selected_intent=None,
                best_score=0.0,
                runner_up_intent=None,
                runner_up_score=0.0,
                matching_method="tfidf_word_char_fuzzy",
                decision_type="fallback",
                answer="",
                degraded_mode=self.degraded_mode,
                diagnostics=diagnostics(
                    "fallback", "No searchable candidate was produced.", "low"
                ),
                decision_reason="No searchable candidate was produced.",
            )

        top = candidates[0]
        runner_up = candidates[1] if len(candidates) > 1 else None
        runner_up_score = runner_up["score"] if runner_up else 0.0
        runner_up_intent = runner_up["intent"] if runner_up else None
        margin = top["score"] - runner_up_score
        has_support = (
            top["phrase_score"] > 0.0
            or top["keyword_score"] >= 0.20
            or top["word_score"] >= 0.50
            or top["char_score"] >= 0.50
        )

        if top["score"] < self.medium_threshold:
            return MatchResult(
                selected_intent=None,
                best_score=top["score"],
                runner_up_intent=runner_up_intent,
                runner_up_score=runner_up_score,
                matching_method="tfidf_word_char_fuzzy",
                decision_type="fallback",
                answer="",
                degraded_mode=self.degraded_mode,
                diagnostics=diagnostics(
                    "fallback",
                    "The best score is below the medium threshold.",
                    "low",
                ),
                decision_reason="The best score is below the medium threshold.",
            )

        if (
            top["score"] < self.high_threshold
            or margin < self.minimum_margin
            or top["negative_evidence"]
        ):
            options = [top["intent"]]
            if runner_up and runner_up_score >= self.medium_threshold:
                options.append(runner_up_intent)
            return MatchResult(
                selected_intent=None,
                best_score=top["score"],
                runner_up_intent=runner_up_intent,
                runner_up_score=runner_up_score,
                matching_method="tfidf_word_char_fuzzy",
                decision_type="clarification",
                answer="",
                clarification_options=tuple(options),
                degraded_mode=self.degraded_mode,
                diagnostics=diagnostics(
                    "clarification",
                    "The best score or top-two margin was insufficient.",
                    "medium",
                ),
                decision_reason=(
                    "The best score or top-two margin was insufficient."
                ),
            )

        if not has_support:
            return MatchResult(
                selected_intent=None,
                best_score=top["score"],
                runner_up_intent=runner_up_intent,
                runner_up_score=runner_up_score,
                matching_method="tfidf_word_char_fuzzy",
                decision_type="fallback",
                answer="",
                degraded_mode=self.degraded_mode,
                diagnostics=diagnostics(
                    "fallback",
                    "Fuzzy evidence alone was not sufficient.",
                    "low",
                ),
                decision_reason="Fuzzy evidence alone was not sufficient.",
            )

        return MatchResult(
            selected_intent=top["intent"],
            best_score=top["score"],
            runner_up_intent=runner_up_intent,
            runner_up_score=runner_up_score,
            matching_method="tfidf_word_char_fuzzy",
            decision_type="nlp",
            answer=self.faq_by_intent[top["intent"]]["answer"],
            degraded_mode=self.degraded_mode,
            diagnostics=diagnostics(
                "nlp",
                "The best score cleared the high threshold and margin.",
                "high",
            ),
            decision_reason=(
                "The best score cleared the high threshold and margin."
            ),
        )
