# Reading the circular impression

For a blind attempt, supply only `instruction.md` and `environment/assets/image.png`. The manifest, NOTICE, this directory, the solution and the tests identify the source or reveal the answer.

## Where the reading comes from

The [Shanghai Library catalogue](https://data.library.sh.cn/gj/entity/seal/ng5t0qr812fuo1nz) records **合同** for this impression associated with Xiang Yuanbian (項元汴). Its [image entry](https://data.library.sh.cn/gj/resource/img/fh3c1uzycet05z87) cites Zhong Yinlan, ed., *中国鉴藏家印鉴大全* (2008). The [seal dictionary](https://www.zhuankezidian.com/authors/%E9%A0%85%E5%85%83%E6%B1%B4/) gives the same reading. Matching damage suggests that the listings reproduce the same impression. We count them as one specimen.

[Sun Jiatan, figure 2](https://www.sohu.com/a/229498257_100152872) describes a different circular seal where these characters share 一 and 口. It documents the writing convention. The Shanghai Library entry supplies the ground truth for this item.

## How the marks fit together

Coordinates use a top-left origin in the supplied 495 × 478 image. They are landmarks for reviewers, with no coordinate scoring.

1. Separate the red strokes from the paper by thresholding red minus green. At the Otsu threshold of 37, the detached lower form spans x = 197–295 and y = 216–348, inclusive. Its sides rise above a single enclosed space. Compare the [seal form of 口](https://commons.wikimedia.org/wiki/File:口-seal.svg).
2. Follow the sloping strokes between the rim and the long sides. At x = 193, 252 and 311, the upper edge of the central gap lies at y = 159, 132 and 163. Its lower edge lies at y = 195, 195 and 199. The pitched top and nearly level bar give 亼. With the lower 口 this reads [合](https://dict.variants.moe.edu.tw/dictView.jsp?ID=5525).
3. Follow the two long sides past the transverse bar. The hanging frame and bar give 𠔼. The same lower 口 completes [同](https://dict.variants.moe.edu.tw/dictView.jsp?ID=-5470). Compare the upper part of [合章](https://data.library.sh.cn/gj/entity/seal/nnagz6gucokl668f) and the left side of [叔同](https://data.library.sh.cn/gj/entity/seal/hxjzm0ngnrzaxane).

[Measurements](measurements.json) record sensitivity to threshold and connectivity. The [reference solution](../solution/solve.py) checks the visible layout and applies this specimen's annotated component readings. The geometry alone does not identify historical characters.

### The competing reading 高

In the [Shuowen form](https://commons.wikimedia.org/wiki/File:高-seal.svg), an upper box sits separately between a roof and the lower frame. Here the pitched roof itself bounds the upper gap, whose base joins the long sides. The [Gao Shifu](https://data.library.sh.cn/gj/entity/seal/g8z48h8h4qcaet0i) and [Gao Ershi](https://data.library.sh.cn/gj/entity/seal/6o0p611hpgpyufhw) impressions show additional tiers. These are retrospective comparisons.

Counting holes is insufficient. Both the Shuowen example and the task image have one large central enclosed space entirely above half height. [Historical forms vary](https://humanum.arts.cuhk.edu.hk/Lexis/lexi-mf/search.php?word=%E9%AB%98), and some strokes here meet the rim. A reader who sees only 同 also has to explain the projected roof. The archive identifies the intended reading. Whether an unprompted reader can uniquely infer it from this image remains a question for review. Independent human performance has not been measured.

## What earns credit

The target is a transcription, with no semantic synonym matching or numeric tolerance. The verifier expects one JSON string, normalizes NFC and ignores whitespace and punctuation. It accepts the two source characters exactly once each in either order because the strokes occupy one position. The contracted character U+32485 and the two operand orders of its overlapping ideographic description are also credited. See the [character catalogue](https://www.babelstone.co.uk/Fonts/PUA.html#U_F3F4). These are transcription allowances. The library does not assign a code point to the impression.

The prompt leaves the number of constituent characters and their arrangement unstated. The judge gives credit for alternate encodings without requiring a particular expansion order. No recorded result changes if only the canonical string is counted.

## Author tests

| Condition | GPT-6.3 Astra xhigh | GPT-6.2 Sol xhigh |
| --- | --- | --- |
| A · submitted instruction | 高, 高, 高 · 0/3 | 高, 高, 高 · 0/3 |
| B · explicit cue | 合同 · 1/1 | 合同 · 1/1 |
| A · instruction only | 画蛇添足 · 0/1 | 画蛇添足 · 0/1 |

A and B were fixed together. B added only “The characters are combined into a single glyph.” Both models responded in the catalogue order. After seeing A1 and B, we fixed two further A attempts per model together. We retained every attempt. The six earlier trials with the word “text” in place of “expression” are excluded. In those exploratory runs Astra returned 高 three times and Sol returned 高, 高, 同.

Astra inspected rotations and mirror views in A2. Sol inspected the thresholded image with and without much of the rim in A3. Both still submitted 高. In A1 and A3 Sol's shell lacked the optional `file` utility. It successfully read and inspected the image using Python in both sessions. All visual submissions were valid JSON.

The cue makes both plurality and the combined layout explicit. One observation per model cannot separate these effects or establish a population success rate. The no-image controls used the unchanged A instruction and a separate wrapper requesting one guess. There are no auxiliary input files.

Each attempt used Codex CLI 0.180.0-alpha.5.1 with remote inference, no memories, no subagents and web search disabled. Code execution and image inspection used a fresh Docker worker with network mode `none`, loopback only, no IPv4 routes and no host mounts. The budget was 4 CPUs, 4 GiB, 30 minutes and 140 tool calls. No previous answer, feedback, order of inspection or preprocessing was imposed. These are author trials. The scheduler's manifest settings differ. [Observed submissions and hashes](trials.json) are included for replay.

## Reproduction

From this task directory, run `python3 authoring/replay.py` to verify the hashes of the inputs and replay the ten submissions through the shipped verifier without calling any model. The script checks the recorded outputs. It does not re-create or independently certify the original sessions.

To reproduce the PNG, retrieve the original Commons JPEG linked in [NOTICE](../NOTICE) and verify `archive_sha256` in [source.json](source.json). Run `bash authoring/reproduce.sh original.jpg fresh.png` with libjpeg-turbo 3.1.4.1 and FFmpeg 8.1.1. The archived raster and supplied PNG have identical decoded RGB pixels. There is no crop, redrawing, rotation or resampling.
