"""Pruebas locales de coherencia del Hito 4 (sin Azure ni Docker)."""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CD = (ROOT / ".github" / "workflows" / "cd.yml").read_text(encoding="utf-8")
DEPLOY_COMPOSE = (ROOT / "compose.deploy.yaml").read_text(encoding="utf-8")
SCRIPT = (ROOT / "scripts" / "deploy-hito4.sh").read_text(encoding="utf-8")


def test_workflow_run_after_successful_ci_push_on_main():
    assert "workflow_run:" in CD
    assert 'workflows: ["CI"]' in CD
    assert "types: [completed]" in CD
    assert "branches: [main]" in CD
    assert "conclusion == 'success'" in CD
    assert "event == 'push'" in CD
    assert "head_branch == 'main'" in CD
    assert "head_repository.full_name == github.repository" in CD


def test_reconciler_audit_blocks_drift():
    assert "needs: reconciler-audit" in CD
    assert "-detailed-exitcode" in CD
    assert 'if [ "$code" -eq 2 ]' in CD
    assert "audit=blocked" in CD


def test_deploy_uses_sha_tags_and_private_runner():
    assert "runs-on: [self-hosted, linux, hito4]" in CD
    assert "sha-${short}" in CD
    assert "sha-${HEAD_SHA}" in CD
    assert "packages: read" in CD


def test_deploy_compose_keeps_project_and_volumes():
    assert "name: voltshare" in DEPLOY_COMPOSE
    assert DEPLOY_COMPOSE.count("pull_policy: always") == 3
    assert "down -v" not in SCRIPT
    assert "--remove-orphans" not in SCRIPT


def test_no_destructive_or_public_access_shortcuts():
    assert "-lock=false" not in CD
    assert "terraform apply" not in CD
    assert "terraform destroy" not in CD
    assert "8003" not in CD
    assert "8003" not in DEPLOY_COMPOSE
