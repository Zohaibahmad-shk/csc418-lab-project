# CSC418 Lab Project — Automated Microservices Deployment and Monitoring

**LabNotes** — a microservices notes application deployed with a full
DevOps pipeline: Jenkins CI/CD on AWS EC2, Docker images on DockerHub,
Kubernetes on Minikube, and Prometheus + Grafana monitoring.

- Student: **Zohaib Ahmad Tariq — FA23-BCT-054**
- Course: CSC418 DevOps for Cloud Computing, COMSATS University Islamabad
- GitHub: https://github.com/Zohaibahmad-shk/csc418-lab-project
- DockerHub images: `YOUR_DOCKERHUB_USERNAME/csc418-lab-web`,
  `csc418-lab-notes`, `csc418-lab-users`, `csc418-lab-db`
  (replace `YOUR_DOCKERHUB_USERNAME` in `Jenkinsfile` and in the
  `k8s/` manifests with your DockerHub username before the first run)

## Architecture

```
                          +------------------+
  Browser / Locust        |  Jenkins (EC2)   |  GitHub webhook
  (NodePort 30300)        |  pipeline:       |  on push
        |                 |  fetch -> build  +<----------------+
        v                 |  -> test -> push |                 |
  +-----------+           |  -> deploy       |                 |
  | labnotes  |           +--------+---------+                 |
  | -web      |                    | kubectl apply             |
  | (Flask)   |                    v                           |
  +-----+-----+           +------------------+                |
        | HTTP            |  Minikube (EC2)  |                |
        +----> labnotes-api (Flask :8001) ---+                |
        |     labusers-api (Flask :8002) ----+--> labnotes-db  |
        |                                      (Postgres 16,  |
        |                                      PV 1Gi)         |
        |     Prometheus :30090 scrapes /metrics of all three  |
        |     services + cAdvisor; Grafana :30301 shows the    |
        +----> dashboards.                                     |
```

Service contract:

| Service | Port | Talks to | Owns |
|---|---|---|---|
| web (Flask UI + gateway) | 5000 | notes-api, users-api (HTTP) | No state; renders the UI |
| notes-api (Flask REST) | 8001 | PostgreSQL | `note` table (CRUD) |
| users-api (Flask REST) | 8002 | PostgreSQL | `user` table (lookup/validation) |
| db (Postgres 16-alpine) | 5432 | — (PV 1Gi, Retain) | `labnotes` database |

The services are genuinely interdependent: the web frontend lists notes
only through notes-api, and it validates a note's author through
users-api before creating the note. A note with an unknown author is
rejected with an error on the page.

## Repository layout

```
Jenkinsfile                 declarative pipeline, all 8 stages from the brief
locustfile.py               Locust load test (GET /, POST /add, GET /health)
services/
  web/                      Flask UI + gateway (Dockerfile, entrypoint.sh, tests/)
  notes-api/                Flask notes REST API (Dockerfile, entrypoint.sh, tests/)
  users-api/                Flask user service (Dockerfile, entrypoint.sh, tests/)
  db/                       Postgres 16 image + init.sql schema
k8s/                        13 manifests (Deployments, Services, PV, PVC,
                            Secret, 2 HPAs) - numbered in apply order
monitoring/                 Prometheus + Grafana (ConfigMaps, RBAC,
                            Deployments, Services, dashboard JSON)
scripts/
  load-generate.sh          parallel-curl load generator (HPA demo)
  run-functional-tests.sh   Docker-based Selenium test runner
tests/
  test_functional.py        Selenium tests (create/list/delete note, bad author)
  requirements.txt          pytest, selenium, requests, locust
```

## Run the unit tests locally

```bash
python3 -m venv venv
venv/bin/pip install -r tests/requirements.txt
venv/bin/pip install -r services/web/requirements.txt
venv/bin/pip install -r services/notes-api/requirements.txt
venv/bin/pip install -r services/users-api/requirements.txt
(cd services/notes-api && ../../venv/bin/python -m pytest tests/ -v)
(cd services/users-api && ../../venv/bin/python -m pytest tests/ -v)
(cd services/web && ../../venv/bin/python -m pytest tests/ -v)
```

Unit tests use a temporary SQLite database, so no PostgreSQL server is
needed. Database behaviour in production is PostgreSQL (the same
SQLAlchemy models).

## Run the whole stack locally with Docker

```bash
docker network create labnotes
docker run -d --name labnotes-db --network labnotes \
  -e POSTGRES_USER=labnotes -e POSTGRES_PASSWORD=labproject123 \
  -e POSTGRES_DB=labnotes postgres:16-alpine
docker build -t labnotes-api:test services/notes-api
docker build -t labnotes-users:test services/users-api
docker build -t labnotes-web:test services/web
docker run -d --name labnotes-api --network labnotes \
  -e DB_HOST=labnotes-db -e DB_PASSWORD=labproject123 labnotes-api:test
docker run -d --name labnotes-users --network labnotes \
  -e DB_HOST=labnotes-db -e DB_PASSWORD=labproject123 labnotes-users:test
docker run -d --name labnotes-web --network labnotes -p 5000:5000 \
  -e NOTES_API_URL=http://labnotes-api:8001 \
  -e USERS_API_URL=http://labnotes-users:8002 labnotes-web:test
curl http://localhost:5000/health
```

## Jenkins setup on the EC2 host

The pipeline runs on the existing EC2 Jenkins server (Jenkins 2.580.3,
Docker 29.1.3, instance i-07d731270e06161a3). One-time setup:

1. **Plugins** — Manage Jenkins → Plugins: Git, Pipeline, Docker
   Pipeline, JUnit, HTML Publisher.
2. **Job** — New Item → Pipeline, name `csc418-lab-project`,
   Definition: Pipeline script from SCM, SCM: Git,
   Repository URL: https://github.com/Zohaibahmad-shk/csc418-lab-project.git,
   Branch: `*/main`, Script Path: `Jenkinsfile`.
3. **Webhook** — in the GitHub repository: Settings → Webhooks → Add,
   Payload URL: `http://<EC2-PUBLIC-IP>:8080/github-webhook/`,
   Content type: application/json, events: Just the push event.
   (Requires a GitHub personal access token with repo scope stored in
   Jenkins as a username/password credential for the SCM checkout if
   the repository is private; the repository is public.)
4. **DockerHub credential** — Manage Jenkins → Credentials → System →
   Global: username/password credential with ID `dockerhub-credentials`
   (your DockerHub username and a DockerHub access token as password).
5. **DockerHub username** — replace `YOUR_DOCKERHUB_USERNAME` in
   `Jenkinsfile` (environment block) with your DockerHub username.
   The pipeline substitutes the same value into the `k8s/` manifests
   at deploy time, so the manifests stay generic in the repository.
6. **Minikube on the EC2 host** — the pipeline starts Minikube itself
   (`minikube start --driver=docker --memory=4096 --cpus=2`) if it is
   not already running, and enables the metrics-server addon for HPA.

## Pipeline run order

1. **Code Fetch** — checkout from GitHub; prints repository, branch,
   latest commit and workspace listing.
2. **Code Build** — `docker build` for web, notes-api, users-api and db;
   each image is tagged `:BUILD_NUMBER` and `:latest`.
3. **Unit Testing** — pytest for each service (JUnit XML published
   through the JUnit plugin). A failure stops the pipeline here.
4. **Docker Image Creation** — the four images are pushed to DockerHub
   with the `dockerhub-credentials` credential.
5. **Functional Testing** — the services and a Selenium Chrome
   container start in Docker; `tests/test_functional.py` drives the
   real UI (create a note, verify it appears, delete it, reject an
   unknown author). Screenshots are archived on failure.
6. **Kubernetes Deployment** — `kubectl apply` of the Secret, PV, PVC
   and all Deployments/Services/HPAs; rollout waits; then three demos:
   HPA scaling under `scripts/load-generate.sh` load, pod-kill fault
   recovery, and a rolling update to web v2 (different `APP_VERSION`
   badge) with an availability curl loop during the rollout.
7. **Prometheus and Grafana** — monitoring stack applied; Prometheus
   `/-/healthy` and Grafana `/api/health` checked; Locust runs 50 users
   for 2 minutes against the NodePort service; `kubectl top` captured
   before and after.
8. **Cleanup** — 5-minute delay so the application and monitoring can
   be verified, then all Kubernetes resources, monitoring components,
   test containers and test images are deleted.

## Monitoring

- Prometheus: NodePort **30090** (`/-/healthy`, targets page lists
  `labnotes-services`, `kubernetes-pods`, `kubernetes-nodes-cadvisor`).
- Grafana: NodePort **30301**, login `admin` / password from the
  `labnotes-grafana-secret` Secret (example value `labgrafana123`).
  The Prometheus datasource and the **LabNotes - Application and Pod
  Monitoring** dashboard are provisioned automatically.
- Dashboard panels: HTTP request rate by service, response-time p95,
  pod CPU, pod memory, running service instances (`up`), container
  restarts (start-time changes, last 10m). kube-state-metrics is not
  deployed, so replica counts use the Prometheus `up` series and
  restarts use container start-time changes; see the dashboard
  description in `monitoring/grafana-dashboard.json`.
- To edit the dashboard, change `monitoring/grafana-dashboard.json`
  and rebuild its ConfigMap:
  ```bash
  cd monitoring
  python3 - <<'PYEOF'
  import json
  with open("grafana-dashboard.json") as f:
      json.load(f)  # validates the JSON
  with open("grafana-dashboard.yaml", "w") as f:
      f.write("# Grafana dashboard ConfigMap (CSC418 Lab Project)\n")
      f.write("# Generated from grafana-dashboard.json - edit that file, then re-run\n")
      f.write("# the generator snippet in README.md to rebuild this file.\n")
      f.write("apiVersion: v1\nkind: ConfigMap\nmetadata:\n  name: labnotes-grafana-dashboard\n")
      f.write("data:\n  labnotes.json: |\n")
      with open("grafana-dashboard.json") as src:
          for line in src:
              f.write("    " + line)
  PYEOF
  ```

## Notes

- The database password (`labproject123`) and the Grafana admin
  password (`labgrafana123`) in `k8s/11-db-secret.yaml` and
  `monitoring/grafana-secret.yaml` are **example values for this lab
  assignment only**, base64-encoded as Kubernetes requires. They are
  not real credentials.
- `YOUR_DOCKERHUB_USERNAME` is a placeholder, not a real account.
  Replace it before running the pipeline.
- All containers run as the non-root `nobody` user. Files copied into
  the images are made world-readable in the Dockerfiles
  (`chmod -R a+rX /app`) because files copied from a project folder
  can carry restrictive modes that block the `nobody` user.
