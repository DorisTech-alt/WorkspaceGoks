---
name: supabase
description: Build and ship apps on Supabase (Postgres, auth, storage, edge functions, row level security) using the CLI.
enabled: true
---

Use this for any task that touches Supabase.

Workflow
1. Link the project once: `supabase login`, then `supabase link --project-ref <ref>`.
2. Schema changes go in migrations: `supabase migration new <name>`, edit the SQL in supabase/migrations, then `supabase db push` to apply it to the linked project.
3. Edge Functions: `supabase functions new <name>`, `supabase functions deploy <name>`. Secrets: `supabase secrets set KEY=value`.
4. Types: `supabase gen types typescript --linked > types.ts`.
5. `supabase start` runs the whole stack in Docker and needs a lot of RAM. On a low-memory laptop use a separate hosted dev project instead.

Rules
- Enable Row Level Security on every table in the public schema, then write explicit policies, for example `using (auth.uid() = user_id)`. A table with RLS on and no policies returns nothing to clients.
- The anon key is public and only safe with RLS on. The service_role key bypasses RLS: server-side only, never in a browser or mobile app.
- Never edit a migration that was already applied. Add a new one.
- Index columns used in policies and filters. Storage buckets need policies too.

Common mistakes
- An empty result usually means a missing RLS policy, not missing data.
- Using the service_role key in client code.
- Running `db push` before `supabase link`.
