# V1.4.1 Development Error Analysis

This analysis uses the existing 132-question labelled dataset as development
data. It is not an untouched independent test set.

## Baseline summary

The original V1.4 engine produced 42 incorrect decisions on the 132-question
development dataset. Categories overlap because one failure can have multiple
causes.

| Category | Count | Representative example | Expected | Actual | Likely root cause |
| --- | ---: | --- | --- | --- | --- |
| Missing phrase evidence | 27 | "When does the application window close" | admission_deadline | clarification | The query used a natural phrase not represented by the FAQ examples. |
| Incorrect intent ranking | 9 | "Can I study management and marketing here" | business_course | fallback | Generic course evidence outranked the intended course. |
| Rule override | 6 | "Which certificates should I submit for enrolment" | admission_documents | admission_process | A generic admission rule ran before the more specific document evidence. |
| Overly strict threshold | 10 | "What is the maximum number of volumes I can take" | library_books | clarification | Lexical evidence was strong but the top score stayed below 0.70. |
| Missing synonym | 5 | "reading room", "enrollment", "residential rooms" | domain intent | fallback or wrong intent | Domain vocabulary was not normalized to a verified canonical term. |
| Generic keyword collision | 4 | "How should I decide on the best program" | course_selection | courses_available | Generic program/course words dominated the ranking. |

## Representative measured failures

### Admission documents

- Question: `Which certificates should I submit for enrolment`
- Expected: `admission_documents`
- Original actual: `admission_process`
- Original top scores: admission_process 0.3607, admission_documents 0.3942
- Root cause: the generic admission rule and apply/enrol evidence outranked
  document evidence.
- General solution: validate an intent phrase for the complete document action,
  then let the specific phrase evidence outrank generic admission evidence.

### Admission deadline

- Question: `When does the application window close`
- Expected: `admission_deadline`
- Original actual: clarification
- Original top scores: admission_documents 0.6956,
  admission_process 0.6956, admission_status 0.6956
- Root cause: shared application words produced a three-way tie.
- General solution: normalize "application window close" to deadline phrase
  evidence.

### Course selection

- Question: `Which subject should I pick for my career`
- Expected: `course_selection`
- Original actual: `courses_available`
- Original top scores: courses_available 0.5137,
  course_selection 0.4841
- Root cause: generic `course` evidence and a broad `which` rule dominated.
- General solution: recognize selection action words together with subject,
  course, or program evidence.

### Library hours

- Question: `When can students enter the reading room`
- Expected: `library_hours`
- Original actual: fallback
- Original top scores: library_hours 0.4761,
  hostel_available 0.4761
- Root cause: "reading room" was not normalized to library evidence.
- General solution: validate a library phrase and canonicalize it to library
  hours evidence.

### Placement record

- Question: `How many eligible graduates received offers`
- Expected: `placement_record`
- Original actual: fallback
- Original top scores: placement_companies 0.4876,
  placement_record 0.4876
- Root cause: placement intents shared the same lexical document evidence.
- General solution: add a phrase for "graduates received offers" and preserve
  the placement-record distinction.

## Changes made

- Added validated `data/synonyms.json` and `data/intent_phrases.json`.
- Added whole-word, longest-phrase-first normalization.
- Added context-sensitive synonym mappings.
- Added 0.30 phrase evidence and 0.10 verified-keyword evidence.
- Added an explicit 0.35 negative-domain penalty.
- Added deterministic diagnostics with normalized text, mappings, candidates,
  backend, and latency.
- Changed rule application so NLP results are not overridden by generic rules,
  except for validated high-precision rule fallbacks.
- Made preprocessing alias expansion idempotent.

## Remaining development failures

After the optimization, the 132-question development set has 17 incorrect
decisions. Representative remaining failures are:

- `Can I see whether my application was accepted` -> fallback
- `Is a visual arts program offered` -> clarification
- `When can students enter the reading room` -> fallback
- `What is the maximum number of volumes I can take` -> clarification
- `What percentage of final-year students receive offers` -> fallback
- `How can I view my grades online` -> fallback
- `Can students travel on college shuttle buses` -> fallback
- `How do I ask for a room in the residence` -> wrong hostel intent

These are kept as development failures; the implementation was not tuned
against the fresh frozen set.
