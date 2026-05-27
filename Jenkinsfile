pipeline {
  agent any

  stages {
    stage('Backend Smoke') {
      steps {
        dir('backend') {
          bat 'python -m pip install -r requirements.txt'
          bat 'python -m pytest tests/test_phase2.py -q'
        }
      }
    }

    stage('Frontend Build') {
      steps {
        dir('frontend') {
          bat 'npm.cmd install --no-audit --no-fund'
          bat 'npm.cmd run build'
        }
      }
    }
  }
}

