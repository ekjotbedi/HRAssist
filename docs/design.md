# Design

## How a question is answered

1. **Check the question.** Attempts to take over the assistant, and questions about someone else's pay, leave or health, are refused before any model sees them.
2. **Search.** TF-IDF compares the question with 40 policy sections. If nothing is close, the assistant says so.
3. **Ask the model.** It gets the three closest sections and must answer only from them, or say that the answer is missing.
4. **Check the reply.** It must point to a section it was given, and every number in it must appear in those sections or in the question. If not, the user sees the policy text instead.

## Decisions

| Decision | Reason | What it costs |
|---|---|---|
| Search first, then the model | Answers come from current policy, and the user can check the source | A wrong search gives a wrong answer |
| TF-IDF instead of embeddings | 40 sections is small. It is fast, free and easy to explain | It misses different words for the same idea: "holiday" does not find "vacation" |
| Numbers are checked in the reply | In HR policy, a wrong number does the most harm | A wrong word can still get through |
| Any OpenAI-style model | It can run on your own computer, so questions stay private | Quality depends on the model |
| SQLite or MySQL through SQLAlchemy | One needs no setup, the other is what many companies run | Queries must work on both |
| Summary table built in SQL after loading | The database does the counting, close to the data | It is only as fresh as the last run |
| Groups under 5 are hidden | An average for 3 people can reveal one person's leave | Small departments see no report |

## How it is evaluated

Questions are split into two sets. The "tune" set was used to choose the lowest accepted search score. Only the "test" set is reported.

Two weaknesses show up without a model. Search ranks the right section second or third for some questions, and it cannot tell that a related policy does not answer the question, such as bringing a dog to the office. Step 3 is there to handle both.

The scores are compared with a saved baseline, so a change to the prompt, model, policies or code that makes answers worse fails the check.

## Limits

- 42 questions is a small set. One question changes a score by several points.
- Accuracy looks for key facts in the answer. It does not judge wording.
- The rules for private questions are patterns, so unusual wording could get past them. The assistant has no access to individual records, so it has none to reveal.
- There is no login.
