"""报告生成器基类 - 为HTML和CLI报告生成提供统一接口"""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any


class ReportGenerationError(Exception):
    """报告生成异常基类"""
    pass


class ReportValidationError(ReportGenerationError):
    """报告验证异常"""
    pass


class ReportFormatError(ReportGenerationError):
    """报告格式异常"""
    pass


@dataclass
class ReportData:
    """报告通用数据结构"""
    title: str
    indicators: list[Any]
    summary: dict
    timestamp: str = field(default_factory=lambda: datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
    metadata: dict = field(default_factory=dict)

    def to_dict(self) -> dict:
        return {
            "title": self.title,
            "indicators": self.indicators,
            "summary": self.summary,
            "timestamp": self.timestamp,
            "metadata": self.metadata
        }

    @classmethod
    def from_dict(cls, data: dict) -> 'ReportData':
        return cls(
            title=data.get('title', ''),
            indicators=data.get('indicators', []),
            summary=data.get('summary', {}),
            timestamp=data.get('timestamp', datetime.now().strftime("%Y-%m-%d %H:%M:%S")),
            metadata=data.get('metadata', {})
        )


class ReportGenerator(ABC):
    """报告生成器抽象基类"""

    def __init__(self, output_path: str = None):
        """
        初始化报告生成器

        Args:
            output_path: 输出文件路径（可选）
        """
        self.output_path = output_path
        self._report_data: ReportData | None = None

    @abstractmethod
    def generate(self, data: ReportData) -> str:
        """
        生成报告

        Args:
            data: ReportData 对象

        Returns:
            生成的报告内容（字符串或文件路径）

        Raises:
            ReportGenerationError: 当报告生成失败时
        """
        pass

    @abstractmethod
    def format_output(self, data: ReportData) -> str:
        """
        格式化报告输出

        Args:
            data: ReportData 对象

        Returns:
            格式化后的报告字符串
        """
        pass

    def validate_data(self, data: ReportData) -> tuple[bool, list[str]]:
        """
        验证报告数据完整性

        Args:
            data: ReportData 对象

        Returns:
            (是否有效, 错误列表)
        """
        errors = []

        if not data.title:
            errors.append("报告标题为空")

        if not data.indicators:
            errors.append("指标列表为空")

        if not data.summary:
            errors.append("摘要信息为空")

        return len(errors) == 0, errors

    def set_output_path(self, path: str) -> 'ReportGenerator':
        """设置输出路径（支持链式调用）"""
        self.output_path = path
        return self

    def get_report_data(self) -> ReportData | None:
        """获取当前报告数据"""
        return self._report_data

    def _preprocess_indicators(self, indicators: list[Any]) -> list[dict]:
        """
        预处理指标数据为字典格式

        Args:
            indicators: 指标列表

        Returns:
            字典列表
        """
        result = []
        for ind in indicators:
            if hasattr(ind, 'to_dict'):
                result.append(ind.to_dict())
            elif isinstance(ind, dict):
                result.append(ind)
            else:
                result.append({"raw_data": str(ind)})
        return result

    def _format_timestamp(self, timestamp: str = None) -> str:
        """格式化时间戳"""
        if timestamp is None:
            return datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        return timestamp