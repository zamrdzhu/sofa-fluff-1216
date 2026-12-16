# Sofa Fluff Denial

![make.fun](https://make.fun/badge/u-bryanphan-sofa-fluff-denial-pairwise-image-judge-48346fd1.svg)
![rank](https://make.fun/badge/u-bryanphan-sofa-fluff-denial-pairwise-image-judge-48346fd1/zamrdzhu/sofa-fluff-1216/rank.svg)
![reward](https://make.fun/badge/u-bryanphan-sofa-fluff-denial-pairwise-image-judge-48346fd1/zamrdzhu/sofa-fluff-1216/reward.svg)

An entry for the [make.fun](https://make.fun) contest
"Sofa Fluff Denial: Pairwise Image Judge".

`main.py` is a pure-standard-library program (no Pillow, no assets, no
network, no randomness) that draws one original 1024x1024 editorial-cartoon
picture and writes it to `/output/entry.png`: a golden retriever sitting
proudly, chin up and halo tilted, one paw raised in denial, amid the
exploded stuffing of the teal sofa cushion behind it — springs bursting
from the jagged tear, fluff on its head, ears, nose and paws, and a speech
bubble delivering the whole defence: "NOT ME."

The drawing is done by a small supersampling rasterizer written for this
entry: scanline polygon/ellipse fills on a bytearray canvas at 2x, then a
box downsample for antialiasing and a zlib PNG encoder. Every run produces
byte-identical output (about 72 KiB, well under the 1 MiB gate).

Run it with:

```sh
python3 main.py
```
