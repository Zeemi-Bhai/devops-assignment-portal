# DevOps Assignment 3

The existing Flask Assignment Submission Portal is tested by Jenkins. The Jenkins Agent runs the tests, archives the test results, and sends a JSON report to the local receiver.

## Run the application and tests

In PowerShell, from this project folder:

```powershell
python -m pip install -r requirements.txt
python run.py
```

In another terminal:

```powershell
python -m pytest -v
```

## Jenkins setup

You need Docker Desktop and a GitHub repository containing this project.

1. Copy `.env.example` to `.env` and set `STUDENT_ID` to your registration number in lowercase (for example `sp23-bcs-027`):

   ```powershell
   Copy-Item .env.example .env
   notepad .env
   ```

   Do not commit `.env`.
2. Confirm the Agent label at the top of `Jenkinsfile` is `<student-id>-linux`; for this submission it is `sp23-bcs-027-linux`. It must match the Jenkins Agent label exactly because Jenkins labels are case-sensitive.
3. Push this project to your GitHub repository:

   ```powershell
   git add -A
   git commit -m "Use Jenkins for CI"
   git push origin main
   ```
4. Start the Jenkins Controller:

   ```powershell
   docker compose up -d controller
   ```

5. Open `http://localhost:8080`. Get the initial password with:

   ```powershell
   docker exec -it <student-id>-jenkins-controller cat /var/jenkins_home/secrets/initialAdminPassword
   ```

   Enter the password, then install the suggested plugins.
6. In **Manage Jenkins → Nodes → Built-In Node → Configure**, set Controller executors to `0`.
7. Create a permanent Agent named `<student-id>-linux`. Set its remote directory to `/home/jenkins/agent`, label to `<student-id>-linux`, and executors to `1`. Enable WebSocket. Put the Agent secret in `.env` as `JENKINS_AGENT_SECRET`.
8. Start the Agent:

   ```powershell
   docker compose up -d --build agent
   ```

9. In Jenkins, create a **Pipeline** job named `<student-id>-assignment-pipeline`. Select **Pipeline script from SCM**, choose **Git**, enter your repository URL, and set the script path to `Jenkinsfile`.
10. Start the report receiver in a separate PowerShell window before each build:

    ```powershell
    python receiver/server.py
    ```

The pipeline checks GitHub for changes every five minutes. It runs tests on the Agent. Even if a test fails, Jenkins generates and archives the test reports and sends the JSON report to `http://host.docker.internal:5001/report`. The receiver saves it as `test-report.json`.

## Required demonstration

Show these items in your own screenshots:

- Controller and Agent running in separate Docker containers; Controller has 0 executors and Agent is online.
- A successful Jenkins build and its archived `test-report.json` and `test-results.xml`.
- Stop the Agent, trigger a build and show it waiting; restart the Agent and show the build run.
- Run `docker stats <student-id>-jenkins-controller <student-id>-jenkins-agent` to show container resource usage.
- Push the working code and show a successful build. Temporarily break submission URL validation, push it and show a failed build and failed JSON report. Fix it, push again, and show a successful build and updated report. Do not leave the deliberate defect in your final code.
- The received report at `test-report.json`.

Submit your GitHub repository URL, `Jenkinsfile`, this README, and your own screenshots/evidence.
