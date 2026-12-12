# Citation Audit Report: `paper/report/macdmi.tex` + `refs.bib`

Date: 2026-12-12. Mode: ARS `academic-paper` citation-check (report only; the draft was not edited).
Style: ICML 2026 author-year (natbib, `icml2026.bst`). This is not one of the styles the ARS checklist was written for (APA 7), so formatting findings are suggestions to check against the ICML template, not automatic corrections.

## How each entry was verified

Every one of the 20 bibliography entries was checked against a primary record, not from memory:

- **DOIs (9 entries):** resolved through the Crossref API; title, authors, venue, year and pages compared field by field.
- **arXiv IDs (7 entries) and the arXiv versions of 5 DOI entries:** checked through the arXiv API (title, full author list, comments/venue notes).
- **Venues not in Crossref:** NeurIPS 2025 poster page (macOSWorld), ACM DL (AppAgent CHI '25), official NeurIPS 2020 BibTeX (RAG), arXiv comments (MacArena at AIWILD @ ICML 2026; GUIrilla at DATA-FM @ ICLR 2026).
- **Web sources (3 entries):** the URL fetched (HTTP 200) and its content checked (MCP spec version, the GitHub repo's README tool list, the Apple page).
- **Claims about sources:** each sentence that attributes something to a source was compared with that source: the DMI paper's own text (`docs/Windows_DMI.pdf`, §5.3–5.6), the arXiv abstracts and full text (HTML) of the macOS benchmarks and GUIrilla, the mcp-server-macos-use README, and macOSWorld's released task files (GitHub `showlab/macosworld`).

## Summary

| Metric | Count |
|---|---|
| `\cite` commands in text | 30 (35 key uses) |
| Reference list entries | 20 |
| Entries that exist (real, verified) | **20 / 20** |
| Orphan in-text citations / orphan references | 0 / 0 (all 20 keys cited; build log has no undefined citations) |
| Errors in reference metadata | 1 (AppAgent author list) |
| Errors in how a source is described in the text | 2 (DMI "24 of 45"; MacAgentBench "screenshot-driven") |
| Incomplete metadata (pages missing, venue outdated) | 4 |
| Self-citation ratio | 0% |
| Sources from the last 5 years (2021+) | 16 / 20 (80%); older ones are foundational (GUI ripping 2003, BM25 2009, RRF 2009, RAG 2020) |

No citation is fabricated. Every DOI resolves to the paper the entry names, and every arXiv ID points to the stated title and authors.

## Errors

| # | Location | Error | Evidence | Suggested fix |
|---|---|---|---|---|
| 1 | Introduction, ¶1: "in one analysis, about half of a GUI agent's failures (24 of 45) came from this navigation rather than from understanding the task \cite{wang2026dmi}" | Misstates the source. In DMI §5.6 / Fig. 6, 24/45 is the GUI-only baseline's **mechanism-level** failures as a whole. Navigation errors are only part of that: "control localization and navigation errors (14/45)" plus "composite-interaction errors (7/45)", among others. | `docs/Windows_DMI.pdf` §5.6 and Fig. 6(b): Policy-level 46.7% (21/45), Mechanism-level 53.3% (24/45) | "...about half of a GUI agent's failures (24 of 45) were mechanism errors, such as locating and navigating to controls or carrying out multi-step interactions, rather than misunderstandings of the task \cite{wang2026dmi}." |
| 2 | Introduction, ¶3: "macOS benchmarks evaluate screenshot-driven agents \cite{yang2025macosworld, muryn2026macarena, fu2026macagentbench}" | Accurate for macOSWorld (screenshot-only observation). MacArena gives a screenshot and optionally the accessibility tree. MacAgentBench explicitly goes beyond the "screenshot–GUI-action loop": it evaluates hybrid frameworks and agent harnesses with shell, AppleScript and skill libraries, and about 60% of its tasks involve both GUI and CLI. | MacAgentBench arXiv 2606.22557 abstract and §1; MacArena 2606.06560 §3.1 | "macOS benchmarks evaluate agents that act through screenshots, clicks and keystrokes (and, in MacAgentBench, also shell commands and AppleScript) \cite{...}". The point that none offers a declarative interface still stands. |
| 3 | `refs.bib`, `zhang2023appagent` | Author list omits **Yanda Li** (4th of 9 authors). The paper was also published at **CHI 2025**, so the archival version should be cited rather than the arXiv preprint. | arXiv 2312.13771v3 author list; ACM DL 10.1145/3706598.3713600 (CHI '25, Article 70) | See corrected entry below. |

Corrected entry for #3:

```bibtex
@inproceedings{zhang2023appagent,
  author    = {Zhang, Chi and Yang, Zhao and Liu, Jiaxuan and Li, Yanda and Han, Yucheng and Chen, Xin and Huang, Zebiao and Fu, Bin and Yu, Gang},
  title     = {{AppAgent}: Multimodal Agents as Smartphone Users},
  booktitle = {Proceedings of the 2025 CHI Conference on Human Factors in Computing Systems (CHI '25)},
  publisher = {ACM},
  year      = {2025},
  doi       = {10.1145/3706598.3713600}
}
```

(If the key is renamed to `zhang2025appagent`, update the one `\cite` in Related Work. The rendered year changes from 2023 to 2025.)

## Items flagged for review (incomplete or conflicting metadata)

| # | Entry | Issue | Suggested action |
|---|---|---|---|
| 1 | `wang2026dmi` | Pages missing. Crossref: pp. 296–310. | Add `pages = {296--310}`. |
| 2 | `xie2024osworld` | Pages missing. Crossref: pp. 52040–52094. | Add `pages = {52040--52094}`. |
| 3 | `memon2003ripping` | Pages missing. Crossref: pp. 260–269. | Add `pages = {260--269}`. |
| 4 | `robertson2009bm25` | The entry gives vol. 3, no. 4, pp. 333–389, the original Now Publishers issue citation. The DOI now redirects to Emerald, whose page and the Crossref record give vol. 4, issue 1–2, pp. 1–174. Title, authors, year and DOI agree. | Keep as is (it matches the original issue and how the work is usually cited). The DOI resolves either way. |
| 5 | Related Work, "Most of their iWork tasks, however, ask for a single change" (macOSWorld, MacArena, MacAgentBench) | Checked for macOSWorld: its 19 single-app iWork tasks (`tasks/productivity`) are one change, or two edits in one place (zoom to 300%, 4:3 slide, name a table, save a file, change two template fields). **Not** checked task by task for MacArena (49 new macOS tasks plus ports) or MacAgentBench (676 tasks). | Either check those two task sets, or narrow the sentence to "macOSWorld's iWork tasks mostly ask for a single change". |

## Verified entries (no problem found)

| Key | Verified against | Claims in the text that cite it |
|---|---|---|
| `wang2026dmi` | Crossref DOI 10.1145/3767295.3803576 (EuroSys '26, ACM); paper PDF | 27 OSWorld-W Office tasks; SR 44.4%→74.1%; steps −43.5% (8.16→4.61): all match §5.3/Table 3. "Release has no crawler..." matches the GitHub release. |
| `zhang2025ufo2` | arXiv 2504.14603 (first six authors in order; "others" for the remaining 15) | HostAgent/AppAgent, UFO2 as baseline: correct. |
| `yang2024sweagent` | Crossref 10.52202/079017-1601, NeurIPS 37, pp. 50528–50652 | Interface design changes performance: correct. |
| `xie2024osworld` | Crossref 10.52202/079017-1650, NeurIPS 37; arXiv 2404.07972 | Correct. |
| `yang2025macosworld` | arXiv 2506.04135; NeurIPS 2025 poster 117427 | Deterministic, script-based checks: correct (each task has evaluation scripts). |
| `muryn2026macarena` | arXiv 2606.06560; accepted to AIWILD @ ICML 2026 | Execution-based evaluation scripts: correct. |
| `fu2026macagentbench` | arXiv 2606.22557 (all 13 authors match) | Deterministic rule-based evaluation: correct (but see Error 2). |
| `garkot2025guirilla` | arXiv 2510.16051; DATA-FM @ ICLR 2026 | Crawls macOS via accessibility; training data (GUIrilla-See) and task sets (GUIrilla-Task, 27,171 tasks): correct. |
| `wen2024autodroid` | Crossref 10.1145/3636534.3649379, MobiCom '24, pp. 543–557 | UI transition graphs guiding an LLM: correct. |
| `lu2025axis` | Crossref 10.18653/v1/2025.acl-long.381, ACL 2025, pp. 7711–7743 | API-first over UI actions; creates APIs through exploration: correct. |
| `patil2024gorilla` | Crossref 10.52202/079017-4020, NeurIPS 37, pp. 126544–126565 | API retrieval for tool calling: correct. |
| `cormack2009rrf` | Crossref 10.1145/1571941.1572114, SIGIR '09, pp. 758–759 | Correct. |
| `memon2003ripping` | Crossref 10.1109/WCRE.2003.1287256 | Reverse-engineers GUIs into a GUI forest for testing: correct. |
| `yang2023som` | arXiv 2310.11441 | See note below. |
| `lewis2020rag` | Official NeurIPS 2020 BibTeX: vol. 33, pp. 9459–9474, all 12 authors | Correct. |
| `mcp2026spec` | modelcontextprotocol.io/specification redirects to `/2026-07-28`, the current version | Correct. |
| `macosuse` | github.com/mediar-ai/mcp-server-macos-use (exists; created 2025-04) | The README's tools are open app, click at (x, y), type, press key, refresh traversal, so "only imperative clicks, typing and key presses" is correct. |
| `apple2026ax` | developer.apple.com/.../axuielement_h (HTTP 200) | Correct. |

## Notes (optional wording; not errors)

- `yang2023som`, Related Work: "Set-of-Mark prompting introduced labelled screenshots for grounding". SoM overlays marks on segmented regions of any image, not only screenshots. "introduced marking image regions with labels for visual grounding" is more exact.
- `zhang2025ufo2`, Related Work: "combines accessibility-based control detection with multi-action turns". UFO2's detection is hybrid (UIA plus vision parsing), and its multi-action mode is "speculative multi-action planning". Adding "and vision" would be more complete.
