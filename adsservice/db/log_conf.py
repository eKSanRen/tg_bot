# -*- coding:utf-8 -*-
import logging
import threading
from logging.config import dictConfig
from pathlib import Path

from opentelemetry._logs import set_logger_provider
from opentelemetry.exporter.otlp.proto.grpc._log_exporter import OTLPLogExporter
from opentelemetry.sdk._logs import LoggerProvider, LoggingHandler
from opentelemetry.sdk._logs.export import BatchLogRecordProcessor
from opentelemetry.sdk.resources import Resource

from .conf import Env, env, l_name

logs_ = Path(__file__).parent.parent / "logs"
if not logs_.exists():
    logs_.mkdir(parents=True, exist_ok=True)
dictConfig(
    {
        "version": 1,
        "formatters": {
            "default": {
                "format": "[%(asctime)s][%(levelname)s][%(process)d][%(thread)d](%(pathname)s:%(lineno)d)- %(message)s",
            }
        },
        "handlers": {
            "file": {
                "class": "db.conf.log_handler.MyTimeRotatingFileHandler",
                "filename": logs_ / "log",
                "when": "MIDNIGHT",
                "interval": 1,
                "backupCount": 20,
                "formatter": "default",
                "level": logging.INFO,
                "encoding": "utf-8",
                ".": {
                    "suffix": "%Y-%m-%d.log",
                },
            },
            "console": {
                "class": "logging.StreamHandler",
                "stream": "ext://sys.stdout",
                "formatter": "default",
                "level": logging.INFO if env == Env.DEV else logging.WARNING,
            },
        },
        "root": {"level": logging.DEBUG, "handlers": ["file", "console"]},
    }
)


class LogInitializer:
    """OpenTelemetry日志初始化器 - 使用单例模式防止重复初始化"""
    _lock = threading.Lock()
    _initialized = False
    
    @classmethod
    def init(cls, name: str):
        with cls._lock:
            if cls._initialized:
                logging.info(f'日志已初始化，跳过重复初始化 (name={name})')
                return
            cls._initialized = True
            logging.info(f'日志初始化 ({name})')
            cls._init_otel_logging(name)
    
    @staticmethod
    def _init_otel_logging(name: str):
        try:
            ip = "54.179.157.180" if env == Env.PROD else "54.179.157.180"
            otel_endpoint = f"http://{ip}:4317"
            # 创建资源标识，包含进程和服务信息
            resource = Resource.create(
                {
                    "service.name": name,
                    "deployment.environment": env,
                }
            )
            # 创建日志导出器
            log_exporter = OTLPLogExporter(
                endpoint=otel_endpoint, insecure=True, headers={}  # 使用HTTP而非HTTPS
            )
            # 创建日志处理器（减少批处理延迟）
            log_processor = BatchLogRecordProcessor(
                log_exporter,
                max_queue_size=2048,
                schedule_delay_millis=500,  # 500ms 后发送
                export_timeout_millis=10000,  # 10s 导出超时
                max_export_batch_size=512,
            )
            # 创建日志提供者
            logger_provider = LoggerProvider(resource=resource)
            logger_provider.add_log_record_processor(log_processor)
            # 设置全局日志提供者
            set_logger_provider(logger_provider)
            # 自定义LoggingHandler，添加详细的上下文信息
            class CustomOTELHandler(LoggingHandler):
                def emit(self, record):
                    if not hasattr(record, "custom"):
                        record.custom = {}
                    record.custom.update(
                        {
                            "created": record.asctime,
                            "filename": record.filename,
                            "lineno": record.lineno,
                            "process": record.process,
                            "thread": record.thread,
                        }
                    )
                    super().emit(record)
            # 创建自定义OpenTelemetry日志处理器
            otel_handler = CustomOTELHandler(
                level=logging.INFO, logger_provider=logger_provider
            )
            # 保持与现有格式一致的格式化器
            otel_formatter = logging.Formatter(
                "[%(asctime)s][%(levelname)s][%(process)d][%(thread)d](%(pathname)s:%(lineno)d)- %(message)s"
            )
            otel_handler.setFormatter(otel_formatter)
            # 添加到根日志记录器
            root_logger = logging.getLogger()
            root_logger.addHandler(otel_handler)
            logging.info(f'日志初始化完成 ({name})')
        except Exception as e:
            logging.error(f"初始化OpenTelemetry logging 失败: {e}")


def init_log(name: str = None):
    if name is None:
        return
    LogInitializer.init(name)
