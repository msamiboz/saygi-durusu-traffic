# Shortening plan (2026-12-22)

Current paper: 27 pages; prose ≈ 7,900 words in the body (Intro 870, Literature 1,180, Data 720,
Method 1,470, Results 1,510, Robustness 1,020 + new pandemic/spatial ≈ 400, Discussion 620,
Conclusion 165), abstract ≈ 270, 76 references, 8 tables, 9 figures.

## Targets

| Journal | Rule (journal page) | Target for us |
|---|---|---|
| Letters in Spatial and Resource Sciences | "under 10 printed pages"; abstract 150–250 words; 4–6 keywords | ≈ 4,000 words of text, 3 tables + 3 figures, ≈ 35 references, Online Resource for the rest |
| Economics Bulletin (fallback 2) | 7 printed pages, excluding references, appendices, tables and figures (referee guidelines; check the current author page) | ≈ 3,200 words of text; tables and figures do not count |
| Applied Economics Letters (fallback 1) | ≤ 2,000 words including references and captions; abstract 200 words; 3–6 keywords | ≈ 1,500 words of text + ≈ 15 references, 1 table + 1 figure |

Write the LSRS version first. The EB version is a further cut of it, and AEL a further cut of EB.
Everything removed goes to an Online Appendix, which stays in the repo and on SSRN, so no result is lost.

## LSRS version (≈ 4,000 words), section by section

1. **Abstract** (270 → 200 words). Lead with the spatial question: where in the network a nationwide
   one-minute stop shows up, and how the effect varies across speed classes and neighbourhoods.
2. **Introduction** (870 → 600). Keep the event, the data, the design in two sentences, and the three
   findings (50–70 km/h effect, its political gradient on slow streets, no extra spatial clustering).
   Move the contribution list into one paragraph.
3. **Literature** (1,180 → 450). Merge the four subsections into one section of three paragraphs:
   collective acts in passive data; one-day events and control days; probe data. Drop most of the
   commemoration history (keep 2–3 sentences on 09:05).
4. **Data** (720 → 450). Keep the cell panel, the speed floor in one sentence, and the pool. Move the
   speed-floor figure and the sample table to the Online Appendix.
5. **Method** (1,470 → 800). Keep the contrast, M and T, minutes, and the randomization test. Cut the
   long justification paragraph (the citations to the randomization literature) to about 4 sentences.
   Put the interval inversion, Romano–Wolf and Γ-sensitivity details in the appendix.
6. **Results** (1,510 → 1,000).
   - Keep: Table main (by speed class), the placebo-dates figure, and the regression with precision weights
     (one paragraph).
   - Keep and **move forward** as the spatial core: political gradient by neighbourhood (Table politics),
     Moran's I, and the LISA map.
   - To the appendix: the min/max/vehicles table, the speed profile, the hour curvature, "which hour moves",
     the 2026 city index.
7. **Robustness** (1,420 → 450). One compact table (pool, trend, reference hours, cells, years,
   pandemic) plus one paragraph on the reference-hour fragility. Everything else goes to the appendix.
8. **Discussion and conclusion** (785 → 350). Merge them.
9. **References** (76 → ≈ 35). Keep the ones cited in the kept text; the rest stay in the appendix
   bibliography.

Exhibits in the main text: Table 1 main estimates; Table 2 regression + political slopes;
Table 3 robustness; Figure 1 placebo dates; Figure 2 LISA map; Figure 3 political gradient
(or the district scatter).

## EB version (≈ 3,200 words)
Start from LSRS. Cut the literature section to one paragraph within the introduction. Cut spatial
dependence to the Moran's I sentence, with no map. Keep the politics result as one paragraph.
EB does not count tables and figures, so keep the three tables.

## AEL version (≈ 1,500 words + ≈ 15 references)
One question, one design, one table, one figure:
- Intro (300), data and design (450), results (500: main estimate by class + regression + one sentence
  each on politics and pandemic robustness), conclusion (150).
- Table: main estimates by speed class, with the regression column. Figure: placebo dates.
- Everything else: "Online Appendix (SSRN)".

## Spatial framing for LSRS (things to make visible)
- The unit is a geohash-6 cell (about 1.2 × 0.6 km), and the outcome is a road-network speed.
- Spatial heterogeneity by speed class (which roads) and by neighbourhood vote share (which places).
- Spatial dependence: Moran's I is positive on 100% of placebo dates (mean 0.16), which is why
  inference is done at the date level. The event is not more clustered than other dates (p = 0.16),
  so the slowdown is diffuse.
- LISA map as description only.

## Open items
- Moran (1950) and Anselin (1995, LISA) are the standard citations for Moran's I and LISA. Their PDFs
  are not on disk, so they are not cited yet. Add the PDFs to `literature/pdfs/` to cite them.
- Economics Bulletin's 7-page rule comes from its referee guidelines (accessecon.com was down on
  2026-12-22); confirm it on the author page before formatting.

## LSRS submission requirements (guidelines section "Important Information on Manuscript Preparation", read 2026-12-22)
- **Double-anonymous review.** Remove the author name, affiliation and anything identifying from the
  manuscript, figures and supplements. That includes the "Data and code" section's GitHub link
  (github.com/msamiboz/...), any SSRN link, and author lines in figure metadata (pdfinfo).
  Name, affiliation, ORCID, acknowledgements, funding and disclosures go on a **separate title page**,
  and some of them only in the submission system's fields.
  Replace the repo link with "code and derived data are available from the authors / in an anonymized repository"
  (e.g. anonymous.4open.science mirror) for review.
- **LLM use must be documented in the Methods section** (pure copy editing is exempt). This paper's code and
  drafting used an AI assistant, so a short statement is required.
- Abstract 150–250 words; 4–6 keywords; JEL codes; "Statements and Declarations" heading with
  Competing Interests; data availability statement.
- LaTeX with the Springer Nature template (sn-jnl), source + compiled PDF; at most three heading levels.
- Under 10 printed pages, longer only with an Editor-in-Chief's approval.
- Note: the SSRN preprint and public repo with your name do not break the rules (preprints are allowed),
  but a reviewer can find them by searching; just keep them out of the manuscript itself.

## Springer Nature LaTeX template (set up 2026-12-22)
- Template: Springer Nature LaTeX author support page, December 2024 package (v3.1). `sn-jnl.cls` and
  `sn-basic.bst` (author–year) are in `tools/sn-template/`.
- `python tools/sn_flatten.py <source.tex> paper/lsrs` builds the submission as the template asks:
  one `manuscript.tex` with no `\input` (number macros and tables inlined), diacritics as TeX codes
  (text and .bib), figures copied flat, and anonymized (no author, no repository link, empty PDF author).
  It adds "Statements and Declarations" and writes `title_page.tex` (fill in email, affiliation, ORCID,
  AI-use statement).
- The full current paper is **29 pages** in this layout, so the LSRS version must come down to about a
  third of it. That matches the 4,000-word target above.
- The upload must be a .zip that compiles with pdflatex.
- Extra LaTeX packages for BasicTeX were installed in the user tree from the TL2025 archive: sttools,
  ncctools, appendix, algorithmicx, algorithms, multirow, mathrsfs, rsfs, dblfloatfix.
