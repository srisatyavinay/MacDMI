# Task sets side by side, with feasibility under our code

The current 12 hand-written tasks (`tasks/iwork.yaml`) are shown next to the 23 proposed OSWorld-W adaptations (`docs/TASKS_OSWORLD_W.md`). Each task is rated by whether our agents can complete it **with the code as it is today**.

## How the ratings were made

- **In forest:** whether the controls the task needs are in our crawled topology (`topologies/<app>/16.0/forest.json`). `visit` (S3) and the forest-as-knowledge prompt (S2) depend on this.
- **GUI route:** whether the task can be done with labelled clicks, typing, keys and scrolling on what our observation shows (S1, and S3's fallback). Since the alignment work, rows, cells and scroll bars are labelled.
- **Ratings:**
  - **Easy:** one or two actions on visible controls.
  - **Moderate:** several steps, or a menu path, or text selection.
  - **Hard:** precise text selection, many cells, colour picking, or long editing; likely to hit the 30-call cap.
  - **"S3: GUI only":** `visit` cannot help (the control is missing from the topology or blocklisted), so S3 behaves like S1.
- **Tested** means a real smoke run with Terra. Untested ratings are my estimates.

## Current 12 tasks (hand-written)

| ID | Task | Needed controls in forest | S1 | S2 | S3 | Evidence |
|---|---|---|---|---|---|---|
| pages_bold_title | Make the selected text bold | bold checkbox ✓ | Easy | Easy | Easy | **Tested:** S2 and S3 succeeded in 4 calls |
| pages_font_courier | Change all text to Courier New | Font family › Courier New ✓ (collapsed; reached via `further_query`) | Moderate | Moderate | Easy | **Tested:** all succeeded. S3 went `further_query` → `visit` |
| pages_size_24 | Paragraph 2 to 24 pt, paragraph 1 stays 11 pt | Font size field ✓ | Moderate (select paragraph 2 by dragging or clicking) | Moderate | Easy (`select_paragraphs`, then `visit` with text) | Untested |
| pages_title_style | Title 20 pt, bold, red | Font size ✓, bold ✓, colour swatches ✓ | Moderate | Moderate | Moderate | Untested; colour choice is the risk |
| numbers_bold_cell | Make the selected cell bold | bold ✓ (Text tab) | Easy | Easy | Easy | **Tested:** all succeeded; S3 did one `visit` into a shared subtree |
| numbers_currency | B2:B3 as currency | Data format › Currency ✓ | Moderate | Moderate | Easy | Untested |
| numbers_sort | Sort by Price, high to low | Sort, Sort Now ✓; the column-tab menu's "Sort Descending" is not in the forest (reference tabs are excluded) | Moderate | Moderate | Moderate | Untested |
| numbers_total | Add a Total row with SUM | Add Row Below ✓; typing a formula | Moderate | Moderate | Moderate | Untested |
| keynote_new_slide | Add a slide at the end | New Slide ✓, Add Slide ✓ | Easy | Easy | Easy | Untested |
| keynote_dissolve | Dissolve transition on slide 1 | Animate › Add an Effect › Dissolve ✓ | Moderate | Moderate | Easy | Untested |
| keynote_widescreen | Slide size Wide (16:9) | Document › Wide (16:9) ✓ | Moderate | Moderate | Easy | Untested |
| keynote_title_style | Slide 2 title italic and 60 pt | Font controls ✓; must select slide 2's title box | Moderate | Moderate | Moderate | Untested |

**All 12 are feasible.** They mostly test single features on tiny documents (4 paragraphs, a 3×3 table, 2 slides).

## Proposed 23 tasks (adapted from OSWorld-W)

The input documents are OSWorld's real files. I have **not** opened them in iWork yet, so their size and import quality are unknown.

### Pages (from Word)

| ID | Task | Needed controls in forest | S1 | S2 | S3 | Notes |
|---|---|---|---|---|---|---|
| W1 | First two paragraphs to double line spacing | Spacing › "2.0 - Double" ✓ | Moderate | Moderate | Easy (`select_paragraphs 1–2` + `visit`) | |
| W2 | The "2" in "H2O" as subscript | Format › Font › Baseline › Subscript ✓ | Hard | Hard | Hard | Selecting **one character** needs Find or Shift+arrow keys; DMI has no character-level select |
| W3 | Font to Times New Roman throughout | Font family › Times New Roman ✓ | Moderate | Moderate | Easy | Like Courier New. **The recent-fonts list must be cleared** |
| W4 | Center the heading | centered checkbox ✓ | Easy–Moderate (click into the heading first) | Easy–Moderate | Easy | |
| W6 | Remove duplicated train ids | text editing only | Hard | Hard | Hard | Long text processing; probably fails in every setting, as in the paper |
| W7 | Spacing single / double / 1.5 per section | Spacing options ✓ | Hard (3 selections in a real course outline) | Hard | Moderate (`select_paragraphs` per section) | Depends on the document's structure |
| W8 | Capitalize the first letter of all words | Format › Font › Capitalization › Title Case ✓ | Moderate | Moderate | Easy | **Checker decision needed:** Title Case is a display attribute; the gold changes the text itself |
| W9 | Blank page right after this one | Insert › Page Break ✓, Add Page ✓ | Moderate | Moderate | Easy–Moderate | The cursor must be at the end of the page |

### Numbers (from Excel)

| ID | Task | Needed controls in forest | S1 | S2 | S3 | Notes |
|---|---|---|---|---|---|---|
| E2 | Freeze columns A and B (headers) | Table › Header Columns, Freeze Header Columns ✓ | Moderate | Moderate | Easy | Adapted (Numbers freezes header columns) |
| E3 | Sort by amount, ascending | Sort, Sort Now ✓ | Moderate | Moderate | Moderate | Like numbers_sort |
| E4 | Hide the rows with 'N/A' | **Hide Row is not in the forest** (it lives in the row-tab menu, which our rules exclude) | Moderate | Moderate | **S3: GUI only** | GUI route: each row's tab menu › Hide Row; the row tabs are labelled |
| E5 | Reorder the columns | none (drag or cut/paste) | Hard | Hard | **S3: GUI only**, Hard | Column drags need `drag_on_coordinates` |
| E6 | Fill "No. #" in Seq No. | typing or a formula | Moderate–Hard (one cell per row) | Moderate–Hard | Moderate (`set_texts` per cell) | Depends on the row count |
| E7 | Weekend cells with red (#ff0000) background | Color Fill ✓; the exact hex needs the Colors window | Hard | Hard | Hard | Many cells, plus exact colour entry |
| E8 | Trim whitespace, capitalize each word | formulas or editing | Hard | Hard | Hard | Many cells |
| E9 | Unique names into another column, in order | typing | Moderate–Hard | Moderate–Hard | Moderate | Depends on the list length |
| E10 | Transpose the table and paste at B8 | Transpose Rows and Columns ✓ (in place only) | Hard | Hard | Hard | iWork has no "paste transposed"; needs copy, paste, transpose |
| E11 | Drop-down list in Pass/Fail/Held | Data format › Pop-Up Menu ✓; options must be entered | Moderate | Moderate | Moderate | The gold defines the options |

### Keynote (from PowerPoint)

| ID | Task | Needed controls in forest | S1 | S2 | S3 | Notes |
|---|---|---|---|---|---|---|
| P1 | Blue background on all slides | **Slide background fill not in the forest** (only Reset/Remove Background, moving backgrounds) | Moderate | Moderate | **S3: GUI only** | Select all slides in the navigator, then the background colour |
| P3 | Strike through lines 1–2 on slide 5 | Format › Font › Strikethrough ✓ | Hard (go to slide 5, select 2 lines) | Hard | Moderate (`select_lines` + `visit`) | |
| P4 | Stretch the image to fill the slide, proportional, centred | **Width / Height fields not in the forest** (no image context was crawled) | Hard (compute and type sizes) | Hard | **S3: GUI only**, Hard | Needs an image crawl context to help S3 |
| P5 | Duplicate the last two slides | **Edit › Duplicate is blocklisted** (the rule `Duplicate` was meant for File › Duplicate) | Moderate (select 2 slides, Cmd+D) | Moderate | **S3: GUI only** (`visit` refuses it) | Narrow the rule to File › Duplicate to give S3 the route |
| P7 | Portrait (upright) slides | Document › slide size ✓ (Standard, Wide); "Custom…" not seen in the forest | Moderate | Moderate | Moderate | Custom size: width < height |

## Summary

| | Current 12 | Proposed 23 |
|---|---|---|
| Easy for S3 | 8 | 6 |
| Moderate | 4 | 8 |
| Hard (likely failures in all settings) | 0 | 9 (W2, W6, W7, E5, E7, E8, E10, P3 for S1/S2, P4) |
| S3 falls back to GUI only | 0 | 5 (E4, E5, P1, P4, P5) |
| Tested end to end | 3 | 0 |

- **The current 12** are all feasible, but easy. They show DMI's mechanics, yet likely give near-100% success for every setting, so the comparison rests mostly on steps, time and cost.
- **The proposed 23** are closer to the paper. They include genuinely hard tasks, so success rates will differ between settings, which is what the paper's Table 3 shows; the paper's GUI-only baseline reached 44.4% success. But **5 give S3 no `visit` route today.** That would understate DMI for reasons of topology coverage, not the interface. The paper's crawl included all the controls its tasks needed.

## What would make the 23 fair to DMI (if adopted)

1. **Narrow the Duplicate rule** to File › Duplicate, then re-publish (no re-crawl), so Edit › Duplicate is in the forest (P5).
2. **Add crawl contexts for Keynote:** an image selected (Arrange size fields, for P4) and the slide background (Format › Background, for P1). About 30–60 min of crawling.
3. **Numbers row operations** (E4 Hide Row): keep one row tab, not all of them, or add a "row selected" context so Table › Hide Row is crawled.
4. **Open the OSWorld input files in iWork** to check import quality and document size before final ratings.
5. **Clear the recent-fonts list** (Full Disk Access) for W3.
