-- ============================================================================
-- DFC: DARK FIGHT CHAMPIONSHIP — PRODUCTION POSTGRES 17 SCHEMA & RLS
-- Supabase PostgreSQL 17 Schema & Row Level Security
-- ============================================================================

create table if not exists public.organizations_catalog (
  tier smallint primary key check (tier in (1, 2, 3)),
  code text unique not null,
  name_tr text not null,
  difficulty_label text not null,
  arena_theme text not null check (arena_theme in ('underground_gym', 'pro_spotlight_cage', 'brutalist_monolith')),
  min_recommended_power integer not null check (min_recommended_power > 0),
  created_at timestamptz not null default now()
);

insert into public.organizations_catalog (tier, code, name_tr, difficulty_label, arena_theme, min_recommended_power)
values
  (1, 'SKL', '1. LİG: Sokak & Demir Minder Ligi', 'BASİT / BAŞLANGIÇ', 'underground_gym', 38),
  (2, 'EFC', '2. LİG: Avrasya Kafes Konfederasyonu', 'ORTA / PROFESYONEL', 'pro_spotlight_cage', 58),
  (3, 'DFC', '3. LİG: DFC Global Apex Şampiyonası', 'ZOR / DÜNYA ZİRVESİ', 'brutalist_monolith', 78)
on conflict (tier) do nothing;

create table if not exists public.coach_profiles (
  id uuid primary key references auth.users(id) on delete cascade,
  username text unique not null check (char_length(username) between 3 and 28 and username ~ '^[A-Za-z0-9_.-]+$'),
  github_handle text not null default 'wvwt9I0J',
  elo_rating integer not null default 1000 check (elo_rating between 100 and 4500),
  online_wins integer not null default 0 check (online_wins >= 0),
  online_losses integer not null default 0 check (online_losses >= 0),
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

create table if not exists public.fighters (
  id bigint generated always as identity primary key,
  coach_id uuid not null references public.coach_profiles(id) on delete cascade,
  name text not null check (char_length(name) between 2 and 32),
  nickname text not null default 'Demir Köşe' check (char_length(nickname) <= 36),
  stance text not null default 'orthodox' check (stance in ('orthodox', 'southpaw')),
  height_cm smallint not null check (height_cm between 160 and 208),
  natural_weight_kg numeric(5,2) not null check (natural_weight_kg between 50.00 and 140.00),
  weight_kg numeric(5,2) not null check (weight_kg between 50.00 and 140.00),
  reach_cm smallint not null check (reach_cm between 160 and 220),
  muscle_pct numeric(4,1) not null default 38.0 check (muscle_pct between 22.0 and 60.0),
  body_fat_pct numeric(4,1) not null default 14.0 check (body_fat_pct between 5.5 and 35.0),
  rest_pct numeric(4,1) not null default 100.0 check (rest_pct between 0.0 and 100.0),
  cns_fatigue numeric(4,1) not null default 5.0 check (cns_fatigue between 0.0 and 100.0),
  active_diet text not null default 'balanced_clean' check (active_diet in ('balanced_clean', 'strict_cut', 'lean_protein', 'hyper_bulk')),
  skill_points integer not null default 4 check (skill_points between 0 and 500),
  skill_mastery_xp smallint not null default 0 check (skill_mastery_xp between 0 and 100),
  unlocked_skills jsonb not null default '["box_jab_cross"]'::jsonb,
  cosmetics jsonb not null default '{}'::jsonb,
  stats jsonb not null default '{}'::jsonb,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

create table if not exists public.career_states (
  id bigint generated always as identity primary key,
  fighter_id bigint unique not null references public.fighters(id) on delete cascade,
  coach_id uuid not null references public.coach_profiles(id) on delete cascade,
  current_org_tier smallint not null default 1 references public.organizations_catalog(tier),
  league_reputation integer not null default 0 check (league_reputation between 0 and 20000),
  current_rank smallint not null default 6 check (current_rank between 0 and 6),
  holds_belt boolean not null default false,
  consecutive_losses smallint not null default 0 check (consecutive_losses >= 0),
  relegation_count integer not null default 0 check (relegation_count >= 0),
  career_day integer not null default 1 check (career_day >= 1),
  wins integer not null default 0 check (wins >= 0),
  losses integer not null default 0 check (losses >= 0),
  ko_wins integer not null default 0 check (ko_wins >= 0),
  sub_wins integer not null default 0 check (sub_wins >= 0),
  defeated_opponent_ids jsonb not null default '[]'::jsonb,
  updated_at timestamptz not null default now()
);

create table if not exists public.match_history (
  id bigint generated always as identity primary key,
  coach_id uuid not null references public.coach_profiles(id) on delete cascade,
  fighter_id bigint not null references public.fighters(id) on delete cascade,
  mode text not null check (mode in ('story_side', 'story_ranked', 'story_title', 'online_pvp')),
  org_tier smallint not null references public.organizations_catalog(tier),
  opponent_name text not null check (char_length(opponent_name) <= 64),
  result text not null check (result in ('WIN', 'LOSS', 'DRAW')),
  method text not null check (method in ('KO/TKO', 'SUBMISSION', 'DECISION')),
  finish_round smallint not null check (finish_round between 1 and 5),
  time_formatted text not null default '5:00',
  earned_sp smallint not null default 0,
  reputation_delta integer not null default 0,
  relegated boolean not null default false,
  belt_change text not null default 'NONE' check (belt_change in ('NONE', 'WON_BELT', 'LOST_BELT')),
  created_at timestamptz not null default now()
);

create table if not exists public.online_arena_rivals (
  id bigint generated always as identity primary key,
  coach_handle text unique not null,
  fighter_name text not null,
  nickname text not null,
  weight_class text not null,
  elo_rating integer not null check (elo_rating between 100 and 4500),
  wins integer not null default 0,
  losses integer not null default 0,
  height_cm smallint not null check (height_cm between 160 and 208),
  weight_kg numeric(5,2) not null check (weight_kg between 50.00 and 140.00),
  muscle_pct numeric(4,1) not null default 40.0,
  body_fat_pct numeric(4,1) not null default 11.0,
  stance text not null default 'orthodox' check (stance in ('orthodox', 'southpaw')),
  unlocked_skills jsonb not null default '["box_jab_cross"]'::jsonb,
  stats jsonb not null default '{}'::jsonb,
  cosmetics jsonb not null default '{}'::jsonb,
  scout_report text not null default '',
  coach_counter_tip text not null default '',
  created_at timestamptz not null default now()
);

create index if not exists coach_profiles_elo_rating_idx on public.coach_profiles (elo_rating desc);
create index if not exists fighters_coach_id_idx on public.fighters (coach_id);
create index if not exists career_states_coach_id_idx on public.career_states (coach_id);
create index if not exists career_states_org_tier_idx on public.career_states (current_org_tier);
create index if not exists match_history_coach_id_created_at_idx on public.match_history (coach_id, created_at desc);
create index if not exists match_history_fighter_id_idx on public.match_history (fighter_id);
create index if not exists match_history_org_tier_idx on public.match_history (org_tier);
create index if not exists online_arena_rivals_elo_idx on public.online_arena_rivals (elo_rating desc);

grant usage on schema public to anon, authenticated;
grant select on public.organizations_catalog, public.online_arena_rivals, public.coach_profiles, public.fighters, public.match_history to anon, authenticated;
grant insert, update on public.coach_profiles to authenticated;
grant insert, update, delete on public.fighters to authenticated;
grant select, insert, update, delete on public.career_states to authenticated;
grant insert on public.match_history to authenticated;
grant usage, select on all sequences in schema public to authenticated;

alter table public.organizations_catalog enable row level security;
alter table public.online_arena_rivals enable row level security;
alter table public.coach_profiles enable row level security;
alter table public.fighters enable row level security;
alter table public.career_states enable row level security;
alter table public.match_history enable row level security;

create policy "organizations_catalog_read" on public.organizations_catalog for select to anon, authenticated using (true);
create policy "online_arena_rivals_read" on public.online_arena_rivals for select to anon, authenticated using (true);
create policy "coach_profiles_read" on public.coach_profiles for select to anon, authenticated using (true);
create policy "coach_profiles_insert" on public.coach_profiles for insert to authenticated
  with check ((select auth.uid()) = id and elo_rating = 1000 and online_wins = 0 and online_losses = 0);
create policy "coach_profiles_update" on public.coach_profiles for update to authenticated
  using ((select auth.uid()) = id)
  with check ((select auth.uid()) = id and elo_rating = (select cp.elo_rating from public.coach_profiles cp where cp.id = (select auth.uid())));

create policy "fighters_read" on public.fighters for select to anon, authenticated using (true);
create policy "fighters_insert" on public.fighters for insert to authenticated with check ((select auth.uid()) = coach_id);
create policy "fighters_update" on public.fighters for update to authenticated using ((select auth.uid()) = coach_id) with check ((select auth.uid()) = coach_id);
create policy "fighters_delete" on public.fighters for delete to authenticated using ((select auth.uid()) = coach_id);

create policy "career_states_select" on public.career_states for select to authenticated using ((select auth.uid()) = coach_id);
create policy "career_states_insert" on public.career_states for insert to authenticated with check ((select auth.uid()) = coach_id);
create policy "career_states_update" on public.career_states for update to authenticated using ((select auth.uid()) = coach_id) with check ((select auth.uid()) = coach_id);
create policy "career_states_delete" on public.career_states for delete to authenticated using ((select auth.uid()) = coach_id);

create policy "match_history_read" on public.match_history for select to anon, authenticated using (true);
create policy "match_history_insert" on public.match_history for insert to authenticated with check ((select auth.uid()) = coach_id);
