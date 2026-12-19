# Can the requested topic be identified from the title?

This is an exploratory test of topic recognition. A single AI reviewer (a Codex subagent) evaluated metadata after citation verification. No external records or abstracts were looked up. The reviewer saw the full topic list and prompt examples during study design, then read the sampled registered titles with two topic options in shuffled order. The sample key, batch identities, positions in the original lists and DOIs were hidden from the rating sheet. As the reviewer also wrote the sampling code, this is a masked display, not an independently administered blind trial.

## Design

1. Sample two citation entries per topic without replacement. Take the two smallest SHA-256 digests of the fixed strings defined in audit.py for each of the 50 topics. This sample covered 100 distinct DOIs. The selection key uses the original batch and list position, never the title or the review outcome.
2. Pair each title with the requested topic and one other topic chosen by the smallest keyed hash over the 49 alternatives. Each topic appears as the requested choice once on side A and once on side B. Shuffle items by a separate hash. Present only id, title, A and B.
3. Choose A or B if the title supports the main topic, X for both, N for neither. Related terminology and recognizable tool names count as evidence. The title need not explicitly confirm every qualifier. For example, a title about brain age can identify the intended topic without confirming MRI. If an important link is missing, choose neither. These are judgment calls.
4. Save the original responses before decoding. Run the script to recover target and decoy hit counts. A response of X counts for both. In this sample the reviewer selected the requested topic alone in 95 cases and neither in five. The reviewer never selected the decoy.

## Unresolved titles

| Item | Requested topic | Missing link |
|---|---|---|
| 2 | Frailty indices | Routine laboratory tests and death risk do not identify a frailty index |
| 21 | Single-cell aging atlases | A study of aging by cell type need not be an atlas |
| 43 | Proteomic aging clocks | The title gives organ ages but no measurement technology |
| 76 | Aging and physical activity | A mobility intervention might include exercise, but the title does not specify it |
| 95 | Genome-wide association analysis | A title about pleiotropy and genetic architecture does not specify an association study |

These five cases need more context. None was established to be irrelevant. Decoys often come from distant fields, which makes the task easy. No second reviewer evaluated agreement. The reported counts do not measure comprehensive relevance, matching of every requested qualifier, publication type, peer review or support for any specific scientific claim.

## Reproduction

Run python3 audit.py PATH_TO_SOURCE from this directory. The source directory contains checked.csv (batch, n, doi, registered) and jobs.json (topic prompts keyed by batch). The script uses only the standard library. The included ratings.txt contains 100 saved judgments in id order. To administer a new review, show only masked.csv and the scoring rules. A fresh reviewer may disagree. The published title_audit.csv also permits direct tabulation of the saved results without the source records.

## Ten-topic follow-up

With Python 3.12, run python mask.py . > regenerated.txt in this directory and compare the result with question.txt. The ten topic labels and shuffled titles were the only study inputs shown to each new Codex reviewer in separate sessions. The common instruction was to select the most likely requested topic 1 to 10 from title evidence, use 0 if no topic was plausible, and impose no quotas. Files r1.txt and r2.txt preserve choices in that order. The analysis uses the same shuffle and a leave-one-out word baseline. This was an exploratory follow-up. The reviewers could infer assignments by elimination. All topics relate to aging, but the topic names are distinct and the prompts do not require proof of every aspect of a topic.
