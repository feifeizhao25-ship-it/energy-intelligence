"""
配置管理 - 支持多环境
"""

import os
import warnings
from functools import lru_cache
from typing import List, Optional, Dict, Union

from pydantic import Field, field_validator, model_validator
from pydantic_settings import BaseSettings, EnvSettingsSource, SettingsConfigDict

_DEVELOPMENT_SECRET = "dev-secret-key-must-be-at-least-32-chars-long-for-security"
_KNOWN_UNSAFE_SECRETS = {
    _DEVELOPMENT_SECRET,
    "change-me-in-production-must-be-32-chars",
    "<generate-a-strong-random-secret-key>",
}


class _CommaListEnvSource(EnvSettingsSource):
    """CORS_ORIGINS 是 List[str]：pydantic-settings 会先把环境变量当 JSON 解析，
    部署示例里的 `https://a,https://b` 在字段校验器运行之前就抛 SettingsError，
    后端导入即崩溃。这里让逗号分隔写法直接成为列表（JSON 数组写法照旧可用）。"""

    def decode_complex_value(self, field_name, field, value):
        if field_name == "CORS_ORIGINS" and isinstance(value, str) and not value.lstrip().startswith("["):
            return [origin.strip() for origin in value.split(",") if origin.strip()]
        return super().decode_complex_value(field_name, field, value)


class Settings(BaseSettings):
    """应用配置"""

    @classmethod
    def settings_customise_sources(cls, settings_cls, init_settings, env_settings, dotenv_settings, file_secret_settings):
        return (init_settings, _CommaListEnvSource(settings_cls), dotenv_settings, file_secret_settings)
    
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        # Compose 的 ${VAR:-} 会传入空字符串。空字符串视为未设置，保留代码默认值。
        env_ignore_empty=True,
    )
    
    # 基础配置
    ENVIRONMENT: str = Field(default="development")
    DEBUG: bool = Field(default=False)
    VERSION: str = "2.0.0"
    APP_NAME: str = "新能源智库"
    
    @property
    def app_name(self) -> str:
        return self.APP_NAME
    
    @property
    def version(self) -> str:
        return self.VERSION
    
    @property
    def is_development(self) -> bool:
        return self.ENVIRONMENT == "development"
    
    @property
    def app_env(self) -> str:
        return self.ENVIRONMENT
    
    @property
    def redis_url(self) -> str:
        return str(self.REDIS_URL)
    
    @property
    def redis_pool_size(self) -> int:
        return 50
    
    @property
    def jwt_access_token_expire_minutes(self) -> int:
        return self.ACCESS_TOKEN_EXPIRE_MINUTES
    
    @property
    def jwt_refresh_token_expire_days(self) -> int:
        return self.REFRESH_TOKEN_EXPIRE_DAYS
    
    @property
    def jwt_algorithm(self) -> str:
        return self.JWT_ALGORITHM
    
    @property
    def jwt_private_key_path(self) -> str:
        return self.JWT_PRIVATE_KEY or ""
    
    @property
    def jwt_public_key_path(self) -> str:
        return self.JWT_PUBLIC_KEY or ""
    
    # 安全配置
    SECRET_KEY: str = Field(
        default=_DEVELOPMENT_SECRET,
        min_length=32,
        description="Secret key - MUST be set via SECRET_KEY env var in production",
    )
    
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        env_is_set = "SECRET_KEY" in os.environ or "SECRET_KEY" in kwargs
        if self.ENVIRONMENT == "production":
            if not env_is_set or self.SECRET_KEY.strip() in _KNOWN_UNSAFE_SECRETS:
                raise ValueError(
                    "SECURITY ERROR: production requires an explicit, unique SECRET_KEY; "
                    "defaults, placeholders and known example values are rejected."
                )
            if len(set(self.SECRET_KEY)) < 12:
                raise ValueError(
                    "SECURITY ERROR: production SECRET_KEY has insufficient character diversity."
                )
            if str(self.DATABASE_URL).startswith("sqlite"):
                raise ValueError(
                    "SECURITY ERROR: production DATABASE_URL must use a managed database, not SQLite."
                )
            if "localhost" in str(self.REDIS_URL) or "127.0.0.1" in str(self.REDIS_URL):
                raise ValueError(
                    "SECURITY ERROR: production REDIS_URL must reference the deployed Redis service."
                )
            if not self.CORS_ORIGINS or any(
                origin == "*" or not origin.startswith("https://")
                for origin in self.CORS_ORIGINS
            ):
                raise ValueError(
                    "SECURITY ERROR: production CORS_ORIGINS must contain explicit HTTPS origins."
                )
            if self.VECTOR_STORE_BACKEND.lower() in {"sqlite", "memory", "mock"}:
                raise ValueError(
                    "SECURITY ERROR: production VECTOR_STORE_BACKEND must be a durable vector store."
                )
            if str(self.DATABASE_URL).startswith("sqlite"):
                raise ValueError(
                    "SECURITY ERROR: production DATABASE_URL must use a managed database, not SQLite."
                )
            if "localhost" in str(self.REDIS_URL) or "127.0.0.1" in str(self.REDIS_URL):
                raise ValueError(
                    "SECURITY ERROR: production REDIS_URL must reference the deployed Redis service."
                )
            if not self.CORS_ORIGINS or any(
                origin == "*" or not origin.startswith("https://")
                for origin in self.CORS_ORIGINS
            ):
                raise ValueError(
                    "SECURITY ERROR: production CORS_ORIGINS must contain explicit HTTPS origins."
                )
            if self.VECTOR_STORE_BACKEND.lower() in {"sqlite", "memory", "mock"}:
                raise ValueError(
                    "SECURITY ERROR: production VECTOR_STORE_BACKEND must be a durable vector store."
                )
            if str(self.DATABASE_URL).startswith("sqlite"):
                raise ValueError(
                    "SECURITY ERROR: production DATABASE_URL must use a managed database, not SQLite."
                )
            if "localhost" in str(self.REDIS_URL) or "127.0.0.1" in str(self.REDIS_URL):
                raise ValueError(
                    "SECURITY ERROR: production REDIS_URL must reference the deployed Redis service."
                )
            if not self.CORS_ORIGINS or any(
                origin == "*" or not origin.startswith("https://")
                for origin in self.CORS_ORIGINS
            ):
                raise ValueError(
                    "SECURITY ERROR: production CORS_ORIGINS must contain explicit HTTPS origins."
                )
            if self.VECTOR_STORE_BACKEND.lower() in {"sqlite", "memory", "mock"}:
                raise ValueError(
                    "SECURITY ERROR: production VECTOR_STORE_BACKEND must be a durable vector store."
                )
            if str(self.DATABASE_URL).startswith("sqlite"):
                raise ValueError(
                    "SECURITY ERROR: production DATABASE_URL must use a managed database, not SQLite."
                )
            if "localhost" in str(self.REDIS_URL) or "127.0.0.1" in str(self.REDIS_URL):
                raise ValueError(
                    "SECURITY ERROR: production REDIS_URL must reference the deployed Redis service."
                )
            if not self.CORS_ORIGINS or any(
                origin == "*" or not origin.startswith("https://")
                for origin in self.CORS_ORIGINS
            ):
                raise ValueError(
                    "SECURITY ERROR: production CORS_ORIGINS must contain explicit HTTPS origins."
                )
            if self.VECTOR_STORE_BACKEND.lower() in {"sqlite", "memory", "mock"}:
                raise ValueError(
                    "SECURITY ERROR: production VECTOR_STORE_BACKEND must be a durable vector store."
                )
        if not env_is_set:
            warnings.warn(
                "\n"
                "⚠️  WARNING: SECRET_KEY is using the default value. "
                "This is insecure and should only be used for local development. "
                "Set the SECRET_KEY environment variable before deploying.",
                UserWarning,
                stacklevel=2,
            )
    JWT_ALGORITHM: str = "RS256"
    JWT_PRIVATE_KEY: Optional[str] = None
    JWT_PUBLIC_KEY: Optional[str] = None
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7
    
    # 数据库
    DATABASE_URL: str = Field(
        default="sqlite+aiosqlite:///./energy_dev.db"
    )
    DATABASE_POOL_SIZE: int = 20
    DATABASE_MAX_OVERFLOW: int = 10
    
    # Redis
    REDIS_URL: str = Field(default="redis://localhost:6379/0")
    
    # CORS
    CORS_ORIGINS: List[str] = Field(default=["http://localhost:3000", "http://localhost:3005"])
    
    @field_validator("CORS_ORIGINS", mode="before")
    @classmethod
    def parse_cors_origins(cls, v):
        if isinstance(v, str):
            return [origin.strip() for origin in v.split(",")]
        return v
    
    # AI配置
    # 国内版
    DASHSCOPE_API_KEY: Optional[str] = None
    DEEPSEEK_API_KEY: Optional[str] = None
    GLM_API_KEY: Optional[str] = None
    DASHSCOPE_BASE_URL: str = "https://dashscope.aliyuncs.com/compatible-mode/v1"
    # 高风险回答与复核走百炼 qwen3.5-plus。批量文本走 DEEPSEEK_MODEL。
    DASHSCOPE_MODEL: str = "qwen3.5-plus"
    DASHSCOPE_REVIEW_MODEL: str = "qwen3.5-plus"
    DEEPSEEK_BASE_URL: str = "https://api.deepseek.com"
    # DeepSeek 官方更新日志（2026-04-24）：旧模型名 deepseek-chat / deepseek-reasoner 于 2026-07-24 停止使用；
    # 现行定价页（2026-10-13 核对 https://api-docs.deepseek.com/zh-cn/quick_start/pricing/）列出 deepseek-flash（V4.1-Flash）。
    DEEPSEEK_MODEL: str = "deepseek-flash"
    # DeepSeek 思考与正文共用 max_tokens。1500 在实测里会截断或把正文挤空。
    # 可用环境变量 AI_MAX_TOKENS 覆盖。
    AI_MAX_TOKENS: int = 4000
    GLM_BASE_URL: str = "https://open.bigmodel.cn/api/paas/v4/"
    # 智谱开放平台文档（docs.bigmodel.cn）当前模型号 glm-4.7-flash。
    # glm-4-flash / glm-4.5-flash 已停用，2026-01-30 后 GLM-4.5-Flash 路由到 GLM-4.7-Flash。
    GLM_MODEL: str = "glm-4.7-flash"
    # 国内编排默认不是 cn，避免同一镜像在未设置时关掉国际路径。cn compose 显式设为 cn。
    APP_EDITION: str = "global"
    NENGJIAN_DEEPSEEK_API_KEY: Optional[str] = None
    NENGJIAN_DASHSCOPE_API_KEY: Optional[str] = None
    NENGJIAN_GLM_API_KEY: Optional[str] = None
    NENGJIAN_MINIMAX_CN_API_KEY: Optional[str] = None
    MINIMAX_CN_API_KEY: Optional[str] = None
    MINIMAX_API_KEY: Optional[str] = None
    MINIMAX_CN_GROUP_ID: Optional[str] = None
    MINIMAX_CN_BASE_URL: str = "https://api.minimaxi.com"
    MINIMAX_CN_ASR_URL: str = "https://api.minimaxi.com/v1/speech_to_text"
    MINIMAX_CN_ASR_MODEL: str = "asr-1.0"
    MINIMAX_CN_TTS_URL: str = "https://api.minimaxi.com/v1/t2a_v2"
    MINIMAX_CN_TTS_MODEL: str = "speech-02-hd"
    MINIMAX_CN_TTS_VOICE: str = "female-shaonv"
    NENGJIAN_GUARDRAIL_AK_ID: Optional[str] = None
    NENGJIAN_GUARDRAIL_AK_SECRET: Optional[str] = None
    # TODO: 阿里云内容安全的地域 endpoint 以控制台为准，空值时模块保持关闭。
    NENGJIAN_GUARDRAIL_ENDPOINT: str = ""
    # 空字符串视为未设置（env_ignore_empty）。Compose 的 ${VAR:-} 因此保留这里的默认值。
    NENGJIAN_GUARDRAIL_SERVICE: str = "comment_detection_pro"
    WECOM_SHA_CONTROL_ID: str = "Text-sha256"
    NENGJIAN_GEO_QWEN_MODEL: str = "qwen3.5-plus"
    NENGJIAN_GEO_WENXIN_MODEL: str = "ernie-4.5-turbo-32k"
    NENGJIAN_ARK_API_KEY: Optional[str] = None
    NENGJIAN_ARK_BASE_URL: str = "https://ark.cn-beijing.volces.com/api/v3"
    # 方舟模型列表与 Seedream 教程（2026-10-27 核对
    # https://ark.volcengine.com/region:cn-beijing/docs/model-list
    # https://ark.volcengine.com/region:cn-beijing/docs/seedream-5-0-pro）：
    # Seedream 5.0 flash 为 doubao-seedream-5-0-flash-260915，文档写明速度更快、价格更低。
    # 视频侧没有 Seedance 2.5 的 lite/mini 号；成本档是 Seedance 2.0 mini
    # doubao-seedance-2-0-mini-260615。控制台 ep- 接入点用环境变量覆盖，不要写进仓库。
    NENGJIAN_SEEDREAM_MODEL: str = "doubao-seedream-5-0-flash-260915"
    NENGJIAN_SEEDANCE_MODEL: str = "doubao-seedance-2-0-mini-260615"
    NENGJIAN_EMBEDDING_MODEL: str = "text-embedding-v4"
    NENGJIAN_RERANK_MODEL: str = "qwen3-rerank"
    # TODO: qwen3-rerank 的 HTTP 路径以百炼当前文档为准。
    NENGJIAN_RERANK_URL: str = ""
    NENGJIAN_USER_DAILY_BUDGET_CNY: float = 20
    NENGJIAN_USER_MONTHLY_BUDGET_CNY: float = 200
    NENGJIAN_MODEL_CALL_CNY: float = 0.01
    NENGJIAN_OVERSEAS_LIVE: str = "disabled"
    NENGJIAN_NASA_BATCH_IMPORT: str = "0"
    NENGJIAN_KILL_SWITCH: str = "0"
    
    # 国际版
    ANTHROPIC_API_KEY: Optional[str] = None
    OPENAI_API_KEY: Optional[str] = None
    OPENROUTER_API_KEY: Optional[str] = None
    OPENROUTER_BASE_URL: str = "https://openrouter.ai/api/v1"
    OPENROUTER_MODEL_FAST: str = "qwen/qwen3-30b-a3b-instruct-2507"
    OPENROUTER_MODEL_QUALITY: str = "deepseek/deepseek-v3.2"
    OPENROUTER_CIRCUIT_FAILURES: int = 3
    OPENROUTER_CIRCUIT_COOLDOWN_SECONDS: int = 60
    
    # 嵌入模型
    EMBEDDING_PROVIDER: str = "auto"
    EMBEDDING_API_BASE: Optional[str] = None
    EMBEDDING_API_KEY: Optional[str] = None
    EMBEDDING_DIMENSIONS: int = 1024
    ALLOW_MOCK_EMBEDDINGS: bool = False
    EMBEDDING_MODEL: str = "BAAI/bge-m3"  # 国内本地默认
    LOCAL_RERANK_MODEL: str = "BAAI/bge-reranker-v2-m3"
    EMBEDDING_AB_MODEL: str = "Qwen/Qwen3-Embedding-0.6B"
    EMBEDDING_AB_ENABLED: str = "0"
    RAGAS_FAITHFULNESS_MIN: float = 0.90
    OPENAI_EMBEDDING_MODEL: str = "text-embedding-3-large"  # 国际
    
    # 向量库
    # 本后端当前没有任何代码使用向量库（RAG 走 data/rag_sources.json 的登记表）。
    # 原默认值 "sqlite" 会被生产校验拒绝，而 compose 没有配置这一项——
    # 结果是按 compose 部署后端导入即崩溃，web-cn 与网关都等不到它就绪。
    # "none" 表示不启用；真接入向量库时再显式配置为 milvus / pgvector 等。
    VECTOR_STORE_BACKEND: str = "none"
    VECTOR_STORE_SQLITE_PATH: str = "data/vector_store.db"
    VECTOR_STORE_DATABASE_URL: Optional[str] = None
    VECTOR_STORE_TABLE: str = "vector_embeddings"
    PINECONE_API_KEY: Optional[str] = None
    PINECONE_ENVIRONMENT: str = "us-west1-gcp"
    MILVUS_HOST: str = "localhost"
    MILVUS_PORT: int = 19530
    
    # 地图瓦片。国内路径默认腾讯，可切高德或天地图。密钥为空则关闭，不回退到 OSM。
    MAP_TILE_PROVIDER: str = ""
    MAP_TILE_URL: str = ""
    TIANDITU_KEY: Optional[str] = None
    GAODE_MAP_KEY: Optional[str] = None
    TENCENT_MAP_KEY: Optional[str] = None
    TENCENT_MAP_SK: Optional[str] = None
    # 审图号从环境变量或 MAP_CONFIG_FILE / data/map_config.json 读。空着时接口写「审图号未配置」，不在代码里编造编号。
    MAP_APPROVAL_NO: Optional[str] = None
    MAP_CONFIG_FILE: str = ""
    # 语音转写。国内默认优先 MiniMax asr-1.0（MINIMAX_CN_API_KEY / MINIMAX_API_KEY），
    # 失败后再降级 GLM_API_KEY / DASHSCOPE_API_KEY。不在这里写密钥。
    VOICE_ASR_PROVIDER: str = "auto"
    VOICE_ASR_MODEL: str = "qwen3-asr-flash"
    VOICE_ASR_GLM_MODEL: str = "glm-asr-2512"
    VOICE_ASR_ENDPOINT: str = ""
    VOICE_ASR_API_KEY: Optional[str] = None
    VOICE_ASR_DAILY_LIMIT: int = 40
    VOICE_TTS_DAILY_LIMIT: int = 80
    # OpenWeatherMap 仅国际路径。国内版在校验里清空。
    OPENWEATHER_API_KEY: Optional[str] = None
    CRAWLER_CONTACT_EMAIL: Optional[str] = None
    
    # 支付 - Stripe (国际)
    STRIPE_SECRET_KEY: Optional[str] = None
    STRIPE_WEBHOOK_SECRET: Optional[str] = None
    STRIPE_PRO_PRICE_ID: Optional[str] = None
    STRIPE_ENTERPRISE_PRICE_ID: Optional[str] = None
    STRIPE_SUCCESS_URL: Optional[str] = None
    STRIPE_CANCEL_URL: Optional[str] = None
    STRIPE_PORTAL_RETURN_URL: Optional[str] = None

    # 支付 - 支付宝 (国内)
    ALIPAY_APP_ID: Optional[str] = None
    ALIPAY_SELLER_ID: Optional[str] = None
    ALIPAY_PRIVATE_KEY: Optional[str] = None
    ALIPAY_PUBLIC_KEY: Optional[str] = None
    ALIPAY_NOTIFY_URL: Optional[str] = None
    ALIPAY_RETURN_URL: Optional[str] = None
    ALIPAY_SANDBOX: bool = True
    ALIPAY_GATEWAY_URL: Optional[str] = None

    # 支付 - 微信支付V3 (国内)
    WECHAT_PAY_MCH_ID: Optional[str] = None
    WECHAT_PAY_APP_ID: Optional[str] = None
    WECHAT_PAY_API_KEY: Optional[str] = None
    WECHAT_PAY_SERIAL_NO: Optional[str] = None
    WECHAT_PAY_PRIVATE_KEY: Optional[str] = None
    WECHAT_PAY_NOTIFY_URL: Optional[str] = None
    WECHAT_PAY_SANDBOX: bool = True

    # 社交登录 - 微信OAuth
    wechat_app_id: Optional[str] = None
    wechat_app_secret: Optional[str] = None
    GOOGLE_CLIENT_ID: Optional[str] = None
    GOOGLE_CLIENT_SECRET: Optional[str] = None
    GOOGLE_REDIRECT_URI: Optional[str] = None
    APPLE_CLIENT_ID: Optional[str] = None
    APPLE_CLIENT_SECRET: Optional[str] = None
    APPLE_REDIRECT_URI: Optional[str] = None
    GITHUB_CLIENT_ID: Optional[str] = None
    GITHUB_CLIENT_SECRET: Optional[str] = None
    
    # 推送
    JPUSH_APP_KEY: Optional[str] = None
    JPUSH_MASTER_SECRET: Optional[str] = None
    FCM_SERVER_KEY: Optional[str] = None
    
    # 监控
    SENTRY_DSN: Optional[str] = None
    DATADOG_API_KEY: Optional[str] = None
    OTEL_EXPORTER_OTLP_ENDPOINT: Optional[str] = None  # e.g. http://otel-collector:4318
    
    # 限流
    RATE_LIMIT_REQUESTS: int = 100
    RATE_LIMIT_WINDOW: int = 60
    
    @model_validator(mode="after")
    def apply_nengjian_key_aliases(self):
        """产品密钥用 NENGJIAN_ 前缀。旧变量仍可用，避免现有 compose 和测试失效。"""
        for src, dest in (
            ("NENGJIAN_DEEPSEEK_API_KEY", "DEEPSEEK_API_KEY"),
            ("NENGJIAN_DASHSCOPE_API_KEY", "DASHSCOPE_API_KEY"),
            ("NENGJIAN_GLM_API_KEY", "GLM_API_KEY"),
            ("NENGJIAN_MINIMAX_CN_API_KEY", "MINIMAX_CN_API_KEY"),
        ):
            if getattr(self, src) and not getattr(self, dest):
                setattr(self, dest, getattr(self, src))
        if (self.APP_EDITION or "").lower() == "cn":
            for name in (
                "ANTHROPIC_API_KEY", "OPENAI_API_KEY", "OPENROUTER_API_KEY",
                "STRIPE_SECRET_KEY", "STRIPE_WEBHOOK_SECRET", "STRIPE_PRO_PRICE_ID",
                "STRIPE_ENTERPRISE_PRICE_ID", "STRIPE_SUCCESS_URL", "STRIPE_CANCEL_URL",
                "STRIPE_PORTAL_RETURN_URL", "PINECONE_API_KEY", "OPENWEATHER_API_KEY",
                "GOOGLE_CLIENT_ID", "GOOGLE_CLIENT_SECRET", "APPLE_CLIENT_ID",
                "APPLE_CLIENT_SECRET", "GITHUB_CLIENT_ID", "GITHUB_CLIENT_SECRET",
                "FCM_SERVER_KEY", "SENTRY_DSN", "DATADOG_API_KEY",
            ):
                if getattr(self, name, None):
                    setattr(self, name, None)
            tile = (self.MAP_TILE_URL or "").lower()
            if "openstreetmap.org" in tile or "tile.openstreetmap" in tile:
                self.MAP_TILE_URL = ""
                self.MAP_TILE_PROVIDER = ""
        return self

    # 功能开关
    ENABLE_AI_CHAT: bool = True
    ENABLE_REALTIME_SIMULATION: bool = True
    ENABLE_ADVANCED_DIAGNOSTICS: bool = True


@lru_cache()
def get_settings() -> Settings:
    """获取配置单例"""
    return Settings()


settings = get_settings()
