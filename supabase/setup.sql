-- SIDEQUEST 2027 private cloud storage
-- Run once in Supabase Dashboard > SQL Editor > New query.
-- The app uses only its publishable key. Supabase Auth + these RLS policies isolate each user's data.

create table if not exists public.sidequest_user_data (
  user_id uuid primary key references auth.users(id) on delete cascade,
  data jsonb not null default '{}'::jsonb,
  updated_at timestamptz not null default now()
);

alter table public.sidequest_user_data enable row level security;

grant select, insert, update, delete on public.sidequest_user_data to authenticated;

drop policy if exists "Users can read their own SIDEQUEST data" on public.sidequest_user_data;
create policy "Users can read their own SIDEQUEST data"
  on public.sidequest_user_data for select to authenticated
  using ((select auth.uid()) = user_id);

drop policy if exists "Users can create their own SIDEQUEST data" on public.sidequest_user_data;
create policy "Users can create their own SIDEQUEST data"
  on public.sidequest_user_data for insert to authenticated
  with check ((select auth.uid()) = user_id);

drop policy if exists "Users can update their own SIDEQUEST data" on public.sidequest_user_data;
create policy "Users can update their own SIDEQUEST data"
  on public.sidequest_user_data for update to authenticated
  using ((select auth.uid()) = user_id)
  with check ((select auth.uid()) = user_id);

drop policy if exists "Users can delete their own SIDEQUEST data" on public.sidequest_user_data;
create policy "Users can delete their own SIDEQUEST data"
  on public.sidequest_user_data for delete to authenticated
  using ((select auth.uid()) = user_id);

-- Private attachments bucket. Each user's objects live under {auth.uid()}/{media-id}.
insert into storage.buckets (id, name, public, file_size_limit)
values ('sidequest-media', 'sidequest-media', false, 26214400)
on conflict (id) do update set public = false, file_size_limit = 26214400;

drop policy if exists "Users can read their own SIDEQUEST files" on storage.objects;
create policy "Users can read their own SIDEQUEST files"
  on storage.objects for select to authenticated
  using (bucket_id = 'sidequest-media' and (storage.foldername(name))[1] = (select auth.uid()::text));

drop policy if exists "Users can upload their own SIDEQUEST files" on storage.objects;
create policy "Users can upload their own SIDEQUEST files"
  on storage.objects for insert to authenticated
  with check (bucket_id = 'sidequest-media' and (storage.foldername(name))[1] = (select auth.uid()::text));

drop policy if exists "Users can update their own SIDEQUEST files" on storage.objects;
create policy "Users can update their own SIDEQUEST files"
  on storage.objects for update to authenticated
  using (bucket_id = 'sidequest-media' and (storage.foldername(name))[1] = (select auth.uid()::text))
  with check (bucket_id = 'sidequest-media' and (storage.foldername(name))[1] = (select auth.uid()::text));

drop policy if exists "Users can delete their own SIDEQUEST files" on storage.objects;
create policy "Users can delete their own SIDEQUEST files"
  on storage.objects for delete to authenticated
  using (bucket_id = 'sidequest-media' and (storage.foldername(name))[1] = (select auth.uid()::text));
