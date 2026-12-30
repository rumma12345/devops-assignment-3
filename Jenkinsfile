pipeline {
    agent any

    triggers {
        githubPush()
    }

    environment {
        IMAGE_NAME = 'ruhma-assignment-portal'
        PORTAL_URL = 'http://host.docker.internal:5000/health'
    }

    stages {
        stage('Docker Check') {
            steps {
                echo '=== Stage: Docker & Compose Version Check ==='
                sh '''
                    docker version
                    docker compose version
                '''
            }
        }

        stage('Build') {
            steps {
                echo '=== Stage: Build Docker Image ==='
                script {
                    env.GIT_SHA = sh(script: 'git rev-parse --short HEAD', returnStdout: true).trim()
                }
                sh '''
                    docker build -t ${IMAGE_NAME}:${BUILD_NUMBER} -t ${IMAGE_NAME}:${GIT_SHA} -t ${IMAGE_NAME}:latest .
                '''
            }
        }

        stage('Test with Docker') {
            steps {
                echo '=== Stage: Test with Docker (docker run) ==='
                sh '''
                    CONTAINER_NAME="portal-docker-test-${BUILD_NUMBER}"
                    docker rm -f "${CONTAINER_NAME}" 2>/dev/null || true
                    EXIT_CODE=0
                    docker run --name "${CONTAINER_NAME}" ${IMAGE_NAME}:${BUILD_NUMBER} pytest -v --junitxml=/tmp/test-results.xml || EXIT_CODE=$?
                    docker cp "${CONTAINER_NAME}:/tmp/test-results.xml" test-results.xml 2>/dev/null || true
                    docker rm -f "${CONTAINER_NAME}" 2>/dev/null || true
                    exit ${EXIT_CODE}
                '''
            }
        }

        stage('Test with Compose') {
            steps {
                echo '=== Stage: Test with Compose (docker compose run) ==='
                sh '''
                    PROJECT_NAME="portal-test-${BUILD_NUMBER}"
                    EXIT_CODE=0
                    docker compose -p "${PROJECT_NAME}" -f compose.yaml run --rm test || EXIT_CODE=$?
                    docker compose -p "${PROJECT_NAME}" -f compose.yaml down --remove-orphans 2>/dev/null || true
                    exit ${EXIT_CODE}
                '''
            }
        }

        stage('Deploy') {
            steps {
                echo '=== Stage: Deploy Portal with Docker Compose ==='
                sh '''
                    docker rm -f ruhma-assignment-portal 2>/dev/null || true
                    docker compose -p ruhma-portal -f compose.yaml up -d --no-build portal
                '''
            }
        }

        stage('Health Check') {
            steps {
                echo '=== Stage: Health-Checked Deployment Verification ==='
                sh '''
                    for i in $(seq 1 20); do
                        STATUS=$(docker inspect --format='{{if .State.Health}}{{.State.Health.Status}}{{else}}none{{end}}' ruhma-assignment-portal 2>/dev/null || echo "missing")
                        echo "Attempt ${i}/20: container health=${STATUS}"
                        if [ "${STATUS}" = "healthy" ]; then
                            curl -fsS "${PORTAL_URL}"
                            echo ""
                            echo "Portal is healthy and answering HTTP requests!"
                            exit 0
                        fi
                        sleep 3
                    done
                    echo "ERROR: Portal failed health check!"
                    exit 1
                '''
            }
        }
    }

    post {
        always {
            junit allowEmptyResults: true, testResults: 'test-results.xml'
            sh '''
                docker rm -f "portal-docker-test-${BUILD_NUMBER}" 2>/dev/null || true
                docker compose -p "portal-test-${BUILD_NUMBER}" -f compose.yaml down --remove-orphans 2>/dev/null || true
            '''
        }
        success {
            echo "Build #${env.BUILD_NUMBER} PASSED and portal is deployed and healthy."
        }
        failure {
            echo "Build #${env.BUILD_NUMBER} FAILED. Deploy skipped (if tests failed); running portal and data remain unchanged."
        }
    }
}
