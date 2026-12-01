# Proposal: evaluation tasks adapted from OSWorld-W, and the run plan

Status: **proposal for review**. Nothing here is implemented yet.

## 1. What the paper used

- Benchmark: the **OSWorld-W** single-app scenarios, 27 tasks: 9 Word, 11 Excel, 7 PowerPoint. The paper (§5.1) leaves out OSWorld-W's multi-app subset "because it exercises the operating system's controls".
- Protocol: each task is **run 3 times**, averaged, with a cap of 30 steps.
- Settings: interfaces (GUI-only, GUI-only + navigation forest, GUI+DMI) × models (GPT-5 medium, GPT-5 minimal, GPT-5-mini).
- The task definitions come from the `osworld` branch of `nice-mee/WindowsAgentArena` (`src/win-arena-container/client/evaluation_examples_windows/examples/{word,excel,ppt}`). Copies are in `docs/reference/osworld_w/` (gitignored).
- Each task opens a real `.docx` / `.xlsx` / `.pptx` downloaded from Google Drive. Most evaluators compare the saved file with a "gold" file (e.g. `compare_docx_files`, `compare_table`, `compare_line_spacing`).

## 2. How we adapt them

- **Instruction:** kept word for word, with the app name changed where it appears ("in Word" becomes "in Pages").
- **Input document:** the **original OSWorld file**, opened in the iWork app; iWork imports `.docx`, `.xlsx` and `.pptx`. If an import loses what the task depends on, we fall back to a synthetic AppleScript fixture with the same content.
- **Checker:**
  - **Where the AppleScript dictionary exposes the property** (fonts, cell values and formats, frozen headers, background colour of cells, slide size and count, image geometry): read it directly, as our checkers do now.
  - **Where it doesn't** (paragraph alignment, line spacing, subscript, strike-through, hidden rows, slide backgrounds): after the run, the harness exports a copy of the document to `.docx` / `.xlsx` / `.pptx` by AppleScript, and checks it with `python-docx` / `openpyxl` / `python-pptx`. This is how OSWorld's own evaluators work, since they compare Office files. The agent is not involved in the export.
  - **Every checker is verified** to fail on the untouched input and pass on a solved copy, but only after Pages' recent-fonts list can be cleared (see §5).
- **Excluded:** the 4 tasks that need the Save or Export panel. On macOS that panel is a separate system process, which is the paper's own reason for excluding multi-app tasks; our safety blocklist also keeps Export and Save out of the topology.

## 3. The 27 OSWorld-W tasks and our version

Status: **keep** = same task in iWork; **adapt** = iWork has the feature but with different wording or mechanics; **exclude** = not used.

### Word → Pages (8 of 9 kept)

| # | OSWorld-W id | Original instruction (abridged) | Status | iWork notes | Checker |
|---|---|---|---|---|---|
| W1 | 0810415c | Make the line spacing of the first two paragraphs double | keep | Spacing popup in the Format inspector | export `.docx`: paragraphs 1–2 line spacing = 2.0 |
| W2 | 0b17a146 | Change the 2 in "H2O" to a subscript | keep | Format › Font › Baseline › Subscript | export `.docx`: that run has `vertAlign=subscript` |
| W3 | 0e763496 | Change the font to "Times New Roman" throughout the text | keep | Like our Courier New task. **Recent-fonts caveat:** Times New Roman may already be in the recent list | AppleScript: every paragraph's font contains `TimesNewRoman` |
| W4 | 3ef2b351 | Center align the heading (in Word → in Pages) | keep | Alignment buttons in the Format inspector | export `.docx`: first paragraph alignment = CENTER |
| W5 | 4bcb1253 | Export the document to PDF, keep the file name | **exclude** | Export panel (system process) | – |
| W6 | 6f81754e | Remove duplicated train ids from the train log | keep | Long text editing; hard in every setting, as in the paper | text of the body (lines) = OSWorld gold |
| W7 | b21acd93 | Single / double / 1.5 spacing for introduction / body / conclusion | keep | Spacing per paragraph | export `.docx`: line spacing per paragraph |
| W8 | e528b65e | Capitalize the first letter of all words | adapt | Pages' Format › Font › Capitalization › Title Case changes the *display*, not the text; editing the text also works | text matches the gold, **or** the Title Case attribute is set (to decide) |
| W9 | ecc2413d | Throw in a blank page right after this one | keep | Insert › Page Break or Add Page | AppleScript: page count = original + 1 |

### Excel → Numbers (10 of 11 kept)

| # | OSWorld-W id | Original instruction (abridged) | Status | iWork notes | Checker |
|---|---|---|---|---|---|
| E1 | 3aaa4e37 | Export the sheet to CSV with the same name | **exclude** | Export panel | – |
| E2 | 4188d3a4 | Freeze columns A and B to keep the headers visible | adapt | Numbers freezes *header* columns: Table › Header Columns (2) and Freeze Header Columns | AppleScript: header column count = 2 and header columns frozen = true |
| E3 | 51b11269 | Sort the records by amount, ascending | keep | Sort in the Organize sidebar or the column menu | AppleScript: column values match the gold order |
| E4 | 6054afcb | Hide the rows with 'N/A' (no delete, no filter) | keep | Table › Hide Row | export `.xlsx`: those rows are hidden, nothing deleted |
| E5 | 7a4e4bc8 | Reorder the columns to Date, First Name, Last Name, Order ID, Sales | keep | Drag the column handles or cut and paste | AppleScript: header row and values in the new order |
| E6 | 7efeb4b1 | Fill the sequence numbers as "No. #" in the "Seq No." column | keep | Typing, a formula, or autofill | AppleScript: values "No. 1" … |
| E7 | 8b1ce5f2 | Highlight weekend days with a red (#ff0000) cell background | keep | Cell fill colour | AppleScript: background colour of the weekend cells = red; other cells unchanged |
| E8 | a9f325aa | Remove extra whitespace, capitalize each word | keep | Formulas (TRIM / PROPER) or editing | AppleScript: values = gold |
| E9 | abed40dc | Put the unique names in "Unique Names", keeping the order | keep | Typing or formulas | AppleScript: values = gold |
| E10 | eb03d19a | Transpose the table and paste it starting at B8 | adapt | Numbers has Transpose Rows and Columns (in place), but no "paste transposed"; copy the table, then transpose | AppleScript: values from B8 = gold |
| E11 | ecb0df7a | Make each cell in column "Pass/Fail/Held" a drop-down list | keep | Cell format › Pop-Up Menu | AppleScript: format of those cells = pop up menu (options per gold) |

### PowerPoint → Keynote (5 of 7 kept)

| # | OSWorld-W id | Original instruction (abridged) | Status | iWork notes | Checker |
|---|---|---|---|---|---|
| P1 | 3b27600c | Make the background blue on all slides | keep | Format › Background, for each slide or all selected slides | export `.pptx`: every slide's background fill is close to blue (OSWorld's RGB-distance check) |
| P2 | 455d3c66 | Export to PNG as res.png | **exclude** | Export panel | – |
| P3 | 550ce7e7 | Strike through the first and second lines on page 5 | keep | Format › Font › Strikethrough | export `.pptx`: those runs have strike set |
| P4 | 5d901039 | Stretch the Columbus image to fill page 1, keeping proportions, centred | keep | Image size and position in the Arrange inspector | AppleScript: image geometry covers the slide, aspect ratio kept, centred |
| P5 | 9ec204e4 | Duplicate the last two slides | keep | Select both, Edit › Duplicate | AppleScript: slide count + 2; the new slides' content equals the last two |
| P6 | a097acff | Save the slides as pre.pptx in this folder | **exclude** | Save / Export panel | – |
| P7 | ce88f674 | Set the slides upright instead of sideways (portrait) | keep | Document › Slide Size › Custom (portrait) | AppleScript: width < height |

**Total kept: 23** (8 Pages, 10 Numbers, 5 Keynote). They would **replace our current 12 hand-written tasks**, because the OSWorld-W origin makes the comparison with the paper direct. The 12 hand-written tasks could stay as an extra set, if wanted.

## 4. Run plan for about 3 hours of Mac time

**Estimates** use the smoke averages (about 45–60 s and $0.05–0.08 per run, on easy tasks). OSWorld-W tasks are harder (longer documents, more steps, failures running up to 30 calls), so I assume **about 1.5–2 minutes and $0.08–0.12 per Terra run**, and recheck after the pilot.

The sweep runs in **blocks, in order of priority**. If time runs out, the later blocks are dropped cleanly; the runner resumes and skips finished runs.

| Block | What | Runs | Est. time | Running total |
|---|---|---|---|---|
| 0 | Pilot: 6 runs over all 3 apps, Terra and Luna | 6 | ~12 min | 0.2 h |
| 1 | **Terra (medium) S1 + S3**, repeat 1 | 46 | ~1.2–1.5 h | ~1.6 h |
| 2 | **Terra S1 + S3**, repeat 2 | 46 | ~1.2–1.5 h | ~3.0 h |
| 3 | Terra **S2** (forest-as-knowledge ablation), 1 repeat | 23 | ~0.6–0.8 h | ~3.7 h |
| 4 | **Luna** (medium) S1 + S3 on 8 tasks, 1 repeat | 16 | ~0.4 h | ~4.1 h |

- **Within 3 hours:** blocks 0–2 are certain, and block 3 is likely only if runs average about 1.5 minutes or less. Alternatively, swap blocks 2 and 3 to get the full ablation with only 1 repeat of the main comparison.
- **Cost for blocks 0–4:** about **$12–17**, under the $27 runner stop.
- **Tokens:** about 15–20M input (about 60% cached) and about 0.1–0.2M output.
- **Compared with the paper:** 23 tasks and 2 repeats instead of 27 and 3. The paper's "minimal reasoning" row would be `terra_none`, which is optional and not in the plan.

## 5. To decide before building

1. **Adopt the 23 OSWorld-W tasks** in place of our 12? Keep or drop the 12?
2. **Use the original OSWorld input files** (downloaded from their public Google Drive links and opened in iWork), or synthetic AppleScript fixtures?
3. **Export-based checkers:** this re-adds `python-docx`, `openpyxl` and `python-pptx` as dependencies.
4. **W8 (capitalize):** accept Pages' Title Case attribute as a pass, or require the text itself to change, as in the gold?
5. **Recent fonts:** grant **Full Disk Access to VS Code**, so every reset (and checker verification) can clear Pages' recent-fonts list. W3 (Times New Roman) depends on this.
6. **Block order:** 1 → 2 → 3 → 4, or 1 → 3 → 2 → 4?
