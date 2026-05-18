"""项目自检脚本 - 验证目录结构、文件完整性、数据有效性、依赖完整性"""

import json
import os
import sys
from pathlib import Path
from typing import Optional


class SelfCheckError(Exception):
    """自检异常"""
    pass


class SelfCheckResult:
    """自检结果"""

    def __init__(self):
        self.passed: list[str] = []
        self.warnings: list[str] = []
        self.failed: list[str] = []

    def add_pass(self, item: str):
        self.passed.append(item)

    def add_warning(self, item: str):
        self.warnings.append(item)

    def add_fail(self, item: str):
        self.failed.append(item)

    @property
    def is_all_passed(self) -> bool:
        return len(self.failed) == 0

    def print_report(self):
        """打印自检报告"""
        print("\n" + "=" * 60)
        print("项目自检报告")
        print("=" * 60)

        if self.passed:
            print(f"\n✅ 通过 ({len(self.passed)})")
            for item in self.passed:
                print(f"   ✓ {item}")

        if self.warnings:
            print(f"\n⚠️  警告 ({len(self.warnings)})")
            for item in self.warnings:
                print(f"   ⚠ {item}")

        if self.failed:
            print(f"\n❌ 失败 ({len(self.failed)})")
            for item in self.failed:
                print(f"   ✗ {item}")

        print("\n" + "-" * 60)
        print(f"总计: {len(self.passed)} 通过, {len(self.warnings)} 警告, {len(self.failed)} 失败")
        print("=" * 60)

        return self.is_all_passed


def get_project_root() -> Path:
    """获取项目根目录"""
    return Path(__file__).parent.parent


def check_directory_structure(result: SelfCheckResult):
    """检查目录结构"""
    print("\n📁 检查目录结构...")

    project_root = get_project_root()
    required_dirs = ['data', 'templates', 'src', 'tools', 'tests', 'output', 'logs']

    for dir_name in required_dirs:
        dir_path = project_root / dir_name
        if dir_path.exists() and dir_path.is_dir():
            result.add_pass(f"目录存在: {dir_name}/")
        else:
            result.add_fail(f"目录缺失: {dir_name}/")


def check_file_integrity(result: SelfCheckResult):
    """检查文件完整性"""
    print("\n📄 检查文件完整性...")

    project_root = get_project_root()

    required_files = {
        '.gitignore': 'gitignore 配置',
        'README.md': '项目说明文档',
        'buymeacoffee.png': '打赏图片',
        'requirements.txt': 'Python 依赖',
        'main.py': '入口脚本',
        'config.json': '配置文件',
        'Dockerfile': 'Docker 配置',
        'docker-compose.yml': 'Docker Compose 配置',
    }

    for filename, description in required_files.items():
        file_path = project_root / filename
        if file_path.exists() and file_path.is_file():
            size = file_path.stat().st_size
            result.add_pass(f"文件存在: {filename} ({size} bytes)")
        else:
            result.add_fail(f"文件缺失: {filename} - {description}")


def check_data_validity(result: SelfCheckResult):
    """检查数据有效性"""
    print("\n📊 检查数据有效性...")

    project_root = get_project_root()

    # 检查 indicators.json
    indicators_path = project_root / 'data' / 'indicators.json'
    if indicators_path.exists():
        try:
            with open(indicators_path, 'r', encoding='utf-8') as f:
                data = json.load(f)

            if 'indicators' in data:
                indicator_count = len(data['indicators'])
                result.add_pass(f"indicators.json 格式正确 ({indicator_count} 个指标)")

                # 检查必要字段
                for ind in data.get('indicators', []):
                    name = ind.get('name', 'unnamed')
                    has_insurance = 'medical_insurance_definition' in ind
                    has_record = 'medical_record_definition' in ind
                    has_diff_points = 'difference_points' in ind

                    if has_insurance and has_record and has_diff_points:
                        result.add_pass(f"  指标 {name} 字段完整")
                    else:
                        missing = []
                        if not has_insurance:
                            missing.append('medical_insurance_definition')
                        if not has_record:
                            missing.append('medical_record_definition')
                        if not has_diff_points:
                            missing.append('difference_points')
                        result.add_warning(f"  指标 {name} 缺少字段: {', '.join(missing)}")
            else:
                result.add_fail("indicators.json 缺少 'indicators' 字段")
        except json.JSONDecodeError as e:
            result.add_fail(f"indicators.json JSON 解析失败: {e}")
        except Exception as e:
            result.add_fail(f"indicators.json 读取失败: {e}")
    else:
        result.add_fail("indicators.json 文件不存在")

    # 检查 caliber_schema.json
    schema_path = project_root / 'data' / 'caliber_schema.json'
    if schema_path.exists():
        try:
            with open(schema_path, 'r', encoding='utf-8') as f:
                schema = json.load(f)
            result.add_pass("caliber_schema.json 格式正确")
        except json.JSONDecodeError as e:
            result.add_fail(f"caliber_schema.json JSON 解析失败: {e}")
    else:
        result.add_warning("caliber_schema.json 文件不存在（可选）")


def check_dependency_completeness(result: SelfCheckResult):
    """检查依赖完整性"""
    print("\n📦 检查依赖完整性...")

    project_root = get_project_root()
    requirements_path = project_root / 'requirements.txt'

    if requirements_path.exists():
        try:
            with open(requirements_path, 'r', encoding='utf-8') as f:
                requirements = [line.strip() for line in f if line.strip() and not line.startswith('#')]

            if requirements:
                result.add_pass(f"requirements.txt 包含 {len(requirements)} 个依赖项")
                for req in requirements:
                    result.add_pass(f"  - {req}")
            else:
                result.add_warning("requirements.txt 为空")
        except Exception as e:
            result.add_fail(f"requirements.txt 读取失败: {e}")
    else:
        result.add_fail("requirements.txt 文件不存在")


def check_src_modules(result: SelfCheckResult):
    """检查核心模块"""
    print("\n🔧 检查核心模块...")

    project_root = get_project_root()
    src_dir = project_root / 'src'

    if not src_dir.exists():
        result.add_fail("src/ 目录不存在")
        return

    required_modules = [
        '__init__.py',
        'caliber_loader.py',
        'discrepancy_calculator.py',
        'report_generator.py',
        'html_report_generator.py',
        'cli_reporter.py',
        'cli.py',
        'cache.py',
        'logger.py',
    ]

    for module in required_modules:
        module_path = src_dir / module
        if module_path.exists():
            result.add_pass(f"模块存在: src/{module}")
        else:
            result.add_warning(f"模块缺失: src/{module}（可选）")


def check_tools(result: SelfCheckResult):
    """检查工具脚本"""
    print("\n🛠️ 检查工具脚本...")

    project_root = get_project_root()
    tools_dir = project_root / 'tools'

    if not tools_dir.exists():
        result.add_warning("tools/ 目录不存在")
        return

    expected_tools = [
        'update_caliber.py',
        'config_manager.py',
        'batch_report.py',
        'init_project.py',
        'report_history.py',
    ]

    for tool in expected_tools:
        tool_path = tools_dir / tool
        if tool_path.exists():
            result.add_pass(f"工具存在: tools/{tool}")
        else:
            result.add_warning(f"工具缺失: tools/{tool}（可选）")


def check_readme_donation_block(result: SelfCheckResult):
    """检查 README 打赏区块"""
    print("\n🎁 检查打赏区块...")

    project_root = get_project_root()
    readme_path = project_root / 'README.md'

    if not readme_path.exists():
        result.add_fail("README.md 不存在")
        return

    with open(readme_path, 'r', encoding='utf-8') as f:
        content = f.read()

    required_items = [
        ('支持作者', '打赏标题'),
        ('Wechat:gdgdmp', '微信收款码'),
        ('buymeacoffee.png', 'Buy Me a Coffee 图片'),
        ('bc1qc0f5tv577z7yt59tw8sqaq3tey98xehy32frzd', 'BTC 地址'),
        ('0x3b7b6c47491e4778157f0756102f134d05070704', 'ETH/USDT 地址'),
        ('6Xuk373zc6x6XWcAAuqvbWW92zabJdCmN3CSwpsVM6sd', 'SOL 地址'),
    ]

    for item, description in required_items:
        if item in content:
            result.add_pass(f"打赏区块包含: {description}")
        else:
            result.add_fail(f"打赏区块缺失: {description}")


def run_self_check() -> SelfCheckResult:
    """运行自检"""
    result = SelfCheckResult()

    print("开始项目自检...")
    print(f"项目路径: {get_project_root()}")

    check_directory_structure(result)
    check_file_integrity(result)
    check_data_validity(result)
    check_dependency_completeness(result)
    check_src_modules(result)
    check_tools(result)
    check_readme_donation_block(result)

    return result


def main():
    """命令行入口"""
    import argparse

    parser = argparse.ArgumentParser(description='项目自检工具')
    parser.add_argument('--json', action='store_true', help='JSON 格式输出')
    parser.add_argument('--strict', action='store_true', help='严格模式（警告也视为失败）')

    args = parser.parse_args()

    result = run_self_check()

    if args.json:
        output = {
            'passed': result.passed,
            'warnings': result.warnings,
            'failed': result.failed,
            'summary': {
                'total_passed': len(result.passed),
                'total_warnings': len(result.warnings),
                'total_failed': len(result.failed),
                'is_all_passed': result.is_all_passed
            }
        }
        print(json.dumps(output, ensure_ascii=False, indent=2))
    else:
        is_success = result.print_report()

        if args.strict and result.warnings:
            print("\n⚠️ 严格模式: 警告视为失败")
            sys.exit(1)
        elif not is_success:
            print("\n❌ 自检未通过，请修复上述问题")
            sys.exit(1)
        else:
            print("\n✅ 自检通过！项目状态良好")
            sys.exit(0)


if __name__ == '__main__':
    main()