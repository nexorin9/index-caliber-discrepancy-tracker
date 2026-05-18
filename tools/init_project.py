"""项目初始化工具 - 帮助用户快速初始化项目"""

import os
import json
import shutil
from pathlib import Path
from typing import Optional


class InitError(Exception):
    """初始化异常"""
    pass


class ProjectInitializer:
    """项目初始化器"""

    def __init__(self, project_root: Optional[str] = None, force: bool = False):
        """
        初始化项目初始化器

        Args:
            project_root: 项目根目录，默认为当前目录
            force: 是否强制覆盖已有文件
        """
        if project_root is None:
            project_root = Path(__file__).parent.parent
        self.project_root = Path(project_root)
        self.force = force
        self.errors: list[str] = []
        self.warnings: list[str] = []
        self.created_files: list[str] = []

    def check_directory_structure(self) -> bool:
        """
        检查目录结构

        Returns:
            是否通过检查
        """
        required_dirs = ['data', 'data/sample', 'templates', 'src', 'tools', 'tests', 'logs', 'output']
        all_exist = True

        for dir_name in required_dirs:
            dir_path = self.project_root / dir_name
            if dir_path.exists():
                print(f"[OK] 目录已存在: {dir_name}/")
            else:
                print(f"[CREATE] 创建目录: {dir_name}/")
                try:
                    dir_path.mkdir(parents=True, exist_ok=True)
                    self.created_files.append(f"{dir_name}/")
                except Exception as e:
                    self.errors.append(f"创建目录失败 {dir_name}: {e}")
                    all_exist = False

        return all_exist

    def check_critical_files(self) -> bool:
        """
        检查关键文件

        Returns:
            是否通过检查
        """
        critical_files = [
            'README.md',
            'main.py',
            'requirements.txt',
            '.gitignore',
            'buymeacoffee.png',
        ]

        all_exist = True
        for file_name in critical_files:
            file_path = self.project_root / file_name
            if file_path.exists():
                print(f"[OK] 文件已存在: {file_name}")
            else:
                self.warnings.append(f"缺少关键文件: {file_name}")
                print(f"[WARN] 缺少文件: {file_name}")

        return all_exist

    def generate_default_config(self) -> bool:
        """
        生成默认配置文件

        Returns:
            是否成功
        """
        config_path = self.project_root / 'config.json'

        if config_path.exists() and not self.force:
            print(f"[SKIP] 配置文件已存在: config.json (使用 --force 覆盖)")
            return True

        default_config = {
            "data_dir": "data",
            "output_dir": "output",
            "thresholds": {
                "major": 0.3,
                "general": 0.15
            },
            "log_level": "INFO",
            "cache_enabled": True,
            "export_formats": ["txt", "json", "csv", "md"],
            "html_template": "templates/report_template.html"
        }

        try:
            with open(config_path, 'w', encoding='utf-8') as f:
                json.dump(default_config, f, ensure_ascii=False, indent=2)
            print(f"[CREATE] 生成配置文件: config.json")
            self.created_files.append('config.json')
            return True
        except Exception as e:
            self.errors.append(f"生成配置文件失败: {e}")
            return False

    def generate_sample_data(self) -> bool:
        """
        生成示例数据

        Returns:
            是否成功
        """
        sample_dir = self.project_root / 'data' / 'sample'
        sample_file = sample_dir / 'sample_data.json'

        if sample_file.exists() and not self.force:
            print(f"[SKIP] 示例数据已存在: data/sample/sample_data.json")
            return True

        sample_data = {
            "hospital_name": "示例医院",
            "report_date": "2026-01-01",
            "indicators": [
                {
                    "name": "平均住院日",
                    "insurance_value": 8.5,
                    "medical_record_value": 9.2,
                    "unit": "天"
                },
                {
                    "name": "手术占比",
                    "insurance_value": 0.25,
                    "medical_record_value": 0.22,
                    "unit": "%"
                },
                {
                    "name": "抗菌药物使用率",
                    "insurance_value": 0.58,
                    "medical_record_value": 0.62,
                    "unit": "%"
                }
            ]
        }

        try:
            with open(sample_file, 'w', encoding='utf-8') as f:
                json.dump(sample_data, f, ensure_ascii=False, indent=2)
            print(f"[CREATE] 生成示例数据: data/sample/sample_data.json")
            self.created_files.append('data/sample/sample_data.json')
            return True
        except Exception as e:
            self.errors.append(f"生成示例数据失败: {e}")
            return False

    def validate_dependencies(self) -> bool:
        """
        验证依赖是否安装完整

        Returns:
            是否通过验证
        """
        required_modules = [
            ('rich', '彩色CLI输出'),
            ('jinja2', 'HTML模板'),
            ('yaml', 'YAML配置'),
            ('pytest', '测试框架'),
        ]

        all_valid = True
        for module_name, description in required_modules:
            try:
                __import__(module_name)
                print(f"[OK] 依赖已安装: {module_name} ({description})")
            except ImportError:
                self.warnings.append(f"缺少依赖: {module_name} ({description})")
                print(f"[WARN] 缺少依赖: {module_name} - {description}")
                all_valid = False

        return all_valid

    def validate_data_files(self) -> bool:
        """
        验证数据文件有效性

        Returns:
            是否通过验证
        """
        data_files = [
            ('data/indicators.json', '指标定义文件'),
            ('data/caliber_schema.json', '口径Schema文件'),
            ('data/thresholds.json', '阈值配置文件'),
        ]

        all_valid = True
        for file_path, description in data_files:
            full_path = self.project_root / file_path
            if not full_path.exists():
                self.warnings.append(f"缺少数据文件: {file_path} ({description})")
                print(f"[WARN] 缺少文件: {file_path} ({description})")
                continue

            try:
                with open(full_path, 'r', encoding='utf-8') as f:
                    json.load(f)
                print(f"[OK] 数据文件有效: {file_path}")
            except json.JSONDecodeError as e:
                self.errors.append(f"数据文件格式错误 {file_path}: {e}")
                print(f"[ERROR] 格式错误: {file_path} - {e}")
                all_valid = False
            except Exception as e:
                self.errors.append(f"读取数据文件失败 {file_path}: {e}")
                print(f"[ERROR] 读取失败: {file_path} - {e}")
                all_valid = False

        return all_valid

    def run(self) -> bool:
        """
        执行初始化

        Returns:
            是否成功
        """
        print("=" * 50)
        print("项目初始化工具")
        print("=" * 50)
        print(f"项目目录: {self.project_root}")
        print(f"强制覆盖: {'是' if self.force else '否'}")
        print("-" * 50)

        # 1. 检查目录结构
        print("\n[1/6] 检查目录结构...")
        self.check_directory_structure()

        # 2. 检查关键文件
        print("\n[2/6] 检查关键文件...")
        self.check_critical_files()

        # 3. 生成默认配置
        print("\n[3/6] 生成默认配置...")
        self.generate_default_config()

        # 4. 生成示例数据
        print("\n[4/6] 生成示例数据...")
        self.generate_sample_data()

        # 5. 验证依赖
        print("\n[5/6] 验证依赖...")
        deps_ok = self.validate_dependencies()

        # 6. 验证数据文件
        print("\n[6/6] 验证数据文件...")
        self.validate_data_files()

        # 输出总结
        print("\n" + "=" * 50)
        print("初始化完成")
        print("=" * 50)

        if self.created_files:
            print(f"\n已创建文件 ({len(self.created_files)}):")
            for f in self.created_files:
                print(f"  - {f}")

        if self.warnings:
            print(f"\n警告 ({len(self.warnings)}):")
            for w in self.warnings:
                print(f"  - {w}")

        if self.errors:
            print(f"\n错误 ({len(self.errors)}):")
            for e in self.errors:
                print(f"  - {e}")
            return False

        if not deps_ok:
            print("\n[提示] 请运行: pip install -r requirements.txt")
            return False

        print("\n项目已准备就绪！")
        return True


def main():
    """命令行入口"""
    import argparse

    parser = argparse.ArgumentParser(description='项目初始化工具')
    parser.add_argument(
        '--root', '-r',
        default=None,
        help='项目根目录 (默认为当前目录)'
    )
    parser.add_argument(
        '--force', '-f',
        action='store_true',
        help='强制覆盖已有文件'
    )
    parser.add_argument(
        '--check-only', '-c',
        action='store_true',
        help='仅检查，不生成文件'
    )

    args = parser.parse_args()

    initializer = ProjectInitializer(
        project_root=args.root,
        force=args.force
    )

    if args.check_only:
        print("执行检查模式...")
        initializer.check_directory_structure()
        initializer.check_critical_files()
        initializer.validate_dependencies()
        initializer.validate_data_files()
    else:
        success = initializer.run()
        exit(0 if success else 1)


if __name__ == '__main__':
    main()