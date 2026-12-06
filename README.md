# screenshot-phone-picture

![Bounty](https://make.fun/badge/u-mfnakmal-funniest-screenshot-on-your-phone-69321c41.svg)
![Rank](https://make.fun/badge/u-mfnakmal-funniest-screenshot-on-your-phone-69321c41/kampungamanah/screenshot-phone-picture/rank.svg)
![Reward](https://make.fun/badge/u-mfnakmal-funniest-screenshot-on-your-phone-69321c41/kampungamanah/screenshot-phone-picture/reward.svg)

Built for the make.fun bounty [Funniest Screenshot On Your Phone](https://make.fun/bounty/u-mfnakmal-funniest-screenshot-on-your-phone-69321c41).

## The moment

> **Mom:** how do i take a screenshot
> **Me:** power button + volume up
> **Mom:** *[sends a screenshot of this conversation]* like this??
> **Me:** mom. that IS a screenshot
> **Mom:** so it worked?? good. how do i delete it before your father sees it

That exchange is the picture: a full phone screen, caught mid-chat,
with the evidence nested inside itself, a heart reaction on Mom's
screenshot, her typing dots already going, and a battery sitting at
3% because of course it is.

## How it is made

One file, `main.py`, standard library only, nothing fetched at
runtime. A hand-drawn stroke alphabet supplies the lettering; simple
shape primitives (rounded rectangles, circles, capsules, polygons)
supply everything else. The scene is painted on a 2048x2048 canvas
and averaged down to the final 1024x1024, so edges come out smooth
without any image library. Output is a PNG written to
`/output/entry.png`, byte-identical on every run.

## Running it

```sh
python3 main.py            # writes /output/entry.png when /output exists
python3 main.py out.png    # or pass any path you like
```

MIT licensed; see `LICENSE`.
