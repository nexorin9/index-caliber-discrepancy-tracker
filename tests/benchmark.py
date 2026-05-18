"""性能测试 - 测试核心模块的性能"""

import sys
import os
import time
import json

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.caliber_loader import CaliberLibrary
from src.discrepancy_calculator import DiscrepancyCalculator
from src.html_report_generator import HtmlReportGenerator
from src.report_generator import ReportData
from src.cache import LRUCache, clear_global_cache, get_global_cache


def format_time(seconds: float) -> str:
    """格式化时间显示"""
    if seconds < 0.001:
        return f"{seconds * 1000000:.2f} µs"
    elif seconds < 1:
        return f"{seconds * 1000:.2f} ms"
    else:
        return f"{seconds:.2f} s"


def print_table(headers: list[str], rows: list[list[str]]):
    """打印 ASCII 表格"""
    # 计算每列宽度
    col_widths = [len(h) for h in headers]
    for row in rows:
        for i, cell in enumerate(row):
            col_widths[i] = max(col_widths[i], len(str(cell)))

    # 打印表头
    header_line = " | ".join(h.ljust(col_widths[i]) for i, h in enumerate(headers))
    print(header_line)
    print("-" * len(header_line))

    # 打印数据行
    for row in rows:
        data_line = " | ".join(str(cell).ljust(col_widths[i]) for i, cell in enumerate(row))
        print(data_line)


class PerformanceBenchmark:
    """性能基准测试"""

    def __init__(self, data_path: str):
        self.data_path = data_path
        self.results = {}

    def benchmark_loading(self, iterations: int = 10) -> dict:
        """测试数据加载性能"""
        times = []
        for _ in range(iterations):
            start = time.perf_counter()
            loader = CaliberLibrary(self.data_path)
            loader.load()
            elapsed = time.perf_counter() - start
            times.append(elapsed)

        return {
            "min": min(times),
            "max": max(times),
            "avg": sum(times) / len(times),
            "times": times
        }

    def benchmark_calculation(self, use_cache: bool = False, iterations: int = 10) -> dict:
        """测试差异计算性能"""
        # 先加载数据
        loader = CaliberLibrary(self.data_path)
        library = loader.load()

        # 清空缓存（如果不用缓存）
        if not use_cache:
            clear_global_cache()

        calculator = DiscrepancyCalculator(use_cache=use_cache)
        indicators = [library.get_indicator(name) for name in library.list_indicators()]

        times = []
        for _ in range(iterations):
            start = time.perf_counter()
            for ind in indicators:
                if ind:
                    calculator.calculate_diff(ind)
            elapsed = time.perf_counter() - start
            times.append(elapsed)

        return {
            "min": min(times),
            "max": max(times),
            "avg": sum(times) / len(times),
            "times": times
        }

    def benchmark_html_generation(self, iterations: int = 5) -> dict:
        """测试 HTML 报告生成性能"""
        # 准备数据
        loader = CaliberLibrary(self.data_path)
        library = loader.load()
        calculator = DiscrepancyCalculator()
        indicators = [library.get_indicator(name) for name in library.list_indicators()]
        reports = [calculator.calculate_diff(ind) for ind in indicators if ind]

        base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        template_dir = os.path.join(base_dir, 'templates')
        output_path = os.path.join(base_dir, 'output', 'benchmark_report.html')

        generator = HtmlReportGenerator(template_dir=template_dir, output_path=output_path)

        report_data = ReportData(
            title="性能测试报告",
            indicators=reports,
            summary=f"共 {len(reports)} 个指标",
            timestamp=time.time()
        )

        times = []
        for _ in range(iterations):
            start = time.perf_counter()
            generator.generate(report_data)
            elapsed = time.perf_counter() - start
            times.append(elapsed)

        return {
            "min": min(times),
            "max": max(times),
            "avg": sum(times) / len(times),
            "times": times
        }

    def run_full_benchmark(self) -> dict:
        """运行完整性能测试"""
        print("=" * 60)
        print("病案首页指标口径差异台账 - 性能测试")
        print("=" * 60)
        print()

        # 1. 数据加载测试
        print("[1/4] 测试数据加载性能...")
        load_result = self.benchmark_loading(iterations=20)
        print(f"  加载 (20次): avg={format_time(load_result['avg'])}")
        self.results['loading'] = load_result

        # 2. 差异计算（无缓存）
        print("\n[2/4] 测试差异计算性能（无缓存）...")
        calc_no_cache = self.benchmark_calculation(use_cache=False, iterations=20)
        print(f"  计算 (20次): avg={format_time(calc_no_cache['avg'])}")
        self.results['calculation_no_cache'] = calc_no_cache

        # 3. 差异计算（有缓存）
        print("\n[3/4] 测试差异计算性能（有缓存）...")
        # 先计算一次填充缓存
        self.benchmark_calculation(use_cache=True, iterations=1)
        calc_with_cache = self.benchmark_calculation(use_cache=True, iterations=20)
        print(f"  计算 (20次): avg={format_time(calc_with_cache['avg'])}")
        self.results['calculation_with_cache'] = calc_with_cache

        # 计算缓存加速比
        speedup = calc_no_cache['avg'] / calc_with_cache['avg'] if calc_with_cache['avg'] > 0 else 0
        print(f"  缓存加速比: {speedup:.2f}x")
        self.results['cache_speedup'] = speedup

        # 4. HTML 报告生成
        print("\n[4/4] 测试 HTML 报告生成性能...")
        html_result = self.benchmark_html_generation(iterations=5)
        print(f"  HTML生成 (5次): avg={format_time(html_result['avg'])}")
        self.results['html_generation'] = html_result

        return self.results

    def generate_baseline(self, path: str):
        """生成性能基线数据"""
        baseline = {
            "timestamp": time.time(),
            "results": self.results
        }
        with open(path, 'w', encoding='utf-8') as f:
            json.dump(baseline, f, indent=2, ensure_ascii=False)
        print(f"\n性能基线已保存到: {path}")

    def compare_with_baseline(self, baseline_path: str) -> dict:
        """与基线数据对比，检测性能回归"""
        if not os.path.exists(baseline_path):
            print(f"基线文件不存在: {baseline_path}")
            return {}

        with open(baseline_path, 'r', encoding='utf-8') as f:
            baseline = json.load(f)

        print("\n" + "=" * 60)
        print("性能回归检测")
        print("=" * 60)

        comparisons = {}
        for key in ['loading', 'calculation_no_cache', 'calculation_with_cache', 'html_generation']:
            if key not in self.results or key not in baseline.get('results', {}):
                continue

            current = self.results[key]['avg']
            baseline_val = baseline['results'][key]['avg']
            diff_pct = ((current - baseline_val) / baseline_val) * 100 if baseline_val > 0 else 0

            status = "✓" if abs(diff_pct) < 20 else "⚠ 回归"
            comparisons[key] = {
                "current": current,
                "baseline": baseline_val,
                "diff_pct": diff_pct,
                "status": status
            }

            direction = "变慢" if diff_pct > 0 else "变快"
            print(f"  {key}: {format_time(current)} (基线: {format_time(baseline_val)}, {direction} {abs(diff_pct):.1f}%) {status}")

        return comparisons


def run_interactive():
    """交互式运行测试"""
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    data_path = os.path.join(base_dir, 'data', 'indicators.json')

    if not os.path.exists(data_path):
        print(f"错误: 数据文件不存在 - {data_path}")
        return

    benchmark = PerformanceBenchmark(data_path)

    print("请选择操作:")
    print("  1. 运行完整性能测试")
    print("  2. 运行测试并保存基线")
    print("  3. 与基线对比")
    print("  4. 运行测试并与基线对比")

    choice = input("\n请输入选项 [1-4]: ").strip()

    if choice == "1":
        benchmark.run_full_benchmark()
    elif choice == "2":
        results = benchmark.run_full_benchmark()
        baseline_dir = os.path.join(base_dir, 'data', 'sample')
        os.makedirs(baseline_dir, exist_ok=True)
        baseline_path = os.path.join(baseline_dir, 'performance_baseline.json')
        benchmark.generate_baseline(baseline_path)
    elif choice == "3":
        baseline_path = os.path.join(base_dir, 'data', 'sample', 'performance_baseline.json')
        benchmark.compare_with_baseline(baseline_path)
    elif choice == "4":
        results = benchmark.run_full_benchmark()
        baseline_path = os.path.join(base_dir, 'data', 'sample', 'performance_baseline.json')
        if os.path.exists(baseline_path):
            benchmark.compare_with_baseline(baseline_path)
        else:
            benchmark.generate_baseline(baseline_path)
    else:
        print("无效选项")


def print_summary(results: dict):
    """打印性能测试摘要"""
    print("\n" + "=" * 60)
    print("性能测试摘要")
    print("=" * 60)

    headers = ["指标", "最小值", "平均值", "最大值"]
    rows = []

    if 'loading' in results:
        r = results['loading']
        rows.append(["数据加载", format_time(r['min']), format_time(r['avg']), format_time(r['max'])])

    if 'calculation_no_cache' in results:
        r = results['calculation_no_cache']
        rows.append(["差异计算(无缓存)", format_time(r['min']), format_time(r['avg']), format_time(r['max'])])

    if 'calculation_with_cache' in results:
        r = results['calculation_with_cache']
        rows.append(["差异计算(有缓存)", format_time(r['min']), format_time(r['avg']), format_time(r['max'])])

    if 'html_generation' in results:
        r = results['html_generation']
        rows.append(["HTML报告生成", format_time(r['min']), format_time(r['avg']), format_time(r['max'])])

    print_table(headers, rows)

    if 'cache_speedup' in results:
        print(f"\n缓存加速比: {results['cache_speedup']:.2f}x")


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="性能测试工具")
    parser.add_argument('--interactive', '-i', action='store_true', help='交互式模式')
    parser.add_argument('--baseline', '-b', metavar='PATH', help='基线文件路径')
    parser.add_argument('--save-baseline', '-s', metavar='PATH', help='保存基线到指定路径')
    parser.add_argument('--summary', action='store_true', help='仅打印摘要')

    args = parser.parse_args()

    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    data_path = os.path.join(base_dir, 'data', 'indicators.json')

    if not os.path.exists(data_path):
        print(f"错误: 数据文件不存在 - {data_path}")
        sys.exit(1)

    benchmark = PerformanceBenchmark(data_path)

    if args.interactive:
        run_interactive()
    elif args.baseline:
        results = benchmark.run_full_benchmark()
        print_summary(results)
        benchmark.compare_with_baseline(args.baseline)
    elif args.save_baseline:
        results = benchmark.run_full_benchmark()
        print_summary(results)
        benchmark.generate_baseline(args.save_baseline)
    elif args.summary:
        results = benchmark.run_full_benchmark()
        print_summary(results)
    else:
        # 默认：运行测试并打印摘要
        results = benchmark.run_full_benchmark()
        print_summary(results)