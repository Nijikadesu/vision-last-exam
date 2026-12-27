# Inspect the reconstruction

This task models a single split correction in a manual connectomics workflow. A one-way track can correctly identify the main profile and still discard part of the arbor. No target count is supplied. The intended bottleneck is maintaining the connectivity of several returning profiles across a spatial stack (D03, II).

## What to inspect

Follow the pale profile immediately above the dark myelin band on section 01. Its changing outline and the dark inclusion toward its right end provide landmarks into section 12. Inspect the full membrane boundary and look on both sides in depth before joining two profiles. A close projection through an intervening membrane is insufficient.

The hidden trace has five surveyed members. The main one is 74. Site 13 attaches via section 13. The right branch leading to 17 turns at 15. The left branch leading to 28 turns at 08. Reaching 68 from 74 first requires going through section 13 into the smaller profile at 12 and then back through 08. This last path changes depth direction twice. Compare the continuous boundaries along these routes against the tempting but separate profile at 49. The coordinates in paths.json are for checking the raw sections. An interior witness is a landmark in one connected profile, not a straight-line interpolation to the next landmark.

The set reachable from the main survey profile using only sections 01–12 is {28, 74}. With just 12–31 it is {13, 17, 74}. Even combining the two answers misses 68. The hidden reference can establish this fact about the archived partition. It does not make every membrane decision equally obvious to a reader. The supplied oracle uses a privileged survey trace for CI and is not a blind reconstruction.

## Reproduce the archived labels

From this task folder, with Python 3.11+, NumPy, Pillow and SciPy, run:

```sh
python3 authoring/check_source.py /path/to/snemi.zip
```

Use the Zenodo archive in NOTICE. The script checks its published MD5, both training TIFFs, all public crops, the seed and all sampled points. In original zero-based indices the crop is z [0,31), y [384,1024), x [384,1024). Survey section 12 is original plane 11. The process stays inside this crop over the supplied depth. Its archived instance ID is 20. Every surveyed ID agrees between six-neighbour connectivity from the seed and the original survey labels. This determines one set without a boundary tolerance.

For each instance on the survey plane, consider its eight-connected planar regions with at least 425 pixels and an inscribed radius of at least ten pixels. Use the first maximum of the Euclidean distance transform in row-major order and retain locations at least 28 pixels from the crop edge. Shuffle point IDs independently of membership. All 75 locations can be reconstructed without knowing the target ID. This sampling rule is separate from the three-dimensional connectivity test.

The script also checks every planar component and shared pixel count on the recorded return paths. Cutting away the first four pixels of each in-plane boundary still gives the same five members. At radius five the link to 28 breaks, and at six the link to 68 also breaks. These are sensitivity checks on the archive. No erosion is applied in scoring.

## Why a one-way trace fails

Run `python3 authoring/check_returns.py` from this task folder with NumPy and SciPy. This check contracts each four-connected section profile into one vertex. Two vertices on adjacent sections share an edge when their interiors share a pixel. Searching this graph while retaining the previous depth direction gives the minimum number of reversals from the seed. Site 74 needs none, 13 and 17 each need one, and 28 and 68 each need two. This checks necessity on the archived partition. It does not recover the partition from the public images.

## Comparison and controls

[VLE PR #4](https://github.com/vision-last-exam/vision-last-exam/pull/4) also uses SNEMI3D. Its two independently labelled endpoint maps support intermediate landmark matching and end-to-end links. This task supplies one seed and asks for a single split correction on an interior plane. Its crucial connection escapes even a union of two one-sided searches. The frozen cell tracking task follows motion through time. The original SNEMI3D challenge asks for dense segmentation.

The [crop ledger for #4](https://github.com/2018cx/vision-last-exam/blob/522e38672414657add95eb331dbb1cc787618d55/tasks/bio-serial-neurite-correspondence-001/authoring/provenance/selection_ledger.json) gives three source boxes. Pairwise intersection with our box yields 19 × 36 × 36, 1 × 286 × 286 and 0 voxels respectively. In total 106,420 of our 12,697,600 source voxels overlap (0.84%). No intersection includes our survey plane or any voxel in the seeded component. These are related tasks with shared source data.

Uniformly guessing a five-element set even given the hidden count succeeds in 1 of 17,259,390 cases. Empty, all, first-five and last-five submissions fail. The complete set in reverse order passes. See `controls.json` for grader checks.

## Isolated trials

The submission evidence is the `submitted_task` record in [frontier.json](frontier.json). The exact instruction, all 33 public assets, and the three grading files were individually matched to the frozen GPT-6.3 Astra xhigh run. It returned a valid edit with three correct sites and missed the two requiring two reversals. A separate diagnostic added ten full-field contact sheets and reproduced the same omissions. That run used an augmented packet. Neither display logs nor the connectivity proof distinguish a missed visual cue from failure to integrate it across sections. The earlier pilot in [blind.json](blind.json) used high effort and is excluded from the xhigh evidence.
