#!/usr/bin/env python3
"""Validación local, sin Azure, del paquete Hito 4."""

from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
CD = (ROOT / ".github" / "workflows" / "cd.yml").read_text(encoding="utf-8")
COMPOSE = (ROOT / "compose.yaml").read_text(encoding="utf-8")
DEPLOY_COMPOSE = (ROOT / "compose.deploy.yaml").read_text(encoding="utf-8")
SCRIPT = (ROOT / "scripts" / "deploy-hito4.sh").read_text(encoding="utf-8")

checks = []


def check(name, condition, detail=""):
    checks.append((name, bool(condition), detail))


check("cd.yml usa workflow_run de CI", "workflow_run:" in CD and 'workflows: ["CI"]' in CD)
check("workflow_run solo completed/main", "types: [completed]" in CD and "branches: [main]" in CD)
check("CI debe ser success", "conclusion == 'success'" in CD)
check("solo push", "event == 'push'" in CD)
check("solo rama main", "head_branch == 'main'" in CD)
check("solo repositorio propio", "head_repository.full_name == github.repository" in CD)
check("checkout del commit exacto", "workflow_run.head_sha" in CD and "persist-credentials: false" in CD)
check("Terraform fijado", "terraform_version: 1.17.2" in CD)
check("OIDC y permiso id-token", "azure/login@v2" in CD and "id-token: write" in CD)
check("OIDC limitado al plan", "OIDC solo para el provider durante plan" in CD)
check("GHCR usa repository_owner", "username: ${{ github.repository_owner }}" in CD)
check("backend-config existente", "resource_group_name=rg-voltshare-hito3" in CD and "container_name=tfstate" in CD)
check("sin -lock=false", "-lock=false" not in CD)
check("sin apply/destroy en CD", "terraform apply" not in CD and "terraform destroy" not in CD)
check("plan con detailed-exitcode", "terraform plan" in CD and "-detailed-exitcode" in CD)
check("código 2 bloquea", 'if [ "$code" -eq 2 ]' in CD and "exit 1" in CD)
check("código 0 permite continuar", 'if [ "$code" -eq 0 ]' in CD and "exit 0" in CD)
check("deploy depende de auditoría", "needs: reconciler-audit" in CD)
check("runner privado", "runs-on: [self-hosted, linux, hito4]" in CD)
check("GHCR con packages: read", "docker/login-action@v3" in CD and "packages: read" in CD)
check("tag SHA, no solo latest", "sha-${short}" in CD and "sha-${HEAD_SHA}" in CD)
check("compose base sin image", "image:" not in COMPOSE)
check("override fija proyecto", "name: voltshare" in DEPLOY_COMPOSE)
check("override usa IMAGE_TAG", all(f"voltshare-{svc}:${{IMAGE_TAG" in DEPLOY_COMPOSE for svc in ("sites", "charging", "frontend")))
check("pull_policy always", DEPLOY_COMPOSE.count("pull_policy: always") == 3)
check("script conserva volúmenes", "down -v" not in SCRIPT and "--remove-orphans" not in SCRIPT)
check("script tiene healthchecks", SCRIPT.count("curl -fsS") == 3)
check("script tiene rollback", "rollback" in SCRIPT and ".hito4-previous-tag" in SCRIPT)
check("sin puerto 8003", all("8003" not in t for t in (CD, DEPLOY_COMPOSE, SCRIPT)))
check("sin valor sensible hardcodeado", not any(k in CD for k in ("client_secret: ", "access_key: ", "password: abc")))
check("documento OIDC/RBAC", (ROOT / "docs" / "evidence" / "hito4-oidc-rbac.md").exists())

for name, ok, detail in checks:
    print(f"{'OK' if ok else 'FAIL'}  {name}" + (f" :: {detail}" if detail else ""))

failed = [name for name, ok, _ in checks if not ok]
print(f"\n{len(checks) - len(failed)}/{len(checks)} checks passed")
if failed:
    print("Failed: " + ", ".join(failed))
    sys.exit(1)
