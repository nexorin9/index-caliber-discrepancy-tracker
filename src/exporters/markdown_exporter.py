"""Markdown导出器 - 将差异报告导出为Markdown格式"""

import io
from typing import Any, List
from datetime import datetime


class MarkdownExporter:
    """Markdown格式导出器"""

    def __init__(self, include_toc: bool = True, table_format: str = 'pipe'):
        """
        初始化Markdown导出器

        Args:
            include_toc: 是否包含目录
            table_format: 表格格式 ('pipe' 或 'grid')
        """
        self.include_toc = include_toc
        self.table_format = table_format

    def _escape_markdown(self, text: str) -> str:
        """转义Markdown特殊字符"""
        if not isinstance(text, str):
            text = str(text)
        # 转义常见Markdown特殊字符
        chars = ['\\', '`', '*', '_', '{', '}', '[', ']', '(', ')', '#', '+', '-', '.', '!']
        for char in chars:
            text = text.replace(char, '\\' + char)
        return text

    def export(self, reports: List[Any], output_path: str = None) -> str:
        """
        导出报告为Markdown格式

        Args:
            reports: 差异报告对象列表
            output_path: 输出文件路径（可选）

        Returns:
            Markdown字符串
        """
        lines = []

        # 标题
        lines.append("# 病案首页指标口径差异台账\n")
        lines.append(f"生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")

        # 统计摘要
        stats = self._calc_stats(reports)
        lines.append("## 统计概览\n")
        lines.append(f"- 指标总数: {stats['total']}")
        lines.append(f"- 重大差异: {stats['major']} ({stats['major_ratio']*100:.0f}%)")
        lines.append(f"- 一般差异: {stats['general']} ({stats['general_ratio']*100:.0f}%)")
        lines.append(f"- 轻微差异: {stats['minor']} ({stats['minor_ratio']*100:.0f}%)\n")

        # 目录
        if self.include_toc:
            lines.append("## 目录\n")
            for i, report in enumerate(reports, 1):
                name = self._escape_markdown(report.indicator_name if hasattr(report, 'indicator_name') else str(report))
                lines.append(f"{i}. [{name}](#{self._to_anchor(name)})")
            lines.append("")

        # 各指标详情
        for report in reports:
            self._add_report_section(lines, report)

        md = '\n'.join(lines)

        if output_path:
            with open(output_path, 'w', encoding='utf-8') as f:
                f.write(md)

        return md

    def _calc_stats(self, reports: List[Any]) -> dict:
        """计算统计信息"""
        total = len(reports)
        if total == 0:
            return {"total": 0, "major": 0, "general": 0, "minor": 0}

        major = 0
        general = 0
        minor = 0

        for r in reports:
            level = r.overall_level.value if hasattr(r.overall_level, 'value') else str(r.overall_level)
            if level in ('重大差异', 'major'):
                major += 1
            elif level in ('一般差异', 'general'):
                general += 1
            else:
                minor += 1

        return {
            "total": total,
            "major": major,
            "general": general,
            "minor": minor,
            "major_ratio": major / total,
            "general_ratio": general / total,
            "minor_ratio": minor / total
        }

    def _to_anchor(self, text: str) -> str:
        """转换为锚点ID"""
        return text.lower().replace(' ', '-').replace('.', '').replace('(', '').replace(')', '')

    def _add_report_section(self, lines: List[str], report: Any):
        """添加单个报告章节"""
        name = report.indicator_name if hasattr(report, 'indicator_name') else str(report)
        lines.append(f"## {self._escape_markdown(name)}\n")

        level = report.overall_level.value if hasattr(report.overall_level, 'value') else str(report.overall_level)
        lines.append(f"**差异等级**: {level}\n")
        lines.append(f"**摘要**: {self._escape_markdown(report.summary if hasattr(report, 'summary') else '')}\n")

        # 差异点表格
        field_diffs = report.field_diffs if hasattr(report, 'field_diffs') else []
        if field_diffs:
            lines.append("### 差异点详情\n")
            lines.append("| 字段 | 医保值 | 病案值 | 差异等级 | 说明 |")
            lines.append("|------|--------|--------|----------|------|")
            for fd in field_diffs:
                field = self._escape_markdown(fd.field if hasattr(fd, 'field') else '')
                ins_val = self._escape_markdown(fd.insurance_value if hasattr(fd, 'insurance_value') else '')
                rec_val = self._escape_markdown(fd.record_value if hasattr(fd, 'record_value') else '')
                diff_level = fd.diff_level.value if hasattr(fd, 'diff_level') and hasattr(fd.diff_level, 'value') else str(fd.diff_level if hasattr(fd, 'diff_level') else '')
                desc = self._escape_markdown(fd.description if hasattr(fd, 'description') else '')
                lines.append(f"| {field} | {ins_val} | {rec_val} | {diff_level} | {desc} |")
            lines.append("")

        lines.append("---\n")

    def export_single(self, report: Any, output_path: str = None) -> str:
        """
        导出单个报告为Markdown格式

        Args:
            report: 差异报告对象
            output_path: 输出文件路径（可选）

        Returns:
            Markdown字符串
        """
        return self.export([report], output_path)
