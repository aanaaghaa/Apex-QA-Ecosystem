pipeline {
    agent any
    environment {
        APP_BASE_URL = 'http://localhost:4200'
        API_BASE_URL = 'http://localhost:8091'
    }
    stages {
        stage('Install Playwright Dependencies') {
            steps {
                dir('automation') {
                    bat 'npm ci'
                    bat 'npx playwright install chromium'
                }
            }
        }
        stage('Execute Deterministic Playwright Suite') {
            steps {
                dir('automation') {
                    bat 'npx playwright test'
                }
            }
        }
    }
    post {
        always {
            publishHTML(target: [
                allowMissing: false,
                alwaysLinkToLastBuild: true,
                keepAll: true,
                reportDir: 'automation/playwright-report',
                reportFiles: 'index.html',
                reportName: 'Playwright Execution Report'
            ])
        }
    }
}
