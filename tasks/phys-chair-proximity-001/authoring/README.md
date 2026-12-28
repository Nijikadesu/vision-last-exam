# Recovering 3D proximity under occlusion

A stereo pair can show the same patch of wood in one eye and a foreground slat at its projected position in the other. The images come from three stations with unknown relative poses. To decide which points are close, a solver must relate measurements made in different camera frames and determine which surface each mark identifies.

## Why use a proximity graph?

A common rotation or translation changes every coordinate while preserving every distance. Asking for one connected component lets solvers choose any common frame and any reconstruction method. The 210 mm threshold lies in the gap between the longest measured edge (173.54 mm) and the closest unlinked pair (250.73 mm). It converts continuous measurements into a discrete question with room for reconstruction error.

Only site 9 links directly to site 15. Site 13 is about 715 mm from site 15, yet a chain of six short links connects them. Every link crosses stations. Testing only distances to the seed misses five members. Assigning a point to the wrong surface can break the chain even when the traversal itself is correct. This makes it possible to diagnose a spatial error by replaying the same grouping rule with one depth changed.

## Solvability reason

Read the magenta dot centers on the guide, then use their panel coordinates on the clean photographs to avoid matching annotations. Use stereo matches on stable texture to relate the three stations, with the supplied baselines providing metric scale. When the partner eye sees a foreground slat, test candidate depths along the original ray against other registered views for depth and appearance support. At 210 mm the recovered component agrees with the independently measured disparity maps, including every link after shifting any two sampled pixels by up to seven pixels along each image axis.

## The decisive observations

![Four recorded surfaces, their occluders and corroborating views](occlusions.jpg)

These are reviewer overlays on the RGB crops. The second column gives the foreground depth gap at the projected pixel. The last column shows one cross-station check, with the absolute difference between projected and observed depth. It does not establish an exact match by texture alone. At site 8 an edge lies close to the projection.

| Record | Stereo mate | Foreground gap | Corroborating image and pixel |
| --- | --- | ---: | --- |
| CL 1 | CR | 356 mm | BR (329, 604) |
| BL 3 | BR | 597 mm | AL (465, 415) |
| CL 8 | CR | 718 mm | AR (463, 323) |
| BR 13 | BL | 747 mm | CR (505, 372) |

The seed component is a chain. Its sites in order are 15, 9, 10, 1, 3, 8 and 13. Their recording stations are A, C, B, C, B, C and B. A direct disparity lookup recovers only 9 and 10 in the first control. Misplacing one bridge can therefore lose several downstream sites. The final breadth-first traversal is straightforward once surface ownership has been resolved.

## Independent reference measurements

[Middlebury Mobile Stereo 2021](https://vision.middlebury.edu/stereo/data/scenes2021/) supplies the RGB images, rectified camera calibration and structured-light disparity maps. See [NOTICE](../NOTICE) and the exact [source file hashes and URLs](source.json). No disparity map, estimated transform or target label is in the environment. Each original RGB image was decoded and compared pixel for pixel to its released counterpart. The guide uses the first 960 columns from each image in grayscale, with circles, centers and site IDs added.

[rebuild.py](rebuild.py) recovers the dot positions independently by row grouping. It lifts each point using the measured disparity for the *recording eye*, adds the right-camera baseline where necessary and transforms to the frame of B. The dataset provides no surveyed inter-station extrinsics. Rough initial poses came from exploratory image and depth alignment. Robust point-to-plane ICP uses structured-light clouds without site labels, RGB disparities from the solver or any fit to the desired component.

[Survey results](survey.json) give all 16 3D positions, the 12 undirected edges and the membership of the seed component. The nominal longest link is 173.54 mm and the nearest nonlink is 250.73 mm. Reversing the fit or changing sampling and the initial rigid transforms in either direction leaves all 120 pair decisions unchanged. The largest change in a pair distance was 1.08 mm. For each of the four fits the script compares 225 × 225 possible pixel pairs on each of 120 pairs of sites. Across these checks all links are shorter than 201 mm, all nonlinks longer than 225 mm. These bounds apply to the sampled surfaces and tested registrations. They are not a distribution-free camera error bound.

## RGB-only evidence and shortcut checks

[solution/survey.py](../solution/survey.py) reads only the released PNGs. Its calibration, panel order and grouping constants are copied from the prompt. It uses SGBM in both directions, SIFT correspondences, PnP and robust bidirectional reprojection fitting. It projects depth hypotheses into the images. A nearer return can be an occluder. A farther return with no intervening surface is evidence against the hypothesized point. The method uses local brightness, depth consistency and support from multiple views. Site selection considered the confidence of this reference method.

The [control results](controls.json) compare the same sites under these changes.

- With multi-view support, six parameter settings recovered all 120 adjacency decisions. Maximum site error was 12.91 mm.
- Restrict depth to the site's own stereo pair. Try raw disparity, nearest valid and five neighborhood medians. Six stereo settings get the benefit of the structured-light registration. One setting uses RGB registration. None of these 49 configurations solved the task. Even the best set differed by four IDs.
- Removing one station's depth votes at a time changed the answer in every case. All poses, guide coordinates and reference intensities remained available. Other algorithms could use different subsets of the evidence.
- A separate replay uses the positions from the completed Flash report, independently of the structured-light measurements. See below.
- Moving only the input coordinate of site 1 or 8 to a nearer slat on the same row changes the result. The measurement and RGB pipelines agree on both changed answers. This checks dependence on the selected surface at fixed calibration, imagery and grouping rule.

[Verifier audit](verifier.json) enumerates every subset excluding the seed. Exactly one of 32,768 is accepted, or one of 5,005 if told the size. The 469 distinct prompt-only guesses enumerate photo subsets with common rank cuts and consecutive ID runs. None pass. These rules provide a finite text-only baseline. The script also exercises the shell entry point on missing and malformed files, duplicate keys, invalid IDs and a permutation of the correct set.

## Evidence from the earlier wording

The blind trials used the [earlier prompt](https://github.com/Nijikadesu/vision-last-exam/blob/1ec6e27749fbf2388f1e6ec41ac7638efdea2b1e/tasks/ind-chair-survey-001/instruction.md). The new title and opening paragraphs ask the geometry question directly. All seven images, site IDs, camera parameters, the inclusive 210 mm rule, seed, answer schema, ground truth and verifier are unchanged. The model results below refer to the earlier wording. The verifier audit above uses the current prompt.

The Astra xhigh trial recovered the full group. It fitted local patches at sites 1, 3 and 13 after inspecting the disparity maps. For site 1, independent fits in C and B gave 73.84 and 73.32 pixels of disparity in CL. The Flash trial identified an approximately 1,345 mm surface consistent with BL and BR but discarded it as occluded in C. An occluder in CR can leave the seat visible in CL. Its final depth choice of 1,020 mm put site 1 on the nearer layer. The separate CLI interruption produced no usable answer.

Use the rounded positions and camera center in [trials.json](trials.json) under `flash_fresh.site_1_replay`. Hold the other 15 positions fixed. Move site 1 along the CL ray by setting `P = O + (P1 - O) * Z / 1020`, with O the CL center and P1 the reported site in AL coordinates. Reapply the same 210 mm rule.

| Z in CL (mm) | 1 to 10 (mm) | 1 to 3 (mm) | Peers of 15 |
| --- | --- | --- | --- |
| 1,020 | 307.7 | 486.8 | 9, 10 |
| 1,345 | 156.9 | 184.6 | 1, 3, 8, 9, 10, 13 |

This isolates one sufficient correction in the submitted geometry. It does not estimate success rates or isolate model effects from differences in tools and budgets.

## Reproduction

Use Python 3.11 or 3.12 with NumPy, SciPy, OpenCV and Pillow. Run from this task directory. Download the 15 files listed in source.json into a separate source directory preserving their paths (so it contains curule1, curule2, curule3). This material is only for the independent reviewer audit. The solver and verifier need no downloads.

```sh
python3 -B authoring/rebuild.py /path/to/source > /tmp/chair-survey.json
python3 -B authoring/controls.py /path/to/source > /tmp/chair-controls.json
python3 -B authoring/checks.py
python3 -B solution/survey.py environment /tmp/chair-answer.json
python3 -I -B tests/evaluate.py /tmp/chair-answer.json /tmp/chair-reward.txt /tmp/chair-report.json
```

Compare memberships and edges. Floating point details may vary. [Trial evidence](trials.json) records the independent agent observations separately from the author's RGB demonstration.
