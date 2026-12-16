# Session 043: /fluent-reading (via /fluent-learn)

- **Date:** 2026-12-16
- **Learner:** Loc Dao (Vietnamese → English, B1 → C1, goal: work)
- **Duration:** ~20 min
- **Topic:** A delayed software release · **Type:** Client status-update email · **Length:** ~330 words
- **Result:** 6 questions, 46/60 (77%). Comprehension correct on every question; points lost on incomplete answers and grammar in free-text answers.

## Text

**Subject:** Update on the 3.0 release: new date and a temporary workaround

Hi Sarah,

I'm writing to give you an update on the 3.0 release, which we had planned to deploy to production this Friday.

During final testing on Tuesday, our QA team found a problem with the new invoice export. When a customer has more than 5,000 invoices, the export times out after about two minutes. The issue went unnoticed in earlier rounds because our test accounts only had a few hundred invoices each. We don't want to ship a feature that fails for your largest customers, so we've decided to move the release to Wednesday, 23 December.

The root cause is a single database query that loads every invoice at once. This query has become a bottleneck, and fixing it properly means rewriting part of the export service. My team estimates two to three days of work, plus a full day of regression testing.

In the meantime, there is a workaround. Your support staff can export invoices month by month instead of all at once. It's slower, but it allows them to get the data they need without errors. I've attached a short guide with screenshots.

Everything else in 3.0, including the new dashboard and the SMS password reset, is ready. If you prefer, we could release those features on Friday as planned and ship the invoice export separately next week. However, that would mean two deployments in one week, and your IT team would need to sign off on both.

Could you let me know which option you prefer by Thursday at noon? Either way, I'll send you a short report next week explaining what we've changed to stop this kind of issue from happening again.

Thanks for your patience, and sorry for the short notice.

Best regards,
Duc Nguyen
Project Manager

## Questions

| # | Type | Question | Learner answer | Score |
|---|---|---|---|---|
| 1 | Main idea | Purpose of the email (a/b/c) | b ✅ | 10 |
| 2 | Detail | Why the bug didn't appear earlier | Because test accounts only had a few hundred invoices each. This bug happens when export a huge number of invoice at once. | 7 |
| 3 | Vocabulary MC | "sign off on" | b (official approval) ✅ | 10 |
| 4 | Vocabulary + why | Explain "bottleneck" and why the query is one | i.e. bottleneck like a blocker, that blocks other parts so make exports error. But to fix it need to rewire | 5 |
| 5 | Inference | Which option Duc prefers + reason | I think Duc prefer option 1. (quoted "However..." sentence) That makes duplicate workload for IT team | 7 |
| 6 | True/False + correct | workaround / deadline / dashboard | 1/F 2/T 3/F (no corrections until prompted: "month by month", "can be release") | 7 |

## Errors

| Pattern | Severity | Learner wrote | Correct |
|---|---|---|---|
| sentence_missing_subject_verb | critical | when export / so make exports error / to fix it need to rewire | when someone exports / so the export times out / we need to rewrite |
| subject_verb_agreement_third_person_singular | critical | Duc prefer | Duc prefers |
| be_plus_base_verb | critical | can be release | can be released |
| incomplete_multi_part_answer | minor | Q4 no "why"; Q6 no corrections | answer every part |
| missing_determiner_article | minor | test accounts / for IT team | the test accounts / for the IT team |
| plural_countable_noun_missing_s | minor | a huge number of invoice | invoices |
| spelling_common_words | minor | rewire / very | rewrite / every |

## Review items covered

- phrase_sign_off_on: quality 5
- vocab_workaround: quality 4
- vocab_bottleneck: quality 2 (confused with "blocker")

## New vocabulary saved

time out, in the meantime, root cause, (sorry for the) short notice

## Next focus

- Every clause needs a subject (after when / so / to fix it)
- Answer every part of multi-part questions
- he/she/it + verb-s in free writing
