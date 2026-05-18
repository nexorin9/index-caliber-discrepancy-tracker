"""CLI工具 - 口径差异台账命令行界面"""

import argparse
import logging
import sys
import os
from datetime import datetime

# 添加项目路径
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from src.logger import setup_logger, LogConfig
from src.caliber_loader import CaliberLibrary, CaliberLoadError, CaliberValidationError
from src.discrepancy_calculator import DiscrepancyCalculator, DiscrepancyCalculatorError
from src.report_generator import ReportData, ReportGenerationError
from src.cli_reporter import CliReporter
from tools.config_manager import ConfigManager, ConfigError

logger = setup_logger("cli", LogConfig(level=os.environ.get("LOG_LEVEL", "INFO")))

__version__ = "1.0.0"
__prog__ = "index-caliber-tracker"


class CLI:
    """命令行工具"""

    def __init__(self, data_path: str = None, config_path: str = None):
        self.data_path = data_path
        self.config_path = config_path
        self.library = None
        self.calculator = None
        self.config_manager = None

    def _init_library(self) -> bool:
        """初始化口径库"""
        logger.info("初始化口径库...")
        try:
            self.library = CaliberLibrary(self.data_path)
            self.library.load()
            self.calculator = DiscrepancyCalculator()
            logger.info(f"口径库加载成功，共 {len(self.library.list_indicators())} 个指标")
            return True
        except CaliberLoadError as e:
            logger.error(f"加载数据失败: {e}")
            self._print_error(f"加载数据失败: {e}")
            return False
        except CaliberValidationError as e:
            logger.error(f"数据验证失败: {e}")
            self._print_error(f"数据验证失败: {e}")
            return False

    def _print_error(self, msg: str):
        """打印错误信息"""
        from rich.console import Console
        console = Console(stderr=True)
        console.print(f"[red]错误: {msg}[/red]")

    def _print_success(self, msg: str):
        """打印成功信息"""
        from rich.console import Console
        console = Console()
        console.print(f"[green]{msg}[/green]")

    def cmd_list(self, args):
        """列出所有指标"""
        if not self._init_library():
            return 1

        from rich.console import Console
        from rich.table import Table
        from rich.panel import Panel

        console = Console()

        # 获取所有指标的差异报告
        reports = self.calculator.summarize(self.library.get_all_indicators())

        # 创建表格
        table = Table(title="指标口径差异列表", show_header=True, header_style="bold cyan")
        table.add_column("指标名称", style="white", min_width=15)
        table.add_column("差异等级", min_width=12)
        table.add_column("差异摘要", min_width=40)

        # 定义差异等级颜色
        level_colors = {
            "重大差异": "red",
            "一般差异": "yellow",
            "轻微差异": "green"
        }

        for report in reports:
            level_style = level_colors.get(report.overall_level.value, "white")
            table.add_row(
                report.indicator_name,
                f"[{level_style}]{report.overall_level.value}[/{level_style}]",
                report.summary
            )

        console.print(table)
        return 0

    def cmd_detail(self, args):
        """显示单指标详情"""
        if not self._init_library():
            return 1

        from rich.console import Console
        from rich.panel import Panel
        from rich.table import Table
        from rich import box

        console = Console()

        # 获取指标
        indicator = self.library.get_indicator(args.indicator)
        if not indicator:
            self._print_error(f"未找到指标: {args.indicator}")
            return 1

        # 计算差异
        try:
            report = self.calculator.calculate_diff(indicator)
        except DiscrepancyCalculatorError as e:
            self._print_error(f"计算差异失败: {e}")
            return 1

        # 显示指标信息
        console.print(Panel.fit(
            f"[bold cyan]指标名称:[/bold cyan] {indicator.name}",
            title="基本信息"
        ))

        # 医保口径
        console.print("\n[bold cyan]医保口径定义:[/bold cyan]")
        for key, value in indicator.insurance_def.items():
            if key != "description":
                console.print(f"  • {key}: {value}")

        # 病案口径
        console.print("\n[bold cyan]病案口径定义:[/bold cyan]")
        for key, value in indicator.record_def.items():
            if key != "description":
                console.print(f"  • {key}: {value}")

        # 差异点详情
        console.print(f"\n[bold cyan]差异点 (共 {len(report.field_diffs)} 个):[/bold cyan]")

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

        console.print(table)

        # 整体评估
        level_color = level_colors.get(report.overall_level.value, "white")
        console.print(f"\n[bold]整体差异等级: [{level_color}]{report.overall_level.value}[/{level_color}][/bold]")
        console.print(f"[dim]{report.summary}[/dim]")

        return 0

    def cmd_summary(self, args):
        """显示差异摘要"""
        if not self._init_library():
            return 1

        from rich.console import Console
        from rich.table import Table
        from rich.panel import Panel
        from rich.layout import Layout
        from rich.text import Text

        console = Console()

        # 计算所有差异
        reports = self.calculator.summarize(self.library.get_all_indicators())
        stats = self.calculator.get_summary_stats(reports)

        # 统计面板
        stat_text = Text()
        stat_text.append("  指标总数: ", style="cyan")
        stat_text.append(f"{stats['total']}\n", style="bold white")
        stat_text.append("  重大差异: ", style="red")
        stat_text.append(f"{stats['major']} ({stats['major_ratio']*100:.0f}%)\n", style="bold red")
        stat_text.append("  一般差异: ", style="yellow")
        stat_text.append(f"{stats['general']} ({stats['general_ratio']*100:.0f}%)\n", style="bold yellow")
        stat_text.append("  轻微差异: ", style="green")
        stat_text.append(f"{stats['minor']} ({stats['minor_ratio']*100:.0f}%)", style="bold green")

        console.print(Panel.fit(stat_text, title="差异统计概览"))

        # 差异摘要表格
        table = Table(title="各指标差异详情", show_header=True, header_style="bold cyan")
        table.add_column("指标名称", style="white", min_width=15)
        table.add_column("字段数", justify="center", min_width=8)
        table.add_column("差异等级", min_width=12)
        table.add_column("说明", min_width=35)

        level_colors = {
            "重大差异": "red",
            "一般差异": "yellow",
            "轻微差异": "green"
        }

        for report in reports:
            level_style = level_colors.get(report.overall_level.value, "white")
            # 获取主要差异描述
            major_diffs = [fd for fd in report.field_diffs if fd.diff_level.value == "重大差异"]
            if major_diffs:
                desc = major_diffs[0].description
            elif report.field_diffs:
                desc = report.field_diffs[0].description
            else:
                desc = "无差异"

            table.add_row(
                report.indicator_name,
                str(len(report.field_diffs)),
                f"[{level_style}]{report.overall_level.value}[/{level_style}]",
                desc
            )

        console.print("\n")
        console.print(table)

        # 建议
        if stats['major'] > 0:
            console.print(f"\n[red]建议:[/red] 存在 {stats['major']} 个重大差异指标，建议优先核查")
        elif stats['general'] > 0:
            console.print(f"\n[yellow]建议:[/yellow] 存在 {stats['general']} 个一般差异指标，建议关注")
        else:
            console.print("\n[green]状态良好:[/green] 所有指标差异均在可控范围内")

        return 0

    def cmd_export(self, args):
        """导出报告"""
        if not self._init_library():
            return 1

        from rich.console import Console
        from src.exporters import JSONExporter, CSVExporter, MarkdownExporter

        console = Console()

        # 获取指标列表
        indicator_names = args.indicators
        all_indicators = self.library.get_all_indicators()

        # 确定要处理的指标
        if indicator_names:
            selected = [ind for ind in all_indicators if ind.name in indicator_names]
            if not selected:
                self._print_error(f"未找到匹配的指标: {indicator_names}")
                return 1
        else:
            selected = all_indicators

        # 计算差异
        reports = self.calculator.summarize(selected)

        # 根据格式导出
        export_format = args.format
        output_path = args.output

        # 根据格式确定默认输出路径
        if not output_path:
            defaults = {
                "txt": "discrepancy_report.txt",
                "json": "discrepancy_report.json",
                "csv": "discrepancy_report.csv",
                "md": "discrepancy_report.md"
            }
            output_path = defaults.get(export_format, "discrepancy_report.txt")

        try:
            if export_format == "json":
                exporter = JSONExporter()
                exporter.export_batch(reports, output_path)
            elif export_format == "csv":
                exporter = CSVExporter()
                exporter.export_reports(reports, output_path)
            elif export_format == "md":
                exporter = MarkdownExporter()
                exporter.export(reports, output_path)
            else:
                # txt 格式（原有逻辑）
                lines = []
                lines.append("=" * 60)
                lines.append("病案首页指标口径差异台账")
                lines.append(f"生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
                lines.append("=" * 60)
                lines.append("")

                # 统计信息
                stats = self.calculator.get_summary_stats(reports)
                lines.append("【统计概览】")
                lines.append(f"  指标总数: {stats['total']}")
                lines.append(f"  重大差异: {stats['major']} ({stats['major_ratio']*100:.0f}%)")
                lines.append(f"  一般差异: {stats['general']} ({stats['general_ratio']*100:.0f}%)")
                lines.append(f"  轻微差异: {stats['minor']} ({stats['minor_ratio']*100:.0f}%)")
                lines.append("")

                # 差异详情
                for report in reports:
                    lines.append("-" * 60)
                    lines.append(f"【{report.indicator_name}】")
                    lines.append(f"  差异等级: {report.overall_level.value}")
                    lines.append(f"  {report.summary}")
                    lines.append("")
                    lines.append("  差异点详情:")
                    for fd in report.field_diffs:
                        lines.append(f"    • {fd.field}:")
                        lines.append(f"      医保: {fd.insurance_value}")
                        lines.append(f"      病案: {fd.record_value}")
                        lines.append(f"      说明: {fd.description}")
                    lines.append("")

                with open(output_path, 'w', encoding='utf-8') as f:
                    f.write('\n'.join(lines))

            self._print_success(f"报告已导出到: {output_path}")
            return 0
        except IOError as e:
            self._print_error(f"导出失败: {e}")
            return 1

    def cmd_html(self, args):
        """生成HTML可视化报告"""
        if not self._init_library():
            return 1

        from rich.console import Console
        console = Console()

        # 获取指标列表
        indicator_names = args.indicators
        all_indicators = self.library.get_all_indicators()

        # 确定要处理的指标
        if indicator_names:
            # 过滤指定指标
            selected = []
            for ind in all_indicators:
                if ind.name in indicator_names:
                    selected.append(ind)
                elif args.indicators == ['all']:
                    selected.append(ind)

            if not selected:
                self._print_error(f"未找到匹配的指标: {indicator_names}")
                return 1
        else:
            selected = all_indicators

        console.print(f"[cyan]正在生成 {len(selected)} 个指标的HTML报告...[/cyan]")

        # 导入报告生成器
        from src.html_report_generator import HtmlReportGenerator
        from src.report_generator import ReportData

        # 计算差异
        reports = self.calculator.summarize(selected)

        # 构建报告数据
        report_dicts = []
        for report in reports:
            # 获取对应的指标定义
            indicator = self.library.get_indicator(report.indicator_name)
            if indicator:
                ind_dict = {
                    "name": report.indicator_name,
                    "insurance_def": indicator.insurance_def,
                    "record_def": indicator.record_def,
                    "field_diffs": [fd.to_dict() for fd in report.field_diffs],
                    "overall_level": report.overall_level.value,
                    "summary": report.summary
                }
                # 计算雷达图评分
                level = report.overall_level.value
                diff_count = len(report.field_diffs)

                if level in ('major', '重大差异'):
                    base_score = 35
                elif level in ('general', '一般差异'):
                    base_score = 55
                else:
                    base_score = 80

                score_adjustment = min(diff_count * 3, 15)
                ins_score = min(base_score + score_adjustment, 95)
                rec_score = max(base_score - score_adjustment, 20)

                ind_dict['insurance_score'] = ins_score
                ind_dict['record_score'] = rec_score
                report_dicts.append(ind_dict)

        # 统计信息
        stats = self.calculator.get_summary_stats(reports)
        summary = {
            "total": stats['total'],
            "major": stats['major'],
            "general": stats['general'],
            "minor": stats['minor'],
            "major_ratio": f"{stats['major_ratio']*100:.0f}",
            "general_ratio": f"{stats['general_ratio']*100:.0f}",
            "minor_ratio": f"{stats['minor_ratio']*100:.0f}"
        }

        # 创建报告数据
        report_data = ReportData(
            title="病案首页指标口径差异台账",
            indicators=report_dicts,
            summary=summary,
            metadata={"generated_by": "index-caliber-tracker"}
        )

        # 生成HTML
        output_path = args.output or "output/report.html"
        try:
            generator = HtmlReportGenerator(output_path=output_path)
            result_path = generator.generate(report_data)

            # 验证生成结果
            is_valid, msg = HtmlReportGenerator.validate_html_file(result_path)
            if is_valid:
                self._print_success(f"HTML报告已生成: {result_path}")
                return 0
            else:
                self._print_error(f"HTML报告生成异常: {msg}")
                return 1

        except Exception as e:
            self._print_error(f"生成失败: {e}")
            return 1

    def cmd_health(self, args):
        """健康检查"""
        from rich.console import Console
        from rich.table import Table
        from rich.panel import Panel

        console = Console()

        # 检查结果数据结构
        checks = []
        all_ok = True

        # 数据文件检查
        data_path = self.data_path
        if data_path is None:
            base_dir = os.path.join(os.path.dirname(__file__), '..')
            data_path = os.path.join(base_dir, 'data', 'indicators.json')

        data_file_ok = os.path.exists(data_path)
        checks.append({
            "item": "数据文件",
            "status": "ok" if data_file_ok else "fail",
            "detail": data_path
        })
        if not data_file_ok:
            all_ok = False

        # 依赖检查
        def get_version(package_name):
            try:
                from importlib.metadata import version
                return version(package_name)
            except:
                return "未知"

        for pkg, import_name in [("rich", "rich"), ("jinja2", "jinja2"), ("pyyaml", "yaml")]:
            try:
                __import__(import_name)
                checks.append({
                    "item": f"{pkg}库",
                    "status": "ok",
                    "detail": f"版本: {get_version(pkg)}"
                })
            except ImportError:
                checks.append({
                    "item": f"{pkg}库",
                    "status": "fail",
                    "detail": f"运行: pip install {pkg}"
                })
                all_ok = False

        # 数据加载检查
        try:
            self._init_library()
            valid, errors = self.library.validate()
            if valid:
                checks.append({
                    "item": "数据加载",
                    "status": "ok",
                    "detail": f"加载 {len(self.library.list_indicators())} 个指标"
                })
            else:
                checks.append({
                    "item": "数据加载",
                    "status": "fail",
                    "detail": "; ".join(errors[:3])
                })
                all_ok = False
        except Exception as e:
            checks.append({
                "item": "数据加载",
                "status": "fail",
                "detail": str(e)[:50]
            })
            all_ok = False

        # JSON 输出模式
        if args.json:
            import json
            result = {
                "status": "ok" if all_ok else "fail",
                "checks": checks,
                "summary": {
                    "total": len(checks),
                    "passed": sum(1 for c in checks if c["status"] == "ok"),
                    "failed": sum(1 for c in checks if c["status"] == "fail")
                }
            }
            console.print(json.dumps(result, ensure_ascii=False, indent=2))
            return 0 if all_ok else 1

        # 人类可读输出
        table = Table(title="健康检查", show_header=True)
        table.add_column("检查项", style="cyan", min_width=20)
        table.add_column("状态", min_width=15)
        table.add_column("详情", min_width=30)

        for check in checks:
            if check["status"] == "ok":
                status_text = "[green]✓ 存在[/green]" if check["item"] == "数据文件" else "[green]✓ 已安装[/green]"
                table.add_row(check["item"], status_text, check["detail"])
            else:
                status_text = "[red]✗ 缺失[/red]" if check["item"] == "数据文件" else "[red]✗ 未安装[/red]"
                table.add_row(check["item"], status_text, check["detail"])

        console.print(table)

        if all_ok:
            console.print("\n[green]所有检查通过 ✓[/green]")
        else:
            console.print("\n[red]存在问题，请检查上述失败项[/red]")

        return 0 if all_ok else 1

    def cmd_interactive(self, args):
        """交互模式 - 问答式界面"""
        try:
            from InquirerPy import inquirer
            from InquirerPy.base.control import Choice
        except ImportError:
            self._print_error("交互模式需要 InquirerPy 库，请运行: pip install InquirerPy")
            return 1

        from rich.console import Console
        console = Console()

        # 初始化库
        if not self._init_library():
            return 1

        all_indicators = self.library.get_all_indicators()
        indicator_choices = [Choice(ind.name, ind.name) for ind in all_indicators]

        try:
            # 选择报告类型
            report_type = inquirer.select(
                message="请选择报告类型:",
                choices=[
                    Choice("summary", "差异统计摘要"),
                    Choice("list", "指标列表"),
                    Choice("detail", "单指标详情"),
                    Choice("html", "HTML可视化报告"),
                    Choice("export", "导出报告")
                ],
                default=None,
                mandatory=False
            ).execute()

            # 选择指标
            selected_indicators = inquirer.checkbox(
                message="选择指标 (按空格选择，回车确认):",
                choices=indicator_choices,
                default=[],
                mandatory=False
            ).execute()

            # 如果选择了 detail，需要进一步选择具体指标
            if report_type == "detail" and selected_indicators:
                detail_indicator = inquirer.select(
                    message="选择要查看详情的指标:",
                    choices=[Choice(name, name) for name in selected_indicators],
                    default=None,
                    mandatory=True
                ).execute()
                selected_indicators = [detail_indicator]

            # 选择输出格式（如果是 export）
            output_format = None
            if report_type == "export":
                output_format = inquirer.select(
                    message="选择导出格式:",
                    choices=[
                        Choice("txt", "文本文件 (.txt)"),
                        Choice("json", "JSON文件 (.json)"),
                        Choice("csv", "CSV文件 (.csv)"),
                        Choice("md", "Markdown文件 (.md)")
                    ],
                    default="txt",
                    mandatory=False
                ).execute()

            # 确认选择
            console.print("\n[cyan]您选择的内容:[/cyan]")
            console.print(f"  报告类型: {report_type}")
            console.print(f"  指标数量: {len(selected_indicators) if selected_indicators else '全部'}")

            confirm = inquirer.confirm(
                message="确认执行?",
                default=True,
                mandatory=False
            ).execute()

            if not confirm:
                console.print("[yellow]已取消[/yellow]")
                return 0

            # 执行对应命令
            import argparse
            class FakeArgs:
                pass

            fake_args = FakeArgs()
            fake_args.indicators = selected_indicators if selected_indicators else []
            fake_args.format = output_format if output_format else "txt"
            fake_args.output = None

            console.print("")

            if report_type == "summary":
                return self.cmd_summary(fake_args)
            elif report_type == "list":
                return self.cmd_list(fake_args)
            elif report_type == "detail":
                return self.cmd_detail(fake_args)
            elif report_type == "html":
                return self.cmd_html(fake_args)
            elif report_type == "export":
                return self.cmd_export(fake_args)

            return 0

        except KeyboardInterrupt:
            console.print("\n[yellow]已退出交互模式[/yellow]")
            return 0

    def cmd_config(self, args):
        """配置管理命令"""
        from rich.console import Console
        console = Console()

        # 初始化配置管理器
        config_manager = ConfigManager(self.config_path)

        if args.show:
            # 显示当前配置
            config = config_manager.get_all()
            if not config:
                console.print("[yellow]当前无配置，使用默认配置[/yellow]")
            else:
                for key, value in config.items():
                    console.print(f"[cyan]{key}[/cyan] = {value}")

        elif args.get:
            # 获取指定配置值
            value = config_manager.get(args.get)
            if value is not None:
                console.print(f"[green]{args.get}[/green] = {value}")
            else:
                console.print(f"[yellow]{args.get} 未设置[/yellow]")

        elif args.set:
            # 设置配置值
            key, value = args.set

            # 类型推断
            if value.lower() == 'true':
                value = True
            elif value.lower() == 'false':
                value = False
            elif value.isdigit():
                value = int(value)
            elif value.replace('.', '', 1).isdigit():
                value = float(value)

            try:
                config_manager.set(key, value)
                console.print(f"[green]已设置 {key} = {value}[/green]")
            except ConfigError as e:
                self._print_error(f"设置失败: {e}")
                return 1

        elif args.reset:
            # 重置配置
            config_manager.reset()
            console.print("[green]配置已重置[/green]")

        elif args.validate:
            # 验证配置
            valid, errors = config_manager.validate()
            if valid:
                console.print("[green]配置验证通过[/green]")
            else:
                console.print("[red]配置验证失败:[/red]")
                for err in errors:
                    console.print(f"  - {err}")
                return 1

        elif args.default:
            # 生成默认配置
            default_config = config_manager.generate_default_config()
            import json
            console.print(json.dumps(default_config, ensure_ascii=False, indent=2))

        else:
            console.print("[yellow]请指定操作：--show, --get, --set, --reset, --validate, --default[/yellow]")

        return 0

    def cmd_history(self, args):
        """查看报告历史记录"""
        from tools.report_history import list_records, format_record, clear_history, delete_record
        from rich.console import Console
        from rich.table import Table

        history_path = os.path.join(os.path.dirname(__file__), '..', 'data', 'report_history.json')
        console = Console()

        # 清空历史
        if args.clear:
            if not args.force:
                console.print("[yellow]警告: 此操作将删除所有历史记录[/yellow]")
                console.print("[yellow]使用 --force 参数确认操作[/yellow]")
                return 1
            try:
                clear_history(confirm=True, history_path=history_path)
                console.print("[green]历史记录已清空[/green]")
                return 0
            except Exception as e:
                self._print_error(f"清空失败: {e}")
                return 1

        # 删除单条记录
        if args.delete:
            if delete_record(args.delete, history_path=history_path):
                console.print(f"[green]已删除记录: {args.delete}[/green]")
                return 0
            else:
                console.print(f"[yellow]未找到记录: {args.delete}[/yellow]")
                return 1

        records = list_records(limit=args.limit, history_path=history_path)

        if not records:
            console.print("[yellow]暂无历史记录[/yellow]")
            return 0

        # 显示记录列表
        if args.json:
            import json
            console.print(json.dumps(records, ensure_ascii=False, indent=2))
            return 0

        table = Table(title="报告历史记录", show_header=True, header_style="bold cyan")
        table.add_column("ID", style="cyan", min_width=8)
        table.add_column("时间", style="white", min_width=20)
        table.add_column("类型", min_width=8)
        table.add_column("指标数", justify="center", min_width=8)
        table.add_column("输出路径", min_width=25)

        for record in records:
            table.add_row(
                record.get('id', ''),
                record.get('timestamp', '')[:19],
                record.get('report_type', ''),
                str(record.get('indicator_count', 0)),
                record.get('output_path', '')[:40]
            )

        console.print(table)

        if args.verbose:
            console.print("\n--- 详情 ---")
            for i, record in enumerate(records, 1):
                console.print(f"\n[cyan]记录 {i}:[/cyan]")
                summary = record.get('summary', {})
                if summary:
                    console.print(f"  统计: 总计{summary.get('total', 0)} | "
                               f"重大{summary.get('major', 0)} | "
                               f"一般{summary.get('general', 0)} | "
                               f"轻微{summary.get('minor', 0)}")
                params = record.get('parameters', {})
                if params:
                    console.print(f"  参数: {params}")

        return 0


def main():
    """主入口"""
    parser = argparse.ArgumentParser(
        prog=__prog__,
        description="病案首页指标口径差异台账 - 医保与病案指标口径差异对照工具",
        formatter_class=argparse.RawDescriptionHelpFormatter
    )

    parser.add_argument(
        "--version",
        action="version",
        version=f"{__prog__} {__version__}"
    )

    parser.add_argument(
        "--data",
        dest="data_path",
        help="指定数据文件路径 (默认: data/indicators.json)"
    )

    parser.add_argument(
        "--config",
        dest="config_path",
        help="指定配置文件路径 (默认: config.json)"
    )

    subparsers = parser.add_subparsers(dest="command", help="子命令")

    # list 命令
    list_parser = subparsers.add_parser("list", help="列出所有指标及其差异等级")
    list_parser.add_argument("--format", choices=["table", "simple"], default="table", help="输出格式")

    # detail 命令
    detail_parser = subparsers.add_parser("detail", help="显示单指标的口径差异详情")
    detail_parser.add_argument("indicator", help="指标名称 (如: 平均住院日)")

    # summary 命令
    summary_parser = subparsers.add_parser("summary", help="显示差异统计摘要")

    # export 命令
    export_parser = subparsers.add_parser("export", help="导出差异报告")
    export_parser.add_argument("-o", "--output", dest="output", help="输出文件路径")
    export_parser.add_argument(
        "--format",
        choices=["txt", "json", "csv", "md"],
        default="txt",
        help="导出格式 (默认: txt)"
    )
    export_parser.add_argument(
        "--indicators",
        nargs="+",
        default=[],
        help="指定指标名称（多个用空格分隔，留空则处理所有指标）"
    )

    # health 命令
    health_parser = subparsers.add_parser("health", help="检查项目状态")
    health_parser.add_argument("--json", action="store_true", help="以JSON格式输出结果（机器可读）")

    # interactive 命令
    interactive_parser = subparsers.add_parser("interactive", help="启动交互式问答界面")

    # html 命令
    html_parser = subparsers.add_parser("html", help="生成HTML可视化报告")
    html_parser.add_argument("-o", "--output", dest="output", help="输出文件路径 (默认: output/report.html)")
    html_parser.add_argument("--indicators", nargs="+", default=[], help="指定指标名称（多个用空格分隔，留空则处理所有指标）")

    # config 命令
    config_parser = subparsers.add_parser("config", help="管理配置文件")
    config_parser.add_argument("--show", action="store_true", help="显示当前配置")
    config_parser.add_argument("--get", metavar="KEY", help="获取配置值")
    config_parser.add_argument("--set", nargs=2, metavar=("KEY", "VALUE"), help="设置配置值")
    config_parser.add_argument("--reset", action="store_true", help="重置所有配置")
    config_parser.add_argument("--validate", action="store_true", help="验证配置")
    config_parser.add_argument("--default", action="store_true", help="生成默认配置")

    # history 命令
    history_parser = subparsers.add_parser("history", help="查看报告历史记录")
    history_parser.add_argument("--limit", type=int, default=20, help="显示记录数量（默认20）")
    history_parser.add_argument("--json", action="store_true", help="以JSON格式输出")
    history_parser.add_argument("--verbose", "-v", action="store_true", help="显示详细信息")
    history_parser.add_argument("--clear", action="store_true", help="清空所有历史记录")
    history_parser.add_argument("--force", action="store_true", help="强制清空（无需确认）")
    history_parser.add_argument("--delete", metavar="ID", help="删除指定ID的记录")

    args = parser.parse_args()

    if not args.command:
        parser.print_help()
        return 0

    cli = CLI(args.data_path, args.config_path)

    # 根据命令调用对应处理函数
    commands = {
        "list": cli.cmd_list,
        "detail": cli.cmd_detail,
        "summary": cli.cmd_summary,
        "export": cli.cmd_export,
        "health": cli.cmd_health,
        "html": cli.cmd_html,
        "config": cli.cmd_config,
        "interactive": cli.cmd_interactive,
        "history": cli.cmd_history
    }

    handler = commands.get(args.command)
    if handler:
        return handler(args)

    return 0


if __name__ == "__main__":
    sys.exit(main())