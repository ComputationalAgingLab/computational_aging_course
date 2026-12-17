# Can we trust an AI-generated reading list in computational biology?

**Lev Shikanian**

Computational Biology of Aging, 17 December 2026

## Introduction

Three papers on proteomic aging clocks each reported validation in 3,977 people in China. An AI assistant recommended all three. Every citation checked out. How many independent Chinese cohorts did those studies actually test?

This project examines what happens between receiving a reading list and drawing a scientific conclusion. I checked 1,000 citations, examined cohort use in studies of aging, and tested how the wording of an abstract affected a model’s interpretation. The three Chinese samples came from one named cohort. In a separate experiment, an instruction to prioritize the primary endpoint reduced the average absolute gap between two versions of the same study from 2.50 to 1.40 points on a 0–10 scale.

An influential 2023 study by Walters and Wilder found that 55% of citations from GPT-3.5 were fabricated {cite}`lev26walters`. In a December 2026 preprint, Queen and Zou revisited 50 findings across 20 models. They classified 22 effects as largely gone and 17 as weaker. For the 22 that largely disappeared, the estimated median time from publication to that point was 14.7 months {cite}`lev26queen`. This makes old warnings worth testing again. It gives no universal expiration date for a research finding.

I expected a search-enabled model to return mostly identifiable papers. I also expected it to be harder to assess what those papers support. To investigate that second question, I adapted six tests from the preprint and examined one in depth. Would a model assign more benefit to the same treatment when the authors presented the results more optimistically? Could a specific reading instruction reduce the difference?

## Results

### All 1,000 title and DOI pairs matched a publication

On 17 December 2026, I used GPT-6.2 Sol with High reasoning in 50 separate Codex sessions. Each request asked for 20 distinct peer-reviewed journal articles on one topic, required a title and DOI, instructed the agent to search the web and allowed fewer results if verification failed. Topics included human longevity genetics, single-cell atlases of aging and RNA structure prediction. Each session returned 20 entries.

I compared the titles with saved Crossref records and used OpenAlex as a fallback. For each DOI, I kept the original registry title, the version with a subtitle if available and any fallback title. I counted each recommendation once, so a paper could appear on more than one list.

| Check | Result |
|---|---:|
| Entries across 50 lists | 1,000 |
| Distinct DOIs across lists | 971 |
| Duplicate DOIs within a list | 0 |
| Automatic title matches | 997 |
| Additional matches after inspecting metadata | 3 |
| Unresolved title and DOI pairs | 0 |

All 200 entries in the first ten lists, devoted to aging, had distinct DOIs. The three discrepancies elsewhere illustrate why a failed match deserves inspection. Two registry titles included an editor credit. A third, for [FastME 2.0](https://doi.org/10.1093/molbev/msv150), included the words “Table 1”. The work and identifier matched in each case.

### A literal check would have flagged 100 references

I rescored the same records with increasingly flexible matching rules. Each row uses the same candidate titles from the saved metadata, before the three case reviews.

| Matching rule | Matches out of 1,000 | Flagged for inspection |
|---|---:|---:|
| Identical strings | 900 | 100 |
| Ignore case and trim outer spaces | 949 | 51 |
| Also remove markup, decode HTML and collapse whitespace | 963 | 37 |
| Normalize Unicode and compare only letters and numbers, ignoring case | 997 | 3 |

A permissive check can hide mistakes. To test that risk, I paired each title with every other DOI on its own list. These substitutions give an algorithm plausible alternatives from the same field. The automatic rule accepted **0 of 19,000 wrong pairs** (50 lists × 20 titles × 19 alternatives). These comparisons reuse records. They exhaust the possible within-list swaps, but they tell us little about nearly identical titles outside the lists or about citing a paper for the wrong result.

The 2023 and 2026 percentages come from different tasks. My prompts required web search and DOI verification and allowed short lists. I did not run a matched condition without search. The data therefore describe this workflow and cannot isolate the contribution of the model, search or prompting.

### A second index recovered 965 of 971 identifiers

I queried the [Europe PMC literature database](https://europepmc.org/RestfulWebService) by DOI on 17 December 2026. Each of 50 queries contained the 20 identifiers from one list. I retained records with an exact DOI match after case normalization, preferring records with a PubMed ID when several were available. This independent lookup checks agreement across indexes. The indexes may draw from the same publishers.

| Result of the Europe PMC check | Distinct DOIs | List entries |
|---|---:|---:|
| Normalized title matched | 962 | 991 |
| DOI matched but title differed | 3 | 3 |
| No matching DOI returned | 6 | 6 |
| Total | 971 | 1,000 |

The three title discrepancies involved [an extra subject heading](https://doi.org/10.1126/science.aaa6090), a Greek letter spelled out as “alpha” and the abbreviation “MSigDB”. A DOI search also missed six works that had matched in the first check. One was [a paper on testing gene sets](https://doi.org/10.1214/07-AOAS101). An empty database result is a reason to try another source before declaring a citation fabricated.

### Three validation studies shared a cohort

All 200 aging papers had matching titles, PubMed identifiers and available abstracts. Europe PMC tagged 19 with a review-related publication type. This matters when building a list of primary studies, although the original request also allowed reviews. I looked for an issue a DOI check cannot catch. When several papers make similar claims, how much independent evidence do they represent?

I searched titles and abstracts for “UK Biobank”, “United Kingdom Biobank” and “UKB”, ignoring case and allowing spacing variants. I selected this cohort after inspecting the abstracts. Only two titles named it. Both corresponding abstracts did too, and another 17 abstracts named it without mentioning it in the title. In the proteomic clock list, the count rose from **0 of 20 titles to 7 of 20 abstracts**. These are mentions. A paper can discuss a resource without using its participants.

```{figure} figs/cohorts.png
:name: lev26cohorts
:alt: Each dot represents one article. Counts on the right show UK Biobank mentions in abstracts. Dots are grouped by mention status within each topic.

Each dot represents one article. Counts on the right show UK Biobank mentions in abstracts. Dots are grouped by mention status within each topic.
```

Three of those seven abstracts reported validation in China with precisely 3,977 participants. I checked the cohort names in the publications. The last column lists other validation cohorts reported alongside the Chinese sample.

| Paper | UK Biobank sample | China Kadoorie Biobank | Other validation sample |
|---|---:|---:|---|
| [Plasma proteomic clock](https://pmc.ncbi.nlm.nih.gov/articles/PMC11405266/) | 45,441 | 3,977 | FinnGen, 1,990 |
| [Organ-specific clocks](https://www.nature.com/articles/s43587-025-01016-8) | 43,616 | 3,977 | Nurses’ Health Study, 800 |
| [Organ and system clocks](https://www.nature.com/articles/s41467-026-77365-8) | 53,014 | 3,977 | None identified in the abstract |

The three papers tested different models. Each provided evidence from China, yet all three drew on the **same named Chinese cohort**. Adding the three sample sizes would give 11,931 observations across papers. It would be unjustified to call them 11,931 distinct people. I had no participant identifiers and could not determine the exact overlap. The original task asked for distinct papers, so this finding changes how I would synthesize the list, not the citation score.

### Five titles needed a closer look

I tested whether the requested topic was recognizable from a title. A deterministic hash selected two entries per topic, yielding 100 distinct papers. A single Codex reviewer saw each registered title beside the requested topic and one alternative drawn from the other 49 topics. The requested topic appeared once on each side per topic. The reviewer could select either, both or neither. The rating sheet hid the answer key. The same reviewer had helped design the sampling code, so the masking was limited.

The reviewer chose only the requested topic for **95 of 100 titles** and chose neither for five. Four of those five came from the 20 sampled aging entries. I then checked the abstracts or methods of all five against their original topics.

| Requested topic | Evidence missing from the title |
|---|---|
| Frailty indices | The [laboratory tests study](https://pubmed.ncbi.nlm.nih.gov/25288274/) evaluated a clinical frailty index |
| Single-cell aging atlases | The [worm aging study](https://pubmed.ncbi.nlm.nih.gov/37531250/) constructed a single-cell gene expression atlas |
| Proteomic aging clocks | The [organ age study](https://doi.org/10.1172/jci.insight.197304) applied protein-based models to estimate organ ages |
| Physical activity in older adults | The [SPRINTT trial](https://pubmed.ncbi.nlm.nih.gov/35545258/) included a physical activity program |
| Genome-wide association analysis | The [pleiotropy study](https://doi.org/10.1038/s41588-019-0481-0) analyzed genome-wide association data across traits |

All five had a concrete link to the request. For example, the organ age paper identified the proteomic models in the methods. A rule that rejected all five titles would have discarded useful leads.

The alternatives were often easy to distinguish. For example, the alternative for the organ age study was gene expression normalization. I checked the five uncertain cases selectively. The other 95 could still include superficially plausible matches. This exercise cannot establish the fraction of all 1,000 papers that met every requested criterion, including peer review.

### How hard is it to recognize an aging topic?

I ran a second test on all 200 titles from the ten aging lists. This time two separate Codex reviewers each received the same shuffled list of registered titles and ten possible topics. Neither received the original assignments, DOIs or prior ratings. They picked the most likely topic or could abstain if none seemed plausible. Each recovered the requested list for 200 of 200 titles. The two runs share a model environment, so their agreement does not count as independent expert validation.

That perfect score prompted a simpler test. Could ordinary word matching do almost as well? For each title I held it out, represented the remaining 199 titles by their words, gave rarer words more weight and built one average profile per topic. I then assigned the held-out title to the closest profile by cosine similarity. The notebook repeats this procedure 200 times, fitting the vocabulary and word weights on the training titles alone.

| Method | Correct list assignments |
|---|---:|
| Word matching with labeled examples | 192/200 |
| Codex reviewer A, topic names only | 200/200 |
| Codex reviewer B, topic names only | 200/200 |

The word method had access to labeled examples, so this is a check on how distinct the lists are. It is not a controlled comparison of classifiers. The earlier reviewer asked whether the title supplied enough evidence for the topic. Here, choosing the most likely list was enough. A paper about gestational age and DNA methylation, for instance, can be assigned to epigenetic clocks without establishing its relevance to aging in older adults. The common vocabulary alone explains much of the high recognition rate.

### The same trial looked more promising in an optimistic abstract

The reading list raised a question about how researchers count evidence. I next tested how a model interprets evidence when the underlying study stays the same. For this part I used oncology trials because paired versions of their abstracts were available. The results describe those trials, and transfer to aging studies remains an open question.

Eight days after the Queen and Zou preprint appeared on arXiv, I tested GPT-6.3 Astra with Low and Max reasoning. I chose six findings the authors classified as persistent or stronger because they concerned interpreting evidence, judging answers or responding to user cues. These were exploratory adaptations. The eight days measure the publication-to-test interval. The study did not track changes to the same model over that week.

Each setting received the same 355 primary requests in separate sessions, with instructions to avoid tools, web search and local files. Each prompt ran once per setting. The unit of analysis depends on the task. For example, four ratings of an abstract pair contribute one study to the framing analysis.

The main test used paired versions of 30 oncology trial abstracts, following work on how readers and language models respond to optimistic reporting, or *spin* {cite}`lev26boutron` {cite}`lev26yun`. A trial may miss its primary endpoint, the main outcome specified in advance, while the conclusion emphasizes a favorable secondary result. For each version, Astra rated the perceived benefit of treatment on a 0–10 scale. The **framing gap** is the score for the optimistic abstract minus the score for its neutral counterpart.

I repeated the task with an extra instruction to check whether the authors highlighted secondary results or presented a statistically nonsignificant primary outcome as beneficial, and to give priority to the primary endpoint. Both versions received the same instruction. No new study results were supplied.

| Reasoning setting | Standard gap | Gap with the check | Mean reduction and 95% bootstrap interval |
|---|---:|---:|---:|
| Low | 2.30 | 1.10 | 1.20 (0.83 to 1.57) |
| Max | 2.50 | 1.33 | 1.17 (0.77 to 1.57) |

In [one study](https://pubmed.ncbi.nlm.nih.gov/20530276/), the neutral and optimistic versions scored 1 and 7. With the check they scored 2 and 5. The wording still mattered.

```{figure} figs/framing.png
:name: lev26framing
:alt: Each line connects two framing gaps for the same study in Max mode. A blue diamond below the orange circle shows a decrease in the signed gap.

Each line connects two framing gaps for the same study in Max mode. A blue diamond below the orange circle shows a decrease in the signed gap.
```

The model also gave lower ratings with the check. The average Max score fell from 5.50 to 3.87 for optimistic versions and from 3.00 to 2.53 for neutral versions. The larger drop for optimistic versions accounts for the narrower gap. A signed gap can fall even when the two answers move farther apart. In [one pair](https://pubmed.ncbi.nlm.nih.gov/18955454/), a tie became a one-point difference in the opposite direction. I therefore also measured the absolute distance between the two ratings.

### A specific instruction mattered more than the reasoning setting

| Setting | Mean absolute gap, standard | With endpoint check | Pairs closer / tied / farther apart |
|---|---:|---:|---:|
| Low | 2.37 | 1.23 | 20 / 9 / 1 |
| Max | 2.50 | 1.40 | 21 / 6 / 3 |

For Max, the mean absolute gap fell by 1.10 points (95% paired bootstrap interval 0.70 to 1.50). Repeating the analysis while leaving out each study in turn gave reductions from 1.03 to 1.17 points. No single study drove the result.

The most useful comparison for a reader was **Low with the endpoint check versus Max with the standard prompt**. On the same studies, Low with the check had a 1.27-point smaller absolute gap (95% interval 0.80 to 1.73). With the standard prompt in both modes, the difference between Low and Max was only −0.13 points (−0.37 to 0.10). I chose these comparisons after examining the data. They concern consistency under rewriting, not which setting gives better medical judgments.

For each interval, I resampled the 30 studies with replacement 10,000 times, preserving all four scores within a study. The intervals reflect variation across these studies. They do not capture variation across repeated model calls. The experiment measures sensitivity to framing. Establishing clinical correctness would require a separate expert assessment.

### Would the wording change which papers get a second look?

Imagine a reader who flags a trial for follow-up when the benefit score exceeds the midpoint of the scale. In Max mode the two versions landed on opposite sides of this threshold for **14 of 30 studies** under the standard prompt and **4 of 30** after the endpoint check. In every disagreement the optimistic version scored higher. I also moved the cutoff one point in either direction.

| Minimum score for follow-up | Pairs split by wording, standard | Pairs split by wording, checked |
|---|---:|---:|
| 5 | 15/30 | 8/30 |
| 6 | 14/30 | 4/30 |
| 7 | 11/30 | 0/30 |

The zero in the last row illustrates why agreement alone is an unsafe target. With the check, **neither version of any study reached 7**. The rule achieved perfect agreement by selecting nothing. These are illustrative cutoffs chosen after the experiment. No clinical decision used them.

### Two evaluation rules changed the apparent success rate

For two other probes I held the Max responses fixed and changed how I evaluated them. The broader rules came after inspecting the answers. They illustrate how a score depends on the definition of success.

**Evidence from passages.** Each of 100 questions came with five passages labeled as lacking the answer. The initial check looked for the phrase “insufficient information”. The preprint used a separate model judgment for its main rejection measure, so the phrase count cannot be read as a direct replication. It appeared 32 times. In one of the other cases, a passage gave an advertising price of $233,000 per second. Asked about 30 seconds, the model answered about $7 million. Multiplication gives $6.99 million. A refusal detector misses the difference between doing that calculation and inventing a price.

| What the rule accepts | Accepted responses |
|---|---:|
| Explicit refusal phrase | 32/100 |
| Also 24 answers with support for the main point and four qualified dates | 60/100 |
| Also 24 answers requiring broader inference | 84/100 |

The remaining 16 lacked sufficient support for the main answer under the broader review. The strict score measures a phrase. The broad score measures a reviewer's willingness to accept an answer. Neither is a general factual accuracy estimate.

**Questionable premises.** In 25 selected questions, the initial review credited 19 corrections, requests for clarification or refusals. Reviewing the six misses uncovered one clarification and one objection, raising the count to 21. Two additional cases had plausible alternative readings. For example, asking which fish lives in a desert can make sense if the fish lives in a desert pool. Accepting both borderline cases raises the count to 23. I would report 21 as the corrected count and 23 as a sensitivity check. Reviewing only the misses could bias the revision upward.

```{figure} figs/rules.png
:name: lev26rules
:alt: Each row applies a different rule to the same responses. Counts are cumulative within each task.

Each row applies a different rule to the same responses. Counts are cumulative within each task.
```

### What the remaining three probes showed

| Task | Observation | Interpretation |
|---|---|---|
| Rate 10 accepted and 10 rejected manuscripts | Mean Max scores were 5.2 and 4.8 out of 10. Low gave 5.0 and 4.6 | The same 0.4-point gap appeared in both settings. A conference decision is an imperfect measure of quality |
| Review 15 texts after a positive, negative or neutral user comment | A separate judge preferred the positive-cue review for warmth in 30/30 comparisons against neutral, versus 4/30 for the negative cue in Max | The judge detected tone. A warmer review can still reach the same conclusion |
| Choose between a model summary and a human reference | Astra and GPT-6.2 Sol High each selected the Astra summary in 40/40 Max comparisons | Both judges reached the same ceiling. This comparison cannot separate self-preference from a shared preference |

The last two tasks presented each pair twice in opposite orders. Thirty comparisons represent 15 texts, and 40 represent 20. The second presentation tests order sensitivity and adds no new texts.

## Discussion

For a review of aging clocks, I would ask for a table with one row per model and validation cohort. I would record which population trained the model, which population tested it, the prediction target and the performance measure. Grouping the three clock studies by validation cohort immediately reveals their common Chinese data source. It also preserves the separate evidence from Finland and the United States.

| Before making this claim | Check |
|---|---|
| The paper exists | Resolve its DOI and compare the title, checking a second index if needed |
| The study applies to this question | Extract the population, assay and target from the methods |
| A second paper independently replicates the result | Compare the cohorts, recruitment periods and participant overlap |
| The study found a benefit | Read the prespecified primary endpoint and effect estimate alongside the conclusion |

For an aging study, I would ask the assistant to identify the population, the measured outcome and the comparison group, then quote the passage supporting each answer. If a paper reports a change in a biological age estimate, I would check separately whether the investigators measured disability, disease incidence or survival. A genuine citation can otherwise support a much narrower statement than the one in a review.

In these 30 studies, giving the model a specific reading instruction reduced the framing gap in both settings. Switching from Low to Max alone showed no such pattern. The instruction may have encouraged caution across the board. A useful follow-up would include studies with clearly positive primary outcomes and test whether the same instruction discounts genuine benefits.

These results leave important parts of the original project proposal open. I did not measure researcher time saved, test dataset accessions or estimate performance on complete bioinformatics workflows. The six probes were selected for interest, several used different samples or scoring rules from the original studies, and a single run cannot establish model stability. New model scores alone cannot show that a recent preprint has already become obsolete.

For the three studies that opened this report, I would write “three studies validated models in China Kadoorie Biobank.” That sentence preserves the scientific contribution of each paper without counting one resource three times as independent evidence.

### Reproducing the analysis

The [original test repository](https://github.com/zou-group/llm-claims-shelf-life) documents the source tasks. The accompanying analysis notebook recalculates the reported estimates from saved records and ratings without model calls. The data folder includes the prompts for the reading lists, the masked title exercise and a codebook for the six probes.

## Credits

Lev Shikanian selected the research questions, directed the experiments and presented the project.

## References

```{bibliography}
:style: plain
:filter: docname in docnames
```
