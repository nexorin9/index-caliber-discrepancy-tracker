"""CSV导出器 - 将差异报告导出为CSV格式"""

import csv
import io
from typing import Any, List


class CSVExporter:
    """CSV格式导出器"""

    def __init__(self, delimiter: str = ',', encoding: str = 'utf-8-sig'):
        """
        初始化CSV导出器

        Args:
            delimiter: 分隔符（默认逗号）
            encoding: 编码格式（utf-8-sig 支持Excel）
        """
        self.delimiter = delimiter
        self.encoding = encoding

    def _flatten_dict(self, data: dict, parent_key: str = '', sep: str = '_') -> dict:
        """将嵌套字典展平"""
        items = []
        for k, v in data.items():
            new_key = f"{parent_key}{sep}{k}" if parent_key else k
            if isinstance(v, dict):
                items.extend(self._flatten_dict(v, new_key, sep=sep).items())
            elif isinstance(v, list):
                items.append((new_key, ';'.join(str(x) for x in v) if v else ''))
            else:
                items.append((new_key, v))
        return dict(items)

    def export(self, data: List[dict], output_path: str = None) -> str:
        """
        导出数据为CSV格式

        Args:
            data: 字典列表
            output_path: 输出文件路径（可选）

        Returns:
            CSV字符串
        """
        if not data:
            return ""

        # 展平所有字典并收集所有字段
        flattened = []
        all_keys = set()
        for item in data:
            flat = self._flatten_dict(item) if isinstance(item, dict) else item
            flattened.append(flat)
            all_keys.update(flat.keys())

        # 按字段名排序以保证一致性
        fieldnames = sorted(all_keys)

        # 生成CSV
        output = io.StringIO()
        writer = csv.DictWriter(output, fieldnames=fieldnames, delimiter=self.delimiter)
        writer.writeheader()
        writer.writerows(flattened)

        csv_str = output.getvalue()

        if output_path:
            with open(output_path, 'w', encoding=self.encoding, newline='') as f:
                f.write(csv_str)

        return csv_str

    def export_reports(self, reports: List[Any], output_path: str = None) -> str:
        """
        导出差异报告列表为CSV格式

        Args:
            reports: 差异报告对象列表
            output_path: 输出文件路径（可选）

        Returns:
            CSV字符串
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

    def export_fields(self, reports: List[Any], field_names: List[str], output_path: str = None) -> str:
        """
        导出指定字段的CSV格式

        Args:
            reports: 差异报告对象列表
            field_names: 要导出的字段名列表
            output_path: 输出文件路径（可选）

        Returns:
            CSV字符串
        """
        data_list = []
        for report in reports:
            if hasattr(report, 'to_dict'):
                report_dict = report.to_dict()
            elif isinstance(report, dict):
                report_dict = report
            else:
                continue

            # 展平并筛选字段
            flat = self._flatten_dict(report_dict)
            filtered = {k: v for k, v in flat.items() if k in field_names}
            data_list.append(filtered)

        if not data_list:
            return ""

        fieldnames = field_names

        output = io.StringIO()
        writer = csv.DictWriter(output, fieldnames=fieldnames, delimiter=self.delimiter)
        writer.writeheader()
        writer.writerows(data_list)

        csv_str = output.getvalue()

        if output_path:
            with open(output_path, 'w', encoding=self.encoding, newline='') as f:
                f.write(csv_str)

        return csv_str
