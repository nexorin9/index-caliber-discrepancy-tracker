"""批量报告生成工具 - 支持并发生成多份报告"""

import os
import sys
import json
import logging
from datetime import datetime
from typing import List, Optional, Dict, Any
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass

# 添加项目路径
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from src.caliber_loader import CaliberLibrary, CaliberLoadError, CaliberValidationError
from src.discrepancy_calculator import DiscrepancyCalculator
from src.html_report_generator import HtmlReportGenerator
from src.report_generator import ReportData

# 配置日志
log_dir = os.path.join(os.path.dirname(__file__), '..', 'logs')
os.makedirs(log_dir, exist_ok=True)
log_file = os.path.join(log_dir, f'batch_report_{datetime.now().strftime("%Y%m%d")}.log')

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(log_file, encoding='utf-8'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


@dataclass
class BatchConfig:
    """批量生成配置"""
    output_dir: str
    report_format: str = "html"
    max_workers: int = 4
    indicator_filter: Optional[List[str]] = None
    include_stats: bool = True


@dataclass
class BatchResult:
    """批量生成结果"""
    success: bool
    output_path: Optional[str]
    indicator_name: str
    error: Optional[str] = None
    duration: float = 0.0


class BatchReportGenerator:
    """批量报告生成器"""

    def __init__(self, data_path: str = None, config: Optional[BatchConfig] = None):
        """
        初始化批量报告生成器

        Args:
            data_path: 数据文件路径（可选）
            config: 批量生成配置（可选）
        """
        self.data_path = data_path
        self.config = config or BatchConfig(output_dir="output/batch")
        self.library: Optional[CaliberLibrary] = None
        self.calculator: Optional[DiscrepancyCalculator] = None

    def _init_library(self) -> bool:
        """初始化口径库"""
        try:
            self.library = CaliberLibrary(self.data_path)
            self.library.load()
            self.calculator = DiscrepancyCalculator()
            logger.info(f"成功加载 {len(self.library.list_indicators())} 个指标")
            return True
        except CaliberLoadError as e:
            logger.error(f"加载数据失败: {e}")
            return False
        except CaliberValidationError as e:
            logger.error(f"数据验证失败: {e}")
            return False

    def generate_single_report(self, indicator_names: List[str], output_filename: str) -> BatchResult:
        """
        生成单个报告

        Args:
            indicator_names: 指标名称列表
            output_filename: 输出文件名

        Returns:
            BatchResult: 生成结果
        """
        start_time = datetime.now()
        indicator_name = indicator_names[0] if indicator_names else "unknown"

        try:
            if not self.library or not self.calculator:
                if not self._init_library():
                    raise Exception("库初始化失败")

            all_indicators = self.library.get_all_indicators()

            # 过滤指标
            if self.config.indicator_filter:
                selected = [ind for ind in all_indicators if ind.name in self.config.indicator_filter]
            else:
                selected = [ind for ind in all_indicators if ind.name in indicator_names]

            if not selected:
                raise Exception(f"未找到匹配的指标: {indicator_names}")

            # 计算差异
            reports = self.calculator.summarize(selected)

            # 构建报告数据
            report_dicts = []
            for report in reports:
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
                title=f"病案首页指标口径差异台账 - {output_filename}",
                indicators=report_dicts,
                summary=summary,
                metadata={"generated_by": "batch-report-generator", "batch": True}
            )

            # 确保输出目录存在
            os.makedirs(self.config.output_dir, exist_ok=True)

            # 生成输出路径
            output_path = os.path.join(self.config.output_dir, output_filename)

            # 生成HTML
            if self.config.report_format == "html":
                generator = HtmlReportGenerator(output_path=output_path)
                generator.generate(report_data)

            duration = (datetime.now() - start_time).total_seconds()
            logger.info(f"成功生成报告: {output_path} (耗时: {duration:.2f}s)")

            return BatchResult(
                success=True,
                output_path=output_path,
                indicator_name=", ".join(indicator_names),
                duration=duration
            )

        except Exception as e:
            duration = (datetime.now() - start_time).total_seconds()
            logger.error(f"生成报告失败 [{indicator_name}]: {e}")
            return BatchResult(
                success=False,
                output_path=None,
                indicator_name=", ".join(indicator_names) if indicator_names else "unknown",
                error=str(e),
                duration=duration
            )

    def generate_batch(self, batch_list: List[Dict[str, Any]], show_progress: bool = True) -> List[BatchResult]:
        """
        批量生成报告

        Args:
            batch_list: 批次列表，每个元素包含 indicators 和 output_filename
            show_progress: 是否显示进度条

        Returns:
            List[BatchResult]: 生成结果列表
        """
        if not self._init_library():
            logger.error("库初始化失败，终止批量生成")
            return []

        results = []

        if show_progress:
            try:
                from rich.progress import Progress, SpinnerColumn, TextColumn, BarColumn, TaskProgressColumn, TimeRemainingColumn
                from rich.console import Console

                console = Console()

                with Progress(
                    SpinnerColumn(),
                    TextColumn("[progress.description]{task.description}"),
                    BarColumn(),
                    TaskProgressColumn(),
                    TimeRemainingColumn(),
                    console=console
                ) as progress:
                    task = progress.add_task(
                        f"[cyan]批量生成报告中...",
                        total=len(batch_list)
                    )

                    with ThreadPoolExecutor(max_workers=self.config.max_workers) as executor:
                        futures = {}
                        for batch in batch_list:
                            future = executor.submit(
                                self.generate_single_report,
                                batch.get('indicators', []),
                                batch.get('output_filename', 'report.html')
                            )
                            futures[future] = batch

                        for future in as_completed(futures):
                            result = future.result()
                            results.append(result)
                            progress.update(task, advance=1)

            except ImportError:
                logger.warning("Rich progress库未安装，使用简单并发模式")
                show_progress = False

        if not show_progress:
            with ThreadPoolExecutor(max_workers=self.config.max_workers) as executor:
                futures = []
                for batch in batch_list:
                    future = executor.submit(
                        self.generate_single_report,
                        batch.get('indicators', []),
                        batch.get('output_filename', 'report.html')
                    )
                    futures.append(future)

                for future in as_completed(futures):
                    results.append(future.result())

        return results

    def generate_all_by_department(self, departments: Dict[str, List[str]], output_dir: str = None) -> List[BatchResult]:
        """
        按科室生成报告

        Args:
            departments: 科室字典，key为科室名，value为指标列表
            output_dir: 输出目录（可选，覆盖配置中的目录）

        Returns:
            List[BatchResult]: 生成结果列表
        """
        if output_dir:
            self.config.output_dir = output_dir

        batch_list = []
        for dept_name, indicators in departments.items():
            safe_name = dept_name.replace(" ", "_").replace("/", "_")
            batch_list.append({
                'indicators': indicators,
                'output_filename': f"{safe_name}_report.html"
            })

        return self.generate_batch(batch_list)

    def generate_time_period_reports(self, periods: List[Dict[str, str]], output_dir: str = None) -> List[BatchResult]:
        """
        按时间段生成报告

        Args:
            periods: 时间段列表，每个元素包含 start, end, name
            output_dir: 输出目录（可选）

        Returns:
            List[BatchResult]: 生成结果列表
        """
        if output_dir:
            self.config.output_dir = output_dir

        batch_list = []
        for period in periods:
            period_name = period.get('name', f"report_{period.get('start', 'unknown')}")
            safe_name = period_name.replace(" ", "_").replace("/", "_")
            batch_list.append({
                'indicators': self.config.indicator_filter or [],
                'output_filename': f"{safe_name}.html"
            })

        return self.generate_batch(batch_list)


def main():
    """主入口 - 命令行工具"""
    import argparse

    parser = argparse.ArgumentParser(
        description="批量报告生成工具",
        formatter_class=argparse.RawDescriptionHelpFormatter
    )

    parser.add_argument(
        "--output-dir",
        dest="output_dir",
        default="output/batch",
        help="输出目录 (默认: output/batch)"
    )

    parser.add_argument(
        "--format",
        dest="format",
        default="html",
        choices=["html", "json", "csv"],
        help="报告格式 (默认: html)"
    )

    parser.add_argument(
        "--workers",
        dest="workers",
        type=int,
        default=4,
        help="最大并发数 (默认: 4)"
    )

    parser.add_argument(
        "--indicators",
        dest="indicators",
        nargs="+",
        default=None,
        help="指定指标名称（留空则处理所有指标）"
    )

    parser.add_argument(
        "--data",
        dest="data_path",
        help="数据文件路径"
    )

    args = parser.parse_args()

    # 创建配置
    config = BatchConfig(
        output_dir=args.output_dir,
        report_format=args.format,
        max_workers=args.workers,
        indicator_filter=args.indicators
    )

    # 创建生成器
    generator = BatchReportGenerator(data_path=args.data_path, config=config)

    # 生成示例报告（演示用）
    print("批量报告生成工具")
    print("=" * 40)

    # 检查数据
    if not generator._init_library():
        print("错误: 无法加载数据文件")
        return 1

    all_indicators = generator.library.get_all_indicators()
    print(f"已加载 {len(all_indicators)} 个指标")

    # 演示：生成所有指标的汇总报告
    batch_list = [{
        'indicators': [ind.name for ind in all_indicators],
        'output_filename': 'all_indicators_report.html'
    }]

    print(f"\n开始批量生成 {len(batch_list)} 份报告...")
    results = generator.generate_batch(batch_list, show_progress=True)

    # 输出结果
    print("\n生成结果:")
    for result in results:
        status = "✓ 成功" if result.success else "✗ 失败"
        print(f"  {status}: {result.indicator_name}")
        if result.error:
            print(f"    错误: {result.error}")
        if result.output_path:
            print(f"    路径: {result.output_path}")

    # 统计
    success_count = sum(1 for r in results if r.success)
    print(f"\n统计: {success_count}/{len(results)} 成功")

    return 0 if success_count == len(results) else 1


if __name__ == "__main__":
    sys.exit(main())