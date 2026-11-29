# PHC ReportReady

Voice-first rural report readiness check for Marathi, Hindi, and English.

## Rules
- Work autonomously and keep scope limited to SPEC.md.
- Commit and push after every green stage.
- Create `.gitignore` before the first commit.
- Run `scripts/check_secrets.sh` before every commit.
- Never commit `.env` or real keys.

## Run
- `docker compose up --build -d`
- Open `http://localhost:8080`
- `docker compose run --rm backend pytest`
- `docker compose down -v`

## Stages
1. Foundation and infrastructure
2. Dialogue engine and APIs
3. Patient and staff interfaces
4. Status, documentation, and final validation
