# Native Mac validation

Automated scope: the macos-latest GitHub Actions job installs Python, checks Bash scripts, executes backend/frontend tests, launches the local service, reuses it, stops/restarts it and checks persisted preferences. A cloud-runner pass is evidence for these automated paths, not Finder or desktop permissions.

Manual status: pending. On a real desktop Mac:

1. Clone the repository and install Python 3.12 if needed.
2. Double-click Start CampusWay.command. Confirm that the browser opens and the backend connects. If a ZIP download lost permissions, follow START_HERE.txt.
3. Route from a ground-level node to Jarvis Level 2. Enable Avoid stairs and confirm the modeled elevator route.
4. Set simulated service hours, then choose 21:00. Confirm unreachable status with Avoid stairs enabled.
5. Reset conditions and confirm the route recovers.
6. Stop with Stop CampusWay.command, restart, and confirm preferences persist.
7. Record Mac model/architecture, macOS version, Python version, Git revision, test date and each result. Do not record passwords, personal routes or precise location.

Do not mark manual validation complete until the observed results are recorded.
