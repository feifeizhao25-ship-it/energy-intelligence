# CI 精简对照（2026-12-05，草稿 PR）

主 CI = `.github/workflows/ci.yml`（名称「新能源智库 CI」）。检查只在 PR→main 与 push→main 触发
（仓库没有 `develop` 分支，旧触发里的 `develop` 为无效项）。

## 旧检查 → 新检查

| 旧工作流 / job | 新位置 | 说明 |
|---|---|---|
| Test Gate / Python Unit Tests | ci.yml `backend-test` | postgis16+redis7，alembic 迁移校验（独立库）、全量 pytest、`--cov-fail-under=55`（app+skills） |
| Test Gate / Authorization & Market Isolation | ci.yml `backend-test` | 6 个测试文件均在 `tests/` 全量内 |
| Test Gate / Coverage Gate (≥55%) | ci.yml `backend-test` | pytest `--cov-fail-under=55`（同口径） |
| Test Gate / API Contract Test | ci.yml `backend-test` | 4 个测试文件均在 `tests/` 全量内 |
| Test Gate / Node.js Unit Tests | ci.yml `node-unit` | 命令不变 `pnpm test:unit:coverage` |
| Test Gate / E2E Tests | ci.yml `e2e` | 仅装 chromium（playwright.config.ts 只有 chromium 项目） |
| Test Gate / Test Summary | ci.yml `ci-gate` | 汇总门 |
| Tests / unit-tests | ci.yml `backend-test` | 同上 |
| Tests / integration-tests | ci.yml `backend-test` | 3 个测试文件均在 `tests/` 全量内 |
| Tests / e2e-tests | ci.yml `e2e` | 同上 |
| Full Test Suite / Backend Tests | ci.yml `backend-test` | 同上；`TEST_DATABASE_URL`/`SUPERUSER_DATABASE_URL` 已设置 |
| Full Test Suite / API Contract Tests | ci.yml `backend-test` | 同上 |
| Full Test Suite / E2E Tests (Playwright) | ci.yml `e2e` | 同上 |
| Full Test Suite / Generate Test Report | ci.yml `ci-gate` | 汇总门 |
| Quality Gate / Coverage Gate | ci.yml `backend-test` 步骤 “Coverage gate (app only, >=55%)” | 口径不变：仅 app 目录 ≥55% |
| Quality Gate / Complexity Gate、Duplication Gate | 保留（quality-gate.yml） | 仅加 timeout / concurrency，触发收窄到 PR→main |
| 新能源智库 CI / Backend Test | ci.yml `backend-test` | 现为全量（含 slow） |
| 新能源智库 CI / Translation Coverage Check | ci.yml `verification-scripts` “Language isolation” | 两处运行同一脚本 `verify_language_isolation.py` |
| 新能源智库 CI / Frontend CN、Global Build、Lint、Verification Scripts | 保留 | 仅加 timeout |
| Mobile Quality / language | ci.yml `verification-scripts` “Language isolation” | 同一脚本 |
| Mobile Quality / flutter（4 个版本） | 保留 | 触发收窄到 main，加 concurrency/timeout |
| Runtime Production Images / verify 中的 web-int 构建、public-build-config 守卫、`render_cn_compose.py --check`、`test_cn_compose.py` | ci.yml `runtime-verify` | 这些检查此前只在 push main 后（发布前）才跑 |
| Security Gate（bandit、pip-audit、trufflehog、npm-audit×5、trivy、checkov、codeql×2） | 全部保留 | 仅加 timeout / concurrency，触发收窄到 main |
| Knowledge improvement audit | 保留 | 原先任何分支 push 都会触发，改为 PR→main + push main（paths 不变） + 定时 |

## 分支保护提醒

若分支保护 / ruleset 里把 Test Gate、Tests、Full Test Suite、Coverage Gate 等旧名称设为必需检查，
合并本 PR 后需要改成 `CI Gate`（或 `Backend Test (Python 3.12)` 等新名称），否则 PR 会一直等待不存在的检查。
本 PR 不改任何仓库设置。
