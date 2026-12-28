# Recover 3D proximity from multiple stereo views

Six photographs show the same stationary scene from three stereo stations. The guide marks 16 surface points (sites) on the folding chair on the left. Each site is marked in just one view.

Find **every other site** connected to site **15** by a chain of 3D proximity links. Link two sites if the straight-line **3D Euclidean distance between their physical positions is at most 210 mm**. Links can cross gaps, pass through wood and join different slats. Group membership is transitive, so a site can belong to the group even if it is more than 210 mm from site 15.

## Photographs and site guide

The six original views are in `/workspace/assets/`, named AL.png, AR.png, BL.png, BR.png, CL.png and CR.png. The letter A, B or C identifies the station. L and R identify its left and right camera.

`/workspace/assets/sites.png` is a guide made from unscaled grayscale crops of the first 960 columns of all six original photos. It is a 3-column by 2-row sheet without gutters. The top panels are AL, BL, CL and the bottom panels are AR, BR, CR, in that order. Each panel is 960 × 1080 pixels. Each magenta dot (RGB 255, 0, 255) marks a site at its **center pixel in the corresponding original photo**, with the same panel-local coordinates. The surrounding rings and IDs are annotations. Here are the site IDs in each panel from top to bottom.

| Photo | IDs |
|---|---|
| AL | 6, 15 |
| AR | 12, 16, 2 |
| BL | 5, 7, 3 |
| BR | 13, 10, 14 |
| CL | 8, 1, 9 |
| CR | 4, 11 |

A site is the first visible surface at that pixel in its recording view. Its counterpart can be hidden by other wood even within the same stereo pair. The original photos contain no added marks. All sites are on the chair. Use nominal camera calibration as given below. Distances are well separated from the grouping threshold.

## Rectified pinhole calibration

Each photo is 1920 × 1080. Pixel centers are indexed from (0, 0) at top left. Image x increases rightward and y downward. Both cameras at a station share the same intrinsics, with square pixels and no residual distortion to model. Camera coordinates have X right, Y down and Z forward. The right camera has the same orientation and its center is (b, 0, 0) mm in the left camera frame. Projection in either camera is (f X/Z + cx, f Y/Z + cy). Station poses relative to one another are unknown.

| Station | f (px) | cx (px) | cy (px) | b (mm) |
|---|---|---|---|---|
| A | 1758.23 | 947.17 | 552.44 | 78.28 |
| B | 1758.23 | 977.42 | 552.15 | 88.39 |
| C | 1758.23 | 955.43 | 552.26 | 56.46 |

## Answer

Write a JSON object to `/workspace/answer.json` with the single key `peers`. Its value must be a list of distinct integer site IDs from 1 through 16, **excluding 15**. Order does not matter. The entire set must be correct.
