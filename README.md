# DevOps Assignment 3

A Flask Assignment Submission Portal tested automatically by Jenkins. The Jenkins Agent runs the tests, archives the results and sends a JSON report to the local report receiver.

## Run the application and tests

In PowerShell, from the project folder:

```powershell
python -m pip install -r requirements.txt
python run.py
```

In a second terminal:

```powershell
python -m pytest -v
```

## Jenkins setup

You need Docker Desktop and a GitHub repository containing this project.

1. Copy `.env.example` to `.env` and set `STUDENT_ID` to your registration number in lowercase (for example `sp23-bcs-027`). Do not commit `.env`.

   ```powershell
   Copy-Item .env.example .env
   notepad .env
   ```

2. Check that the Agent label at the top of `Jenkinsfile` matches the Jenkins Agent label exactly. Jenkins labels are case-sensitive; for this submission it is `sp23-bcs-027-linux`.

3. Push the project to your GitHub repository.

   ```powershell
   git add -A
   git commit -m "Use Jenkins for CI"
   git push origin main
   ```

4. Start the Jenkins Controller.

   ```powershell
   docker compose up -d controller
   ```

5. Open `http://localhost:8080` and read the initial admin password.

   ```powershell
   docker exec -it <student-id>-jenkins-controller cat /var/jenkins_home/secrets/initialAdminPassword
   ```

   Enter the password and install the suggested plugins.

6. Set the Controller executors to `0` in **Manage Jenkins → Nodes → Built-In Node → Configure**.

7. Create a permanent Agent named `<student-id>-linux` with remote directory `/home/jenkins/agent`, label `<student-id>-linux`, one executor and WebSocket enabled. Put its secret in `.env` as `JENKINS_AGENT_SECRET`.

8. Start the Agent.

   ```powershell
   docker compose up -d --build agent
   ```

9. Create a Pipeline job named `<student-id>-assignment-pipeline`, choose **Pipeline script from SCM**, select **Git**, enter the repository URL and set the script path to `Jenkinsfile`.

10. Start the report receiver before each build.

    ```powershell
    python receiver/server.py
    ```

The pipeline polls GitHub every five minutes and runs the tests on the Agent. Even when a test fails, Jenkins generates and archives `test-report.json` and `test-results.xml` and sends the JSON report to `http://host.docker.internal:5001/report`; the receiver saves it as `test-report.json`.