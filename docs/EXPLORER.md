# EmberEstimate Explorer — a plain-language app

A friendly, local-only window into both research models, for people who are not
specialists. It runs on your own computer only, because it shows restricted satellite photos
(Maxar, licensed for non-commercial use) and CAL FIRE inspection records.

## Start it

```bash
.venv/bin/python scripts/run_explorer.py
```

On the first run it builds its data in about a minute (`outputs/explorer/`, git-ignored),
then prints the address, normally http://127.0.0.1:8510. If that port is busy, it picks the
next free one. Use `--rebuild` after the research outputs change.

It needs the Phase 3 dataset, predictions and image tiles, plus the Phase 4 outputs
(`scripts/active_fire/run_all.py`). Without the Phase 4 outputs, only the fire pages are empty.

## Pages

| Page | What you can do |
|---|---|
| 🏠 Start here | What the two models are, in two sentences each, and where to click next |
| 🗺️ Damage map | Satellite map of the whole fire (before or after photo). Colour every inspected building by **what the model said**, **what inspectors found** or **right vs wrong**. Click a building to see it; zoom in around it. It shows only houses the model never saw by default |
| 🏡 House details | The model's answer and the inspectors' answer side by side, with a ✅ / ❌ / 🟠 verdict. A **drag-to-compare before/after photo**, side-by-side photos, and a zoomed-out **neighbourhood view** (200–800 m). A **during-the-fire timeline**: when satellites first saw fire over the home, and how the warning model ranked it hour by hour. Plain-language quality notes. Quick picks: any, model wrong, model right, partly damaged, model unsure |
| ⏯️ Fire replay | Hour by hour, in Los Angeles time, with a ▶ Play button: fire seen by GOES-18 (orange squares) and VIIRS (red dots), homes already reached (grey), and the top 10% warning list (pink). **Reveal what really happened** colours homes by outcome and says whether the warning list beat chance at that hour. You can rank by the warning model or by distance to the fire only |
| 🎯 Beat the model | A quiz: look at before/after photos of a house the model never saw, guess *destroyed* or *not destroyed*, then see the model's answer and the truth, with a running score |
| 📊 How good is it? | Report cards in everyday words, such as "Right on 99 of every 100 houses" and "Found 98% of destroyed houses". It explains where the model struggles (partial damage) and gives the honest fire-spread result |
| ❓ Help | Glossary, photo sources and privacy |

## Notes

- **Fair test.** The damage detector learned from part of Palisades. The app's scores use
  only houses it never saw, with good-quality photos (Palisades test blocks and every Eaton
  house). These numbers match the official Phase 3 results: 2,668 and 11,798 houses, with
  97.7% and 97.8% of destroyed houses found.
- **No WebGL needed.** Maps are drawn with Altair (Vega) over the project's own satellite
  mosaics, so they work offline and in any browser.
- **Privacy.** No addresses or owner names exist in the data. Houses are identified by CAL
  FIRE inspection number only. Do not deploy or share screenshots, because Maxar terms are
  non-commercial and DINS reuse terms are unconfirmed.
- **Not a decision tool.** It is not for evacuation, insurance, engineering or property
  decisions.
