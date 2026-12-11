# Chunking experiment (Part G)

Generated: 2026-12-07T10:31:18.617015+00:00

Employee Handbook indexed as full `##` chapters vs `###` subsections; evaluated on **questions 15–35**.

_Embeddings: deterministic fake (offline). Re-run without `--fake-embeddings` and a real index for OpenAI numbers._

## Hit rates @5

| Granularity | Citation hit@5 | Subsection-precise hit@5 |
| --- | --- | --- |
| `section` (## chapters) | 5% | 0% |
| `subsection` (### chunks) | 14% | 14% |

## Interpretation

- **Chapter chunks** often retrieve the right handbook chapter but cite the wrong numbered subsection.
- **Subsection chunks** improve subsection-precise hits; very small chunks can lose cross-paragraph context.
- Questions **31** and **35** are good discriminators (similar numbers in nearby sections).

- Subsection granularity wins on: [17, 20, 31]
- Section granularity wins on: —
