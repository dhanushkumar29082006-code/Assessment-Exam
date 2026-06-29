# ProctorAI Frontend

This directory contains a Next.js 15 frontend scaffold for the AI internal assessment and proctoring platform.

## Setup

1. Copy `.env.example` to `.env.local`.
2. Set your Supabase values in `.env.local`:
   - `NEXT_PUBLIC_SUPABASE_URL=https://<your-project-id>.supabase.co`
   - `NEXT_PUBLIC_SUPABASE_ANON_KEY=<your-anon-key>`
   - `NEXT_PUBLIC_BACKEND_URL=http://127.0.0.1:8000`
3. Install dependencies with `npm install`.
4. Run the app with `npm run dev`.

### Required Supabase settings

- `Project URL` - your Supabase project URL, e.g. `https://your-project-id.supabase.co`
- `Anon Key` - the public anonymous API key from Supabase
- `Redirect URLs` - include your frontend origin(s) such as `http://localhost:3000` and `http://127.0.0.1:3000`
- `Authentication providers` - enable Email auth (magic-link/email OTP)
- `Storage bucket configuration` - create a bucket for document uploads, such as `documents`

### Supabase Auth configuration notes

- The frontend uses Supabase Magic Link authentication via `supabase.auth.signInWithOtp()`.
- If you provide `emailRedirectTo`, make sure the redirect origin is included in Supabase Auth redirect URLs.
- Supabase Auth itself does not require additional browser CORS settings for the official client SDK, but the app origin must be allowed in your redirect settings.

## Available routes

- `/` - Landing page
- `/login` - Login via Supabase email link
- `/dashboard` - Main dashboard
- `/student` - Student exam list
- `/faculty` - Faculty exam creation
- `/analytics` - Exam analytics
- `/upload` - Document upload
- `/exams/[id]` - Exam detail
