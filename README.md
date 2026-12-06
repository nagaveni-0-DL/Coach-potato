# Couch Potato

Couch Potato is a DBMS mini-project for discovering movies and managing what you watch. The Flask scaffold currently serves a home page and four module placeholders.

## Run locally on Windows

From the repository root in PowerShell, activate your virtual environment:

```powershell
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

If you do not have a working virtual environment, use `py -0p` to check for an installed Python interpreter. If activation or `python --version` fails because an existing `.venv` points to a missing interpreter, move that folder outside the repository first. Then run `py -m venv .venv` and repeat the commands above.

For local configuration, copy the example once and generate a secret:

```powershell
Copy-Item .env.example .env
python -c "import secrets; print(secrets.token_hex(32))"
```

Paste the generated value into `SECRET_KEY` in `.env`. If you already have a local `.env`, keep it and compare its settings with the example. Keep `.env` private.

```powershell
python -m flask --app app routes
python -m flask --app app run --debug
```

Open <http://127.0.0.1:5000/> and follow the four module links. The canonical paths are `/account/`, `/movies/`, `/social/`, and `/activity/`. Stop the server with Ctrl+C.

## Database setup

The schema targets MySQL Community Server 8.4.13. The Flask placeholder pages can run before the schema is imported.

1. In MySQL Workbench, connect using an administrative database account with schema creation permissions. Create the `couch_potato` schema if needed, using `utf8mb4`. Confirm that the intended schema is empty, select it as the default schema, and ensure the session has foreign-key checks enabled.
2. Open and run each SQL file in order. Stop at the first error and check which tables were created before continuing. The scripts use plain `CREATE TABLE`, so an existing table raises an error. MySQL commits table creation independently, so earlier tables can remain after an import error. For another verification run, select a fresh scratch schema.

   1. `sql/01_accounts.sql` creates `users`.
   2. `sql/02_catalogue.sql` creates `movies`, `genres`, `movie_genres`, and `user_genres`.
   3. `sql/03_social.sql` creates `platforms`, `movie_platforms`, `subscriptions`, `watch_parties`, and `party_members`.
   4. `sql/04_activity.sql` creates `watchlist`, `watch_history`, and `reviews`.

3. Refresh the schema in Workbench and confirm it contains all 13 tables. Flask uses `DB_NAME=couch_potato` and `DB_USER=couch_app`. The application account has `SELECT`, `INSERT`, `UPDATE`, and `DELETE` on the project schema. Keep administrative credentials separate from Flask configuration.

### Load the shared development data

Each teammate can use their own local MySQL instance and an empty schema. Create the local schema and run `01_accounts.sql` through `04_activity.sql` as described above. If those four scripts are already imported, start with the seed file. Set your private local `DB_NAME` to the schema you want Flask to use and connect as `couch_app` with CRUD access to that schema. A separate schema such as `couch_potato_test` can be used to check the import first.

1. In Workbench, select the intended schema as the default. With foreign-key checks enabled, open `sql/05_seed_data.sql` and execute the entire file in the same connection. Use an account with permission to select and insert catalogue data, such as `couch_app` if it has access to that schema.
2. Use a client configured to stop on the first error. If an import stops with the transaction still open, roll it back in that connection before retrying. Run one seed import at a time and avoid catalogue edits during the import.
3. On a fresh schema, confirm that the seed added 40 movies, 13 genres, and six platforms, plus their genre links and 20 sample platform links. Run the seed again and confirm the counts stay the same.

The seed includes eight movies each from Hollywood, Bollywood, Kannada, Tamil, and Telugu cinema. Synopses are original summaries and runtimes can vary by edition. New seed movies have `NULL` TMDB IDs and poster URLs. **Movie-platform availability is illustrative demo data and has not been verified live.** Sample links have no watch URLs.

Sequential reruns look up genres and platforms by name and movies by title and release year. They insert missing rows and links while preserving existing metadata, watch URLs, and user data. If more than one existing movie matches a seed title and year, the script skips links for that pair. The seed creates no accounts or activity records.

### Table ownership

- **Accounts** owns `users` and `user_genres`. The catalogue script creates `user_genres` after both `users` and `genres` exist.
- **Catalogue** owns `movies`, `genres`, and `movie_genres`.
- **Social** owns `platforms`, `movie_platforms`, `subscriptions`, `watch_parties`, and `party_members`.
- **Activity** owns `watchlist`, `watch_history`, and `reviews`.

### Rules enforced by MySQL

The schema enforces required fields, defaults, unique emails and room codes, unique supplied TMDB IDs, and one row per pair in each link or activity table. Checks enforce the role and party status values, positive runtime and party capacity, the room code length, and ratings from 1 to 5.

Foreign keys enforce valid parent IDs and restrict changes to referenced IDs. Hard deletion of a movie is blocked while a watchlist entry, progress record, review, or watch party references it. Hard deletion of a user is blocked while progress, reviews, hosted parties, or party memberships reference the user. Cascades apply to simple links where declared. Deactivating a movie changes its active flag and leaves its related rows intact.

### Rules for the Flask module owners

- **Accounts.** Hash passwords, normalize and validate email, and assign the `user` role on the server during registration. Signed-in users can select their own favourite genres after registration.
- **Catalogue and Activity.** Require an application `admin` for movie management. Use soft deletion and exclude inactive titles from discovery and recommendations. For runtime corrections, lock the movie row, update the runtime, and cap only progress values above the new runtime in the same transaction. Every progress writer must lock that same movie row before validating and writing progress. Roll back the whole operation on failure.
- **Activity.** Read and write watchlists and progress only for the signed-in owner. Validate whole minutes from zero through the current runtime. Derive **Not Started** from an absent row or zero minutes, **In Progress** from positive minutes below runtime, and **Completed** from progress equal to runtime. Leave completed titles on the watchlist until manually removed. Allow resets to zero and preserve existing reviews. Lock and check the user's progress row in the same transaction as any review creation or edit, which requires positive progress.
- **Social.** Generate private room codes on the server and retry on a unique-key collision. Create a party only for an active movie and only at a future time. Lock the movie row while checking availability and creating the party, so deactivation and party creation are ordered consistently. Insert the host as a member in the creation transaction. The host counts toward capacity. Existing scheduled parties for inactive movies may proceed.
- **Social joins and status.** Lock the party row first in a transaction before checking or changing membership, capacity, or status. Use current membership reads after acquiring the lock. Reject duplicate joins and joins when the party is full, cancelled, completed, or at or past its scheduled start. Only the host may cancel or reschedule a scheduled party. Any new scheduling time must be in the future. Only the host may mark a scheduled party completed, at or after its start.
- **Recommendations.** Use active movies that match favourite genres. Rank by number of matching genres, then popularity, then movie ID. Popularity counts users with positive progress for that movie. Aggregate the genre matches and viewer counts separately. If the user has no favourites, rank active movies by popularity. Keep individual viewing records private.
- **Shared database access.** Use `app.db.get_db()` and put feature queries in the owning module's `queries.py`. Bind query values separately with MySQL Connector's `%s` placeholders. Configure database sessions to use UTC so timestamp defaults and scheduling comparisons follow the same time standard.

## Team workflow

`main` is the stable integration branch. This scaffold is being developed on `feature/project-setup`. After it is merged, branch from `main` for feature work and keep changes in your module folder and corresponding SQL file.
