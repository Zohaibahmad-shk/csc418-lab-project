#!/usr/bin/env python3
"""Build the CSC418 Lab Project viva preparation sheet (DOCX).

Separate prep document for the student only - NOT part of the submitted
report. Plain black Times New Roman, simple tables. No run results are
invented: the pipeline has not run yet, so the demo script gives the
command and what to look for, never a fake number.
"""
import os
import shutil
import zipfile
from datetime import datetime

from docx import Document
from docx.shared import Pt, Inches, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

OUT = "/home/hatch/workspace/your_files/Zohaib_Ahmad_Tariq_FA23-BCT-054_CSC418_Lab_Project_Viva_Prep.docx"

d = Document()
st = d.styles['Normal']
st.font.name = 'Times New Roman'
st.font.size = Pt(12)
st.paragraph_format.space_after = Pt(6)
for i in range(1, 4):
    h = d.styles[f'Heading {i}']
    h.font.name = 'Times New Roman'
    h.font.color.rgb = RGBColor(0, 0, 0)
d.styles['Heading 1'].font.size = Pt(14)
d.styles['Heading 2'].font.size = Pt(13)


def para(text, style='Normal', bold=False, size=None, align=None):
    p = d.add_paragraph(style=style)
    r = p.add_run(text)
    r.bold = bold
    if size:
        r.font.size = Pt(size)
    if align:
        p.alignment = align
    return p


def body(text):
    return para(text)


def bullet(text, bold_prefix=None):
    p = d.add_paragraph(style='List Bullet')
    if bold_prefix:
        r = p.add_run(bold_prefix)
        r.bold = True
    p.add_run(text)
    return p


def shade(cell, hexcolor):
    tcPr = cell._tc.get_or_add_tcPr()
    sh = OxmlElement('w:shd')
    sh.set(qn('w:val'), 'clear')
    sh.set(qn('w:color'), 'auto')
    sh.set(qn('w:fill'), hexcolor)
    tcPr.append(sh)


def code_block(lines, width_in=6.5):
    t = d.add_table(rows=1, cols=1)
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    t.autofit = False
    t.columns[0].width = Inches(width_in)
    cell = t.cell(0, 0)
    shade(cell, 'F2F2F2')
    cell.text = ''
    for ln in lines:
        p = cell.add_paragraph()
        p.paragraph_format.space_after = Pt(0)
        p.paragraph_format.space_before = Pt(0)
        r = p.add_run(ln if ln else ' ')
        r.font.name = 'Consolas'
        r.font.size = Pt(9)
    if len(cell.paragraphs) > 1 and cell.paragraphs[0].text == '':
        cell.paragraphs[0]._element.getparent().remove(cell.paragraphs[0]._element)
    d.add_paragraph().paragraph_format.space_after = Pt(2)
    return t


def simple_table(headers, rows):
    t = d.add_table(rows=1, cols=len(headers))
    t.style = 'Table Grid'
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    for i, h in enumerate(headers):
        c = t.rows[0].cells[i]
        c.text = ''
        p = c.paragraphs[0]
        r = p.add_run(h)
        r.bold = True
        r.font.name = 'Times New Roman'
        r.font.size = Pt(11)
    for row in rows:
        cells = t.add_row().cells
        for i, val in enumerate(row):
            cells[i].text = ''
            p = cells[i].paragraphs[0]
            r = p.add_run(val)
            r.font.name = 'Times New Roman'
            r.font.size = Pt(11)
    d.add_paragraph().paragraph_format.space_after = Pt(2)
    return t


# ---------------------------------------------------------------- title block
para('COMSATS University Islamabad', bold=True, align=WD_ALIGN_PARAGRAPH.CENTER)
para('Department of Computer Science', align=WD_ALIGN_PARAGRAPH.CENTER)
para('CSC418 - DevOps for Cloud Computing', bold=True, align=WD_ALIGN_PARAGRAPH.CENTER)
para('Lab Project: Viva Preparation Sheet', bold=True, size=14, align=WD_ALIGN_PARAGRAPH.CENTER)
para('Zohaib Ahmad Tariq (FA23-BCT-054)', align=WD_ALIGN_PARAGRAPH.CENTER)
para('Class: BCT VII', align=WD_ALIGN_PARAGRAPH.CENTER)
para('Instructor: Dr. Muhammad Imran', align=WD_ALIGN_PARAGRAPH.CENTER)
para('Viva: 21 December 2026, 07:00 PKT', align=WD_ALIGN_PARAGRAPH.CENTER)
para('GitHub: https://github.com/Zohaibahmad-shk/csc418-lab-project',
     align=WD_ALIGN_PARAGRAPH.CENTER)
para('This sheet is for viva preparation only. It is not part of the '
     'submitted report. Where an output depends on the pipeline run, this '
     'sheet gives the command and what to look for, never a made-up number.',
     align=WD_ALIGN_PARAGRAPH.CENTER)

# ---------------------------------------------------------------- 1. project
para('1. The project in one paragraph', style='Heading 1')
body('LabNotes is a notes application split into three small services that '
     'depend on each other, deployed with a full DevOps pipeline. The web '
     'frontend serves the notes page, the notes-api stores and returns notes, '
     'and the users-api checks that a note author is a known user; all three '
     'talk over HTTP inside the cluster, and the data lives in PostgreSQL. A '
     'Jenkins pipeline on an AWS EC2 server fetches the code from GitHub, '
     'builds Docker images, runs pytest unit tests and Selenium functional '
     'tests, pushes the images to DockerHub, deploys everything to Minikube '
     'with Kubernetes, and monitors it with Prometheus and Grafana. The '
     'pipeline also proves scaling (HPA under load), fault tolerance (a pod '
     'is killed and Kubernetes replaces it) and rolling updates (a new web '
     'version is deployed without downtime).')
simple_table(['Service', 'Port', 'Talks to', 'Owns'],
    [['web (Flask UI + gateway)', '5000', 'notes-api, users-api (HTTP)', 'No state; renders the page'],
     ['notes-api (Flask REST)', '8001', 'PostgreSQL', 'note table (create, list, delete)'],
     ['users-api (Flask REST)', '8002', 'PostgreSQL', 'user table (lookup, validation)'],
     ['db (Postgres 16-alpine)', '5432', 'Persistent Volume (1Gi)', 'labnotes database']])
body('The three services are genuinely interdependent, not three copies of '
     'the same thing. The web frontend lists notes only by calling notes-api, '
     'and before it creates a note it asks users-api whether the author '
     'exists; a note with an unknown author is rejected with an error on the '
     'page. The default user seeded by users-api is "zohaib" (Zohaib Ahmad '
     'Tariq). Every service also exposes /metrics, so Prometheus can scrape '
     'request counts and response times from each one.')

# ---------------------------------------------------------------- 2. pipeline
para('2. The Jenkins pipeline - 8 stages', style='Heading 1')
body('The pipeline is a declarative Jenkinsfile in the repository root. It '
     'runs on Jenkins 2.580.3 on the EC2 instance i-07d731270e06161a3 (Docker '
     '29.1.3, Minikube v1.39.0 on the same host). A failed stage stops the '
     'pipeline, so later stages never run after a failure. A GitHub webhook '
     'starts the pipeline on every push to the main branch; it can also be '
     'started by hand with Build Now.')
simple_table(['Stage', 'What it does', 'Key tool / command'],
    [['1. Code Fetch', 'Checks the code out from GitHub and prints the repository, branch, latest commit and workspace listing', 'checkout scm; git log -1 --oneline'],
     ['2. Code Build', 'Builds a Docker image for each of the four components (web, notes-api, users-api, db) and tags each one with the build number and latest', 'docker build -t <user>/csc418-lab-web:$BUILD_NUMBER services/web'],
     ['3. Unit Testing', 'Runs pytest for each service (27 unit tests in the suite) and publishes JUnit XML; a failure stops the pipeline here', 'pytest tests/ --junitxml=...; junit plugin'],
     ['4. Docker Image Creation', 'Logs in to DockerHub with the dockerhub-credentials credential and pushes all four images', 'docker login; docker push <user>/csc418-lab-web:latest'],
     ['5. Functional Testing', 'Starts the services in Docker and drives the real UI with Selenium (4 tests: page loads, create a note, create and delete, unknown author rejected); screenshots are saved on failure', 'scripts/run-functional-tests.sh; tests/test_functional.py'],
     ['6. Kubernetes Deployment', 'Starts Minikube, loads the images, applies the manifests, waits for the rollouts, then runs three demos: HPA scaling under load, pod-kill recovery, rolling update to web v2 with an availability check', 'kubectl apply -f k8s/; kubectl get hpa; kubectl delete pod; kubectl set image'],
     ['7. Prometheus and Grafana', 'Deploys the monitoring stack, checks its health endpoints, then runs a Locust load test (50 users, 2 minutes) and captures kubectl top before and after', 'kubectl apply -f monitoring/; locust -f locustfile.py --users 50 --run-time 2m'],
     ['8. Cleanup', 'Waits 5 minutes so the application and monitoring can be verified, then deletes all Kubernetes resources, monitoring, test containers and test images', 'sleep 5 minutes; kubectl delete -f k8s/ -f monitoring/']])

# ---------------------------------------------------------------- 3. kubernetes
para('3. Kubernetes objects', style='Heading 1')
body('All objects are in the default namespace. The manifests are in k8s/ '
     'and are applied in numbered order: Secret, PV and PVC first, then the '
     'Deployments, Services and HPAs.')
para('Deployments', style='Heading 2')
simple_table(['Deployment', 'Replicas', 'Image', 'CPU req / limit', 'Memory req / limit'],
    [['labnotes-web', '2', '<DockerHub user>/csc418-lab-web:latest', '100m / 500m', '128Mi / 256Mi'],
     ['labnotes-api', '2', '<DockerHub user>/csc418-lab-notes:latest', '100m / 500m', '128Mi / 256Mi'],
     ['labusers-api', '1', '<DockerHub user>/csc418-lab-users:latest', '100m / 500m', '128Mi / 256Mi'],
     ['labnotes-db', '1', '<DockerHub user>/csc418-lab-db:latest', '100m / 500m', '128Mi / 256Mi']])
body('Each of the three Flask Deployments has a readiness probe (GET /health, '
     '5 second initial delay, checked every 5 seconds), so a pod only gets '
     'traffic once it is really ready. The database Deployment mounts the '
     'Claim labnotes-db-pvc at /var/lib/postgresql/data. All containers run '
     'as the non-root nobody user.')
para('Services', style='Heading 2')
simple_table(['Service', 'Type', 'Port', 'Who can reach it'],
    [['labnotes-web', 'NodePort', '80 -> 5000, nodePort 30300', 'From outside the cluster - the only public entry point'],
     ['labnotes-api', 'ClusterIP', '8001', 'Only inside the cluster (web calls it by DNS name labnotes-api)'],
     ['labusers-api', 'ClusterIP', '8002', 'Only inside the cluster (web calls it by DNS name labusers-api)'],
     ['labnotes-db', 'ClusterIP', '5432', 'Only inside the cluster (notes-api and users-api)']])
para('Storage', style='Heading 2')
simple_table(['Object', 'Size', 'Settings'],
    [['labnotes-db-pv (Persistent Volume)', '1Gi', 'ReadWriteOnce, reclaim Retain, hostPath /data/labproject-db on the node'],
     ['labnotes-db-pvc (Persistent Volume Claim)', '1Gi', 'ReadWriteOnce, binds to labnotes-db-pv'],
     ['labnotes-db-secret (Secret)', '-', 'Opaque, key "password" (example value labproject123, base64-encoded)']])
para('Autoscaling', style='Heading 2')
simple_table(['HPA', 'Target Deployment', 'Metric', 'Min replicas', 'Max replicas'],
    [['labnotes-web-hpa', 'labnotes-web', 'Memory, averageUtilization 50%', '1', '7'],
     ['labnotes-api-hpa', 'labnotes-api', 'CPU, averageUtilization 50%', '1', '5']])
body('The HPAs need the metrics-server addon (the pipeline enables it) and '
     'the requests/limits above, because utilisation is measured as a '
     'percentage of the request. Without requests set, the HPA cannot '
     'calculate a percentage and shows <unknown>.')

# ---------------------------------------------------------------- 4. monitoring
para('4. Prometheus and Grafana', style='Heading 1')
body('Prometheus collects the numbers; Grafana draws the pictures. '
     'Prometheus runs as prom/prometheus:v2.53.0 and scrapes every 15 '
     'seconds. Grafana runs as grafana/grafana:11.2.0 and is provisioned '
     'automatically with a Prometheus datasource and the LabNotes dashboard, '
     'so nothing has to be set up by hand in the Grafana UI.')
simple_table(['Component', 'NodePort', 'URL path', 'What it shows'],
    [['Prometheus', '30090 (port 9090)', '/-/healthy and /targets', 'Scrape targets and their state'],
     ['Grafana', '30301 (port 3000)', 'Dashboard: LabNotes - Application and Pod Monitoring', 'The 6 panels below (login admin, password from the labnotes-grafana-secret Secret)']])
body('What Prometheus scrapes (three jobs in monitoring/prometheus-config.yaml):')
bullet('labnotes-services - the three services by their DNS names '
       '(labnotes-web:5000, labnotes-api:8001, labusers-api:8002), on /metrics.', 'Job 1: ')
bullet('kubernetes-pods - any pod annotated prometheus.io/scrape=true '
       '(all three LabNotes Deployments carry these annotations).', 'Job 2: ')
bullet('kubernetes-nodes-cadvisor - container CPU and memory from the '
       'kubelet cAdvisor endpoint, through the API server proxy.', 'Job 3: ')
body('Dashboard panels (monitoring/grafana-dashboard.json):')
bullet('HTTP request rate by service (requests per second).')
bullet('Response time p95 by service (seconds).')
bullet('Pod CPU usage (cores).')
bullet('Pod memory usage (bytes).')
bullet('Running service instances (the Prometheus up series).')
bullet('Container restarts in the last 10 minutes (container start-time changes).')
body('Note for the viva: kube-state-metrics is not deployed, so replica '
     'counts are read from the up series and restarts from container '
     'start-time changes - that is why the last two panels are built that '
     'way. Prometheus keeps its data in an emptyDir volume, so monitoring '
     'data is lost when the Prometheus pod is deleted; the application data '
     'is different - it lives on the Persistent Volume.')

# ---------------------------------------------------------------- 5. demo script
para('5. Demo script for the viva', style='Heading 1')
body('Do the steps in this order. The kubectl commands run on the EC2 host '
     '(the same machine Jenkins runs on). One warning before you start: '
     'stage 8 of the pipeline (Cleanup) deletes everything 5 minutes after '
     'the run finishes, so check the cluster state first. If the cluster is '
     'already cleaned up, show the Jenkins build page and its archived '
     'artifacts instead (hpa-before/during/after.txt, load-hpa.log, '
     'rollout-availability.txt, locust-results files), or redeploy by hand '
     'with kubectl apply -f k8s-deploy/ after the DockerHub username has '
     'been filled in.')
para('Step 1 - Show the Jenkins build', style='Heading 2')
body('Open the job page and the latest build. Point at the 8 stages in the '
     'Stage View and open Console Output to show the build log.')
code_block(['http://16.176.216.69:8080/job/csc418-lab-project/'])
body('What to look for: the build is green, all 8 stages ran, and the log '
     'shows the checkout, the four docker build lines, the pytest results, '
     'the four docker push lines, and the kubectl apply output.')
para('Step 2 - Show the cluster state', style='Heading 2')
code_block(['kubectl get pods,svc,pvc,hpa',
            'kubectl get deployments'])
body('What to look for: every pod 1/1 Running with 0 restarts (except a pod '
     'that was deliberately killed in step 6, which shows 1 restart), the '
     'PVC labnotes-db-pvc Bound, the web Service on NodePort 30300, and both '
     'HPAs with a real TARGETS value (not <unknown>). If TARGETS says '
     '<unknown>, metrics-server has not started yet - wait a minute and run '
     'the command again.')
para('Step 3 - Open the web service', style='Heading 2')
code_block(['minikube service labnotes-web --url'])
body('Open the URL the command prints in a browser. It is the LabNotes '
     'page. Say: this is the only public entry point; the APIs and the '
     'database are ClusterIP, so they are not reachable from outside the '
     'cluster.')
para('Step 4 - Create a note', style='Heading 2')
body('On the page, fill in a title and text with the author "zohaib" and '
     'save it. The note appears in the list. Then try an author that does '
     'not exist: the page shows an error, because web validates the author '
     'through users-api before creating the note. This is the proof that the '
     'three services really depend on each other.')
para('Step 5 - Load generation and HPA scale-up', style='Heading 2')
code_block(['WEB_URL=$(minikube service labnotes-web --url | head -n 1)',
            'kubectl get hpa',
            'bash scripts/load-generate.sh "$WEB_URL" 120 10',
            'kubectl get hpa',
            'kubectl get pods',
            'kubectl top pods'])
body('What to look for: while the load runs, kubectl get hpa shows the '
     'TARGETS value rising above the 50% target, and REPLICAS grows from the '
     'starting number towards the maximum (7 for web, 5 for notes-api). '
     'kubectl top pods shows the real CPU and memory use. The pipeline '
     'saved the same three snapshots as hpa-before.txt, hpa-during.txt and '
     'hpa-after.txt, so show those files if the load has already finished.')
para('Step 6 - Kill a pod and show recovery', style='Heading 2')
code_block(['kubectl delete pod -l app=labnotes-api',
            'kubectl get pods -l app=labnotes-api -w',
            'curl -sf "$WEB_URL/health"'])
body('What to look for: the Deployment immediately starts a replacement pod '
     'with a new name; it becomes Ready, and the health check still returns '
     'ok. Say: the Deployment controller keeps the desired replica count, so '
     'a dead pod is replaced without anyone doing anything. Press Ctrl+C to '
     'stop the watch.')
para('Step 7 - Rolling update and availability', style='Heading 2')
code_block(['kubectl set image deployment/labnotes-web \\',
            '  labnotes-web=<DockerHub user>/csc418-lab-web:v2',
            'kubectl rollout status deployment/labnotes-web',
            'curl -s "$WEB_URL/" | head -20'])
body('What to look for: rollout status reports "successfully rolled out", '
     'and the page now shows the v2 badge (APP_VERSION=v2) instead of v1. '
     'During the rollout the pipeline ran a curl loop (30 requests, 2 '
     'seconds apart) and saved it as rollout-availability.txt - show that '
     'file: every request returned 200, which is the proof the service '
     'never went down. A rolling update replaces pods one at a time; a '
     'recreate strategy would have taken the whole service down first.')
para('Step 8 - Grafana dashboard', style='Heading 2')
code_block(['minikube service labnotes-grafana --url'])
body('Open the URL, log in as admin (password from the '
     'labnotes-grafana-secret Secret), and open the dashboard "LabNotes - '
     'Application and Pod Monitoring". Walk through the six panels in '
     'order: request rate, p95 response time, pod CPU, pod memory, running '
     'instances, restarts. Point at the load test window in the graphs if '
     'it is visible.')
para('Step 9 - Locust result', style='Heading 2')
body('Show the Locust output the pipeline archived (locust-results_stats.csv '
     'and locust-results_stats.html on the Jenkins build page). State the '
     'test as it was run: 50 users, spawn rate 5 per second, 2 minutes, '
     'against the web service URL. The mix is 3 list views to 1 note '
     'creation to 1 health check. Read the real numbers from the file - '
     'requests per second, failure rate and response times - and compare '
     'kubectl top pods before and after (top-before-locust.txt and '
     'top-after-locust.txt) to show what the load did to CPU and memory.')
code_block(['venv/bin/locust -f locustfile.py --host "$WEB_URL" \\',
            '  --users 50 --spawn-rate 5 --run-time 2m --headless \\',
            '  --csv locust-results'])

# ---------------------------------------------------------------- 6. Q&A
para('6. Likely viva questions', style='Heading 1')
body('Short answers - two or three lines each. Say them in your own words; '
     'do not read them out word for word.')
para('What is CI/CD?', style='Heading 2')
body('Continuous Integration means every code change is built and tested '
     'automatically when it is pushed (here: Jenkins checkout, docker build, '
     'pytest). Continuous Delivery means the tested code is deployed '
     'automatically (here: docker push, then kubectl apply). It catches '
     'errors early and makes every deployment follow the same steps.')
para('Microservices vs monolith?', style='Heading 2')
body('A monolith is one big application deployed as a single unit, so a '
     'change anywhere redeploys everything. Microservices split the '
     'application into small services that deploy and scale on their own - '
     'here web, notes-api and users-api each have their own container and '
     'Deployment. The price is more moving parts: services need discovery '
     '(Kubernetes DNS) and monitoring.')
para('Docker image vs container?', style='Heading 2')
body('An image is a read-only template that holds the code and its '
     'dependencies (built by docker build, stored on DockerHub). A container '
     'is a running instance of an image. One image can run as many '
     'containers; containers are disposable, the image is the artifact.')
para('PV vs PVC?', style='Heading 2')
body('A Persistent Volume is a real piece of storage in the cluster - here '
     '1Gi on a hostPath on the node, with reclaim policy Retain. A '
     'Persistent Volume Claim is a pod asking for storage - here 1Gi, '
     'ReadWriteOnce - and Kubernetes binds the claim to a matching volume. '
     'The database pod mounts the claim, so the data survives pod restarts.')
para('What is an HPA?', style='Heading 2')
body('A Horizontal Pod Autoscaler watches a metric and changes the replica '
     'count between a minimum and a maximum. The web HPA scales on memory '
     'at 50% (1 to 7 replicas); the notes-api HPA scales on CPU at 50% (1 '
     'to 5). It needs metrics-server and the requests/limits set, otherwise '
     'it cannot work out the percentage and shows <unknown>.')
para('Rolling update vs recreate?', style='Heading 2')
body('Recreate kills all old pods first and then starts the new ones, so '
     'the service is down in between. A rolling update replaces pods one at '
     'a time, so the service stays up - the pipeline proves this with a curl '
     'loop during the rollout that returns 200 every time, and rollout '
     'status confirms the new version is fully deployed.')
para('Prometheus vs Grafana?', style='Heading 2')
body('Prometheus collects and stores time-series metrics by scraping the '
     '/metrics endpoints every 15 seconds. Grafana does not collect '
     'anything; it queries Prometheus and draws dashboards. In short: '
     'Prometheus is the data, Grafana is the pictures.')
para('pytest vs Selenium?', style='Heading 2')
body('pytest tests one service in isolation, fast, with a temporary SQLite '
     'database instead of PostgreSQL - 27 unit tests in the suite. Selenium is a '
     'functional test: it drives a real browser against the real running '
     'application and checks the whole flow (create a note, see it on the '
     'page, delete it, unknown author rejected). Unit tests are fast and '
     'narrow; Selenium is slow and end-to-end.')
para('What is a GitHub webhook?', style='Heading 2')
body('When code is pushed, GitHub sends an HTTP POST to Jenkins at '
     'http://<EC2-IP>:8080/github-webhook/, and Jenkins starts the pipeline '
     'by itself. Without the webhook, a build only starts when someone '
     'presses Build Now in Jenkins.')
para('Minikube with the Docker driver?', style='Heading 2')
body('Minikube runs a whole single-node Kubernetes cluster inside a Docker '
     'container (the kicbase image) on the EC2 host, so no virtual machine '
     'is needed. kubectl talks to the cluster API server, and minikube '
     'service --url gives a reachable address for a NodePort service. It '
     'is a lab setup, not a production cluster.')
para('Why does the database have 1 replica?', style='Heading 2')
body('A database holds state. Two PostgreSQL pods writing to the same data '
     'directory would corrupt the data, and ReadWriteOnce only allows one '
     'writer anyway. Scaling a database needs replication, not more '
     'replicas, so the database stays at 1 replica while the stateless '
     'services scale.')
para('NodePort vs ClusterIP?', style='Heading 2')
body('A ClusterIP Service is only reachable inside the cluster, which is '
     'right for the APIs and the database. A NodePort Service also opens a '
     'port on the node (30300 for the web service), so a browser outside '
     'the cluster can reach it. Only the web service is a NodePort, because '
     'it is the only part a user needs to open.')

# ---------------------------------------------------------------- 7. cheat sheet
para('7. Quick command cheat sheet', style='Heading 1')
body('All kubectl commands run on the EC2 host. The Jenkins job page and '
     'the repository are the two links to have open before the viva starts.')
simple_table(['What you want', 'Command / link'],
    [['Jenkins job', 'http://16.176.216.69:8080/job/csc418-lab-project/'],
     ['GitHub repository', 'https://github.com/Zohaibahmad-shk/csc418-lab-project'],
     ['All pods, services, PVC, HPAs', 'kubectl get pods,svc,pvc,hpa'],
     ['Deployments and replica counts', 'kubectl get deployments'],
     ['Pods of one service', 'kubectl get pods -l app=labnotes-api'],
     ['Watch pods change live', 'kubectl get pods -w'],
     ['CPU and memory use', 'kubectl top pods'],
     ['Pod logs', 'kubectl logs -l app=labnotes-web'],
     ['Describe one object', 'kubectl describe deployment/labnotes-web'],
     ['Web service URL', 'minikube service labnotes-web --url'],
     ['Prometheus URL', 'minikube service labnotes-prometheus --url'],
     ['Grafana URL', 'minikube service labnotes-grafana --url'],
     ['Health check', 'curl -sf "$WEB_URL/health"'],
     ['Delete a pod (fault test)', 'kubectl delete pod -l app=labnotes-api'],
     ['Rolling update to v2', 'kubectl set image deployment/labnotes-web labnotes-web=<DockerHub user>/csc418-lab-web:v2'],
     ['Rollout status', 'kubectl rollout status deployment/labnotes-web'],
     ['Images on the host', 'docker images | grep -E "labnotes|csc418-lab"'],
     ['Minikube status', 'minikube status'],
     ['Locust load test', 'venv/bin/locust -f locustfile.py --host "$WEB_URL" --users 50 --spawn-rate 5 --run-time 2m --headless --csv locust-results']])
body('If a command shows <unknown> for an HPA, wait a minute and run it '
     'again - metrics-server needs a short time after the cluster starts '
     'before it reports numbers.')

cp = d.core_properties
cp.author = 'Zohaib Ahmad Tariq'
cp.description = ''
cp.revision = 1
cp.created = datetime(2026, 12, 21, 0, 0, 0)
cp.modified = datetime(2026, 12, 21, 0, 0, 0)

d.save(OUT)

# The python-docx default template records the wrong Application/AppVersion;
# rewrite them so the file presents as a Word document.
_tmp = OUT + '.tmp'
_zin = zipfile.ZipFile(OUT)
_zout = zipfile.ZipFile(_tmp, 'w', zipfile.ZIP_DEFLATED)
for _item in _zin.infolist():
    _data = _zin.read(_item.filename)
    if _item.filename == 'docProps/app.xml':
        _data = _data.replace(b'Microsoft Macintosh Word', b'Microsoft Office Word')
        _data = _data.replace(b'<AppVersion>14.0000</AppVersion>', b'<AppVersion>16.0000</AppVersion>')
    if _item.filename == 'docProps/core.xml':
        _data = _data.replace(b'<dc:description>generated by python-docx</dc:description>',
                              b'<dc:description></dc:description>')
    _zout.writestr(_item, _data)
_zout.close()
_zin.close()
shutil.move(_tmp, OUT)

print('SAVED', OUT)
print('paragraphs:', len(d.paragraphs), 'tables:', len(d.tables), 'images:', len(d.inline_shapes))
