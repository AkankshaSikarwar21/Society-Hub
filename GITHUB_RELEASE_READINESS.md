# SocietyHub GitHub Release-Readiness Checklist

This document prepares a future release review only. It does not create a GitHub repository, publish code, create a release, or perform a deployment.

## Repository preparation

Before the first public GitHub publication:

- Initialize or confirm a Git repository.
- Add a meaningful repository description and license after project owner approval.
- Review every committed file for secrets, credentials, personal data, database backups and environment files.
- Confirm `.env` is excluded by `.gitignore`.
- Confirm `db.sqlite3`, `*.sqlite3`, `*.bak`, `staticfiles/`, `media/`, `venv/` and IDE folders are excluded.
- Keep `.env.example` tracked with placeholders only.
- Keep no real hostnames, SMTP credentials, secret keys or database credentials in source or documentation.
- Remove local backup artifacts before public publication if they contain personal or application data.
- Ensure `DEPLOYMENT.md` remains documentation-only and does not contain executable deployment secrets.

## Required secret review

Before committing or publishing:

- Search source and documentation for `SECRET_KEY`, passwords, SMTP credentials and database URLs.
- Confirm no real `.env` file is staged.
- Confirm no SQLite database or backup is staged.
- Confirm no generated `staticfiles/` or `media/` content is staged.
- Rotate any credential that may already have been exposed.

## Recommended GitHub controls

After repository creation and owner approval:

- Configure branch protection for the default branch.
- Require pull-request review and passing checks.
- Add secret-scanning and dependency review where available.
- Enable two-factor authentication for maintainers.
- Limit repository and Actions permissions to least privilege.
- Store production secrets only in the deployment platform or approved GitHub Actions secrets.
- Do not store production credentials in GitHub Actions workflow YAML.

## Release checklist

Complete every item before a release:

- `python manage.py check` passes locally.
- `python manage.py makemigrations --check --dry-run` reports no pending changes.
- `python manage.py test` passes.
- `python manage.py collectstatic --noinput` succeeds.
- `pip-audit -r requirements.txt` passes or all findings are documented and approved.
- Production deployment check passes with no unresolved secret or host configuration error.
- HSTS is configured conservatively after real domain verification.
- PostgreSQL migration is complete or explicitly deferred.
- Database backup and rollback procedures are documented and tested.
- Smoke tests cover authentication and resident isolation.
- Production SMTP, domain, TLS and proxy variables are supplied by the infrastructure owner.
- No actual domain or credential placeholder is invented.

## Release blockers

A public release remains blocked until:

- A real hosting domain is approved.
- HTTPS termination and trusted-proxy configuration are approved.
- A production secret key is stored outside source control.
- Allowed hosts and CSRF origins are set to real domains.
- PostgreSQL migration is approved and staged if SQLite is not retained.
- Static hosting is configured.
- The hosting platform and WSGI process are selected.
- A review of `.env`, database, backups and generated assets is complete.

No paid hosting, domain registration, public deployment or GitHub publication is authorized by this checklist.
