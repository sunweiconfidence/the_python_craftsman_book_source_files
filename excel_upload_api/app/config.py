# -*- coding: utf-8 -*-
import os


class Settings:
    """应用配置。默认使用本地 SQLite，可通过环境变量覆盖。"""

    def __init__(self) -> None:
        self.database_url: str = os.getenv(
            "DATABASE_URL", "sqlite:///./excel_upload.db"
        )
        # 单个上传文件的最大大小（字节），默认 10MB
        self.max_upload_size: int = int(
            os.getenv("MAX_UPLOAD_SIZE", 10 * 1024 * 1024)
        )


settings = Settings()
