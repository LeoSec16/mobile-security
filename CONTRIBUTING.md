# Contributing

Thanks for your interest in improving `mobile-security`.

## Ground rules

- This project is for **authorized** security testing only. Contributions must
  not add functionality whose only purpose is to attack systems without
  authorization.
- **Never commit real secrets, real client/project names, real bundle IDs, real
  report hashes, or real target identifiers.** Use generic placeholders
  (`com.example.sampleapp`, synthetic keys) in code, docs, tests, and examples.
- Keep examples and fixtures synthetic.

## Development setup

```bash
python -m pip install -r requirements.txt
python tools/test_mobile_tools.py
```

For the static-only container (apktool/jadx are downloaded at build time):

```bash
docker build -t mobile-security:dev .
```

## Before opening a pull request

CI runs on every push/PR and must be green:

1. **Secret scan** — `gitleaks` and `trufflehog` (verified) must report nothing.
   A local pre-check:
   ```bash
   docker run --rm -v "$PWD:/repo" zricethezav/gitleaks:latest detect --source=/repo --no-git --config=/repo/.gitleaks.toml
   docker run --rm -v "$PWD:/repo" trufflesecurity/trufflehog:latest filesystem /repo --only-verified
   ```
2. **Unit tests** — `python tools/test_mobile_tools.py` (all tests pass).
3. **Docker build + Trivy** — the image builds and Trivy finds no CRITICAL/secret
   issues (documented base-OS exceptions live in `.trivyignore`).

## Style

- Python: standard library preferred where reasonable; keep modules importable
  and testable. Run `python -m py_compile tools/*.py` before submitting.
- Docs: Markdown, keep the existing structure and tone.

## PR checklist

- [ ] No real engagement identifiers or secrets (see rule above)
- [ ] Tests added/updated and passing
- [ ] `gitleaks` / `trufflehog` clean
- [ ] Docker build + Trivy gate passes
- [ ] README/docs updated for user-facing changes
