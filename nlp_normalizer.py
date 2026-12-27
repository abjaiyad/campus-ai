"""Validated synonym and intent-phrase normalization for Campus AI."""

from dataclasses import dataclass
import json
from pathlib import Path
import re


def _reject_duplicate_json_keys(pairs):
    """Reject duplicate JSON keys before configuration validation."""
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"Duplicate JSON key: {key}")
        result[key] = value
    return result


@dataclass(frozen=True)
class NormalizationResult:
    """Text and evidence produced by the local normalizer."""

    normalized_text: str
    synonym_mappings: tuple[tuple[str, str], ...]
    phrase_mappings: tuple[tuple[str, str], ...]
    phrase_evidence: dict[str, tuple[str, ...]]
    negative_intents: tuple[str, ...]


class TextNormalizer:
    """Load validated local vocabulary and normalize questions safely."""

    def __init__(
        self,
        synonyms_path,
        intent_phrases_path,
        known_intents,
        preprocess_func,
    ):
        self.preprocess_func = preprocess_func
        self.synonym_entries = self._load_synonyms(synonyms_path)
        self.phrase_entries = self._load_intent_phrases(
            intent_phrases_path, known_intents
        )

    def _read_json(self, path):
        """Read one configuration file and convert errors to clear failures."""
        try:
            return json.loads(
                Path(path).read_text(encoding="utf-8"),
                object_pairs_hook=_reject_duplicate_json_keys,
            )
        except (OSError, json.JSONDecodeError) as error:
            raise ValueError(f"Could not load NLP configuration {path}: {error}") from error

    def _load_synonyms(self, path):
        """Validate synonym entries and reject duplicate terms."""
        data = self._read_json(path)
        if not isinstance(data, dict) or data.get("version") != 1:
            raise ValueError("Synonym configuration must have version 1.")
        entries = data.get("synonyms")
        if not isinstance(entries, list):
            raise ValueError("Synonym configuration must contain a list.")

        seen_terms = {}
        validated = []
        for entry in entries:
            if not isinstance(entry, dict):
                raise ValueError("Every synonym entry must be an object.")
            canonical = entry.get("canonical")
            terms = entry.get("terms")
            contexts = entry.get("contexts", [])
            if not isinstance(canonical, str) or not canonical.strip():
                raise ValueError("Every synonym entry needs a canonical text.")
            if not isinstance(terms, list) or not terms:
                raise ValueError("Every synonym entry needs a terms list.")
            if not isinstance(contexts, list):
                raise ValueError("Synonym contexts must be a list.")
            if not all(isinstance(term, str) and term.strip() for term in terms):
                raise ValueError("Synonym terms must be non-empty text.")
            if not all(
                isinstance(context, str) and context.strip()
                for context in contexts
            ):
                raise ValueError("Synonym contexts must be non-empty text.")

            canonical = self.preprocess_func(canonical)
            if not canonical:
                raise ValueError("Synonym canonical text cannot be empty.")
            for term in terms:
                normalized_term = self.preprocess_func(term)
                if not normalized_term:
                    raise ValueError("Synonym terms cannot be empty.")
                if normalized_term in seen_terms:
                    raise ValueError(
                        f"Duplicate synonym term: {normalized_term}"
                    )
                seen_terms[normalized_term] = canonical
                validated.append(
                    {
                        "term": normalized_term,
                        "canonical": canonical,
                        "contexts": [
                            self.preprocess_func(context)
                            for context in contexts
                        ],
                    }
                )

        validated.sort(key=lambda item: len(item["term"]), reverse=True)
        return validated

    def _load_intent_phrases(self, path, known_intents):
        """Validate intent phrase definitions against FAQ intent IDs."""
        data = self._read_json(path)
        if not isinstance(data, dict) or data.get("version") != 1:
            raise ValueError("Intent phrase configuration must have version 1.")
        intents = data.get("intents")
        if not isinstance(intents, dict):
            raise ValueError("Intent phrase configuration needs an intents object.")

        validated = {}
        for intent, entry in intents.items():
            if intent not in known_intents:
                raise ValueError(f"Unknown intent phrase intent: {intent}")
            if not isinstance(entry, dict) or not isinstance(
                entry.get("phrases"), list
            ):
                raise ValueError(
                    f"Intent {intent} must contain a phrases list."
                )
            entries = []
            seen = set()
            for phrase_entry in entry["phrases"]:
                if not isinstance(phrase_entry, dict):
                    raise ValueError("Every intent phrase must be an object.")
                phrase = phrase_entry.get("text")
                canonical = phrase_entry.get("canonical")
                if not isinstance(phrase, str) or not phrase.strip():
                    raise ValueError("Intent phrase text cannot be empty.")
                if not isinstance(canonical, str) or not canonical.strip():
                    raise ValueError("Intent phrase canonical text cannot be empty.")
                normalized_phrase = self.preprocess_func(phrase)
                normalized_canonical = self.preprocess_func(canonical)
                if normalized_phrase in seen:
                    raise ValueError(
                        f"Duplicate phrase for intent {intent}: {normalized_phrase}"
                    )
                seen.add(normalized_phrase)
                entries.append(
                    {
                        "text": normalized_phrase,
                        "canonical": normalized_canonical,
                    }
                )
            entries.sort(key=lambda item: len(item["text"]), reverse=True)
            validated[intent] = entries
        return validated

    @staticmethod
    def _contains(text, phrase):
        """Match a whole word or phrase, never a substring."""
        pattern = rf"(?<!\w){re.escape(phrase)}(?!\w)"
        return re.search(pattern, text) is not None

    def _replace(self, text, entries, mappings, evidence=None):
        """Replace longest phrases first and record applied mappings."""
        for entry in entries:
            term = entry["text"]
            if not self._contains(text, term):
                continue
            if "contexts" in entry:
                contexts = entry["contexts"]
                if contexts and not any(
                    self._contains(text, context) for context in contexts
                ):
                    continue
            canonical = entry["canonical"]
            pattern = rf"(?<!\w){re.escape(term)}(?!\w)"
            text = re.sub(pattern, canonical, text)
            mappings.append((term, canonical))
            if evidence is not None:
                evidence.setdefault(entry["intent"], []).append(term)
        return text

    def normalize(self, text):
        """Normalize one question and return diagnostics."""
        cleaned = self.preprocess_func(text)
        synonym_mappings = []
        synonym_entries = []
        for entry in self.synonym_entries:
            synonym_entries.append(
                {
                    "text": entry["term"],
                    "canonical": entry["canonical"],
                    "contexts": entry["contexts"],
                }
            )
        cleaned = self._replace(
            cleaned, synonym_entries, synonym_mappings
        )

        phrase_mappings = []
        phrase_evidence = {}
        phrase_entries = []
        for intent, entries in self.phrase_entries.items():
            for entry in entries:
                phrase_entries.append(
                    {
                        "text": entry["text"],
                        "canonical": entry["canonical"],
                        "intent": intent,
                    }
                )
        phrase_entries.sort(key=lambda item: len(item["text"]), reverse=True)
        cleaned = self._replace(
            cleaned,
            phrase_entries,
            phrase_mappings,
            phrase_evidence,
        )
        cleaned = self.preprocess_func(cleaned)

        return NormalizationResult(
            normalized_text=cleaned,
            synonym_mappings=tuple(synonym_mappings),
            phrase_mappings=tuple(phrase_mappings),
            phrase_evidence={
                intent: tuple(phrases)
                for intent, phrases in phrase_evidence.items()
            },
            negative_intents=self._negative_intents(cleaned),
        )

    def _negative_intents(self, text):
        """Find explicit negation of a domain in a question."""
        negation_patterns = (
            "not asking about",
            "not about",
            "not interested in",
            "do not want",
            "dont want",
        )
        domain_intents = {
            "admission": {
                intent
                for intent in self._known_intents
                if intent.startswith("admission")
                or intent in {"undergraduate_eligibility", "postgraduate_eligibility"}
            },
            "hostel": {
                intent
                for intent in self._known_intents
                if intent.startswith("hostel")
            },
            "course": {
                intent
                for intent in self._known_intents
                if intent.startswith("course")
                or intent in {"computer_science_course", "business_course", "design_course"}
            },
            "fee": {
                intent
                for intent in self._known_intents
                if "fee" in intent
            },
            "scholarship": {
                intent
                for intent in self._known_intents
                if "scholarship" in intent
            },
            "library": {
                intent
                for intent in self._known_intents
                if intent.startswith("library")
            },
            "placement": {
                intent
                for intent in self._known_intents
                if intent.startswith("placement")
            },
            "exam": {
                intent
                for intent in self._known_intents
                if intent.startswith("exam")
            },
            "attendance": {
                intent
                for intent in self._known_intents
                if intent.startswith("attendance")
            },
            "transport": {
                intent
                for intent in self._known_intents
                if intent.startswith("transportation")
            },
        }
        negative = set()
        words = text.split()
        for pattern in negation_patterns:
            pattern_words = pattern.split()
            for index in range(len(words) - len(pattern_words) + 1):
                if words[index:index + len(pattern_words)] != pattern_words:
                    continue
                following = words[index + len(pattern_words):index + 4]
                for domain, intents in domain_intents.items():
                    if domain in following:
                        negative.update(intents)
        return tuple(sorted(negative))

    @property
    def _known_intents(self):
        """Return intent IDs used for negation evidence."""
        return set(self.phrase_entries)
