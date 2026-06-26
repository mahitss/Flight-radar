# Contributing Guide: SkylineIQ Monorepo

We follow strict enterprise development standards.

## 1. Commit Message Conventions
Commit messages must follow **Conventional Commits**:
- `feat: <description>`: New service feature additions.
- `fix: <description>`: Regression/error fixes.
- `docs: <description>`: Code documentation updates.
- `refactor: <description>`: Restructuring files without adding features.

## 2. Formatting Guidelines
- **Python**: PEP-8 alignment checked via Flake8. Run:
  ```bash
  make lint
  ```
- **Node/TypeScript**: ESLint standards.
- Run tests before submitting a Pull Request:
  ```bash
  make test
  ```
