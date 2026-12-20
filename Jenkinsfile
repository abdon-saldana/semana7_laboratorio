pipeline {
  agent any
  options { timestamps(); disableConcurrentBuilds() }
  stages {
    stage('Checkout') { steps { checkout scm } }
    stage('Test') { steps { sh 'python3 -m unittest discover -s tests -v' } }
    stage('Package') { steps { sh 'python3 scripts/pack.py' } }
    stage('Deploy local') {
      steps { sh '/opt/venv/bin/python scripts/deploy_local.py' }
    }
    stage('Smoke') {
      steps {
        sh '''URL=$(python3 -c 'import json;print(json.load(open("local-output.json"))["url_container"])')
python3 scripts/smoke.py "$URL"'''
      }
    }
  }
  post { success { archiveArtifacts artifacts: 'dist/function.zip', fingerprint: true } }
}
