# Evaluation and media checks for synchronized twizzles

## What the task measures

Two skaters can fall out of sync even when each appears to be turning continuously. To identify the affected partner, compare their entries and exits across two performances of the same routine. The woman opens out at a similar point in the third twizzle in both V1 and V2. The man continues turning longer in V2. In V4 the woman also opens out first, but here her own early change of support is the distinguishing cue.

V3 and V4 test a different judgment. In V3 the blades come close after roughly four turns and both partners change direction together. In V4 the woman opens out as the man keeps turning. A count of visible turns alone leaves the timing and control of the transition unresolved. The four supplied alternatives make this a comparative judgment. The [final protocols and frame landmarks](PROVENANCE.md) give the labels and the visual case for the matching. A single camera cannot establish every credited feature or the panel's full rationale.

## Frontier self-evaluation

GPT-6.3 Astra submitted five valid answer files in six isolated visual trials. All five scored 4/4. The remaining run exhausted its tool budget without submitting a file. Its four codes in the final message were correct. **We observed a submission failure and no incorrect visual assignments in the isolated trials.** Trained-human accuracy has not been measured.

| Run | V1 | V2 | V3 | V4 | Correct | Reward | Commands | Images received |
|---|---|---|---|---|---:|---:|---:|---:|
| X1 | `SyTwW+SyTwM4` | `SyTwW4+SyTwM1` | `SyTwW4+SyTwM4` | `SyTwW1+SyTwM4` | 4/4 | 1 | 36 | 81 |
| X2 | `SyTwW+SyTwM4` | `SyTwW4+SyTwM1` | `SyTwW4+SyTwM4` | `SyTwW1+SyTwM4` | 4/4 | 1 | 26 | 94 |
| H1 | `SyTwW+SyTwM4` | `SyTwW4+SyTwM1` | `SyTwW4+SyTwM4` | `SyTwW1+SyTwM4` | 4/4 | 1 | 26 | 78 |
| H2 | `SyTwW+SyTwM4` | `SyTwW4+SyTwM1` | `SyTwW4+SyTwM4` | `SyTwW1+SyTwM4` | 4/4 | 1 | 41 | 92 |
| A1 | `SyTwW+SyTwM4` | `SyTwW4+SyTwM1` | `SyTwW4+SyTwM4` | `SyTwW1+SyTwM4` | 4/4 | 1 | 52 | 78 |
| A2 | — | — | — | — | No file | 0 | 72 | 62 |

We ran three batches in sequence. We set the number of trials to two before starting each batch and retained every run that accessed the task.

- **X1–X2** used xhigh effort. **H1–H2** used high effort. The wrapper asked for a short measurement report outside the graded answer. All four runs identified consecutive recovery steps in V1, a delay of about ten frames by the man in V2, sustained rotations in V3 and an earlier exit by the woman in V4.
- **A1–A2** used high effort with the reporting paragraph removed. A2 used 72 commands and 68 viewer requests. The verifier assigned zero for the missing file. The [four codes in its ungraded message](high-trials.json) match A1. We did not copy them into a submission. The small sequential batches cannot establish an effect of reasoning effort or reporting instructions.
- **Instruction-only controls** ran separately. XT scored 0/4, missing V1–V4. HT assigned the codes in list order and scored 2/4, missing V1 and V3. Both received zero reward. No further control was run for A1–A2.

## Test conditions

Each trial started in a fresh Codex CLI 0.180.0-alpha.5.1 session with remote inference, code execution and image viewing. The solver had access only to its Docker workspace with networking disabled, no mounts and `web_search = 0`. Each container ran as an unprivileged user with 4 CPUs and 4 GiB of memory. We verified the isolation settings and input hashes at setup and collection. Only the instruction and four silent videos were in the initial visual workspace.

The self-test allowed 140 combined command and viewer calls in 30 minutes from first tool use. Image counts include crops and contact sheets. A viewer request that returned only a size warning counts as a call but contributes no image. Three initial launches in the X batch could not access the instruction due to a tool permission setting and recorded zero container calls. We corrected that before the trials above.

The answer key and grading code stayed outside the containers. We graded after each run without feedback and replayed all six visual trials and both controls through `tests/test.sh`. See the [xhigh records](blind.json) and [high records, including the two wrapper variants](high-trials.json).

## Earlier development checks

Two earlier high runs in local CLI workspaces scored 1/4 (missed V2, V3 and V4) and 2/4 (missed V3 and V4). Both assigned the highest call to V4. The second treated the woman's change of support near 11.8 seconds in V3 as an early touchdown. Comparing the preceding turns with the subsequent shared change of direction helps resolve this ambiguity.

Three exploratory sessions scored 4/4, 4/4 and 2/4 (missed V1 and V4). These five tests used different tools, prompts or isolation settings. We report them separately from the isolated trials. The public instruction, four videos, labels and grading logic stayed fixed across those tests and the isolated runs. A still earlier pilot used a different encode and instruction.

## Engineering checks

- All 2,200 frames had the expected display timestamps. At 160 × 90 luma resolution, every output frame was closer to its intended masked source frame than to either adjacent frame.
- The interiors of the masks passed an eight-pixel inset black-level check. A stricter edge check found isolated compression artifacts in V1 frame 375 and seven V4 frames. Visual inspection showed no readable text in those areas. Rink boards can still identify the event.
- The three final ISU PDF files were checked locally with pdftotext. All four rows matched the key. Harbor 0.31.0 with Docker gave the oracle 1 and the empty submission 0. Structural validation and the repository's malformed-input probes passed.
- The evaluator accepted exactly one of 24 permutations. A uniform guess succeeds with probability 1/24 (4.17%). Assigning calls in list order, ascending MP4 size order or descending MP4 size order gave 2/4 each, all reward 0. This calculation does not measure reasoning difficulty.
