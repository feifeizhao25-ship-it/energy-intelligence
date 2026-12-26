#!/usr/bin/env python3
"""Fail CI when production-facing code can present synthetic results as real."""

from pathlib import Path
import sys


ROOT = Path(__file__).resolve().parents[1]

GRADLE_MIRROR_SCRIPT = ROOT / "scripts" / "gradle-cn-mirrors.init.gradle"
errors: list[str] = []

# The supported Python services live under runtime/backend, services/ and 后端/.
# A former import accidentally committed truncated extraction fragments under
# top-level backend/; fail if that shadow tree is ever reintroduced.
legacy_backend = ROOT / "backend"
if legacy_backend.exists() and any(legacy_backend.rglob("*.py")):
    errors.append(
        "backend/: unsupported shadow backend contains Python sources; "
        "use runtime/backend, services/ or 后端 instead"
    )


def require(path: str, text: str) -> None:
    target = ROOT / path
    if not target.is_file():
        errors.append(f"{path}: required production source file is missing")
        return
    content = target.read_text(encoding="utf-8")
    if text not in content:
        errors.append(f"{path}: missing production guard {text!r}")


def _is_test_source(file: Path) -> bool:
    # 测试文件不进生产包；它们为了断言「某个词被禁止」必须写出这个词
    # （例如 lib/ops/banned-overseas.test.ts 断言 OPENROUTER_API_KEY 在海外变量名单里）。
    name = file.name
    return ".test." in name or ".spec." in name or "__tests__" in file.parts


def forbid_tree(path: str, patterns: tuple[str, ...]) -> None:
    for file in (ROOT / path).rglob("*"):
        if file.suffix not in {".ts", ".tsx", ".js", ".jsx"} or not file.is_file():
            continue
        if _is_test_source(file):
            continue
        content = file.read_text(encoding="utf-8")
        for pattern in patterns:
            if pattern in content:
                errors.append(f"{file.relative_to(ROOT)}: forbidden production UI text {pattern!r}")


require(
    "services/knowledge-service/app/skills/knowledge_management.py",
    "synthetic fallback is disabled in production",
)
require(
    "services/ai-engine/app/vector_store/milvus_client.py",
    "refusing to generate synthetic production embeddings",
)
require(
    "services/ai-engine/app/skills/v31_new_skills.py",
    "No synthetic result was generated.",
)
require(
    "runtime/backend/app/services/resource_service.py",
    "production calculations never use synthetic data",
)
require(
    "runtime/backend/app/services/nasa_power_service.py",
    "NASA POWER solar resource data is currently unavailable",
)
require(
    "runtime/backend/app/routers/reports.py",
    "仅使用当前用户拥有的真实项目数据",
)
require(
    "runtime/backend/app/routers/reports.py",
    "财务模型缺少可核验的数据来源",
)
require(
    "runtime/backend/Dockerfile",
    "fonts-noto-cjk",
)
require(
    "runtime/web/src/lib/api/semantic-scholar.ts",
    "未返回任何替代或模拟论文",
)
require(
    "runtime/web/src/app/api/v1/papers/search/route.ts",
    "UPSTREAM_UNAVAILABLE",
)
require(
    "runtime/web/src/lib/api/arxiv.ts",
    "https://export.arxiv.org/api/query",
)
require(
    "runtime/web/src/lib/api/openalex.ts",
    "未返回模拟论文",
)
require(
    "runtime/web/src/app/api/papers/chat/route.ts",
    "NO_VERIFIED_EVIDENCE",
)
require(
    "runtime/web/src/lib/papers/search.ts",
    "全部学术数据源暂时不可用，未返回空结果或模拟论文",
)
require("runtime/web/src/lib/papers/rag.ts", "validateRagMetadata")
require("runtime/web/src/lib/papers/rag-metadata.ts", "RAG 来源已过期")
require("runtime/web/src/lib/papers/rag-metadata.test.ts", "拒绝过期、未来和非法检索日期")
require(
    "runtime/web/src/lib/crawler/policy-crawler.ts",
    "绝不回退到静态补贴金额或伪造的 /mock 链接",
)
require(
    "web-frontend/src/lib/crawler/policy-crawler.ts",
    "Never substitute static amounts or invented `/mock` links",
)
forbid_tree(
    "web-frontend/src/lib/crawler",
    ("getMockPoliciesForRegion", "sourceUrl: 'https://fgw", "sourceUrl: 'https://fzggw"),
)
require(
    "runtime/web/src/app/api/papers/search/route.ts",
    "UPSTREAM_UNAVAILABLE",
)
require(
    "runtime/web/src/lib/papers/rag.ts",
    "prisma.documentChunk",
)
if (ROOT / "runtime/web/src/lib/supabase.ts").exists():
    errors.append("runtime/web/src/lib/supabase.ts: 国内版不接境外托管数据库，该文件必须删除")
require(
    "runtime/docker-compose.production.yml",
    "OPENALEX_CONTACT_EMAIL is required",
)
require(
    "runtime/web/src/lib/ai/router.ts",
    "AI 服务已拒绝生成替代内容",
)
require(
    "runtime/web/src/lib/ai/router.ts",
    "向量服务已拒绝生成替代向量",
)
require(
    "runtime/web/src/app/api/orchestrator/route.ts",
    "当前账号还没有项目，请先创建项目",
)
require(
    "runtime/web/src/app/(dashboard)/projects/page.tsx",
    "今日发电', value: '待接入",
)
require(
    "runtime/web/src/app/(dashboard)/projects/[id]/page.tsx",
    "尚无已采集的发电数据",
)
require(
    "runtime/web/src/app/(dashboard)/projects/[id]/page.tsx",
    "暂无真实告警记录",
)
require(
    "runtime/web/src/contexts/StationContext.tsx",
    "const INITIAL_STATIONS: Station[] = [];",
)
require(
    "runtime/web/src/contexts/StationContext.tsx",
    "const INITIAL_ISSUES: Issue[] = [];",
)
require(
    "runtime/web/src/app/(dashboard)/referral/page.tsx",
    "系统不会生成示例邀请码、虚构好友记录或未配置的返现承诺",
)
require("runtime/web/src/proxy.ts", "'/terms'")
require("runtime/web/src/proxy.ts", "'/privacy'")
require(
    "runtime/web/src/app/api/projects/diagnosis/route.ts",
    "NO_VERIFIED_TELEMETRY",
)
# 项目级监控/分析/报告接口自 5311dff 起共用 lib/maintenance/project-telemetry.ts：
# 没有已入库的经验证遥测就返回 503 TELEMETRY_NOT_CONNECTED，不生成模拟曲线。
PROJECT_TELEMETRY = "runtime/web/src/lib/maintenance/project-telemetry.ts"
require(PROJECT_TELEMETRY, "if (!rows.length) return { error: NextResponse.json(UNAVAILABLE, { status: 503 }) };")
require(PROJECT_TELEMETRY, "error: 'TELEMETRY_NOT_CONNECTED'")
for telemetry_route in (
    "runtime/web/src/app/api/projects/[id]/monitoring/route.ts",
    "runtime/web/src/app/api/projects/[id]/analytics/route.ts",
    "runtime/web/src/app/api/projects/[id]/reports/route.ts",
):
    require(telemetry_route, "const loaded = await loadOwnedSamples(id);")
    require(telemetry_route, "if ('error' in loaded) return loaded.error;")
require("runtime/web/src/app/api/v1/projects/[id]/monitoring/route.ts", "503")
require(
    "runtime/web/src/lib/api/nasa-power.ts",
    "历史气象数据暂时不可用，请稍后重试",
)
require(
    "runtime/web/src/lib/api/nasa-power.ts",
    "direction: null",
)
forbid_tree(
    "web-global/src",
    (
        "realbackend",
        "backendreal",
        'https://docs.example.com/',
        'https://example.com/wp',
        "mock-user-id",
    ),
)
forbid_tree(
    "runtime/web/src",
    (
        "超级测试账号硬编码逻辑",
        "dev-master-id",
        "cus_demo",
        "模拟支付成功",
        "MOCK_PAY_",
        "400-888-8888",
        "business@xinnengyuan.com",
        "sourceUrl: 'https://fgw.sh.gov.cn/mock'",
        "sourceUrl: 'https://fgw.beijing.gov.cn/mock'",
        "sourceUrl: 'https://fgw.jiangsu.gov.cn/mock'",
        "sourceUrl: 'https://fzggw.zj.gov.cn/mock'",
        "sourceUrl: 'https://fzggw.gd.gov.cn/mock'",
        "const mockQuestions = [",
        "let questions: Question[] = [",
        "const mockPapers = [",
        "Math.floor(Math.random() * 5)",
        "mock-el-original.jpg",
        "Mock JSON response",
        "const projectsData = [",
        "const demoNotifications = [",
        "export-mock-1",
        "@supabase/",
        "requireSupabaseAdmin",
    ),
)
require(
    "runtime/web/src/lib/maintenance/solar-advanced.ts",
    "未生成任何诊断结果",
)
require(
    "runtime/web/src/lib/maintenance/wind-advanced.ts",
    "叶片图像分析服务尚未接入经验证的生产模型",
)
require(
    "runtime/web/src/app/api/community/questions/route.ts",
    "COMMUNITY_STORAGE_UNAVAILABLE",
)
require("runtime/web/src/app/api/v1/projects/route.ts", "未返回示例数据")
require("runtime/web/src/app/api/v1/projects/[id]/route.ts", "userId: keyData.userId")
require("runtime/web/src/app/api/exports/route.ts", "未生成随机数据")
require("runtime/web/src/lib/ai/router.ts", "https://api.siliconflow.cn/v1")
require("runtime/web/src/lib/ai/router.ts", "Math.min(4096")
require("runtime/backend/app/services/ai_service.py", '"zdr": True')
require("runtime/backend/app/services/ai_service.py", 'market == "global"')
require("runtime/backend/app/services/ai_service.py", 'market == "cn"')
require("runtime/backend/app/services/ai_service.py", "chat_openai_with_metadata")
require("runtime/backend/app/api/v1/ai_assistant.py", '"ai_metadata"')
require("runtime/backend/app/api/v1/ai_assistant.py", "_market_for_user")
require("runtime/backend/app/services/alipay_service.py", "FAST_INSTANT_TRADE_PAY")
require("runtime/backend/app/services/alipay_service.py", "verify_callback")
require("runtime/backend/app/api/v1/billing.py", ".with_for_update()")
require("runtime/backend/app/api/v1/billing.py", "paid_amount != order.amount_cny")
require("runtime/backend/alembic/versions/0004_payment_orders.py", "provider_trade_no")
require("runtime/docker-compose.production.yml", "ALIPAY_SELLER_ID is required")
require("runtime/web/src/lib/payments/alipay.ts", "RSA-SHA256")
require("runtime/web/src/app/api/membership/alipay/notify/route.ts", "Serializable")
require("runtime/web/src/app/api/membership/alipay/notify/route.ts", "Number(payment.amount) !== totalAmount")
require("runtime/web/src/app/(dashboard)/checkout/checkout-client.tsx", "支付宝支付")
require("runtime/backend/app/schemas/auth.py", "data_transfer_consent")
require("android-cn/lib/services/api_service.dart", "'market': 'cn'")
require("ios-cn/lib/services/api_service.dart", "'market': 'cn'")
require("android-global/lib/services/api_service.dart", "'market': 'global'")
require("ios-global/lib/services/api_service.dart", "'market': 'global'")
forbid_tree("runtime/web/src", ("OPENROUTER_API_KEY", "openrouter.ai"))
for mobile_root in ("android-global/lib", "ios-global/lib"):
    forbid_tree(
        mobile_root,
        (
            "http://116.62.32.43",
            "MockData.projects",
            "MockData.weeklyGen",
            "847 GWh",
            "\$46.6M",
            "Fallback: compute locally",
            "Navigator.pushReplacementNamed(context, '/main');\n  }",
        ),
    )
    require(
        f"{mobile_root}/services/api_service.dart",
        "API_BASE_URL must be supplied as an HTTPS URL",
    )
    require(
        f"{mobile_root}/screens/auth/login_screen.dart",
        "await ApiService.login",
    )
    require(
        f"{mobile_root}/screens/auth/register_screen.dart",
        "await ApiService.register",
    )
    require(
        f"{mobile_root}/screens/resource/solar_resource_screen.dart",
        "Verified solar resource data is temporarily unavailable",
    )
    require(
        f"{mobile_root}/screens/finance/wind_finance_screen.dart",
        "await ApiService.calcWindFinance",
    )
    require(
        f"{mobile_root}/screens/finance/storage_finance_screen.dart",
        "await ApiService.calcStorageFinance",
    )
    require(
        f"{mobile_root}/screens/operations/cleaning_screen.dart",
        "await ApiService.calculateCleaningSchedule",
    )
    require(
        f"{mobile_root}/screens/operations/anomaly_screen.dart",
        "No synthetic alerts are shown",
    )
for mobile_root in ("android-cn/lib", "ios-cn/lib"):
    require(
        f"{mobile_root}/screens/operations/anomaly_screen.dart",
        "不会生成示例设备、随机指标或虚构损失",
    )
    forbid_tree(
        mobile_root,
        (
            "Deterministic mock anomalies",
            "山东德州100MW光伏",
            "estimatedLoss': 18600.0",
        ),
    )
require(
    "runtime/backend/app/api/v1/finance.py",
    "storage_response",
)
require(
    "runtime/backend/app/services/finance_calc.py",
    "storage-arbitrage-v1.1",
)
require(
    "runtime/backend/app/api/v1/operations.py",
    "cleaning-economic-interval-v1.0",
)
require(
    "runtime/backend/app/api/v1/operations.py",
    "系统不会返回模拟健康分、告警、发电量或设备状态",
)
require(
    "runtime/backend/app/api/v1/resource.py",
    "Project.id == project_id, Project.user_id == user_id",
)
require(
    "runtime/backend/app/api/v1/resource.py",
    "if project_id:",
)
# 运维页自 5311dff 起是真实的诊断工作台：只用用户在本页填写的数字，
# 由登录后的 /api/maintenance/diagnostics 本地计算，不再跳走，也不展示演示数据。
for maintenance_page in (
    "runtime/web/src/app/(dashboard)/maintenance/page.tsx",
    "runtime/web/src/app/[locale]/(dashboard)/maintenance/page.tsx",
):
    require(maintenance_page, "<DiagnosticsWorkbench />")
WORKBENCH = "runtime/web/src/components/maintenance/DiagnosticsWorkbench.tsx"
require(WORKBENCH, "fetch('/api/maintenance/diagnostics'")
require(WORKBENCH, "只使用本页填写的数字")
require(
    "runtime/web/src/app/api/maintenance/diagnostics/route.ts",
    "if (!session?.user?.id) return NextResponse.json({ error: '请先登录' }, { status: 401 });",
)
for pattern in ("Math.random", "MockData", "mockData", "demoData"):
    if pattern in (ROOT / WORKBENCH).read_text(encoding="utf-8"):
        errors.append(f"{WORKBENCH}: forbidden production UI text {pattern!r}")
require("runtime/web/src/app/api/dashboard/route.ts", "buildPersonalDashboard")
require("runtime/web/src/app/api/papers/graph/route.ts", "VERIFIED_CITATION_GRAPH_UNAVAILABLE")
require("runtime/web/src/app/api/projects/unlock/route.ts", "VERIFIED_ENTITLEMENT_REQUIRED")
require("runtime/web/src/app/api/projects/[id]/stations/route.ts", "STATION_LIMIT_REACHED")
require("runtime/web/src/app/api/projects/[id]/stations/route.ts", "尚无经验证的 SCADA/IoT 测量数据")
# SiteWizard（假的选址向导，展示编造的测算）已删除；不再要求它存在。
require("runtime/web/src/app/api/projects/report/route.ts", "SERVER_REPORT_EXPORT_REQUIRED")
for route, destination in (
    ("runtime/web/src/app/my/achievements/page.tsx", "/achievements"),
    ("runtime/web/src/app/[locale]/(dashboard)/projects/page.tsx", "/projects"),
    ("runtime/web/src/app/[locale]/(dashboard)/calculator/result/page.tsx", "/calculator"),
):
    require(route, f"redirect('{destination}')")
require(
    "runtime/web/src/app/(dashboard)/calculator/result/page.tsx",
    "data.metadata?.calculationId || data.metadata?.snapshotId || '尚未生成'",
)
forbid_tree(
    "runtime/backend/app/api/v1",
    (
        "_mock_health_data",
        '"overall_score": round(overall',
        '"capacity_factor": 0.215',
    ),
)
forbid_tree(
    "runtime/web/src/app/api",
    (
        "stationsDb",
        "模拟用户数据汇总",
        "模拟知识图谱数据",
        "reportStatus: 'READY'",
        "power: Math.random()",
        "BR-{Math.random()",
    ),
)
require(
    "runtime/backend/app/main.py",
    "v1_operations.router",
)
require(
    "runtime/backend/app/main.py",
    "personalization.router",
)
require(
    "runtime/backend/app/api/v1/ai_assistant.py",
    '@router.post("/chat-json")',
)
for mobile_root in ("android-cn/lib", "ios-cn/lib"):
    forbid_tree(
        mobile_root,
        (
            "http://116.62.32.43",
            "http://localhost:4002",
            "mockData",
            "MockData",
            "Fallback: compute locally",
            "项目已创建",
            "年均GHI: 1456.8",
            "项目IRR: 12.47%",
            "综合健康评分: 82分",
        ),
    )
    # b8f26fa 起缺地址时不再抛异常白屏，改为显示配置错误页；仍然只接受 https:// 地址。
    require(
        f"{mobile_root}/services/api_service.dart",
        "if (!_baseUrl.startsWith('https://')) {",
    )
    require(
        f"{mobile_root}/services/api_service.dart",
        "正式版未配置接口地址，应用无法连接服务器。",
    )
    require(
        f"{mobile_root}/screens/resource/compare_screen.dart",
        "真实资源数据暂时不可用，请稍后重试",
    )
    # 国内版「立即注册」：和网页版一样走手机号验证码（首次验证即创建账号），
    # 不允许再出现不调接口就提示「注册成功」的假页面。
    require(
        f"{mobile_root}/screens/auth/register_screen.dart",
        "await (widget.sendCode ?? ApiService.sendSms)(",
    )
    require(
        f"{mobile_root}/screens/auth/register_screen.dart",
        "await (widget.verify ?? ApiService.loginWithSms)(",
    )
    for dart_file in (ROOT / mobile_root).rglob("*.dart"):
        if "注册成功" in dart_file.read_text(encoding="utf-8"):
            errors.append(f"{dart_file.relative_to(ROOT)}: forbidden production UI text '注册成功'")
    # fb92738 起 AI 助手走 ApiService.askAssistant（POST /api/v1/ai/chat-json），测试可注入替身。
    require(
        f"{mobile_root}/screens/ai_assistant/ai_assistant_screen.dart",
        "await (widget.chat ?? ApiService.askAssistant)(q, _style)",
    )
    require(
        f"{mobile_root}/services/api_service.dart",
        ".post(_uri('/api/v1/ai/chat-json')",
    )
    require(
        f"{mobile_root}/screens/finance/storage_finance_screen.dart",
        "await ApiService.calcStorageFinance",
    )
    require(
        f"{mobile_root}/screens/operations/cleaning_screen.dart",
        "await ApiService.calculateCleaningSchedule",
    )

# 工作台展示当前登录用户自己的数据（不再是演示人设「陈欣」）
require("runtime/web/src/app/(dashboard)/dashboard/page.tsx", "/api/dashboard")
require(
    "web-global/src/components/dashboard/personalization-preview.ts",
    "new Set(['john_smith', 'sarah_miller'])",
)
require(
    "scripts/gradle-cn-mirrors.init.gradle",
    "https://maven.aliyun.com/repository/public",
)
require(
    "scripts/gradle-cn-mirrors.init.gradle",
    "https://repo.huaweicloud.com/repository/maven/",
)
require(
    ".github/workflows/mobile-quality.yml",
    "Configure resilient Gradle repositories",
)

service_dockerfiles = sorted((ROOT / "services").glob("*/Dockerfile"))
if len(service_dockerfiles) != 15:
    errors.append(
        f"services: expected 15 production Dockerfiles, found {len(service_dockerfiles)}"
    )
for dockerfile in service_dockerfiles:
    content = dockerfile.read_text(encoding="utf-8")
    service_dir = dockerfile.parent
    source_files = [
        path
        for path in service_dir.rglob("*")
        if path.is_file()
        and path != dockerfile
        and "__pycache__" not in path.parts
    ]
    if not source_files:
        errors.append(
            f"{service_dir.relative_to(ROOT)}: service source and dependency files are missing"
        )
    if len(content.splitlines()) < 12:
        errors.append(
            f"{dockerfile.relative_to(ROOT)}: Dockerfile is an incomplete recovery fragment"
        )
    if dockerfile.parent.name == "gateway":
        continue
    if "FROM python:3.12-slim" not in content:
        errors.append(
            f"{dockerfile.relative_to(ROOT)}: must use the tested Python 3.12 runtime"
        )
    if "USER appuser" not in content:
        errors.append(
            f"{dockerfile.relative_to(ROOT)}: production image must run as appuser"
        )
    if "HEALTHCHECK " not in content:
        errors.append(
            f"{dockerfile.relative_to(ROOT)}: production image needs a health check"
        )

if errors:
    print("Production code gate failed:", file=sys.stderr)
    for error in errors:
        print(f"- {error}", file=sys.stderr)
    raise SystemExit(1)

print("Production code gate passed")
