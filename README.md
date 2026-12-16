# DevOps Assignment 3 — Jenkins Pipeline Automation & Controller-Agent Architecture

- **Course:** CSC418 — DevOps for Cloud Computing
- **Instructor:** Babar Shazad
- **Student Name:** Ruhma
- **Registration Number:** FA23-BAI-035
- **University:** COMSATS University Islamabad, Attock Campus
- **Repository URL:** https://github.com/rumma12345/devops-assignment-3

---

## Project Overview

This repository contains the **Assignment Submission Portal** (Flask web application), automated **pytest** test suite, JSON report generator, local **Flask Report Receiver**, Docker Compose configuration for the **Jenkins Controller-Agent architecture**, and declarative **Jenkinsfile** for Continuous Integration (CI).

### Repository Structure

```text
devops-assignment-3/
├── app.py                   # Assignment Submission Portal (Flask app)
├── templates/
│   └── index.html           # Web interface for submitting & viewing assignments
├── tests/
│   └── test_portal.py       # Automated pytest test cases
├── generate_report.py       # Converts pytest JUnit XML into structured JSON report
├── report_receiver.py       # Local Flask report receiver (runs outside Docker on port 5001)
├── Jenkinsfile              # Declarative CI pipeline (7 stages, runs on Jenkins Agent)
├── docker-compose.yml       # Separate Controller & Agent containers, volumes, network, resource limits
├── agent/
│   └── Dockerfile           # Custom Jenkins inbound agent image with Python 3, pip, git, curl
├── requirements.txt         # Python dependencies
└── README.md                # Setup and execution instructions
```

---

## Unique Resource Naming (`fa23-bai-035`)

| Component | Name |
| --- | --- |
| Jenkins Controller Container | `fa23-bai-035-jenkins-controller` |
| Jenkins Agent Container | `fa23-bai-035-jenkins-agent` |
| Jenkins Agent Node Name | `fa23-bai-035-linux` |
| Jenkins Agent Label | `fa23-bai-035-linux` |
| Jenkins Pipeline Job | `fa23-bai-035-assignment-pipeline` |
| Controller Persistent Volume | `fa23-bai-035-jenkins-home` |
| Agent Workspace Volume | `fa23-bai-035-agent-workspace` |
| Docker Network | `fa23-bai-035-jenkins-network` |

---

## 1. Local Application Setup & Execution

### Install Dependencies
```bash
pip install -r requirements.txt
```

### Run the Assignment Submission Portal
```bash
python app.py
```
Open `http://localhost:5000` in a browser to submit and view assignments.

### Run Automated Tests Locally
```bash
python -m pytest -v --junitxml=test-results.xml
python generate_report.py test-results.xml test-report.json
```

---

## 2. Start the Local Report Receiver (Outside Docker)

Start the Flask report receiver on the host machine **before** triggering Jenkins builds:
```bash
python report_receiver.py
```
- Listens on `0.0.0.0:5001`
- Receives `POST` requests at `http://host.docker.internal:5001/report` from the Jenkins Agent container
- Saves incoming reports into `received_reports/`

---

## 3. Jenkins Controller & Agent Setup (Docker)

### Step A: Start the Jenkins Controller
```bash
docker compose up -d fa23-bai-035-jenkins-controller
```
Access Jenkins UI at `http://localhost:8081`.

### Step B: Configure Controller & Agent Node
1. Set **Built-In Node** executors to `0` under **Manage Jenkins → Nodes → Built-In Node → Configure** so the Controller never executes builds.
2. Create a new Permanent Agent node under **Manage Jenkins → Nodes → New Node**:
   - **Node name:** `fa23-bai-035-linux`
   - **Number of executors:** `2`
   - **Remote root directory:** `/home/jenkins/agent`
   - **Labels:** `fa23-bai-035-linux`
   - **Launch method:** Launch agent by connecting it to the controller (WebSocket enabled)
3. Copy the generated agent secret and create a `.env` file in the project root:
   ```env
   JENKINS_AGENT_SECRET=<your-generated-agent-secret>
   ```

### Step C: Build & Start the Jenkins Agent
```bash
docker compose up -d --build fa23-bai-035-jenkins-agent
```
Verify both containers are running and monitor resource limits:
```bash
docker ps --filter "name=fa23-bai-035"
docker stats --no-stream fa23-bai-035-jenkins-controller fa23-bai-035-jenkins-agent
```

---

## 4. Jenkins Pipeline Configuration

Create a **Pipeline** job named `fa23-bai-035-assignment-pipeline`:
- **Build Triggers:** Poll SCM (`* * * * *`)
- **Pipeline Definition:** Pipeline script from SCM
- **SCM:** Git → `https://github.com/rumma12345/devops-assignment-3.git`
- **Branch Specifier:** `*/main`
- **Script Path:** `Jenkinsfile`

### Pipeline Stages
1. **Checkout:** Pulls the triggering GitHub commit.
2. **Environment Check:** Prints job name, build number, agent name, workspace, and commit hash.
3. **Install Dependencies:** Creates a Python virtual environment and installs `requirements.txt`.
4. **Test:** Executes `pytest -v --junitxml=test-results.xml`. Marks the build as `FAILURE` if any test fails while allowing reporting stages to run.
5. **Generate Report:** Parses actual test results into `test-report.json`.
6. **Archive Artifacts:** Archives `test-report.json` and `test-results.xml` in Jenkins.
7. **Send Report:** Sends `test-report.json` via HTTP POST to `http://host.docker.internal:5001/report`.

---

## 5. Demonstrating Queueing & Passing/Failing Builds

- **Passing Build:** Push working code → Jenkins builds on `fa23-bai-035-linux` → `SUCCESS` → JSON report sent to receiver.
- **Failing Build:** Introduce a validation defect in `app.py` and push → Jenkins tests fail → `FAILURE` → failed JSON report archived and sent to receiver.
- **Corrected Build:** Fix validation in `app.py` and push → Jenkins build recovers → `SUCCESS` → updated JSON report sent to receiver.
- **Agent Queueing:**
  ```bash
  docker stop fa23-bai-035-jenkins-agent
  # Trigger pipeline in Jenkins -> stays in Build Queue waiting for fa23-bai-035-linux
  docker start fa23-bai-035-jenkins-agent
  # Agent reconnects and automatically executes the queued build
  ```
