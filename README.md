# SIDEQUEST 2027

A personal goals, schedule and journal PWA.

## Hosting

The static app is published on GitHub Pages from the main branch using GitHub Actions:
https://lord-fourth.github.io/sidequest-2027/

## Private cloud sync

The app remains local-first and supports optional private cross-device sync through Supabase Auth, Postgres Row Level Security and a private Storage bucket.

Follow [SUPABASE_SETUP.md](SUPABASE_SETUP.md) and run [supabase/setup.sql](supabase/setup.sql) once in your project's Supabase SQL Editor. The browser app uses only the Supabase publishable key; never add a secret key or service-role key to this repository.

Existing records on a device are retained and uploaded when you first sign in. Keep using Settings & backup to export independent backups.

## Interface

The app uses a Gemini-inspired dark interface with Inter and JetBrains Mono typography, amber accents, compact cards and responsive navigation. This is a visual-only layer over the original SIDEQUEST goal trackers, planner, journal and sync behavior.
