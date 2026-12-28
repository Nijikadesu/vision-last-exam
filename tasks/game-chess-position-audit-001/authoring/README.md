# Chess position audit

A side-by-side study highlights a square only if its occupants have the same side and type. An editor who overlooks an occluded piece erases a genuine correspondence. Reporting squares occupied in both positions would return 15 addresses. Checking side leaves 13, and checking type leaves six. The two positions are independent. No legal transition between them is implied.

**Scope.** D08 Games & Magic, II. Hyper-Capacity. The task requires keeping a consistent account of overlapping pieces across four board orientations. A local geometric check helps with one occlusion. [PR #111](https://github.com/vision-last-exam/vision-last-exam/pull/111) uses exposed wood grain to infer location and orientation. Here the four orientations are given. [PR #223](https://github.com/vision-last-exam/vision-last-exam/pull/223) counts parts across views. Even perfect piece counts would not establish the square-wise intersection here. The photographs depict real positions. The club's editorial assignment is a proposed use of those records.

## Check the decisive region

1. Orient each board by the corner table. The grid pitch is about 50 px. Record the bases, side and plausible types. A projected head can be several squares from its foot.
2. In A, follow the pale crenellated crest near (469, 229) in the first view and (187, 101) in the second. The apparent long shaft runs into the outline of a second light piece. Compare its length with the three unobscured rooks in each photograph. See the [enlargements](geometry.jpg) and the [calibration points](../solution/observations.json).
3. Project the base of that crest into all 64 candidate squares in both views. At common height in each rectified plane, the pinhole relationship is `crest = scale × base + translation`. [The reference](../solution/solve.py) fits a separate scale and translation per view, allows 4 px for anchor base readings and the full candidate square plus 2 px for grid alignment, then minimizes the maximum coordinate residual. The worse of the two residuals is 1.60 px at f1, 12.83 px at the runner-up g1 and 17.38 px at e2. These are diagnostics. No pixel tolerance enters the grade.
4. Compare nonempty side/type readings at each address. The residual silhouette choices on b1, e2 and h7 do not change the decision. Under the recorded feature alternatives all eight transcriptions yield f1, a2, e3, d5, e5 and f7, or IDs **6, 9, 21, 36, 37, 54**.

**Scope of the reconstruction.** The reference uses manually transcribed pixel landmarks and type alternatives. The annotator had access to the source. The disputed rook has crest readings only. The script estimates its base and recomputes the decision without opening the original FEN records or verifier. [37 sensitivity checks](stress.json) cover anchor omissions, allowances, crest shifts and perturbed images with fixed feature readings. All retain the same decision. This is conditional on the readings. We have no trained-human timing data and make no claim that each photograph is independently necessary.

## Independent source of truth

[Felix Fabricius's board records](https://huggingface.co/datasets/felixfabricius/robot-chess-commentator-squares/tree/d71ba52761e497b18bbe5743efcbafb0d1f21091) provide move histories and digital positions in Forsyth–Edwards Notation (FEN). See [NOTICE](../NOTICE) for the CC BY 4.0 attribution and transformations. A scan of [all 371 records](survey.json) found 28 disagreements between FEN and per-square annotations, covering 52 squares. We excluded those records.

[Source replay](source.py) verifies the two independent positions using records 132/133 and 359/360. In each pair the two digital positions agree, applying the stored move to the preceding position gives the same placement, and the 64 labels agree. These records share a collection pipeline. They do not constitute independent sensors. [Origin](origin.json) pins the hashes, corners and transitions. [Join](join.json) is the full comparison from the archived positions, independent of the reference annotations.

## Checks against shortcuts

Even when told the six-piece answer size, the best of 60 [positional rankings](shortcuts.json) gets four. With privileged access to the 13 same-side candidates, 150 crop comparisons get at most five. A uniform six-element subset of those 13 would succeed with probability 1/1716. This is a conditional baseline. A purpose-trained chess classifier could behave differently.

[Grader regression](grader_checks.json) covers the 8,192 subsets of those 13 addresses, all 720 answer permutations, 64 additions, 384 substitutions, five text priors and 34 missing or malformed inputs through the verifier entry point. Only the exact set scores.

## Offline trial evidence

Two fresh GPT-6.3 Astra xhigh trials received the same instruction and four PNGs. Each used an empty context with ordinary image and code tools in a separate non-root Docker workspace, network disabled, no mounts and no web search. The model and effort are the requested settings. The [instrument log](blind.json) records delivered displays, command hashes, comparison code, the second trial's crop code, solver notes, submitted answers and grades. [Replay](verify_evidence.py) verifies the input, evaluator and packet hashes and regrades all answers. It reads the recorded dictionaries as data without running the logged commands.

|Condition|Observed work|Grade|
|---|---|---|
|First, all four photos|7 commands, 14 displays. The solver fit radial directions and heights, located f1 in its comparison table and then checked polar remaps. All 128 cell labels match the source.|1|
|Second, same packet|6 commands, 14 displays. The solver used enlarged grids and sharpened crops. A contained 27 pieces in its table, against 28 in the source. It read a white rook on e2 in place of a white knight and left f1 empty. All other cell labels agree.|0|
|Text only, separate forced guess|Two commands, zero displays. The same instruction with pictures withheld yielded two correct squares, four misses and ten extras.|0|

In the second trial the full photographs and full grid overlays were displayed. Neither additional A1 crop reached the reference crest point at x=469. Both additional A2 crops started below its y=101 landmark. These facts concern crop coverage and cannot establish visual attention. Editing just e2 in the recorded table leaves the grade at 0. Restoring f1 alone yields 1. The solver returned valid JSON and there was no timeout or numerical tolerance issue.

**Presentation sensitivity.** Earlier studies used a different prompt with the same photographs. Two xhigh attempts in the original order missed f1. Two with the roles of the positions exchanged succeeded, as did a trial with per-square contact sheets. These are development observations, excluded from the two final trials. The sample cannot establish a failure rate or isolate order effects.

## Reproduce from this task directory

The scoring and log checks use Python's standard library and Bash. The projection uses SciPy, Pillow and NumPy. The crop audit also needs OpenCV. For source replay, use DuckDB and Pillow with the five files named in [origin.json](origin.json). Only the optional `source.py --fetch` command needs network access.

```sh
python3 -B authoring/verify_evidence.py
python3 -B authoring/verify_grader.py
python3 -B solution/solve.py environment --report
python3 -B authoring/stress.py
python3 -B authoring/shortcuts.py
python3 -B authoring/source.py --cache /path/to/source-files
```

Keep this directory, `tests/` and `solution/` out of the solver workspace.
