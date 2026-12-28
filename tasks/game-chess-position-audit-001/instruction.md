# Compare two photographed chess positions

A chess club is preparing a side-by-side study of two positions, A and B. The editor wants to highlight the pieces that both diagrams have in common. Identify every occupied square where the **side and piece type** agree in A and B.

Compare the two positions independently of any move history. The sets may have different designs. Ignore finish, facing direction and small offsets within a square. Exclude squares that are empty in either position. Locate each piece by its base. The board surface has been rectified in each photograph. Tall pieces still project across several squares.

There are two views of each position in `/workspace/assets/`. The table gives the chess coordinates of the four corner squares in each image, clockwise from the top left.

| Photograph | Top left | Top right | Bottom right | Bottom left |
|---|---|---|---|---|
| a1.png | h8 | h1 | a1 | a8 |
| a2.png | h1 | a1 | a8 | h8 |
| b1.png | h8 | h1 | a1 | a8 |
| b2.png | a8 | h8 | h1 | a1 |

Use these square IDs. Rank 1 is the first row of the table regardless of the viewing angle.

```
     a  b  c  d  e  f  g  h
1    1  2  3  4  5  6  7  8
2    9 10 11 12 13 14 15 16
3   17 18 19 20 21 22 23 24
4   25 26 27 28 29 30 31 32
5   33 34 35 36 37 38 39 40
6   41 42 43 44 45 46 47 48
7   49 50 51 52 53 54 55 56
8   57 58 59 60 61 62 63 64
```

Write a UTF-8 JSON object to `/workspace/answer.json` (at most 8192 bytes). Its only key must be `keep`, appearing once, with a list of distinct integer square IDs from 1 through 64. The score is 1 for the exact set in any order and 0 otherwise. Missing, malformed or extra entries receive 0.
