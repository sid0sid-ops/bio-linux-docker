# Contributing to bio-linux-docker

Contributions, bug reports, and documentation improvements are welcome!

## Workflow
1. Fork or branch from `main` (for example, `feat/your-change` or `fix/your-fix`).
2. Keep changes focused and minimal—avoid adding unnecessary background services or image bloat.
3. Run local checks before opening a Pull Request:
   ```bash
   python3 -m unittest discover -s tests -v
   bash -n get-deps.sh scripts/smoke-test.sh root/scripts/entrypoint.sh root/scripts/clean-desktop.sh
   docker compose config -q
   ```
4. If your change affects the container image or runtime scripts, also verify `docker compose up -d --build` and `./scripts/smoke-test.sh`.
5. Open a Pull Request against `main` and ensure the CI workflow passes.
