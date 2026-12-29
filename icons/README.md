# City emblem icons

Source assets + a resolution cache for each city's emblem (shown in the site's city
picker / header). One folder per city `slug`:

```
icons/<slug>/
  original.png     1024×1024 RGBA — the source (AI-generated, transparent)
  <slug>.svg       scalable wrapper that embeds original.png (source art is raster)
  512.png 256.png 128.png 64.png 48.png 32.png 24.png   cached square downscales
```

- **san-francisco** — Golden Gate towers + fog (neon purple/magenta).
- **los-angeles** — palm trees + sunset + skyline.
- **chicago** — Willis Tower and the Hancock + sunset. Drawn by a script, not AI-generated
  (issue #52 has it), as is New York's.
- **new-york** — Statue of Liberty and the Empire State Building + sunset.

The live icon is a small display copy in the site root: `city-<slug>.png`, 96×96, under
256 KB. party-scout-service reads that file and gives it to the website and the phone app
(`GET /events/cities`), so it is the only copy to keep. This folder is the **original +
SVG + extra-resolution cache** to pull from whenever a different size is needed.
Regenerate the downscales from `original.png` with PIL (`Image.resize(..., LANCZOS)`).
Keep the neon-purple `#7c5cff`/`#c86bff` palette and a transparent background when adding
a new city's emblem.

**To replace an icon**, commit a new `city-<slug>.png` under the same name, and update
`icons/<slug>/` with it. The service offers the new icon about 15 minutes after GitHub
Pages publishes the file, and the website and installed apps show it the next time they
are opened. Only phone app builds older than 42 keep the icons packed inside them.

## Mascot

`icons/owl/` — the Party Scout owl badge:
- `original.png` — the source raster mascot (512×512).
- `owl.svg` — a **true vector** trace of it (via vtracer, multi-color). Scales
  infinitely; the soft outer glow of the raster is flattened. ~460 KB.
