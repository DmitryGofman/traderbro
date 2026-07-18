# TAPE Journal — deploy your own cloud app (Vercel + Supabase + PWA)

The app works fully as a single file with local storage. This guide turns it into
your **personal cloud app**: installed on your phone's home screen, with your
trades synced across every device and your Anthropic key kept server-side.

You need two free accounts: **Supabase** (database + login) and **Vercel** (hosting).
Total time: ~15 minutes, one-time.

---

## 1. Supabase — database + login (~5 min)

1. Go to **supabase.com** → sign in → **New project**. Pick a name and a strong
   database password (you won't need it again). Wait for it to finish provisioning.
2. Open **SQL Editor → New query**, paste the entire contents of
   [`supabase/schema.sql`](supabase/schema.sql), and click **Run**. This creates the
   `accounts`, `trades`, and `profile` tables with row-level security (each user only
   ever sees their own data).
3. Go to **Project Settings → API** and copy two values:
   - **Project URL** — looks like `https://xxxxxxxx.supabase.co`
   - **anon public** key — a long `eyJ...` string (this one is safe to use in the
     browser; row-level security protects your data).
4. (Email login) Under **Authentication → Providers → Email**, make sure **Email** is
   enabled. Magic-link sign-in works out of the box on the free tier.

> Screenshots are stored inline with each trade for now. If you attach a lot of them,
> move them to Supabase **Storage** later — noted as a phase-2 improvement.

---

## 2. Vercel — hosting + server-side AI key (~5 min)

1. Push this repo to GitHub (already done if you're reading this on GitHub).
2. Go to **vercel.com** → **Add New → Project** → import the `traderbro` repo.
3. Framework preset: **Other** (it's a static site + one serverless function). Leave
   the build/output settings empty — Vercel serves the files as-is and auto-detects
   the `api/` function.
4. Under **Environment Variables**, add:
   - `ANTHROPIC_API_KEY` = your `sk-ant-...` key (from console.anthropic.com).
   This keeps the key on the server; your browser never holds it.
5. Click **Deploy**. You'll get a URL like `https://traderbro.vercel.app`.

---

## 3. Connect the app (~2 min)

Open your Vercel URL, go to **Settings**:

- **AI:** turn on **"Use server proxy"** — now AI calls go through your Vercel
  function using the key you set in step 2 (nothing to paste in the browser). *(Or
  skip the proxy and paste an API key directly — either works.)*
- **Cloud sync:** paste your Supabase **URL** and **anon key** from step 1 → **Connect**
  → enter your email → **Email me a sign-in link** → open the link → you're signed in.
  Your existing local data uploads automatically, and every device you sign into stays
  in sync.

---

## 4. Install on your phone (PWA)

- **iPhone (Safari):** open the Vercel URL → tap **Share** → **Add to Home Screen**.
- **Android (Chrome):** you'll get an **Install** button in Settings, or use the
  browser's "Install app" menu item.

It opens full-screen like a native app, works offline, and the mic + screenshot
capture work. Log a debrief the moment you close a trade, from anywhere.

---

## Notes

- **Costs:** Supabase and Vercel free tiers are plenty for personal use. The only
  metered cost is the Anthropic API (~cents per summary / screenshot; set a spend cap
  in the Anthropic console).
- **Privacy:** with row-level security, each signed-in user only sees their own rows.
  The anon key is designed to be public.
- **No backend? No problem.** Everything still runs locally with no Supabase/Vercel —
  cloud sync and the server proxy are opt-in.
