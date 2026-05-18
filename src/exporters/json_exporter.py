"""JSON导出器 - 将差异报告导出为JSON格式"""

import json
from typing import Any


class JSONExporter:
    """JSON格式导出器"""

    def __init__(self, indent: int = 2, ensure_ascii: bool = False):
        """
        初始化JSON导出器

        Args:
            indent: JSON缩进空格数
            ensure_ascii: 是否转义非ASCII字符
        """
        self.indent = indent
        self.ensure_ascii = ensure_ascii

    def export(self, data: Any, output_path: str = None) -> str:
        """
        导出数据为JSON格式

        Args:
            data: 要导出的数据（dict或list）
            output_path: 输出文件路径（可选）

        Returns:
            JSON字符串
        """
        json_str = json.dumps(
            data,
            indent=self.indent,
            ensure_ascii=self.ensure_ascii
        )

        if output_path:
            with open(output_path, 'w', encoding='utf-8') as f:
                f.write(json_str)

        return json_str

    def export_report(self, report: Any, output_path: str = None) -> str:
        """
        导出差异报告为JSON格式

        Args:
            report: 差异报告对象或字典
            output_path: 输出文件路径（可选）

        Returns:
            JSON字符串
        """
        # 如果是对象，转换为字典
        if hasattr(report, 'to_dict'):
            data = report.to_dict()
        elif isinstance(report, dict):
            data = report
        else:
            data = {"raw_data": str(report)}

        return self.export(data, output_path)

    def export_batch(self, reports: list, output_path: str = None) -> str:
        """
        批量导出多个报告为JSON格式

        Args:
            reports: 报告列表
            output_path: 输出文件路径（可选）

        Returns:
            JSON字符串
        """
        data_list = []
        for report in reports:
            if hasattr(report, 'to_dict'):
                data_list.append(report.to_dict())
            elif isinstance(report, dict):
                data_list.append(report)
            else:
                data_list.append({"raw_data": str(report)})

        return self.export(data_list, output_path)
