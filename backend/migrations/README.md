This folder contains the initial SQL schema for the project.

Applying schema to Supabase

1. Open your Supabase project dashboard.
2. Go to 'SQL Editor'.
3. Paste the contents of `schema.sql` and run the query. This will create the necessary tables.

Applying schema locally

- Ensure `DATABASE_URL` in `backend/.env` points to your local Postgres.
- Run the SQL file with psql:

```bash
psql "$DATABASE_URL" -f migrations/schema.sql
```

Or use the SQLAlchemy helper for development:

```bash
# from repo root
python -m backend.app.scripts.create_tables
```

Notes
- For production, prefer Alembic migrations. If you want, I can scaffold Alembic and an initial migration.