# Synchronized twizzles in senior free dance

## Ground truth

The source broadcasts are from Skating ISU, senior ice dance, free dance, 2026/27. Use the original broadcasts to identify the team and competition. In the ISU final Judges Details per Skater sheet, locate the team and starting order, check the segment place, then read the full executed-element code at the indicated row. Page numbers are one-based. The initial broadcast levels in V1, V2 and V4 changed before publication of the official results. Only the final sheets define the key.

| Clip | Broadcast and team | Final sheet | Place | Start | Row | Live W/M | Final call |
|---|---|---:|---:|---:|---:|---|---|
| V1 | [Japan, Turkkila / Versluis](https://www.youtube.com/watch?v=NITeNpyF9_4&t=889s) | [p. 2](https://results.isu.org/results/season2627/gpjpn2026/FSKXICEDANCE----------FNL-000100--_JudgesDetailsperSkater.pdf#page=2) | 4 | 6 | 3 | 2/4 | `SyTwW+SyTwM4` |
| V2 | [Finland, Turkkila / Versluis](https://www.youtube.com/watch?v=5tMQIKx9pEE&t=1877s) | [p. 1](https://results.isu.org/results/season2627/gpfin2026/FSKXICEDANCE----------FNL-000100--_JudgesDetailsperSkater.pdf#page=1) | 2 | 9 | 3 | 4/2 | `SyTwW4+SyTwM1` |
| V3 | [Finland, Orihara / Pirinen](https://www.youtube.com/watch?v=jH_vPY3jE6E&t=2011s) | [p. 3](https://results.isu.org/results/season2627/gpfin2026/FSKXICEDANCE----------FNL-000100--_JudgesDetailsperSkater.pdf#page=3) | 6 | 4 | 5 | 4/4 | `SyTwW4+SyTwM4` |
| V4 | [Canada, Pidgaina / Koval](https://www.youtube.com/watch?v=XkPPnXNVVXY&t=1814s) | [p. 4](https://results.isu.org/results/season2627/gpcan2026/FSKXICEDANCE----------FNL-000100--_JudgesDetailsperSkater.pdf#page=4) | 8 | 4 | 3 | 3/4 | `SyTwW1+SyTwM4` |

[ISU Communication 2797, sections 7.1 and 7.3, printed pages 19–22](https://isu-d8g8b4b7ece7aphs.a03.azurefd.net/isudamcontainer/uploads/isunewrevamp/document/original/81b259e47d62e73e0b1e26ec65c042f0935b89aa7c253f0997612b54e1aaec9f.pdf#page=19) gives the calling principles and level requirements. A single touchdown need not constitute an interruption. The basic principles on printed page 2 distinguish weight transfer from proximity to the ice. Independent reports for [Japan](https://www.goldenskate.com/zingas-and-kolesnik-win-second-consecutive-grand-prix-in-japan/) and [Finland](https://www.goldenskate.com/fournier-beaudry-and-cizeron-defend-finlandia-trophy-title/) corroborate the affected partners in V1 and V2. No reports or protocol pages are supplied to solvers.

## Reading the footage offline

Frame numbers are zero-based at 25 fps. These are review landmarks only. The grader accepts an exact bijection between the four IDs and the four official calls. Track both torsos and supporting legs through each sustained run, including the exit into the next run. Judge brief blade proximity in context.

1. **V1, early interruption.** During the second required twizzle, the woman tips off axis at frames 326–338, then takes successive recovery steps through frame 354. The man continues turning. An interruption in either of the first two required twizzles leaves the affected partner without a level. The only call with no suffix on W is `SyTwW+SyTwM4`.
2. **V2, attribution of a timing difference.** Compare the same team's third twizzle in V1 and V2. Back-facing passes occur around 408, 418–419, 429–430 and 441 in V1 and 411, 421, 432 and 445 in V2. The woman opens out after these passes in both performances. The V2 man changes balance around 420–432, passes through the back-facing orientation again near 457 and still has his arms down at 467–469 when his partner has raised hers. Together these observations favor the one low male call, `SyTwW4+SyTwM1`. The extra pass is a relative timing cue. It has no fixed level penalty on its own.
3. **V3, shared transition.** Around frames 64–124, 242–295 and 310–357 both partners show sustained rotation. In the second run the woman returns to a similar facing at 245, 257, 269, 281 and 293, spanning approximately four cycles. When the skates come close together, both skaters face the camera around 295, turn away by 304 and raise their arms around 308–311. The matched transition favors `SyTwW4+SyTwM4` over the low female alternative in V4.
4. **V4, different exits.** The first twizzle is partly occluded. After the partners separate, the woman changes support around 188–189, leans to the side, extends her free leg and draws it back. The man faces the camera near 188, turns his back by 193 and faces the camera again near 203. The woman does not make that additional facing cycle. This contrast with V3 supports `SyTwW1+SyTwM4`. It does not establish a multi-step interruption. An interruption in the first twizzle would imply no level, which is inconsistent with the final call.

The four official records are unambiguous. Visual matching is comparative, especially for V3 versus V4. A single camera cannot recover every entry edge, weight transfer or credited feature. An unprompted calculation of both exact levels from any isolated clip would overstate what the footage shows. A human review should check whether the available comparisons are sufficient under the one-use constraint. No time, frame or feature is scored.

## Media and reproducibility

The four 1920 × 1080 clips are 550 consecutive frames each, 22 seconds at native 25 fps. The table uses local video-only section masters. Times are locators in the original broadcasts. Frame offsets refer to these specific masters, with the end excluded.

| Clip | Section master | Requested source seconds | First frame | End frame |
|---|---|---:|---:|---:|
| V1 | jp.mp4 | 886–925 | 90 | 640 |
| V2 | fi.mp4 | 1869–1910 | 220 | 770 |
| V3 | fih.mp4 | 2004–2041 | 175 | 725 |
| V4 | cah.mp4 | 1806–1850 | 200 | 750 |

The render script uses the pilot's mask geometry for each broadcast and a two-pass H.264 encode at the same target bitrate for all four clips. It strips audio, captions, metadata, chapters and H.264 SEI. Black rectangles cover the score graphics, names and program clocks. There are no replays, mirrors, time warps or added labels. Broadcast faces are retained under the public-broadcast exception for continuous tracking through rapid turns and overlaps. Costumes and rink boards can identify events. Run the solver offline. The research metadata tag grants no new license to the original footage.

From the task directory, run `python3 -B authoring/render.py MASTERS OUTPUT` with the four local masters in one directory and a separate output directory. FFmpeg builds may differ. Run `python3 -B authoring/check.py --pdf-dir PATH` against the three local files `gpjpn2026.pdf`, `gpfin2026.pdf` and `gpcan2026.pdf`. The check verifies PDF hashes, page, place, name, start, row, code, video hashes, cadence and scoring. Omit the PDF flag for media and scoring checks only.

## Scope and prior tasks

[PR 523](https://github.com/vision-last-exam/vision-last-exam/pull/523) classifies individual jump types and revolutions. All clips here contain the same element type. The visual problem is attributing a change of support or timing to one partner across the complete set. The footage, discipline and answers differ. [PR 522](https://github.com/vision-last-exam/vision-last-exam/pull/522) and [PR 244](https://github.com/vision-last-exam/vision-last-exam/pull/244) also use sports codes. Only this mixed set is proposed as a task.
