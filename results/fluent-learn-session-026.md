# Session 026: /fluent-learn (option 4, reading)

- **Date:** 2026-12-07 (second session of the day)
- **Learner:** Loc Dao (Vietnamese → English, B1 → C1, goal: work)
- **Duration:** ~20 min
- **Result:** 6 questions; 6/6 scored ≥ 7 (100%); average 7.7/10
- **Streak:** 1 day 🔥
- **Note:** first reading session since Nov 27

## Text

"Postmortem: Checkout outage on Tuesday", an email from engineering lead Daniel Wright (B2 level, ~230 words). A partly AI-written change mishandled euro currency conversion; the tests only covered US dollars; payments failed for 47 minutes and about 1,200 orders were affected; the change was rolled back at 2:57 p.m. Three changes: two reviewers for AI-generated code, tests for every currency, and gradual release starting with 5% of traffic.

## Questions

| # | Type | Learner answer (first attempt) | Score |
|---|---|---|---|
| 1 | True/false + corrections | a F b F c T (corrections added after a reminder: only euro payments / the tests passed) | 7 |
| 2 | Vocabulary in context | mishandled / unnoticed / ruling out / blameless | 10 |
| 3 | Details (2 parts) | a, On 8 minutes from 2:10 p.m. to 2:18 p.m. on-call engineer was alerted. b, Because the tests only cover US dollar payments. | 7 |
| 4 | Inference: change → problem | wrong code from AI assistant / uncovered currencies / Huge orders were affected | 8 |
| 5 | Opinion: pros and cons | In my opinion, two reviewer for all AI-generated code is a good idea, but we need to consider pros and cons: Pros: two reviewers to make sure no human's mistake... Cons: double effort for reviewing code. | 7 |
| 6 | Summary (3 parts) | Hi Minh, the checkout was down for 47 minutes, so we estimated about 1200 orders were affected. This issue was caused by a merge request created by AI assistant. So Engineer lead changes a bit in our workflow: ... | 7 |

**Model answers:**

- **Q3:** a) The on-call engineer was alerted 8 minutes after the deployment. b) Because the tests only covered US dollar payments.
- **Q4:** Change 1 → buggy AI-generated code; Change 2 → untested currencies; Change 3 → a large number of affected orders.
- **Q5:** In my opinion, two reviewers for all AI-generated code is a good idea, but we need to consider the pros and cons. Pro: two reviewers reduce the risk of human error. Con: it doubles the review effort, so features may ship more slowly.
- **Q6:** Hi Minh, the checkout was down for 47 minutes, and about 1,200 orders were affected. It was caused by an AI-generated change that mishandled euro payments, and our tests only covered dollars. Our engineering lead is making a few changes: AI-generated code must be reviewed by two engineers, we'll add tests for every currency, and large payment changes will be released gradually, starting with 5% of traffic.

## Error patterns

- 🟡 `sentence_missing_subject_verb`: "two reviewers to make sure no human's mistake"; "So Engineer lead changes a bit in our workflow"
- 🟡 `parallel_structure_lists` (new): mixed forms in the list of changes
- 🟡 `time_preposition_after_later` (new): On 8 minutes → 8 minutes after the deployment
- 🟡 `missing_determiner_article`: the on-call engineer, the pros and cons, an AI assistant, our engineering lead
- 🟡 `plural_countable_noun_missing_s`: two reviewer → two reviewers
- 🟢 `incomplete_multi_part_answer`: Q1 corrections missing (added on request)
- 🟢 `tense_consistency_past_narrative` (new): cover → covered
- 🟢 `word_confusion_uncovered_huge` (new): uncovered → untested; huge orders → a huge number of orders
- 🟢 `linking_word_so_vs_but`: so → and for an added fact

## New vocabulary

- mishandle (xử lý sai)
- go unnoticed (không bị phát hiện)
- rule out (loại trừ)
- human error (lỗi do con người)

## Breakthroughs

- Every part answered on the first try in Q2–Q6 (this morning: 4 parts missed)
- Vocabulary in context: 4/4
- Inferred the meaning of "ruling out" from context
- Three correct passives in the summary: was caused by, must be reviewed, will be released
- 6/6 questions scored 7 or above

## Next session focus

1. Parallel structure in lists
2. 8 minutes after / later (not "on")
3. Keep the past tense in past stories
4. Articles: the on-call engineer, an AI assistant, the pros and cons
