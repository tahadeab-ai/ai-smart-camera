# Contributing to AI Smart Camera

Use an isolated cloud or development environment. Do not commit access tokens, environment files with credentials, model weights, or private images and videos.

## Set up and verify a change

The hosted workflows use Python 3.11 and Node.js 20. From the repository root:

```bash
python -m pip install -r requirements-dev.txt
ruff check .
pytest -v tests/ --cov=app --cov-report=term-missing
cd frontend
npm ci
npm test
npm run build
```

Do not replace the frontend lockfile workflow with an unpinned install. See the [development guide](docs/development.md) for backend test organization and the [Docker workflow](.github/workflows/docker-build.yml) for the CPU smoke test with verified model weights.

For a UI change, state the browser version and viewports used. Include keyboard and focus checks for interactive settings; label mobile emulation separately from testing on a physical device. For a stream change, use generated frames or explicit test assets and cover reconnect, missing permission, reset, or backpressure when relevant. Do not present screenshots, model-only timings, or mocked stream tests as proof of live throughput.

## Open a pull request

1. Keep each change focused and describe the behavior or documentation it changes.
2. Add a regression test when a behavior changes. State the commands run, their results, and what you did not test.
3. Wait for the applicable CI and Docker checks and respond to review feedback.

Report ordinary bugs with the commit or version, expected behavior, and reproduction steps that do not include sensitive material. For a security issue, use [GitHub's Security tab](https://github.com/tahadeab-ai/ai-smart-camera/security) to report privately if available. If private reporting is unavailable, request a private reporting channel without publishing vulnerability details, tokens, or private captured material. See the [threat model](docs/security.md) for application boundaries.

Contribution credit comes from [the repository's Git history](https://github.com/tahadeab-ai/ai-smart-camera/graphs/contributors). Preserve existing notices and do not introduce model or dependency assets whose distribution rights are unclear.
