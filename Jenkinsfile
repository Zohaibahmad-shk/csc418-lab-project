// LabNotes - Jenkins CI/CD pipeline (CSC418 Lab Project)
//
// Runs on the AWS EC2 Jenkins server (Jenkins 2.580.3). Minikube runs
// on the same EC2 host, so the pipeline deploys straight to it.
//
// Stages (from the project brief):
//   1. Code Fetch          2. Code Build            3. Unit Testing
//   4. Docker Image Creation  5. Functional Testing  6. Kubernetes Deployment
//   7. Prometheus and Grafana 8. Cleanup
//
// A failed stage stops the pipeline: later stages never run after a
// failure (declarative-pipeline default), as the brief requires.
//
// Required Jenkins setup (see README.md):
//   - Plugins: Git, Pipeline, Docker Pipeline, JUnit, HTML Publisher
//   - GitHub webhook -> http://<EC2-IP>:8080/github-webhook/
//   - Credential id 'dockerhub-credentials' (DockerHub username + password)
//   - DOCKERHUB_USER below must be replaced with your DockerHub username.
pipeline {
  agent any

  environment {
    // TODO: replace with your DockerHub username before the first run.
    DOCKERHUB_USER = 'zohaibahmadtariq'
    IMAGE_TAG = "${env.BUILD_NUMBER}"
    WEB_URL = ''
  }

  options {
    timeout(time: 90, unit: 'MINUTES')
    timestamps()
  }

  stages {
    stage('Code Fetch') {
      steps {
        checkout scm
        echo 'Code checked out from GitHub.'
        sh 'echo "Repository: $(git config --get remote.origin.url)"'
        sh 'echo "Current Git Branch: ${GIT_BRANCH}"'
        sh 'git log -1 --oneline'
        sh 'git status --short'
        sh 'ls -la'
      }
    }

    stage('Code Build') {
      steps {
        echo 'Building Docker images for all four components.'
        sh '''
          docker build -t labnotes-web:test \
            -t $DOCKERHUB_USER/csc418-lab-web:$IMAGE_TAG \
            -t $DOCKERHUB_USER/csc418-lab-web:latest services/web
          docker build -t labnotes-api:test \
            -t $DOCKERHUB_USER/csc418-lab-notes:$IMAGE_TAG \
            -t $DOCKERHUB_USER/csc418-lab-notes:latest services/notes-api
          docker build -t labnotes-users:test \
            -t $DOCKERHUB_USER/csc418-lab-users:$IMAGE_TAG \
            -t $DOCKERHUB_USER/csc418-lab-users:latest services/users-api
          docker build -t labnotes-db:test \
            -t $DOCKERHUB_USER/csc418-lab-db:$IMAGE_TAG \
            -t $DOCKERHUB_USER/csc418-lab-db:latest services/db
          docker images | grep -E 'labnotes|csc418-lab'
        '''
      }
    }

    stage('Unit Testing') {
      steps {
        echo 'Running pytest unit tests for each microservice.'
        sh '''
          python3 -m venv venv
          venv/bin/pip install --quiet --upgrade pip
          venv/bin/pip install --quiet -r tests/requirements.txt
          venv/bin/pip install --quiet -r services/web/requirements.txt
          venv/bin/pip install --quiet -r services/notes-api/requirements.txt
          venv/bin/pip install --quiet -r services/users-api/requirements.txt
          mkdir -p test-results
          # Drop any JUnit file left by the previous build: the junit
          # step below records test-results/*.xml, and a stale
          # functional-junit.xml from a failed earlier build would be
          # counted as this build's failures (that is what marked
          # build #10 UNSTABLE even though all its tests passed).
          rm -f test-results/*.xml
          (cd services/notes-api && ../../venv/bin/python -m pytest tests/ -v --junitxml=../../test-results/notes-junit.xml)
          (cd services/users-api && ../../venv/bin/python -m pytest tests/ -v --junitxml=../../test-results/users-junit.xml)
          (cd services/web && ../../venv/bin/python -m pytest tests/ -v --junitxml=../../test-results/web-junit.xml)
        '''
        junit 'test-results/*.xml'
      }
    }

    stage('Docker Image Creation') {
      steps {
        echo 'Pushing the built images to DockerHub.'
        withCredentials([usernamePassword(
          credentialsId: 'dockerhub-credentials',
          usernameVariable: 'DH_USER',
          passwordVariable: 'DH_PASS'
        )]) {
          sh '''
            echo "$DH_PASS" | docker login -u "$DH_USER" --password-stdin
            docker push $DOCKERHUB_USER/csc418-lab-web:$IMAGE_TAG
            docker push $DOCKERHUB_USER/csc418-lab-web:latest
            docker push $DOCKERHUB_USER/csc418-lab-notes:$IMAGE_TAG
            docker push $DOCKERHUB_USER/csc418-lab-notes:latest
            docker push $DOCKERHUB_USER/csc418-lab-users:$IMAGE_TAG
            docker push $DOCKERHUB_USER/csc418-lab-users:latest
            docker push $DOCKERHUB_USER/csc418-lab-db:$IMAGE_TAG
            docker push $DOCKERHUB_USER/csc418-lab-db:latest
          '''
        }
      }
    }

    stage('Functional Testing') {
      steps {
        echo 'Running Selenium functional tests against the Docker-built services.'
        sh '''
          WEB_IMAGE=labnotes-web:test NOTES_IMAGE=labnotes-api:test \
          USERS_IMAGE=labnotes-users:test PYTEST_PYTHON="$WORKSPACE/venv/bin/python" \
          bash scripts/run-functional-tests.sh
        '''
        junit 'test-results/functional-junit.xml'
      }
      post {
        failure {
          archiveArtifacts artifacts: 'screenshots/**/*.png', allowEmptyArchive: true
        }
      }
    }

    stage('Kubernetes Deployment') {
      steps {
        echo 'Deploying LabNotes to Minikube.'
        sh '''
          minikube status || minikube start --driver=docker --memory=4096 --cpus=2
          minikube addons enable metrics-server || true
          kubectl get nodes

          # Load the locally built images into Minikube.
          minikube image load labnotes-web:test
          minikube image load labnotes-api:test
          minikube image load labnotes-users:test
          minikube image load labnotes-db:test

          # Fill the DockerHub username into a deploy copy of the manifests.
          rm -rf k8s-deploy && cp -r k8s k8s-deploy
          sed -i "s|YOUR_DOCKERHUB_USERNAME|$DOCKERHUB_USER|g" k8s-deploy/*.yaml

          kubectl apply -f k8s-deploy/11-db-secret.yaml
          kubectl apply -f k8s-deploy/09-db-pv.yaml
          kubectl apply -f k8s-deploy/10-db-pvc.yaml
          kubectl apply -f k8s-deploy/
          kubectl wait --for=condition=available --timeout=300s deployment/labnotes-db
          kubectl wait --for=condition=available --timeout=300s deployment/labnotes-api
          kubectl wait --for=condition=available --timeout=300s deployment/labusers-api
          kubectl wait --for=condition=available --timeout=300s deployment/labnotes-web
          kubectl get pods,svc,pvc,hpa

          WEB_URL=$(minikube service labnotes-web --url | head -n 1)
          echo "Web service URL: $WEB_URL"
          echo "$WEB_URL" > web-url.txt
          curl -sf "$WEB_URL/health"

          # --- HPA scaling demo: load the web service, watch replicas grow.
          kubectl get hpa > hpa-before.txt
          kubectl get pods >> hpa-before.txt
          bash scripts/load-generate.sh "$WEB_URL" 120 10 > load-hpa.log 2>&1 &
          LOAD_PID=$!
          sleep 60
          kubectl get hpa > hpa-during.txt
          kubectl get pods >> hpa-during.txt
          wait $LOAD_PID
          sleep 30
          kubectl get hpa > hpa-after.txt
          kubectl get pods >> hpa-after.txt
          kubectl top pods > top-after-load.txt || true

          # --- Fault tolerance: kill a notes-api pod, Kubernetes must recover it.
          kubectl delete pod -l app=labnotes-api
          kubectl wait --for=condition=available --timeout=300s deployment/labnotes-api
          kubectl get pods -l app=labnotes-api
          curl -sf "$WEB_URL/health"

          # --- Rolling update: deploy web v2 (different APP_VERSION badge).
          # The Deployment manifest hardcodes APP_VERSION=v1 as a container
          # env var, which overrides the image's baked-in value, so the
          # version only changes when the env is updated too.
          kubectl set env deployment/labnotes-web APP_VERSION=v2
          docker build --build-arg APP_VERSION=v2 \
            -t $DOCKERHUB_USER/csc418-lab-web:v2 services/web
          docker push $DOCKERHUB_USER/csc418-lab-web:v2
          minikube image load $DOCKERHUB_USER/csc418-lab-web:v2
          (for i in $(seq 1 30); do curl -s -o /dev/null -w "%{http_code} " "$WEB_URL"; sleep 2; done) > rollout-availability.txt &
          kubectl set image deployment/labnotes-web labnotes-web=$DOCKERHUB_USER/csc418-lab-web:v2
          kubectl rollout status deployment/labnotes-web --timeout=300s
          wait
          echo "HTTP codes seen during the rollout:"
          cat rollout-availability.txt
          echo
          # The last old pod terminates as the rollout finishes, so the
          # service can be briefly unreachable right after "successfully
          # rolled out". Wait (up to 60s) for the new pods to answer
          # instead of failing on a single curl.
          for _ in $(seq 1 30); do
            curl -sf "$WEB_URL/" >/dev/null 2>&1 && break
            sleep 2
          done
          curl -sf "$WEB_URL/"
        '''
        archiveArtifacts artifacts: 'hpa-*.txt,top-after-load.txt,load-hpa.log,rollout-availability.txt,web-url.txt', allowEmptyArchive: true
      }
    }

    stage('Prometheus and Grafana') {
      steps {
        echo 'Deploying Prometheus and Grafana, then load-testing.'
        sh '''
          for f in monitoring/*.yaml; do kubectl apply -f "$f"; done
          kubectl wait --for=condition=available --timeout=300s deployment/labnotes-prometheus
          kubectl wait --for=condition=available --timeout=300s deployment/labnotes-grafana
          kubectl get pods -l app=labnotes-prometheus
          kubectl get pods -l app=labnotes-grafana

          PROM_URL=$(minikube service labnotes-prometheus --url | head -n 1)
          GRAFANA_URL=$(minikube service labnotes-grafana --url | head -n 1)
          echo "Prometheus: $PROM_URL"
          echo "Grafana: $GRAFANA_URL"
          # Both servers take a few seconds to serve HTTP after the
          # deployment reports available, so wait (up to 60s) for each
          # health endpoint instead of failing on a single curl.
          for _ in $(seq 1 30); do
            curl -sf "$PROM_URL/-/healthy" >/dev/null 2>&1 && break
            sleep 2
          done
          curl -sf "$PROM_URL/-/healthy"
          for _ in $(seq 1 30); do
            curl -sf "$GRAFANA_URL/api/health" >/dev/null 2>&1 && break
            sleep 2
          done
          curl -sf "$GRAFANA_URL/api/health"

          WEB_URL=$(cat web-url.txt)
          kubectl top pods > top-before-locust.txt || true
          venv/bin/locust -f locustfile.py --host "$WEB_URL" \
            --users 50 --spawn-rate 5 --run-time 2m --headless \
            --csv locust-results
          kubectl top pods > top-after-locust.txt || true
          kubectl get hpa > hpa-after-locust.txt
          ls -la locust-results*
        '''
        archiveArtifacts artifacts: 'locust-results*,top-before-locust.txt,top-after-locust.txt,hpa-after-locust.txt', allowEmptyArchive: true
      }
    }

    stage('Cleanup') {
      steps {
        echo 'Waiting 5 minutes so the application and monitoring can be verified, then cleaning up.'
        sleep time: 5, unit: 'MINUTES'
        sh '''
          kubectl delete -f k8s-deploy/ --ignore-not-found || true
          for f in monitoring/*.yaml; do kubectl delete -f "$f" --ignore-not-found || true; done
          docker rm -f labproject-test-selenium labproject-test-web \
            labproject-test-notes labproject-test-users labproject-test-db 2>/dev/null || true
          docker rmi labnotes-web:test labnotes-api:test labnotes-users:test labnotes-db:test 2>/dev/null || true
          kubectl get pods,svc,pvc,hpa || true
        '''
      }
    }
  }

  post {
    success {
      echo 'Pipeline finished successfully: LabNotes is deployed and monitored.'
    }
    failure {
      echo 'Pipeline failed. See the failed stage above; later stages were not run.'
    }
    always {
      echo 'Pipeline execution completed.'
    }
  }
}
