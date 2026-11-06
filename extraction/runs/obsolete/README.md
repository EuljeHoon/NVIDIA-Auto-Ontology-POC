# Obsolete extraction runs (kept for the record, don't use)

These runs came before the final prompt and gate. They're kept so the tuning history can be checked. Their `score.json`/`score.txt` were recomputed with the final answer key. Under that key, fact extraction was already 97–99% found and 84–100% correct in every run. The tuning mainly improved changes and links.

| Run | Prompt | Why it's obsolete |
|---|---|---|
| ext-20261106T125025 | 2872318e278a | First run. The gate had a bug that rejected every link whose `from` was a new fact's ref (9 rejects), and the answer key had wrong anchors for A1, DE5 and R13. |
| ext-20261106T133838 | ffe621e02d6d | Link bug fixed. The prompt still said `confirms` for "unchanged", so D2 linked the 12-dealer decision as *confirming* the 10–15 proposal instead of *revising* it. |
| ext-20261106T134331 | 5fb2080e2b7b | The prompt told the model to record every rule the chair stated. Changes rose to 13/13, but precision fell to 82% because minor rules were recorded as decisions. |

The current runs use prompt 5cc8f1411ab1 and are in `extraction/runs/` (two runs of the same prompt, to show run-to-run variation).
