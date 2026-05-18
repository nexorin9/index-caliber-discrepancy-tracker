"""
日志记录模块
提供统一的日志记录功能，支持文件和控制台输出，可配置日志级别
"""
import logging
import logging.handlers
import os
from pathlib import Path
from typing import Optional


class LogConfig:
    """日志配置类"""
    DEFAULT_FORMAT = "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s"
    DEFAULT_DATE_FORMAT = "%Y-%m-%d %H:%M:%S"

    def __init__(
        self,
        level: str = "INFO",
        log_dir: str = "logs",
        max_bytes: int = 10 * 1024 * 1024,  # 10MB
        backup_count: int = 5,
        format: Optional[str] = None,
        date_format: Optional[str] = None,
    ):
        self.level = getattr(logging, level.upper(), logging.INFO)
        self.log_dir = log_dir
        self.max_bytes = max_bytes
        self.backup_count = backup_count
        self.format = format or self.DEFAULT_FORMAT
        self.date_format = date_format or self.DEFAULT_DATE_FORMAT


def setup_logger(
    name: str,
    config: Optional[LogConfig] = None,
    console: bool = True,
    file: bool = True,
) -> logging.Logger:
    """
    创建并配置一个logger

    Args:
        name: logger名称
        config: 日志配置，如果为None则使用默认配置
        console: 是否输出到控制台
        file: 是否输出到文件

    Returns:
        配置好的logger
    """
    if config is None:
        config = LogConfig()

    logger = logging.getLogger(name)
    logger.setLevel(config.level)
    logger.handlers.clear()

    formatter = logging.Formatter(config.format, datefmt=config.date_format)

    # 控制台输出
    if console:
        console_handler = logging.StreamHandler()
        console_handler.setLevel(config.level)
        console_handler.setFormatter(formatter)
        logger.addHandler(console_handler)

    # 文件输出（带轮转）
    if file:
        log_path = Path(config.log_dir)
        log_path.mkdir(parents=True, exist_ok=True)

        file_handler = logging.handlers.RotatingFileHandler(
            log_path / f"{name}.log",
            maxBytes=config.max_bytes,
            backupCount=config.backup_count,
            encoding="utf-8",
        )
        file_handler.setLevel(config.level)
        file_handler.setFormatter(formatter)
        logger.addHandler(file_handler)

    return logger


def get_logger(name: str) -> logging.Logger:
    """获取已配置的logger"""
    return logging.getLogger(name)


class LoggerMixin:
    """为类提供日志功能的Mixin"""
    _logger: Optional[logging.Logger] = None

    @property
    def logger(self) -> logging.Logger:
        if self._logger is None:
            self._logger = get_logger(self.__class__.__module__)
        return self._logger


def configure_root_logger(level: str = "INFO") -> None:
    """配置根logger"""
    config = LogConfig(level=level)
    logging.basicConfig(
        level=config.level,
        format=config.format,
        datefmt=config.date_format,
        handlers=[
            logging.StreamHandler(),
            logging.handlers.RotatingFileHandler(
                Path(config.log_dir) / "app.log",
                maxBytes=config.max_bytes,
                backupCount=config.backup_count,
                encoding="utf-8",
            )
        ]
    )