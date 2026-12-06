pipeline {
    agent {
        label 'replace-with-your-registration-number-linux'
    }

    triggers {
        pollSCM('H/5 * * * *')
    }

    environment {
        PYTEST_EXIT_CODE = '0'
        REPORT_URL = 'http://host.docker.internal:5001/report'
    }

    stages {
        stage('Checkout') {
            steps {
                checkout scm
            }
        }

        stage('Environment Check') {
            steps {
                sh 'echo "Job: $JOB_NAME"; echo "Build: $BUILD_NUMBER"; echo "Agent: $NODE_NAME"'
            }
        }

        stage('Install Dependencies') {
            steps {
                sh 'python3 -m venv .venv && .venv/bin/python -m pip install -r requirements.txt'
            }
        }

        stage('Test') {
            steps {
                catchError(buildResult: 'FAILURE', stageResult: 'FAILURE') {
                    sh 'set +e; .venv/bin/python -m pytest -v tests --junitxml=test-results.xml; result=$?; echo $result > pytest.exit; exit $result'
                }
            }
        }

        stage('Generate Report') {
            steps {
                script {
                    env.PYTEST_EXIT_CODE = readFile('pytest.exit').trim()
                }
                sh '.venv/bin/python scripts/generate_test_report.py --junitxml test-results.xml --output test-report.json'
            }
        }

        stage('Archive Artifacts') {
            steps {
                archiveArtifacts artifacts: 'test-report.json,test-results.xml'
            }
        }

        stage('Send Report') {
            steps {
                sh '.venv/bin/python scripts/send_report.py --report test-report.json'
            }
        }
    }
}
