# Couch Potato

Couch Potato is a DBMS mini-project for discovering movies and managing what you watch. The Flask app provides shared accounts and four module entry points.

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

## Authentication

Register at `/account/register` and sign in at `/account/login`. Both routes show forms on GET and accept CSRF-protected POST requests. Registering creates a normal `user` account and sends you to sign in. Signing in sets `session["user_id"]`. The first sign-in after registration in the same browser session offers favourite genre setup. Other sign-ins return to the home page. The **Sign out** button submits a POST to `/account/logout` and clears the session. The endpoint names are `accounts.register`, `accounts.login`, and `accounts.logout`.

Flask signs its session cookie with the configured `SECRET_KEY`. Use a generated secret for each environment. The cookie is HttpOnly and SameSite=Lax, defaults to Secure, and uses Flask's browser-session mode with an eight-hour maximum age for the signed cookie. For local HTTP only, set `$env:SESSION_COOKIE_SECURE = "false"` in the terminal running Flask. Keep the default for HTTPS and run deployed instances with debug mode off.

### Public deployment limitations

Login and registration currently have no rate limits. Before public deployment, throttle repeated login attempts and registration bursts to limit password guessing and repeated scrypt work.

Duplicate registration returns HTTP 409, while successful registration redirects. This lets someone check whether an email is registered. If account privacy is required in a public deployment, use a registration flow with indistinguishable responses for new and existing addresses.

### Shared contract for module owners

The request loader reads `session["user_id"]` and fetches the current row from MySQL. In each view, `g.user` is `None` for a guest or a dictionary with `g.user["id"]`, `g.user["display_name"]`, and `g.user["role"]`. Use the database-backed role and the session-backed user ID when authorizing an action.

```python
from flask import g

from app.csrf import csrf_required
from app.modules.accounts.auth import admin_required, login_required
```

`login_required` redirects guests to `accounts.login`. `admin_required` also checks the current database role and returns 403 for a signed-in user who is not an admin. Keep the Blueprint route decorator outermost, then the authorization decorator, then `@csrf_required` for a form-writing handler.

- **Catalogue.** Wrap movie listing, searching, filtering, and detail handlers with `@login_required`. Wrap creation, editing, runtime correction, and deactivation handlers with `@admin_required`. Add `@csrf_required` to every form-writing handler.
- **Social.** For a party join handler, use `@bp.post("/parties/join")`, then `@login_required`, then `@csrf_required`. Inside, use `g.user["id"]` as the joining member. For a host action, also compare that ID with the stored host ID.
- **Activity.** For a watchlist page, use `@bp.get("/watchlist")` and `@login_required`. Query with `g.user["id"]` as the watchlist owner. For progress and other mutations, also apply `@csrf_required` and bind the owner ID in the write query.

For example, a Catalogue admin handler would start with:

```python
@bp.post("/<int:movie_id>/deactivate")
@admin_required
@csrf_required
def deactivate_movie(movie_id):
    # The catalogue module supplies this operation.
    return deactivate_and_redirect(movie_id)
```

Templates can call `csrf_token()` directly. For Python code, the import is `from app.csrf import csrf_token`. Add this field to each POST form:

```html
<input type="hidden" name="csrf_token" value="{{ csrf_token() }}">
```

Keep server-side authorization and CSRF checks even if the template hides the corresponding form. Authentication is shared across modules. Each feature owner still applies the decorators and checks ownership in their own routes.

### Test authentication in a separate database

1. Use a VS Code PowerShell terminal. Prepare an initialized disposable schema such as `couch_potato_test` and verify `couch_app` has CRUD access to it. Use a fresh browser profile or private window to avoid sharing cookies with your regular local app.

   ```powershell
   .\.venv\Scripts\Activate.ps1
   $env:DB_NAME = "couch_potato_test"
   $env:SESSION_COOKIE_SECURE = "false"
   python -m flask --app app routes
   python -m flask --app app run --port 5001
   ```

   The process-level `DB_NAME` takes precedence over the value in `.env`. Keep the remaining connection settings and secret in your private local configuration.

2. Visit `http://127.0.0.1:5001/account/register`. Register a disposable identity such as `auth-demo@example.test` using a new password you use only for testing. Confirm the redirect to sign-in. Run this read-only check in Workbench with the test schema selected:

   ```sql
   SELECT email, display_name, role, password_hash LIKE 'scrypt:%' AS uses_scrypt
   FROM users
   WHERE email = 'auth-demo@example.test';
   ```

   Expect one row with `role = 'user'` and `uses_scrypt = 1`. Try registering again with a differently cased email while signed out. Expect 409 and still one row. Try an invalid email, a short password, or mismatched confirmation and expect validation errors. To confirm role protection, add a hidden `role=admin` field with browser developer tools and register a second disposable identity. Its stored role should still be `user`.
3. Try an incorrect password and an unknown email. Both should display the same error. Sign in using the correct password and an uppercase version of the email. Refresh the home page to verify the name persists. Sign out using the button. Opening `/account/logout` directly should return 405.
4. In browser developer tools, remove or change the hidden CSRF field before submitting each authentication form. Try a non-ASCII token such as `é`, and try submitting an old form left open before signing in or out in another tab. Expect 400 and no account or session change from the invalid submission.
5. In Workbench, change the role of a second disposable test user through an authorized test-only database operation. When a feature owner wires a protected route, verify guest redirect, ordinary-user 403 on admin routes, and admin access. Demote the test user while signed in and confirm the next request returns 403. Deleting an unused disposable account while signed in should make the next request a guest request. No existing module placeholder serves as an admin-only test route.
6. Inspect the local cookie in the browser. Expect HttpOnly and SameSite=Lax. On an HTTPS deployment without the local override, also expect Secure. Stop Flask with Ctrl+C and remove the terminal overrides with `Remove-Item Env:DB_NAME, Env:SESSION_COOKIE_SECURE`.

For a duplicate-registration race, open the registration form in two independent browser sessions and submit the same unused test email from both. Expect one success, one duplicate response, and exactly one row. In the session that got the duplicate response, register a different test email to confirm the failure did not prevent a subsequent registration.

## Profile and favourite genres

Signed-in users can open **Profile** at `/account/profile` to see their email, edit their display name, and save their favourite genres. Clear every checkbox and save to remove all favourites. Both forms use the signed-in user ID and require a CSRF token. A save accepts up to 128 submitted genre values and validates all selected IDs before replacing preferences in one transaction.

The first-login prompt is browser-session based. It uses a temporary registration marker consumed at sign-in, with no durable account-level onboarding marker. **Skip for now** links to the home page and makes no database writes. Users can open Profile at any time, including if they registered in a different browser or lost the session before signing in.

### Activity read contract

From a protected Activity route, import `get_favourite_genre_ids` from `app.modules.accounts.queries` and call `get_favourite_genre_ids(g.user["id"])`. It returns a sorted list of integer IDs from `user_genres`. An empty list means the user has no saved favourites and recommendations can use the popularity fallback. A recommendation query can also join `user_genres` directly, scoped to `g.user["id"]`.

### Test profiles in the separate database

1. Start Flask with the PowerShell commands under **Test authentication in a separate database**. Confirm the terminal points to `couch_potato_test`, and seed that schema if it has no genres.
2. Register a new disposable account and sign in in the same private browser window. Confirm you see the genre prompt. Select **Skip for now**, then open **Profile** and check that no genres are selected. Sign out and back in to check that the prompt is offered only once.
3. Confirm your email is displayed. Save a new display name and check that the navigation updates. Try a blank name and confirm the saved name stays intact.
4. Save two genres, reload, then remove one and save again. Clear both checkboxes and save to remove all favourites. Repeat with a second disposable account and confirm that one account's changes do not appear in the other.
5. Save a valid genre, then edit a checkbox value in browser developer tools to an invalid value such as `-1` and submit it checked. Expect 400 and the original favourite to remain. Repeat after removing the hidden CSRF field. Sign out and visit `/account/profile` to verify the login redirect.

## Database setup

The schema targets MySQL Community Server 8.4.13. Install the schema and its stored procedures before using the database-backed pages.

### Fresh installation

In MySQL Workbench, connect as a local database administrator. Create an empty schema with `utf8mb4`, select it as the default, verify it with `SELECT DATABASE();`, and keep foreign-key checks enabled. Use `couch_potato` for normal use or `couch_potato_test` for a disposable test installation. Install each schema separately.

Run **SQL 01–06 in order, followed by 08**:

1. `sql/01_accounts.sql`
2. `sql/02_catalogue.sql`
3. `sql/03_social.sql`
4. `sql/04_activity.sql`
5. `sql/05_seed_data.sql`
6. `sql/06_dbms_enhancements.sql` using the [DBMS installation checks](#install-the-dbms-enhancement)
7. `sql/08_movie_posters.sql` using the [poster import instructions](#load-posters-for-the-40-seeded-films)

`sql/07_faculty_demo.sql` is a separate demonstration script. It selects `couch_potato_test` and runs sample writes and transaction examples there. Run it separately after the test installation is complete.

Scripts 01–04 create 13 base tables. After 06, expect 14 base tables, one view, three triggers, and two stored procedures. Stop at the first error and inspect what completed before resuming. MySQL commits successful DDL independently, so rerunning the full sequence can encounter objects that already exist.

### Upgrade an existing database

Keep existing tables and data. Skip scripts 01–04 on an initialized schema. Use 05 only if the seed movies or links still need to be loaded. If all DBMS enhancement objects are absent, apply 06 after its preflight. If only some are present, follow the [partial installation recovery instructions](#install-the-dbms-enhancement) and apply only the missing definitions. Run 08 only if the poster mappings still need loading. The two current project databases already have the DBMS enhancements and all 40 poster mappings, so skip both imports on those instances.

### Create the local Flask database account

In a private local MySQL session, connect as an administrator authorized to create users and grant privileges. Run the account creation once per MySQL server:

```sql
CREATE USER 'couch_app'@'localhost' IDENTIFIED BY RANDOM PASSWORD;
SELECT @@GLOBAL.partial_revokes;
```

MySQL displays the generated password to the administrator. Save it as `DB_PASSWORD` in your private `.env` and set `DB_USER=couch_app`. Keep the generated value out of shared terminals, screenshots, SQL files, and Git. If the account already exists, use its existing password and grant only missing privileges.

For MySQL's default `partial_revokes=OFF`, run only the grants for schemas you intend this account to use. The backslashes make the underscores literal in database-level grants. If your server already has `partial_revokes=ON`, omit the backslashes.

```sql
GRANT SELECT, INSERT, UPDATE, DELETE ON `couch\_potato`.* TO 'couch_app'@'localhost';
GRANT SELECT, INSERT, UPDATE, DELETE ON `couch\_potato\_test`.* TO 'couch_app'@'localhost';
```

After installing script 06, grant `EXECUTE` on both Activity procedures in the same schema, using the commands in the [DBMS installation section](#install-the-dbms-enhancement). Keep schema creation, routine creation, and trigger privileges on the installer account. Confirm the MySQL account matched over TCP before starting Flask:

```powershell
mysql.exe --host=127.0.0.1 --port=3306 --user=couch_app --password --database=couch_potato --execute="SELECT DATABASE(), CURRENT_USER(); SHOW GRANTS;"
```

Use `--database=couch_potato_test` for the test schema. Match the account and host in the grants to the account your local connection uses.

### Load the shared development data

On a fresh installation, load the seed after scripts 01–04. On an existing installation, load it only if you need the shared development catalog. Confirm the selected schema is the intended target before importing.

1. In Workbench, select the intended schema as the default. With foreign-key checks enabled, open `sql/05_seed_data.sql` and execute the entire file in the same connection. Use an account with permission to select and insert catalogue data, such as `couch_app` if it has access to that schema.
2. Use a client configured to stop on the first error. If an import stops with the transaction still open, roll it back in that connection before retrying. Run one seed import at a time and avoid catalogue edits during the import.
3. On a fresh schema, confirm that the seed added 40 movies, 13 genres, and six platforms, plus their genre links and 20 sample platform links. Run the seed again and confirm the counts stay the same.

The seed includes eight movies each from Hollywood, Bollywood, Kannada, Tamil, and Telugu cinema. Synopses are original summaries and runtimes can vary by edition. New seed movies have `NULL` TMDB IDs and poster URLs. **Movie-platform availability is illustrative demo data and has not been verified live.** Sample links have no watch URLs.

Sequential reruns look up genres and platforms by name and movies by title and release year. They insert missing rows and links while preserving existing metadata, watch URLs, and user data. If more than one existing movie matches a seed title and year, the script skips links for that pair. The seed creates no accounts or activity records.

### Load posters for the 40 seeded films

Run `sql/08_movie_posters.sql` after the seed movies exist. It only fills missing `movies.tmdb_id` and `movies.poster_url` values where the exact title and year identify one movie and existing values agree with the TMDB mapping. A missing seed row, duplicate title/year, conflicting TMDB ID, or different existing poster is reported and left for review. Existing movie details and all other tables are preserved. Run one import at a time with Catalogue writes paused.

From the repository root in PowerShell, select the intended schema explicitly and verify it first. These examples use the local MySQL client and the test schema. Use the appropriate local account with `SELECT` and `UPDATE` privileges on `movies`. The client prompts for its password.

```powershell
$schema = 'couch_potato_test'
mysql.exe --host=127.0.0.1 --port=3306 --user=couch_app --password "--database=$schema" --execute="SELECT DATABASE();"
```

Only after the result matches the intended schema, run:

```powershell
cmd.exe /d /c "mysql.exe --host=127.0.0.1 --port=3306 --user=couch_app --password --database=$schema < sql\08_movie_posters.sql"
if ($LASTEXITCODE -ne 0) { throw 'Poster import failed.' }
```

The import prints the changed row count and a status for each of the 40 seed entries. An unmodified seeded database should report 40 verified mappings, and a second import should report zero updates. Review any other status before making a manual correction. To populate the normal schema separately, use `$schema = 'couch_potato'` and repeat the same target check. The import needs no TMDB token and does not rerun the DBMS enhancement migration.

The mapping records each film's original language, its TMDB ID, the selected poster's language tag, and its verified TMDB CDN URL. The source for an entry is `https://www.themoviedb.org/movie/<tmdb_id>`. The app's Credits section displays the approved TMDB logo and required notice. To refresh a mapping, use a TMDB developer Read Access Token in the private `.env` under `TMDB_READ_ACCESS_TOKEN`. Load it with `python-dotenv` for authenticated metadata requests, check the title, year, original language, and available poster variants, then verify the resulting HTTPS image before editing the import. Keep the token out of SQL, browser code, logs, and Git.

The app uses one 2:3 poster component across Catalogue, Movie Details, Watchlist, Recommendations, and Social. The hosted posters require internet access. Keep downloaded film artwork out of shared submissions unless separate permissions allow it. The original local artwork appears when a poster is missing or fails to load. See [TMDB's official API and attribution guidance](https://developer.themoviedb.org/docs/faq) and [image URL documentation](https://developer.themoviedb.org/docs/image-basics).

### Choose the database for Flask

Use `couch_potato` for the normal application and `couch_potato_test` for the faculty SQL demonstration, regression tests, and disposable accounts. Confirm that your local app account can connect to the chosen schema and execute both Activity procedures.

Open PowerShell from the repository root with the project virtual environment activated. Set one database name, leave your credentials in your private `.env`, and start a single Flask process.

```powershell
$env:DB_NAME = "couch_potato"
# For the test database, use $env:DB_NAME = "couch_potato_test" instead.
$env:SESSION_COOKIE_SECURE = "false"  # Local HTTP only.
python -m flask --app app run --port 5001
```

With Flask stopped, use the matching `--database=couch_potato` or `--database=couch_potato_test` option in the MySQL client and check `SELECT DATABASE();` before running SQL. Sign in after starting Flask and open Statistics and Recommendations to confirm the procedures are available.

### Install the DBMS enhancement

Run script 06 after 01–05 on a fresh installation, or on an initialized schema where the enhancement objects are absent. The enhancement adds one audit table, one reporting view, three triggers, and two procedures. It contains no data backfill. The migration has no `USE` statement and requires you to select the target schema explicitly.

1. Stop local app writes during installation. In a fresh local MySQL session with an authorized installer account, run the preflight below. Proceed only if the selected schema is the intended `couch_potato` or `couch_potato_test`, foreign-key checks are enabled, strict SQL mode is active, and the progress query returns no rows. Investigate any existing violations using Catalogue's runtime correction workflow before installing the triggers. Take a backup if the schema has data you want to retain.

   ```sql
   SELECT DATABASE(), CURRENT_USER(), @@session.foreign_key_checks, @@session.sql_mode;
   SELECT history.user_id, history.movie_id, history.minutes_watched, movie.runtime_minutes
   FROM watch_history AS history
   JOIN movies AS movie ON movie.id = history.movie_id
   WHERE history.minutes_watched > movie.runtime_minutes;
   ```

2. Check the object inventory below before a first install. If it already contains any of the enhancement objects, follow the recovery instructions instead of running the entire file.
3. From the repository root in PowerShell, use the MySQL 8.4 command-line client. This example uses an authorized local `root` installer and prompts interactively for its password. Use your local installer account if it differs and substitute the full path to `mysql.exe` if it is absent from PATH. Keep the batch client's default stop-on-error behavior.

   ```powershell
   # Set this to the schema verified above, where the enhancement objects are absent.
   $schema = 'couch_potato_test'  # Use 'couch_potato' for the normal application.
   cmd.exe /d /c "mysql.exe --host=127.0.0.1 --port=3306 --user=root --password --database=$schema < sql\06_dbms_enhancements.sql"
   if ($LASTEXITCODE -ne 0) { throw 'Migration stopped. Inspect the object inventory before retrying.' }
   ```

4. Verify the installed objects in the selected local schema. Expect one added base table and one view, three triggers, and two procedures. Use `SHOW CREATE TABLE`, `SHOW CREATE VIEW`, `SHOW CREATE TRIGGER`, and `SHOW CREATE PROCEDURE` to compare any questionable definitions with the migration.

   ```sql
   SELECT DATABASE();
   SELECT TABLE_NAME, TABLE_TYPE
   FROM information_schema.TABLES
   WHERE TABLE_SCHEMA = DATABASE()
     AND TABLE_NAME IN ('watch_party_status_audit', 'catalogue_movie_report');
   SELECT TRIGGER_NAME, ACTION_TIMING, EVENT_MANIPULATION, EVENT_OBJECT_TABLE
   FROM information_schema.TRIGGERS
   WHERE TRIGGER_SCHEMA = DATABASE()
     AND TRIGGER_NAME IN ('watch_history_validate_insert', 'watch_history_validate_update',
                          'watch_parties_audit_status_update');
   SELECT ROUTINE_NAME, ROUTINE_TYPE, SECURITY_TYPE, SQL_DATA_ACCESS
   FROM information_schema.ROUTINES
   WHERE ROUTINE_SCHEMA = DATABASE()
     AND ROUTINE_NAME IN ('get_personal_viewing_statistics', 'get_personal_movie_recommendations');
   ```

5. Grant the application account `EXECUTE` on the two routines in the chosen schema. Retain its existing table access for the invoker-security reads. Verify the account identity using `SELECT CURRENT_USER()` when signed in as that MySQL account, then issue the grants as an authorized grantor. The example assumes the matched account is `'couch_app'@'localhost'`. For a fresh normal installation, use `couch_potato` in both procedure names below.

   ```sql
   GRANT EXECUTE ON PROCEDURE couch_potato_test.get_personal_viewing_statistics TO 'couch_app'@'localhost';
   GRANT EXECUTE ON PROCEDURE couch_potato_test.get_personal_movie_recommendations TO 'couch_app'@'localhost';
   ```

6. Start Flask with `DB_NAME` set to the same schema. Sign in and open Activity's Statistics and Recommendations pages. Both pages call the installed procedures using the signed-in user's ID. Backend database access is shared, so these routines should be invoked through authenticated app routes. SQL users granted direct `EXECUTE` can pass other user IDs and should be trusted for that access.

**Privileges.** The installer needs `CREATE` and `REFERENCES` for the audit table and its foreign key, `CREATE VIEW` and access to the view's referenced columns, `CREATE ROUTINE`, and `TRIGGER` on the subject tables. Triggers run as their definer. Keep that account valid with `TRIGGER`, the required reads of trigger and movie columns, and `INSERT` on the audit table. An authorized administrator may be needed if binary logging restricts trigger creation. This project does not change global MySQL settings. For separate reporting access, grant `SELECT` on the invoker-security view and its underlying tables as appropriate. Keep installer credentials out of Flask.

**Partial installation recovery.** MySQL commits each successful DDL statement independently. Keep the app stopped, read the first error, then inspect the inventory and compare each present object's definition. Correct the cause and execute only the missing definitions in migration order, including the matching `DELIMITER` directives for compound statements. Preserve the audit table and its records. If an existing definition differs, prepare a targeted repair after reviewing dependencies and taking a backup. After recovery, rerun the inventory and application checks. If the upgrade must be backed out, restore the matching application code before removing its procedure dependencies. Handle any audit data separately.

**Runtime correction contract.** Progress triggers validate writes to `watch_history`. They do not fire on a direct runtime update to `movies`. Use Catalogue's runtime correction action. If performing equivalent maintenance in SQL, start a transaction, lock the movie by primary key with `SELECT ... FOR UPDATE`, update its runtime, and clamp only history rows above that runtime before committing. Roll back on any failure. Every progress writer must lock the movie before touching history. A history-first writer can deadlock with runtime correction even though the trigger performs a locking read. Leave inactive progress, zero-minute resets, and the existing host and membership rules in place. No historical timestamps or schedules are migrated.

### Faculty demonstration

Run the read and disposable-transaction examples separately from installation. The script demonstrates INSERT, UPDATE, DELETE, COMMIT and ROLLBACK, two JOIN queries, a correlated genre lookup, an above-average rating subquery, aggregates, GROUP BY, HAVING, and EXPLAIN. It leaves no committed fixture rows. Empty review data can produce no above-average results. Add ratings through disposable test users if you want that query to return rows.

```powershell
cmd.exe /d /c 'mysql.exe --host=127.0.0.1 --port=3306 --user=root --password --database=couch_potato_test < sql\07_faculty_demo.sql'
```

1. Confirm the rollback and commit examples both finish with zero fixture rows, and the DELETE reports one affected row. Compare the EXPLAIN candidate and chosen keys for the active listing, genre membership, and history lookup. A small fixture set can make a scan cheaper.
2. Use two disposable accounts with different favourite genres and viewing histories. Open Statistics and Recommendations for each in Flask. In the test SQL session, set `@demo_user_id` to one disposable user's numeric ID and run the calls below. Compare the results with the pages and repeat for the other account. Include a user with no history or favourite genres, and confirm inactive movies are excluded from recommendations.

   ```sql
   CALL get_personal_viewing_statistics(@demo_user_id);
   CALL get_personal_movie_recommendations(@demo_user_id);
   ```

3. With disposable accounts and titles, save zero minutes and the exact runtime in Activity. Check the `BEFORE INSERT` and `BEFORE UPDATE` triggers separately using an over-runtime SQL write inside a transaction. Lock the movie first and explicitly roll back after each expected `SQLSTATE 45000` error. Correct a runtime through Catalogue and verify only above-limit progress is clamped. Repeat with two connections, one holding the movie lock and one submitting progress, to verify the waiting writer uses the committed runtime. Test a deliberately rolled-back correction and verify both runtime and progress are restored.
4. Create disposable parties through Social. Verify a reschedule produces no audit row, a committed cancellation or completion produces one entry, and an unauthorized change produces none. In a separate SQL transaction on a disposable party, update its status and inspect the audit row, then roll back and verify both state and audit from a fresh connection. Read the audit with `SELECT old_status, new_status, changed_at_utc FROM watch_party_status_audit WHERE party_id = @demo_party_id ORDER BY changed_at_utc, id`. If cleaning up, delete only the disposable party's audit rows before deleting that party, since the audit foreign key restricts deletion.

### Table ownership

- **Accounts** owns `users` and `user_genres`. The catalogue script creates `user_genres` after both `users` and `genres` exist.
- **Catalogue** owns `movies`, `genres`, and `movie_genres`.
- **Social** owns `platforms`, `movie_platforms`, `subscriptions`, `watch_parties`, `party_members`, and the `watch_party_status_audit` table installed by the enhancement.
- **Activity** owns `watchlist`, `watch_history`, and `reviews`.

### Rules enforced by MySQL

The schema enforces required fields, defaults, unique emails and room codes, unique supplied TMDB IDs, and one row per pair in each link or activity table. Checks enforce the role and party status values, positive runtime and party capacity, the room code length, and ratings from 1 to 5.

Foreign keys enforce valid parent IDs and restrict changes to referenced IDs. Hard deletion of a movie is blocked while a watchlist entry, progress record, review, or watch party references it. Hard deletion of a user is blocked while progress, reviews, hosted parties, or party memberships reference the user. Cascades apply to simple links where declared. Deactivating a movie changes its active flag and leaves its related rows intact.

### Rules for the Flask module owners

- **Accounts.** Hash passwords, normalize and validate email, and assign the `user` role on the server during registration. Signed-in users can select their own favourite genres after registration.
- **Catalogue and Activity.** Require an application `admin` for movie management. Use soft deletion and exclude inactive titles from discovery and recommendations. For runtime corrections, lock the movie row, update the runtime, and cap only progress values above the new runtime in the same transaction. Every progress writer must lock that same movie row before validating and writing progress. Roll back the whole operation on failure.
- **Activity.** Read and write watchlists and progress only for the signed-in owner. Validate whole minutes from zero through the current runtime. Derive **Not Started** from an absent row or zero minutes, **In Progress** from positive minutes below runtime, and **Completed** from progress at or above runtime. Normal writes must never exceed runtime. Leave completed titles on the watchlist until manually removed. Allow resets to zero and preserve existing reviews. Lock and check the user's progress row in the same transaction as any review creation or edit, which requires positive progress.
- **Social.** Generate private room codes on the server and retry on a unique-key collision. Create a party only for an active movie and only at a future time. Lock the movie row while checking availability and creating the party, so deactivation and party creation are ordered consistently. Insert the host as a member in the creation transaction. The host counts toward capacity. Existing scheduled parties for inactive movies may proceed.
- **Social joins and status.** Lock the party row first in a transaction before checking or changing membership, capacity, or status. Use current membership reads after acquiring the lock. Reject duplicate joins and joins when the party is full, cancelled, completed, or at or past its scheduled start. Only the host may cancel or reschedule a scheduled party. Any new scheduling time must be in the future. Only the host may mark a scheduled party completed, at or after its start.
- **Recommendations.** Use active movies that match favourite genres. Rank by number of matching genres, then popularity, then movie ID. Popularity counts users with positive progress for that movie. Aggregate the genre matches and viewer counts separately. If the user has no favourites, rank active movies by popularity. Keep individual viewing records private.
- **Shared database access.** Use `app.db.get_db()` and put feature queries in the owning module's `queries.py`. Bind query values separately with MySQL Connector's `%s` placeholders. Configure database sessions to use UTC so timestamp defaults and scheduling comparisons follow the same time standard.

## Catalogue and admin

Sign in to browse, search, filter, and open active movies at `/movies/`. Movie details display platform associations as demo availability and submit **Add to watchlist** to Activity. Social owns writes to platform associations.

Admins can manage active and inactive titles at `/movies/admin/`. The add and edit forms use existing genres. Runtime correction has its own form. Deactivating a title removes it from catalogue discovery and recommendations while preserving its watchlist entries, progress, reviews, platform links, and watch parties.

### Shared movie-row locking

Catalogue locks the movie row by primary key with `SELECT ... FOR UPDATE` before editing its metadata or genres, correcting runtime, or changing active status. Genre edits hold shared locks on selected genre rows until commit. Runtime correction updates the movie and clamps excessive progress in the same transaction.

Activity uses the same movie-first order before checking availability for a watchlist addition, validating progress, or locking a history row to save a review. Social party creation must lock that same movie row before checking that it is active and hold the lock through the party and host-membership insert. Existing parties can proceed after deactivation. Keep checks and writes on the same connection and commit once, or roll back on failure.

### Live catalogue checks

Start Flask with the PowerShell commands under **Test authentication in a separate database** and use disposable accounts in `couch_potato_test`. Use the same authorized test-only admin provisioning process described there.

1. As a normal user, search and filter the seeded catalogue, open a movie, and use **Add to watchlist**. Verify that the admin pages return 403.
2. As an admin, create a movie with two genres. Edit the metadata and change the genres. Submit invalid input and confirm the previously saved data is intact.
3. Record test progress below, at, and above a proposed lower runtime. Correct the runtime and verify that only progress above the new runtime was reduced. Increase the runtime and confirm the recorded minutes stay the same.
4. Deactivate the movie and confirm it disappears from search, direct catalogue details, and recommendations. Verify that existing activity and party records remain. Reactivate the movie and confirm it returns.
5. With two test connections, run a runtime correction concurrently with a progress update for the same movie. Confirm the second writer waits for the movie lock and the final progress never exceeds the committed runtime. Once Social's creation route is integrated, test party creation against deactivation in both lock orders.

## Team workflow

`main` is the stable integration branch. This scaffold is being developed on `feature/project-setup`. After it is merged, branch from `main` for feature work and keep changes in your module folder and corresponding SQL file.
