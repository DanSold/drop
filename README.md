# DROP

A Dutch-language online store for individual clothing items, built with FastAPI, SQLAlchemy, and PostgreSQL.

## Implemented Features

### Storefront

- Browse a paginated catalog and open individual product pages.
- Filter by category, condition, size, and minimum or maximum price, and sort the results.

### Accounts and Checkout

- Register, sign in, and sign out through the web interface. A JSON authentication API also supports registration, login, logout, and retrieving the current user.
- Check out one available item at a time as a signed-in customer. The checkout form validates contact and address details and collects shipping and payment selections.
- Choose PostNL delivery (€4.95) or free pickup. Orders store the purchase price and shipping charge; the item is marked sold when the order is committed. A database row lock prevents simultaneous checkouts from buying the same item.
- View order confirmation and order history. Customers can access only their own orders.

### Administration

- View inventory totals and counts of available and sold items.
- Create and edit listings with category, size, condition, price, material, description, and product photos. Upload photos when creating a listing and optionally replace them when editing.
- Delete unsold listings and their photos. Sold listings are retained because they belong to orders.
- Browse all orders, filter by status, view order details and counts, and advance fulfillment one step at a time: Paid → Shipped → Delivered.
- Create an administrator account from the command line. Management pages require the administrator role; checkout and customer order pages require a customer account.

### Application Operations

- Check database connectivity through `/health` and explore the JSON API through Swagger UI at `/docs`.
- Apply database schema changes through Alembic. The Docker setup applies existing migrations on startup.

## Project Scope

Checkout is for one item at a time, not a multi-item cart. The application records payment selections and sets new orders to `Paid` locally; that status does not mean an external payment gateway has processed a payment. Likewise, the fulfillment statuses are updated by an administrator, not by a carrier integration.

## Running with Docker

Requirements: Git, Docker, and Docker Compose v2.

```bash
git clone https://github.com/DanSold/drop.git
cd drop
cp .env.example .env
```

Set `POSTGRES_PASSWORD` and `SECRET_KEY` in `.env`. Use `POSTGRES_HOST=db`, `POSTGRES_PORT=5432`, and `COOKIE_SECURE=false` for local HTTP in Compose. Do not commit `.env`.

```bash
docker compose up --build
```

Open <http://127.0.0.1:8000/>. The `web` container waits for PostgreSQL, applies `alembic upgrade head`, then starts Uvicorn with auto-reload. Press `Ctrl+C` to stop the services and run `docker compose down` to remove the containers while keeping database data.

## Local Setup (without Docker for the application)

Use Python 3.12 to match the Docker image. PostgreSQL still runs in Docker. Stop the full Compose stack first so its web service does not occupy port 8000.

1. Create a virtual environment and activate it:

   macOS / Linux:
   ```bash
   python3.12 -m venv .venv
   source .venv/bin/activate
   ```

   Windows PowerShell:
   ```powershell
   py -3.12 -m venv .venv
   .\.venv\Scripts\Activate.ps1
   ```

2. Install dependencies from the repository root:

   ```bash
   python -m pip install -r requirements.txt
   ```

3. Prepare `.env` as above, but set `POSTGRES_HOST=127.0.0.1` and `POSTGRES_PORT=5432` so the Python process uses the database port published on the host. Change the host back to `db` before running the full stack in Compose.
4. Start PostgreSQL, confirm it is healthy, and start the application:

   ```bash
   docker compose up -d db
   docker compose ps
   python -m alembic upgrade head
   python -m uvicorn app.main:app --reload
   ```

5. Open <http://127.0.0.1:8000/> and check connectivity with `curl --fail http://127.0.0.1:8000/health`. The expected response is `{"status":"ok","database":"ok"}`.

## Configuration

| Variable | Example value | Purpose |
| --- | --- | --- |
| `POSTGRES_USER` | `drop` | PostgreSQL user |
| `POSTGRES_PASSWORD` | Placeholder | PostgreSQL password; replace before starting |
| `POSTGRES_DB` | `drop` | Database name |
| `POSTGRES_HOST` | `db` | Database service name on the Compose network |
| `POSTGRES_PORT` | `5432` | PostgreSQL port |
| `DEBUG` | `true` | Debug mode |
| `SECRET_KEY` | Placeholder | Application secret; use a long, random value |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | `1440` | Access token lifetime in minutes |
| `COOKIE_SECURE` | `false` | Cookie `Secure` flag; enable when serving over HTTPS |

The supplied Compose file targets local development: it mounts the source tree, enables Uvicorn reload, and publishes the PostgreSQL port on the host. Before a public deployment, disable debug mode and reload, configure HTTPS and secure cookies, and avoid publishing the database port unless required.

## Database Migrations

Alembic is already configured; do not run `alembic init`. With the virtual environment active and PostgreSQL running, use:

```bash
python -m alembic current
python -m alembic heads
python -m alembic check
python -m alembic upgrade head
```

After changing a database model, generate a migration with `python -m alembic revision --autogenerate -m "describe schema change"`, review it in `migrations/versions/`, then apply and commit it with the model changes. To run these commands inside the running `web` service, prefix them with `docker compose exec web`.

## Pages and Routes

| Route | Description |
| --- | --- |
| `GET /`, `GET /product/{product_id}` | Public catalog and product details |
| `GET /registreren`, `POST /registreren` | Customer registration |
| `GET /inloggen`, `POST /inloggen`, `POST /uitloggen` | Sign in and sign out |
| `GET /afrekenen/{product_id}`, `POST /afrekenen/{product_id}` | Customer checkout |
| `GET /bestellingen`, `GET /bestellingen/{order_id}` | Customer order history and confirmation |
| `GET /beheer` | Admin inventory overview |
| `GET` / `POST /beheer/nieuw` | Create a listing |
| `GET` / `POST /beheer/{product_id}/bewerken` | Edit a listing |
| `GET` / `POST /beheer/{product_id}/verwijderen` | Confirm and delete an unsold listing |
| `GET /beheer/bestellingen`, `GET /beheer/bestellingen/{order_id}` | Admin order list and details |
| `POST /beheer/bestellingen/{order_id}/status` | Advance order status |
| `POST /api/auth/register`, `POST /api/auth/login`, `POST /api/auth/logout`, `GET /api/auth/me` | JSON authentication API |
| `GET /health`, `GET /docs` | Database connectivity check and Swagger UI |

## Creating an Administrator

```bash
docker compose exec web python -m app.scripts.create_admin
```

For the local Python setup, run `python -m app.scripts.create_admin` instead. Enter an unused email address, full name, and password, then sign in and open `/beheer`.

## Developer Workflow

1. Create a branch with `git switch -c feature/short-description` and start the services using the quick-start commands above.
2. Edit the source on the host. Compose mounts the repository at `/code`; Uvicorn reloads when watched Python files change. If a change is not picked up, run `docker compose restart web`. If you change `requirements.txt` or the `Dockerfile`, rebuild with `docker compose up --build -d`.
3. Put HTTP handlers in `app/web/` or `app/api/`, business logic in `app/services/`, and data validation in `app/schemas/`. When adding a router, check that it is registered in `app/main.py`. For database model changes, follow the migration workflow above and commit the migration with the model changes.
4. Check `docker compose ps`, run `curl --fail http://localhost:8000/health`, and exercise the behavior you changed. For HTML changes, check the page in a browser; for API changes, use `/docs` where applicable. For authentication or admin changes, verify both an authorized request and a request that should be denied. The health endpoint alone does not validate these flows.
5. Review `git status --short` and `git diff` before committing. Keep secrets and local configuration out of the commit. In the pull request, summarize the change, list the checks you ran, and call out any migration or configuration changes.

## Inspecting the Local Database

```sh
docker compose exec db sh
psql -U "$POSTGRES_USER" -d "$POSTGRES_DB"
```

In `psql`, use `\dt` to list tables, `\d table_name` to inspect a table, and `\q` to quit. Run `exit` to leave the container shell.

### Resetting the Local Database

`docker compose down -v` permanently deletes the PostgreSQL data volume. Use it only to reset a disposable local database. Restart the full stack to reapply migrations automatically, or restart `db` and run `python -m alembic upgrade head` if running the app locally. Use `docker compose down` without `-v` to preserve the data.
