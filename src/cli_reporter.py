"""CLI报告输出器 - 基于Rich的彩色CLI报告生成"""

import os
import sys
from datetime import datetime
from typing import Optional

from .report_generator import ReportGenerator, ReportData, ReportGenerationError

# 添加项目路径以便导入
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

DEFAULT_HISTORY_PATH = os.path.join(os.path.dirname(__file__), '..', 'data', 'report_history.json')


class CliReporterError(ReportGenerationError):
    """CLI报告输出异常"""
    pass


class CliReporter(ReportGenerator):
    """基于Rich的CLI彩色报告输出器"""

    def __init__(self, output_path: str = None, console=None):
        """
        初始化CLI报告输出器

        Args:
            output_path: 输出文件路径（可选）
            console: Rich Console实例（可选，默认创建新实例）
        """
        super().__init__(output_path)
        self._console = console

    @property
    def console(self):
        """获取或创建Rich Console实例"""
        if self._console is None:
            from rich.console import Console
            self._console = Console()
        return self._console

    def _record_to_history(self, report_type: str, indicator_count: int, output_path: str,
                          format: str, parameters: dict, summary: dict) -> str:
        """记录报告生成历史"""
        try:
            from tools.report_history import add_record
            record_id = add_record(
                report_type=report_type,
                indicator_count=indicator_count,
                output_path=output_path or "",
                format=format,
                parameters=parameters,
                summary=summary,
                history_path=DEFAULT_HISTORY_PATH
            )
            return record_id
        except Exception:
            return ""

    def generate(self, data: ReportData) -> str:
        """
        生成CLI报告并输出到控制台

        Args:
            data: ReportData 对象

        Returns:
            报告内容字符串
        """
        output = self.format_output(data)
        self.console.print(output)

        # 记录到历史
        summary_dict = data.summary if isinstance(data.summary, dict) else {}
        self._record_to_history(
            report_type="cli",
            indicator_count=len(data.indicators) if data.indicators else 0,
            output_path="",
            format="txt",
            parameters={"title": data.title},
            summary=summary_dict
        )

        return output

    def format_output(self, data: ReportData) -> str:
        """
        格式化报告为可打印的字符串

        Args:
            data: ReportData 对象

        Returns:
            格式化后的报告字符串
        """
        from rich.text import Text
        from rich.panel import Panel

        lines = []
        lines.append("=" * 60)
        lines.append(f"  {data.title}")
        lines.append(f"  生成时间: {data.timestamp}")
        lines.append("=" * 60)

        # 添加摘要信息
        if data.summary:
            stats = data.summary
            lines.append("")
            lines.append("【统计概览】")
            if 'total' in stats:
                lines.append(f"  指标总数: {stats['total']}")
            if 'major' in stats:
                lines.append(f"  重大差异: {stats['major']} ({stats.get('major_ratio', 0)*100:.0f}%)")
            if 'general' in stats:
                lines.append(f"  一般差异: {stats['general']} ({stats.get('general_ratio', 0)*100:.0f}%)")
            if 'minor' in stats:
                lines.append(f"  轻微差异: {stats['minor']} ({stats.get('minor_ratio', 0)*100:.0f}%)")

        lines.append("")
        return "\n".join(lines)

    def print_diff_summary_table(self, reports: list) -> None:
        """
        打印差异摘要表格

        Args:
            reports: DiscrepancyReport 列表
        """
        from rich.table import Table

        table = Table(title="指标口径差异摘要", show_header=True, header_style="bold cyan")
        table.add_column("指标名称", style="white", min_width=15)
        table.add_column("差异等级", min_width=12)
        table.add_column("说明", min_width=40)

        level_colors = {
            "重大差异": "red",
            "一般差异": "yellow",
            "轻微差异": "green"
        }

        for report in reports:
            level_style = level_colors.get(report.overall_level.value, "white")
            major_diffs = [fd for fd in report.field_diffs if fd.diff_level.value == "重大差异"]
            if major_diffs:
                desc = major_diffs[0].description
            elif report.field_diffs:
                desc = report.field_diffs[0].description
            else:
                desc = "无差异"

            table.add_row(
                report.indicator_name,
                f"[{level_style}]{report.overall_level.value}[/{level_style}]",
                desc
            )

        self.console.print(table)

    def print_indicator_detail(self, indicator, report) -> None:
        """
        打印单指标详情

        Args:
            indicator: IndicatorCaliber 对象
            report: DiscrepancyReport 对象
        """
        from rich.panel import Panel
        from rich.table import Table
        from rich import box

        # 基本信息面板
        self.console.print(Panel.fit(
            f"[bold cyan]指标名称:[/bold cyan] {indicator.name}",
            title="基本信息"
        ))

        # 医保口径
        self.console.print("\n[bold cyan]医保口径定义:[/bold cyan]")
        for key, value in indicator.insurance_def.items():
            if key != "description":
                self.console.print(f"  • {key}: {value}")

        # 病案口径
        self.console.print("\n[bold cyan]病案口径定义:[/bold cyan]")
        for key, value in indicator.record_def.items():
            if key != "description":
                self.console.print(f"  • {key}: {value}")

        # 差异点详情
        self.console.print(f"\n[bold cyan]差异点 (共 {len(report.field_diffs)} 个):[/bold cyan]")

        table = Table(box=box.ROUNDED, show_header=True)
        table.add_column("字段", style="yellow", min_width=12)
        table.add_column("医保值", style="cyan", min_width=20)
        table.add_column("病案值", style="magenta", min_width=20)
        table.add_column("差异等级", min_width=10)

        level_colors = {
            "重大差异": "red",
            "一般差异": "yellow",
            "轻微差异": "green"
        }

        for fd in report.field_diffs:
            level_style = level_colors.get(fd.diff_level.value, "white")
            table.add_row(
                fd.field,
                fd.insurance_value,
                fd.record_value,
                f"[{level_style}]{fd.diff_level.value}[/{level_style}]"
            )

        self.console.print(table)

        # 整体评估
        level_color = level_colors.get(report.overall_level.value, "white")
        self.console.print(f"\n[bold]整体差异等级: [{level_color}]{report.overall_level.value}[/{level_color}][/bold]")
        self.console.print(f"[dim]{report.summary}[/dim]")

    def export_to_file(self, content: str, filepath: str = None) -> str:
        """
        导出报告到文件

        Args:
            content: 报告内容
            filepath: 文件路径（可选，使用self.output_path）

        Returns:
            实际写入的文件路径
        """
        output_path = filepath or self.output_path
        if not output_path:
            raise CliReporterError("未指定输出文件路径")

        try:
            with open(output_path, 'w', encoding='utf-8') as f:
                f.write(content)
            return output_path
        except IOError as e:
            raise CliReporterError(f"导出文件失败: {e}")

    def format_indicator_for_export(self, indicator, report) -> str:
        """
        格式化单指标详情用于导出

        Args:
            indicator: IndicatorCaliber 对象
            report: DiscrepancyReport 对象

        Returns:
            格式化的字符串
        """
        lines = []
        lines.append("=" * 60)
        lines.append(f"指标: {indicator.name}")
        lines.append("=" * 60)
        lines.append("")

        # 医保口径
        lines.append("【医保口径定义】")
        for key, value in indicator.insurance_def.items():
            if key != "description":
                lines.append(f"  {key}: {value}")
        lines.append("")

        # 病案口径
        lines.append("【病案口径定义】")
        for key, value in indicator.record_def.items():
            if key != "description":
                lines.append(f"  {key}: {value}")
        lines.append("")

        # 差异点
        lines.append(f"【差异点】(共 {len(report.field_diffs)} 个)")
        for fd in report.field_diffs:
            lines.append(f"  • {fd.field}:")
            lines.append(f"    医保: {fd.insurance_value}")
            lines.append(f"    病案: {fd.record_value}")
            lines.append(f"    说明: {fd.description}")
        lines.append("")

        # 整体评估
        lines.append(f"整体差异等级: {report.overall_level.value}")
        lines.append(report.summary)

        return "\n".join(lines)

    def get_colored_diff_level(self, level: str) -> str:
        """
        获取差异等级的彩色格式

        Args:
            level: 差异等级字符串

        Returns:
            Rich格式的颜色字符串
        """
        level_colors = {
            "重大差异": "[red]重大差异[/red]",
            "一般差异": "[yellow]一般差异[/yellow]",
            "轻微差异": "[green]轻微差异[/green]"
        }
        return level_colors.get(level, level)

    def print_stats_panel(self, stats: dict) -> None:
        """
        打印统计信息面板

        Args:
            stats: 统计信息字典
        """
        from rich.text import Text
        from rich.panel import Panel

        stat_text = Text()
        stat_text.append("  指标总数: ", style="cyan")
        stat_text.append(f"{stats.get('total', 0)}\n", style="bold white")
        stat_text.append("  重大差异: ", style="red")
        stat_text.append(f"{stats.get('major', 0)} ({stats.get('major_ratio', 0)*100:.0f}%)\n", style="bold red")
        stat_text.append("  一般差异: ", style="yellow")
        stat_text.append(f"{stats.get('general', 0)} ({stats.get('general_ratio', 0)*100:.0f}%)\n", style="bold yellow")
        stat_text.append("  轻微差异: ", style="green")
        stat_text.append(f"{stats.get('minor', 0)} ({stats.get('minor_ratio', 0)*100:.0f}%)", style="bold green")

        self.console.print(Panel.fit(stat_text, title="差异统计概览"))

    def print_recommendation(self, stats: dict) -> None:
        """
        打印建议信息

        Args:
            stats: 统计信息字典
        """
        major = stats.get('major', 0)
        general = stats.get('general', 0)

        if major > 0:
            self.console.print(f"\n[red]建议:[/red] 存在 {major} 个重大差异指标，建议优先核查")
        elif general > 0:
            self.console.print(f"\n[yellow]建议:[/yellow] 存在 {general} 个一般差异指标，建议关注")
        else:
            self.console.print("\n[green]状态良好:[/green] 所有指标差异均在可控范围内")