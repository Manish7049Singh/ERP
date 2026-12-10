# Deploy on AWS EC2

These steps assume an EC2 instance with Docker and Docker Compose installed. Run the commands from the repository root on the instance.

```sh
cp .env.production .env.production.local
```

Set `POSTGRES_PASSWORD` and `SECRET_KEY` in `.env.production.local`. A URL-safe value for the database password can be used directly in the Compose connection URL. Set `NEXT_PUBLIC_API_URL` to the backend address reachable by the browser, and set `BACKEND_CORS_ORIGINS` to the deployed frontend origin. Configure your reverse proxy and EC2 security group for those addresses.

```sh
docker compose --env-file .env.production.local up --build -d
docker compose --env-file .env.production.local ps
docker compose --env-file .env.production.local logs --tail 100 backend
```

Check that the frontend loads and the deployed API returns a successful response at `/health`. The backend creates missing tables at startup. Use the same Compose command after updating the checkout or changing build-time frontend settings.

## Back up PostgreSQL

```sh
docker compose --env-file .env.production.local exec -T postgres \
  sh -c 'pg_dump -U "$POSTGRES_USER" "$POSTGRES_DB"' > college_erp.sql
```

Store backups outside the repository. When restoring to a fresh database, use the corresponding PostgreSQL credentials and database name.
