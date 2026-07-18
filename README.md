# TAPE Journal 📼

A voice-first trading journal. Speak a debrief after each trade — it transcribes,
summarizes into a structured after-action report (before / why / during / pros /
cons) in your chosen style, and rolls everything up into weekly & monthly reviews.
Full StonkJournal-style trade tracking: accounts, executions ledger, dashboard KPIs,
equity curve, calendar heatmap, and AI screenshot import (drop a chart or broker
fills screen and the numbers fill themselves).

**It's a single self-contained `index.html`** — open it in any browser and it works,
local-first, no build step, no login. Add an Anthropic API key for Claude-quality
summaries and screenshot reading; connect Supabase + Vercel to sync across devices
and install it as a phone app.

## Run it

- **Instant:** open `index.html` in a browser, or the hosted link.
- **As an installable phone app with cloud sync:** follow [`DEPLOY.md`](DEPLOY.md)
  (Vercel + Supabase, ~15 min, free tiers).

## Features

- 🎙️ **Voice debriefs** — speak after a trade; live transcription → structured summary
- 🎖️ **One consistent summary style** — Military / Coach / Neutral / Analyst presets, or your own
- 📸 **AI screenshot import** — read symbol, direction, entry/stop/target and broker fills from an image
- 💼 **Multi-account** — balances, deposits/withdrawals, per-account equity & open risk
- 📊 **Dashboard** — win rate, expectancy ($ & R), profit factor, streaks, equity curve, R histogram
- 📅 **Calendar heatmap** + 🧠 **Insights** with recurring behavior themes and tag analytics
- ☁️ **Optional cloud sync** (Supabase) and 📱 **installable PWA**

## Layout

- `index.html` — the whole app
- `manifest.webmanifest`, `sw.js`, `icons/` — PWA (installable + offline)
- `api/ai.js` — Vercel serverless proxy so the Anthropic key stays server-side
- `supabase/schema.sql` — database tables + row-level security
- `eval/` — screenshot-extraction eval harness
- `DEPLOY.md` — one-time cloud setup

## AI cost (with your own Anthropic key)

Debrief summaries ≈ $0.002 each · screenshot reads ≈ 1–1.5¢ each. Realistic heavy
daily use ≈ $3–9/month; set a spend cap in the Anthropic console. Debrief
summarizing also works **offline for free** with the built-in engine.
