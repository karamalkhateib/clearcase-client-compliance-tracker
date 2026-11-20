CLEARCASE CLIENT COMPLIANCE TRACKER: SPRINT 1

Purpose
Local SWE6011 coursework application for fictional client onboarding records.
Python + Django + SQLite; HTML/CSS pages, no front-end build system.

Implemented scope
SCRUM-5 / US-01: staff login and POST logout.
SCRUM-6 / US-02: authenticated, active staff access; no public registration.
SCRUM-7 / US-03: create clients with required name, email and country.
SCRUM-8 / US-04: paginated list and individual profile; empty and missing states.
SCRUM-9 / US-05: edit profile; generated ID, date and status cannot be edited.
SCRUM-23 / TK-01: reproducible environment, migrations and local source history.
Compliance checklists, decisions, risk ratings and dashboard belong to Sprint 2.

Run on Windows PowerShell from this folder
1. python -m venv .venv
2. .\.venv\Scripts\python.exe -m pip install -r requirements.txt
3. .\.venv\Scripts\python.exe manage.py migrate
4. .\.venv\Scripts\python.exe manage.py seed_demo
5. .\.venv\Scripts\python.exe manage.py runserver 127.0.0.1:8000
6. Open http://127.0.0.1:8000/ and use the account in .demo-credentials.txt.

A start.ps1 script is provided after the initial setup above.
If python is not on PATH, use the Python executable installed on your computer.
The seed command is safe to rerun: it does not replace passwords or client records.
To provision an administrator: .\.venv\Scripts\python.exe manage.py createsuperuser
Use /admin/ as that administrator to provision other staff accounts.

Test
.\.venv\Scripts\python.exe manage.py check
.\.venv\Scripts\python.exe manage.py test --verbosity 2
Tests use a separate temporary database; normal demo data is preserved.
TC-01 to TC-09 correspond to Zephyr cases SCRUM-T1 to SCRUM-T9.
Extra tests cover staff permissions, CSRF, unsafe redirects, escaping and pagination.
On 20 November 2026, all 15 automated tests passed. The nine acceptance results
were recorded in Zephyr cycle SCRUM-R1 with the test-method mappings and actual
outcomes. Execution used the local Django runner, not Zephyr cloud automation.
The student walkthrough and tutor review and retrospective are still pending.

How the code fits together
config/urls.py connects URLs to views.
clients/models.py defines the stored client record.
clients/forms.py restricts editable fields and validates input.
clients/views.py checks access, reads/writes records and chooses the page.
templates/ contains HTML; static/app.css controls appearance.
clients/tests.py verifies the acceptance behaviour.
clients/migrations/ records database schema changes.

Local use
Run on loopback only. DEBUG is enabled for this coursework build.
The app is not production ready: deployment hardening, HTTPS and login throttling
would need separate work before an Internet-facing release. Do not enter real
identity documents or financial client data. The local database, secret and demo
credentials are excluded from Git and should not be submitted as evidence.

Development assistance
This initial implementation, test suite and setup documentation were produced
with Codex assistance. The student should run, inspect and understand the code,
record their own changes and reflect accurately on the assistance used.

Official technical references
https://docs.djangoproject.com/en/5.2/intro/install/
https://docs.djangoproject.com/en/5.2/topics/auth/default/
https://docs.djangoproject.com/en/5.2/topics/testing/tools/
