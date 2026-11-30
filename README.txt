CLEARCASE CLIENT COMPLIANCE TRACKER
Sprint 2 coursework build, 30 November 2026

PURPOSE AND SCOPE
Local SWE6011 prototype using Python, Django and SQLite. Staff can manage
fictional clients, record four document requirements, review document metadata,
assign a manual risk with a reason, approve or reject a client, request more
information, search/filter records, view a dashboard and read decision history.
Identity requires ONE supported type: Passport, National ID or Driving licence.
No identity files are uploaded. This is not an automated compliance decision system.

HOW TO RUN ON WINDOWS
1. Unzip the whole package first. Open its Application folder.
2. Open PowerShell in that folder. Install Python 3.12 if it is not available.
3. Run: python -m venv .venv
4. Run: .\.venv\Scripts\python.exe -m pip install -r requirements.txt
5. Optional: copy Database/clearcase_demo.sqlite3 from the package into this
   Application folder and rename the copy db.sqlite3. Back up an existing database.
6. Run: .\.venv\Scripts\python.exe manage.py migrate
7. Run: .\.venv\Scripts\python.exe manage.py seed_demo
8. Run: .\.venv\Scripts\python.exe manage.py runserver 127.0.0.1:8000
9. Open http://127.0.0.1:8000/ in your browser. Read .demo-credentials.txt in this
   folder for the newly generated demo_staff password. Keep that file private.
10. Keep PowerShell open while using the app. Press Ctrl+C there to stop it.

If python is not recognised, try py -3.12 in step 3. If port 8000 is already
occupied, use 127.0.0.1:8001 in step 8 and http://127.0.0.1:8001/ in step 9.
After setup, start.ps1 is a shortcut to the normal run command.
The seed command preserves existing client records and passwords.
To create an administrator, run the same Python executable with:
manage.py createsuperuser
Use /admin/ to provision staff accounts. Public registration is not provided.

DATABASE
Without the export, migration and seeding create a fresh demo with three clients.
The supplied sanitised export includes four fictional clients and review history.
Historical reviewers are disabled aliases with unusable passwords. Sessions and
personal account fields have been removed. Running seed_demo creates a new login.
Database/README.txt also explains the alternative SQL restore.

VERIFICATION
.\.venv\Scripts\python.exe manage.py check
.\.venv\Scripts\python.exe manage.py test --verbosity 2
Tests use a separate temporary database and do not change normal demo records.
All 36 tests passed on 30 November 2026 in 10.550 seconds. Fifteen cover the
original access/client features; 21 cover the added workflow and regression risks.
Zephyr records acceptance cases TC-01 to TC-27 with mapped local checks.
The local Django runner executes tests; Zephyr stores the recorded results.
Tutor review, retrospective and the student's viva remain separate activities.

CODE MAP
config/urls.py: URL routing.
clients/models.py: Client, Requirement and History database models.
clients/forms.py: editable profile fields and input validation.
clients/views.py: access checks, request handling, search and page rendering.
clients/workflow.py: allowed transitions, approval conditions and atomic writes.
clients/tests.py and test_workflow.py: regression and failure-path tests.
clients/migrations/: reproducible database schema history.
templates/: page content and forms. static/app.css: responsive layout.

DEMO ORDER
Sign in, create a fictional client, edit its profile, start onboarding, try an
incomplete approval, submit/review the four requirements, set risk with a reason,
approve the client, then replace evidence to show approval is reopened. Finish
with history, dashboard, search and combined filters. Explain one failing-path test.

LIMITATIONS
Loopback coursework use only. DEBUG is enabled. Production deployment would need
HTTPS, hardened settings, login throttling, operational monitoring and a separate
security review. No claim is made that this prototype meets financial regulations.
SQLite is suitable for this small local demonstration, not a tested high-concurrency
service. History is read-only through the app, not tamper-proof against a database
administrator. Basic keyboard and narrow-screen checks are not a full WCAG audit.
Do not enter real identity documents or financial client information.

PROJECT LINKS
https://github.com/karamalkhateib/clearcase-client-compliance-tracker
https://karamalkhateib.atlassian.net/jira/software/projects/SCRUM/boards/1

DEVELOPMENT ASSISTANCE
Codex assisted with planning, implementation, debugging, tests, Jira/Zephyr
recording and documentation. The student must inspect and understand the work,
check permitted assistance with the module guidance and acknowledge it accurately.
No activity dates, attendance or test outcomes have been invented.

OFFICIAL TECHNICAL REFERENCES
https://docs.djangoproject.com/en/5.2/intro/install/
https://docs.djangoproject.com/en/5.2/topics/auth/default/
https://docs.djangoproject.com/en/5.2/topics/db/transactions/
https://docs.djangoproject.com/en/5.2/topics/testing/tools/
