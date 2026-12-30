# Assignment Submission Portal — Containerised CI with Jenkins and Docker

**Student:** Ruhma  
**Registration No.:** FA23-BAI-035  
**Course:** CSC418 DevOps — Lab Final Examination  
**GitHub Repository:** https://github.com/rumma12345/devops-assignment-3

---

## Overview

The Assignment Submission Portal is a Python/Flask web application containerised with Docker and Docker Compose and automated through a declarative Jenkins Pipeline (`Jenkinsfile`). Submissions are stored atomically in `$DATA_DIR/submissions.json` backed by a named Docker volume (`ruhma_portal_data`) so data survives container restarts, removals, and upgrades.

---

## Task 1: Application Preparation

- Reads `DATA_DIR` (default `./data`, `/data` inside containers) and `PORT` (default `5000`) from environment variables.
- Listens on `0.0.0.0` so the portal is reachable from outside a container.
- Exposes `GET /health` returning `{"status": "ok", "service": "assignment-submission-portal"}` with HTTP `200`.
- `tests/test_portal.py` uses `tmp_path` and `monkeypatch.setenv("DATA_DIR", str(tmp_path))` so tests never write to the portal's real data.

Run tests locally:
```bash
python -m pytest -v
```

---

## Task 2: Dockerfile Method

Build the image:
```bash
docker build -t ruhma-assignment-portal:v1 .
```

Run automated tests inside a container from the built image:
```bash
docker run --rm ruhma-assignment-portal:v1 pytest -v
```

Start the portal with a published port and named volume:
```bash
docker run -d --name portal-v1 -p 5000:5000 -v ruhma_portal_data:/data ruhma-assignment-portal:v1
```

Prove persistence across container removal:
```bash
docker rm -f portal-v1
docker run -d --name portal-v2 -p 5000:5000 -v ruhma_portal_data:/data ruhma-assignment-portal:v1
```

---

## Task 3: Docker Compose Method

Start the portal (builds from `Dockerfile`, attaches named volume `ruhma_portal_data`, publishes port `5000`, and enables healthcheck):
```bash
docker compose up -d --build portal
```

Run automated tests inside the Compose `test` service:
```bash
docker compose run --rm test
```

Verify persistence across `docker compose down` and `docker compose up -d`:
```bash
docker compose down
docker compose up -d portal
```

> **What does `docker compose down -v` do?**  
> Adding `-v` removes the named volume (`ruhma_portal_data`) declared in `compose.yaml` along with the containers and network, permanently deleting all saved submissions. Without `-v`, `docker compose down` stops and removes containers and networks while preserving `ruhma_portal_data`.

Inspect the volume:
```bash
docker volume ls
docker volume inspect ruhma_portal_data
```

---

## Task 4 & 5: Jenkins Pipeline & GitHub Webhook

- Jenkins job: `assignment-submission-portal` (Pipeline script from SCM, `main` branch, `Jenkinsfile`).
- Triggered automatically on every `git push` via GitHub webhook (`https://public-squids-clap-qb4c.loca.lt/github-webhook/`).
- Stages in `Jenkinsfile`:
  1. **Docker Check:** Prints `docker version` and `docker compose version`.
  2. **Build:** Builds `ruhma-assignment-portal:${BUILD_NUMBER}` (and `:${GIT_SHA}`, `:latest`).
  3. **Test with Docker:** Runs `pytest -v --junitxml=/tmp/test-results.xml` via `docker run`, copies the JUnit XML, and removes the temporary container.
  4. **Test with Compose:** Runs `docker compose -p portal-test-${BUILD_NUMBER} -f compose.yaml run --rm test` and cleans up temporary resources.
  5. **Deploy:** Runs only if both test stages pass; updates `ruhma-assignment-portal` via Docker Compose attached to `ruhma_portal_data`.
  6. **Health Check (Bonus):** Waits until `ruhma-assignment-portal` reports `healthy` and responds HTTP `200` on `/health`.

---

## Task 6: Demonstrated Workflow & Evidence

| Build | Commit | Result | Behaviour Verified |
|---|---|---|---|
| **#2** | `5685024` | `SUCCESS` | Automatic webhook trigger, all tests passed, portal deployed & healthy |
| **#3** | `204123b` | `FAILURE` | Deliberate URL validation defect -> `Test with Docker` failed, `Deploy` skipped, saved submissions preserved |
| **#4** | `6b793b1` | `SUCCESS` | Defect fixed -> all tests passed, portal redeployed, saved submissions still intact |

### Screenshots

- **Portal Persistence (Task 2 & 3):** [01-portal-persistence.png](screenshots/01-portal-persistence.png)
- **GitHub Webhook Delivery (200 OK):** [02-github-webhook-delivery.png](screenshots/02-github-webhook-delivery.png)
- **Jenkins Pipeline Overview & Build History:** [03-jenkins-pipeline-overview.png](screenshots/03-jenkins-pipeline-overview.png)
- **Jenkins Failing Build (#3 — Defect Pushed, Deploy Skipped):** [04-jenkins-failing-build-3.png](screenshots/04-jenkins-failing-build-3.png)
- **Jenkins Corrected Passing Build (#4):** [05-jenkins-passing-build-4.png](screenshots/05-jenkins-passing-build-4.png)
- **Jenkins Build #4 Console (Deploy & Health Check):** [05b-jenkins-build-4-console.png](screenshots/05b-jenkins-build-4-console.png)
- **Final Deployed Portal (Persisted Submissions Intact):** [06-portal-final-persisted.png](screenshots/06-portal-final-persisted.png)
