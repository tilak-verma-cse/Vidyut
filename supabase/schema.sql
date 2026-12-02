-- Vidyut — Multi-Tenant Supabase Schema (Strict RLS)
-- Applied via Supabase MCP or SQL Editor

create extension if not exists pgcrypto;

create table if not exists public.profiles (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null default auth.uid() references auth.users(id) on delete cascade,
  name text not null,
  dob date not null,
  birth_time text not null default '12:00:00',
  tz double precision not null default 5.5,
  lat double precision not null,
  lon double precision not null,
  gender text not null default 'male',
  place text not null default '',
  created_at timestamptz not null default now()
);

create table if not exists public.chat_messages (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null default auth.uid() references auth.users(id) on delete cascade,
  profile_id uuid not null references public.profiles(id) on delete cascade,
  role text not null check (role in ('user', 'assistant')),
  content text not null,
  backend_used text not null default '',
  live_dates jsonb not null default '[]'::jsonb,
  created_at timestamptz not null default now()
);

create table if not exists public.calibration_feedback (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null default auth.uid() references auth.users(id) on delete cascade,
  profile_id uuid references public.profiles(id) on delete set null,
  topic text not null,
  rating text not null check (rating in ('hit', 'partial', 'miss')),
  note text not null default '',
  created_at timestamptz not null default now()
);

create index if not exists idx_profiles_user on public.profiles (user_id, created_at desc);
create index if not exists idx_chat_messages_user_profile on public.chat_messages (user_id, profile_id, created_at);
create index if not exists idx_chat_messages_profile_id on public.chat_messages (profile_id);
create index if not exists idx_feedback_user on public.calibration_feedback (user_id, created_at desc);
create index if not exists idx_feedback_profile_id on public.calibration_feedback (profile_id);

alter table public.profiles enable row level security;
alter table public.chat_messages enable row level security;
alter table public.calibration_feedback enable row level security;

revoke all on public.profiles, public.chat_messages, public.calibration_feedback from anon;
grant select, insert, update, delete on public.profiles, public.chat_messages, public.calibration_feedback to authenticated;

-- Drop & recreate strict per-user RLS policies with initplan optimization
drop policy if exists "profiles_own_all" on public.profiles;
create policy "profiles_own_all" on public.profiles
  for all to authenticated
  using ((select auth.uid()) = user_id)
  with check ((select auth.uid()) = user_id);

drop policy if exists "messages_own_all" on public.chat_messages;
create policy "messages_own_all" on public.chat_messages
  for all to authenticated
  using ((select auth.uid()) = user_id)
  with check ((select auth.uid()) = user_id);

drop policy if exists "feedback_own_all" on public.calibration_feedback;
create policy "feedback_own_all" on public.calibration_feedback
  for all to authenticated
  using ((select auth.uid()) = user_id)
  with check ((select auth.uid()) = user_id);


create table if not exists public.timeline_events (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null default auth.uid() references auth.users(id) on delete cascade,
  profile_id uuid not null references public.profiles(id) on delete cascade,
  event_date date not null,
  title text not null,
  kind text not null default 'neutral' check (kind in ('good', 'hard', 'change', 'neutral')),
  created_at timestamptz not null default now()
);

create index if not exists idx_timeline_events_user_profile on public.timeline_events (user_id, profile_id, event_date);
create index if not exists idx_timeline_events_profile_id on public.timeline_events (profile_id);

alter table public.timeline_events enable row level security;

revoke all on public.timeline_events from anon;
grant select, insert, delete on public.timeline_events to authenticated;

drop policy if exists "timeline_own_all" on public.timeline_events;
create policy "timeline_own_all" on public.timeline_events
  for all to authenticated
  using ((select auth.uid()) = user_id)
  with check ((select auth.uid()) = user_id);


create table if not exists public.family_members (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null default auth.uid() references auth.users(id) on delete cascade,
  role text not null default 'Family',
  name text not null,
  dob date not null,
  birth_time text not null default '12:00:00',
  tz double precision not null default 5.5,
  lat double precision not null,
  lon double precision not null,
  gender text not null default 'male',
  place text not null default '',
  created_at timestamptz not null default now()
);

create index if not exists idx_family_user on public.family_members (user_id, created_at asc);
alter table public.family_members enable row level security;
revoke all on public.family_members from anon;
grant select, insert, delete on public.family_members to authenticated;

drop policy if exists "family_own_all" on public.family_members;
create policy "family_own_all" on public.family_members
  for all to authenticated
  using ((select auth.uid()) = user_id)
  with check ((select auth.uid()) = user_id);


create table if not exists public.daily_checkins (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null default auth.uid() references auth.users(id) on delete cascade,
  profile_id uuid not null references public.profiles(id) on delete cascade,
  checkin_date date not null,
  felt text not null check (felt in ('great', 'normal', 'rough')),
  note text not null default '',
  created_at timestamptz not null default now(),
  unique (user_id, profile_id, checkin_date)
);

create index if not exists idx_checkins_user_profile on public.daily_checkins (user_id, profile_id, checkin_date desc);
alter table public.daily_checkins enable row level security;
revoke all on public.daily_checkins from anon;
grant select, insert, update, delete on public.daily_checkins to authenticated;

drop policy if exists "checkins_own_all" on public.daily_checkins;
create policy "checkins_own_all" on public.daily_checkins
  for all to authenticated
  using ((select auth.uid()) = user_id)
  with check ((select auth.uid()) = user_id);
