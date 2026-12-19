# Todo API: projet DevOps

API REST de liste de tâches (FastAPI, moins de 150 lignes) avec un cycle DevOps complet : CI/CD, Docker, Kubernetes, observabilité et sécurité.

## Architecture

Code → Git/PR → GitHub Actions (tests, Bandit, build, push) → Docker Hub → Kubernetes (kind) → Prometheus/Grafana → ZAP

## Prérequis

Git, Python 3.12, Docker Desktop, kind, kubectl.

## Lancer en local

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
pytest
uvicorn main:app --reload
```

Documentation interactive : http://localhost:8000/docs

## Docker

```powershell
docker compose up --build
```

- API : http://localhost:8000
- Métriques : http://localhost:8000/metrics
- Prometheus : http://localhost:9090
- Grafana : http://localhost:3000 (admin / admin), dashboard importable depuis `grafana/dashboard.json`

Image publiée : `docker run -p 8000:8000 yasminekhh/todo-api:latest`

## Exemples d'API

```powershell
curl.exe http://localhost:8000/health
curl.exe -X POST http://localhost:8000/todos -H "Content-Type: application/json" -d "{\"title\":\"learn devops\",\"done\":false}"
curl.exe http://localhost:8000/todos
curl.exe http://localhost:8000/todos/1
```

| Méthode | Route | Description |
|---|---|---|
| GET | /health | État du service |
| GET | /metrics | Métriques Prometheus |
| GET / POST | /todos | Lister / créer |
| GET / PUT / DELETE | /todos/{id} | Lire / modifier / supprimer |

## Observabilité

- **Métriques** : `http_requests_total` et `http_request_duration_seconds`, affichées dans Grafana.
- **Logs** : un objet JSON par requête (id, méthode, chemin, statut, durée).
- **Traçage** : en-tête `X-Request-ID` sur chaque réponse et chaque ligne de log.

## CI/CD

`.github/workflows/ci.yml` : tests (pytest), scan SAST (Bandit, rapport en artifact), build Docker, puis push sur Docker Hub depuis `main`.

## Sécurité

- SAST : Bandit dans le pipeline.
- DAST : OWASP ZAP (`zap-api-scan.py`) ; rapports dans `zap-reports/` (avant et après ajout des en-têtes de sécurité).

## Kubernetes

```powershell
kubectl apply -f k8s/
kubectl get pods,svc
kubectl port-forward svc/todo-api 8080:80
```

## Preuves

| Sujet | Capture |
|---|---|
| API (POST 201) | ![](screenshots/api-post-201.png) |
| Métriques | ![](screenshots/metrics-endpoint.png) |
| Logs JSON | ![](screenshots/json-logs.png) |
| Prometheus targets | ![](screenshots/prometheus-targets-up.png) |
| CI verte | ![](screenshots/ci-pipeline-green.png) |
| Docker Hub | ![](screenshots/dockerhub-repo.png) |
| Kubernetes pods | ![](screenshots/k8s-pods-svc.png) |
| ZAP avant/après | ![](screenshots/zap-before-after.png) |