# Dependency vulnerability scanning

The GitHub Actions workflow audits both backend and frontend dependencies on each CI run.

## Commands

Backend:

```bash
cd backend
python -m pip install --upgrade pip pip-audit
pip-audit -r requirements.txt
```

Frontend:

```bash
cd frontend
npm install
npm audit --audit-level=high
```

## Failure policy

- A known Python dependency vulnerability reported by `pip-audit` fails the audit job.
- npm vulnerabilities at **high** or **critical** severity fail the audit job; lower-severity findings remain visible in the command output for triage.
- Review the advisory, affected dependency path, and available fixed version before changing constraints.
- Update dependency constraints deliberately, rerun backend tests, frontend build, and the audit.
- Do not suppress an advisory without a documented reason and an owner for follow-up.

## Initial finding

The first audit detected `pytest 8.4.2` (PYSEC-2026-1845). The backend test dependency was raised to `pytest>=9.0.3,<10.0`, the published fixed-version range. The first npm audit also found the vulnerable Vite/esbuild dependency chain (esbuild <=0.24.2, affecting Vite <=6.4.5). Vite was raised to `^6.4.6`, which stays within the supported Vite 6 range for the current React plugin. CI must pass the audit again before this issue is closed.

## Reproducibility note

The repository currently declares compatible version ranges rather than committing an npm lockfile. The npm audit runs after `npm install` in CI and therefore audits the dependency resolution produced by that install. Committing and maintaining a lockfile is a separate reproducibility improvement.
