pipeline {
    agent {
        label 'fa23-bai-035-linux'
    }

    triggers {
        pollSCM('* * * * *')
    }

    environment {
        REPORT_RECEIVER_URL = 'http://host.docker.internal:5001/report'
        VENV_DIR = '.venv'
    }

    stages {
        stage('Checkout') {
            steps {
                echo '=== Stage 1: Checkout ==='
                checkout scm
            }
        }

        stage('Environment Check') {
            steps {
                echo '=== Stage 2: Environment Check ==='
                sh '''
                    echo "Job Name     : ${JOB_NAME}"
                    echo "Build Number : ${BUILD_NUMBER}"
                    echo "Agent Name   : ${NODE_NAME}"
                    echo "Workspace    : ${WORKSPACE}"
                    echo "Git Commit   : $(git rev-parse --short HEAD)"
                    python3 --version
                    git --version
                '''
            }
        }

        stage('Install Dependencies') {
            steps {
                echo '=== Stage 3: Install Dependencies ==='
                sh '''
                    python3 -m venv ${VENV_DIR}
                    . ${VENV_DIR}/bin/activate
                    pip install --quiet --upgrade pip
                    pip install --quiet -r requirements.txt
                '''
            }
        }

        stage('Test') {
            steps {
                echo '=== Stage 4: Test ==='
                catchError(buildResult: 'FAILURE', stageResult: 'FAILURE') {
                    sh '''
                        . ${VENV_DIR}/bin/activate
                        python3 -m pytest -v --junitxml=test-results.xml
                    '''
                }
            }
        }

        stage('Generate Report') {
            steps {
                echo '=== Stage 5: Generate Report ==='
                sh '''
                    . ${VENV_DIR}/bin/activate
                    python3 generate_report.py test-results.xml test-report.json
                    cat test-report.json
                '''
            }
        }

        stage('Archive Artifacts') {
            steps {
                echo '=== Stage 6: Archive Artifacts ==='
                archiveArtifacts artifacts: 'test-report.json, test-results.xml', allowEmptyArchive: false, fingerprint: true
            }
        }

        stage('Send Report') {
            steps {
                echo '=== Stage 7: Send Report ==='
                sh '''
                    echo "Sending test-report.json to ${REPORT_RECEIVER_URL}..."
                    curl --fail --show-error --silent \
                        -X POST "${REPORT_RECEIVER_URL}" \
                        -H "Content-Type: application/json" \
                        --data-binary @test-report.json
                    echo ""
                '''
            }
        }
    }

    post {
        always {
            echo "Pipeline completed with result: ${currentBuild.currentResult}"
        }
        failure {
            echo "Build #${env.BUILD_NUMBER} FAILED. Test report has been archived and sent to ${env.REPORT_RECEIVER_URL}."
        }
        success {
            echo "Build #${env.BUILD_NUMBER} SUCCEEDED. All automated tests passed."
        }
    }
}
