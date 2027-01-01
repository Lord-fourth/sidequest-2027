# SIDEQUEST cloud sync setup

SIDEQUEST keeps working locally when offline. With a Supabase account it also syncs goal state, schedules, logs, settings and attachments across devices.

## One-time Supabase setup

1. Open the Supabase project SQL Editor.
2. Open the supabase/setup.sql file in this repository, copy its full contents, paste into a new SQL query and press Run.
3. In Authentication > URL Configuration, set the Site URL to:
   https://lord-fourth.github.io/sidequest-2027/
4. Add that same URL to the Redirect URLs allow-list.
5. In Authentication > Sign In / Providers, make sure Email is enabled. Email confirmation can remain enabled; new users will need to confirm their address before signing in.

## Use SIDEQUEST

1. Open the deployed app and choose Sign in to sync.
2. Create an account with your email and a password, then confirm the email if prompted.
3. Sign in using that same account on your other devices.

The first device's existing browser records are uploaded on sign-in. If the account already has cloud records, SIDEQUEST merges logs by ID and combines goal settings before syncing. Attachments are uploaded to a private Storage bucket.

## Privacy and keys

The app contains only the Supabase publishable key, which is designed for browser use. The database and storage policies in setup.sql restrict each signed-in user to their own row and their own media folder. Never put a Supabase secret key or service-role key in this repository or browser code.

## Backups

Use Settings & backup > Export regularly. Cloud sync is an additional copy, not a substitute for an independent backup.
