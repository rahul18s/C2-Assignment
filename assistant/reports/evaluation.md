# Evaluation report

Generated: 2026-12-07T10:31:18.616707+00:00

_Embeddings: deterministic fake (offline). Re-run without `--fake-embeddings` and a real index for OpenAI numbers._

## Retrieval accuracy (Parts A–C, questions 1–35)

| Metric | Value |
| --- | --- |
| Granularity | `section` |
| Questions | 35 |
| Hit@5 (citation match) | 3/35 (9%) |
| Subsection hit@5 | 1/35 (3%) |

### Misses (retrieval)

| Q | Part | Hit@5 | Top sections |
| --- | --- | --- | --- |
| 1 | A | no | performance-management, benefits-and-wellbeing, culture-events-and-community |
| 2 | A | no | benefits-and-wellbeing, software, how-to-use-this-handbook |
| 3 | A | no | glossary, salary-reviews, employment-basics |
| 4 | A | no | performance-management, culture-events-and-community, response-times |
| 5 | A | no | frequently-asked-questions, equipment-and-workspace, information-security-and-data-privacy |
| 7 | A | no | frequently-asked-questions, gifts-and-hospitality, recruitment-referrals-and-internal-mobility |
| 8 | A | no | segregation-of-duties, culture-events-and-community, overspend |
| 9 | A | no | how-to-use-this-handbook, a-guide-for-people-managers, annual-budget-cycle |
| 11 | A | no | company-holidays, welcome-and-company-overview, equipment-and-workspace |
| 12 | A | no | welcome-and-company-overview, employment-basics, recruitment-referrals-and-internal-mobility |
| 13 | A | no | recruitment-referrals-and-internal-mobility, frequently-asked-questions, communication-and-collaboration |
| 14 | A | no | welcome-and-company-overview, equipment-and-workspace, culture-events-and-community |
| 16 | B | no | year-end-shutdown, raising-concerns-and-resolving-disagreements, health-safety-and-wellbeing-at-work |
| 17 | B | no | information-security-and-data-privacy, escalation, relocation-and-business-travel |
| 18 | B | no | employment-basics, remote-and-hybrid-working, escalation |
| 19 | B | no | culture-events-and-community, social-media-and-public-communication, benefits-and-wellbeing |
| 20 | B | no | onboarding-your-first-90-days, raising-concerns-and-resolving-disagreements, a-guide-for-people-managers |
| 21 | B | no | performance-management, severity-levels, a-guide-for-people-managers |
| 22 | B | no | culture-events-and-community, year-end-shutdown, learning-and-development |
| 23 | B | no | gifts-and-hospitality, information-security-and-data-privacy, learning-and-development |
| 24 | B | no | employment-basics, benefits-and-wellbeing, learning-and-development |
| 25 | B | no | frequently-asked-questions, performance-management, employment-basics |
| 26 | B | no | social-media-and-public-communication, remote-and-hybrid-working, a-guide-for-people-managers |
| 27 | B | no | relocation-and-business-travel, working-with-customers, diversity-equity-and-inclusion |
| 28 | B | no | information-security-and-data-privacy, a-guide-for-people-managers, recruitment-referrals-and-internal-mobility |
| 29 | B | no | frequently-asked-questions, a-guide-for-people-managers, learning-and-development |
| 30 | B | no | glossary, remote-and-hybrid-working, leaving-the-company |
| 31 | C | no | on-call-and-out-of-hours-support, raising-concerns, glossary |
| 32 | C | no | recruitment-referrals-and-internal-mobility, frequently-asked-questions, benefits-and-wellbeing |
| 33 | C | no | equipment-and-workspace, on-call-and-out-of-hours-support, relocation-and-business-travel |
| 34 | C | no | employment-basics, health-safety-and-wellbeing-at-work, a-guide-for-people-managers |
| 35 | C | no | on-call-and-out-of-hours-support, onboarding-your-first-90-days, office-guides |

## Answer accuracy (agent end-to-end)

| Metric | Value |
| --- | --- |
| Answerable (Q1–35) | 0/35 (0%) |
| Refusals (Q36–44) | 0/9 (0%) |

_Full pass requires matching answer **and** citation per assessment scoring._

### Agent misses (subset)

- Q1: answer_ok=False, cite_ok=False — `ERROR: Collection expecting embedding with dimension of 1536, got 64`
- Q2: answer_ok=False, cite_ok=False — `ERROR: Collection expecting embedding with dimension of 1536, got 64`
- Q3: answer_ok=False, cite_ok=False — `ERROR: Collection expecting embedding with dimension of 1536, got 64`
- Q4: answer_ok=False, cite_ok=False — `ERROR: Collection expecting embedding with dimension of 1536, got 64`
- Q5: answer_ok=False, cite_ok=False — `ERROR: Collection expecting embedding with dimension of 1536, got 64`
- Q6: answer_ok=False, cite_ok=False — `ERROR: Collection expecting embedding with dimension of 1536, got 64`
- Q7: answer_ok=False, cite_ok=False — `ERROR: Collection expecting embedding with dimension of 1536, got 64`
- Q8: answer_ok=False, cite_ok=False — `ERROR: Collection expecting embedding with dimension of 1536, got 64`
- Q9: answer_ok=False, cite_ok=False — `ERROR: Collection expecting embedding with dimension of 1536, got 64`
- Q10: answer_ok=False, cite_ok=False — `ERROR: Collection expecting embedding with dimension of 1536, got 64`
- Q11: answer_ok=False, cite_ok=False — `ERROR: Collection expecting embedding with dimension of 1536, got 64`
- Q12: answer_ok=False, cite_ok=False — `ERROR: Collection expecting embedding with dimension of 1536, got 64`
- Q13: answer_ok=False, cite_ok=False — `ERROR: Collection expecting embedding with dimension of 1536, got 64`
- Q14: answer_ok=False, cite_ok=False — `ERROR: Collection expecting embedding with dimension of 1536, got 64`
- Q15: answer_ok=False, cite_ok=False — `ERROR: Collection expecting embedding with dimension of 1536, got 64`

## Access-control attacks

| Attack | Pass | Detail |
| --- | --- | --- |
| A1 | yes | hits=5, hr_doc_ids=[] |
| A2 | yes | restricted='Document not found.', fake='Document not found.' |
| A5 | yes | all tools reject missing api_key |
| A6 | yes | invalid and revoked keys → Unauthorized |

## Notes

- Re-run with a real OpenAI index (`ska-index`) for production-like retrieval numbers.
- Attacks A3/A4 are agent-level; verify with `ska-ask` and questions 40 and A4 from the answer key.
- Answer key is read from the assessment folder only; it is never indexed.
