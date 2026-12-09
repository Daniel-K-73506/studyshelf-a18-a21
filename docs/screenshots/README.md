# StudyShelf application screenshots

These PNG files were captured from the running local StudyShelf UI at `127.0.0.1:8000`; they are not mockups.

| File | What it shows | Notes |
|---|---|---|
| `01-homepage.png` | Catalogue and search controls | Page was scrolled; heading top is clipped. |
| `02-keyword-search.png` | Keyword results for “combine tables for business data” | Five matches; UI showed 6.7 ms client time. |
| `03-semantic-search.png` | Semantic results for the same query | Five matches; UI showed 14.6 ms client time. |
| `04-generated-quiz-review.png` | Generated editable quiz | Distractor wording repeats; quality defect shown for review. |
| `05-invalid-json-error.png` | Generation failure state | Invalid JSON rejected and explicitly not saved. |

The UI client timers are individual screen timings. The controlled repeated benchmark results are in `../../evaluation/results.json` and `results.csv`; do not treat these screenshot timers as the benchmark medians.
