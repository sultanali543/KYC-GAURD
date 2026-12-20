import os


class Settings:
    APP_NAME: str = "KYC-GAURD"
    # Update APP_VERSION to trigger live CI/CD verification
    # Example: "v1.0.1 - Live Change Verified"
    APP_VERSION: str = os.getenv("APP_VERSION", "v1.0.4")
    APP_ENV: str = os.getenv("APP_ENV", "production")
    LOG_LEVEL: str = os.getenv("LOG_LEVEL", "INFO")
    DATABASE_URL: str = os.getenv("DATABASE_URL", "sqlite:///./kyc_gaurd.db")
    RISK_PASS_THRESHOLD: int = int(os.getenv("RISK_PASS_THRESHOLD", "30"))
    RISK_FLAG_THRESHOLD: int = int(os.getenv("RISK_FLAG_THRESHOLD", "65"))
    CORS_ORIGINS: list[str] = os.getenv("CORS_ORIGINS", "*").split(",")


settings = Settings()
