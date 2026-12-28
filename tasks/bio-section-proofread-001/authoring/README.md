# Inspect the reconstruction

This task models a single split correction in a manual connectomics workflow. A one-way track can correctly identify the main profile and still discard part of the arbor. No target count is supplied. The intended bottleneck is maintaining the connectivity of several returning profiles across a spatial stack (D03, II).

## What to inspect

Follow the pale profile immediately above the dark myelin band on section 01. Its changing outline and the dark inclusion toward its right end provide landmarks into section 12. Inspect the full membrane boundary and look on both sides in depth before joining two profiles. A close projection through an intervening membrane is insufficient.

The four surveyed members are 13, 17, 68 and 74. Follow the main profile to 74. On section 13 a narrow strip descends along the left edge of the dark band to the smaller profile containing site 13 on section 12. The right branch to site 17 turns at section 15. Check the intervening boundaries near sites 49 and 60.

To trace site 68, start at 74 on section 12, turn on 13 and return to the smaller profile at site 13. Follow this profile through sections 11, 10 and 09 to the upper end of the narrow passage on 08 near (325, 414). Inspect the two sides of this passage as it widens below (316, 430). Return through the lower profile on 09 and continue to (286, 491) on 12. The coordinates in `paths.json` mark interior landmarks. Check the outline between entry and exit on each section before switching layers.

From the main survey profile, sections 01–12 alone reach {74}. Sections 12–31 alone reach {13, 17, 74}. Their union misses 68. The archived partition establishes these reachability results. The oracle reads the archived survey mask for CI. Visual review uses the original sections.

## Reproduce the archived labels

From this task folder, with Python 3.11+, NumPy, Pillow and SciPy, run:

```sh
python3 authoring/check_source.py /path/to/snemi.zip
```

Use the Zenodo archive in NOTICE. The script checks its published MD5, both training TIFFs, all public crops, the seed and all sampled points. In original zero-based indices the crop is z [0,31), y [384,1024), x [384,1024). Survey section 12 is original plane 11. The process stays inside this crop over the supplied depth. Its archived instance ID is 20. Every surveyed ID agrees between six-neighbour connectivity from the seed and the original survey labels. This determines one set without a boundary tolerance.

For each instance on the survey plane, consider its eight-connected planar regions with at least 425 pixels and an inscribed radius of at least ten pixels. Use the first maximum of the Euclidean distance transform in row-major order and retain locations at least 28 pixels from the crop edge. This produces 75 candidate locations before visual screening.

The revised survey omits (132, 295), formerly site 28. At the left return on section 08, the dark band near (212, 295) and (227, 295) made the membrane boundary difficult to resolve. This is an explicit review exclusion after sampling. The original shuffled site 75 at (600, 161) now occupies ID 28, and all other retained IDs stay fixed. Only the list of queried coordinates changed. The volume, seed and expert labels are intact. All 74 listed points are scored.

The script also checks every planar component and shared pixel count on the recorded return paths. The same four members remain connected after excluding pixels within five pixels of each in-plane boundary. At radius six the link to 68 breaks. These are sensitivity checks on the archive. No erosion is applied in scoring.

## Why a one-way trace fails

Run `python3 authoring/check_returns.py` from this task folder with NumPy and SciPy. This check contracts each four-connected section profile into one vertex. Two vertices on adjacent sections share an edge when their interiors share a pixel. Searching this graph while retaining the previous depth direction gives the minimum number of reversals from the seed. Site 74 needs none, 13 and 17 each need one, and 68 needs two. The script also checks all 31 depth restrictions in `paths.json`. This checks necessity on the archived partition. It does not recover the partition from the public images.

## Comparison and controls

[VLE PR #4](https://github.com/vision-last-exam/vision-last-exam/pull/4) also uses SNEMI3D. Its two independently labelled endpoint maps support intermediate landmark matching and end-to-end links. This task supplies one seed and asks for a single split correction on an interior plane. Its crucial connection escapes even a union of two one-sided searches. The frozen cell tracking task follows motion through time. The original SNEMI3D challenge asks for dense segmentation.

The [crop ledger for #4](https://github.com/2018cx/vision-last-exam/blob/522e38672414657add95eb331dbb1cc787618d55/tasks/bio-serial-neurite-correspondence-001/authoring/provenance/selection_ledger.json) gives three source boxes. Pairwise intersection with our box yields 19 × 36 × 36, 1 × 286 × 286 and 0 voxels respectively. In total 106,420 of our 12,697,600 source voxels overlap (0.84%). No intersection includes our survey plane or any voxel in the seeded component. These are related tasks with shared source data.

Even given the hidden count, a uniformly random four-site set succeeds in 1 of 1,150,626 cases. Run `python3 authoring/check_controls.py` to replay the 37 cases in `controls.json`, all 24 correct orderings, all 74 single-site membership changes and the raw oracle output through `tests/test.sh`.

## Isolated trials

[frontier.json](frontier.json) records one fresh GPT-6.3 Astra xhigh trial on the 74-site task. The offline container had no network or host mounts. All 34 input files and three grader files matched the frozen hashes. The solver returned a valid set of three sites, 13, 17 and 74. It missed only 68 and scored 0 without any false joins.

The solver displayed the full survey and a threefold enlargement of sections 07–12 covering the narrow passage on 08. That enlargement ended above the location of site 68. The logs do not establish whether the solver missed a local cue or failed to integrate the return across sections.

The [high-effort pilot](blind.json) and the [previous xhigh run](https://github.com/vision-last-exam/vision-last-exam/blob/439b40e7dbff88d309997cb2ae759e0b072595fd/tasks/bio-section-proofread-001/authoring/frontier.json) used the previous 75-site survey. They are historical comparisons only.
