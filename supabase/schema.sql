-- TAPE Journal — Supabase schema
-- Run this once in your Supabase project: SQL Editor → New query → paste → Run.
-- Every row is owned by a user (auth.uid()); Row-Level Security guarantees each
-- person only ever sees and edits their own data. Trades/accounts are stored as
-- whole JSON objects to match the app's data model 1:1 (no transform needed).

-- ---- Accounts ------------------------------------------------------------
create table if not exists public.accounts (
  id         text        not null,
  user_id    uuid        not null default auth.uid() references auth.users(id) on delete cascade,
  data       jsonb       not null,          -- { id, name, currency, primary, transactions, createdAt }
  deleted    boolean     not null default false,
  updated_at timestamptz not null default now(),
  primary key (user_id, id)
);

-- ---- Trades --------------------------------------------------------------
create table if not exists public.trades (
  id         text        not null,
  user_id    uuid        not null default auth.uid() references auth.users(id) on delete cascade,
  account_id text,                          -- denormalized for quick filtering
  closed_at  timestamptz,                   -- denormalized for quick sorting
  data       jsonb       not null,          -- the full Trade object
  deleted    boolean     not null default false,
  updated_at timestamptz not null default now(),
  primary key (user_id, id)
);
create index if not exists trades_user_closed_idx on public.trades (user_id, closed_at desc);

-- ---- Profile (per-user settings + summary style) -------------------------
create table if not exists public.profile (
  user_id    uuid        primary key default auth.uid() references auth.users(id) on delete cascade,
  settings   jsonb       not null default '{}'::jsonb,
  style      text        default '',
  updated_at timestamptz not null default now()
);

-- ---- Row-Level Security --------------------------------------------------
alter table public.accounts enable row level security;
alter table public.trades   enable row level security;
alter table public.profile  enable row level security;

drop policy if exists "own accounts" on public.accounts;
create policy "own accounts" on public.accounts
  for all using (user_id = auth.uid()) with check (user_id = auth.uid());

drop policy if exists "own trades" on public.trades;
create policy "own trades" on public.trades
  for all using (user_id = auth.uid()) with check (user_id = auth.uid());

drop policy if exists "own profile" on public.profile;
create policy "own profile" on public.profile
  for all using (user_id = auth.uid()) with check (user_id = auth.uid());
