"""配置管理工具 - 管理配置文件（数据路径、阈值、输出格式等）"""

import json
import os
import copy
from pathlib import Path
from typing import Optional, Any
import yaml


class ConfigError(Exception):
    """配置异常"""
    pass


class ConfigSchema:
    """配置 Schema 定义"""

    # 默认配置结构
    DEFAULT_SCHEMA = {
        "data_dir": {
            "type": "string",
            "default": "data",
            "description": "数据文件目录"
        },
        "output_dir": {
            "type": "string",
            "default": "output",
            "description": "输出文件目录"
        },
        "thresholds": {
            "type": "object",
            "default": {"major": 0.3, "general": 0.15},
            "description": "差异等级阈值配置"
        },
        "log_level": {
            "type": "string",
            "default": "INFO",
            "allowed": ["DEBUG", "INFO", "WARNING", "ERROR"],
            "description": "日志级别"
        },
        "cache_enabled": {
            "type": "boolean",
            "default": True,
            "description": "是否启用缓存"
        },
        "export_formats": {
            "type": "array",
            "default": ["txt", "json", "csv", "md"],
            "description": "支持的导出格式"
        },
        "html_template": {
            "type": "string",
            "default": "templates/report_template.html",
            "description": "HTML报告模板路径"
        }
    }

    @classmethod
    def get_schema(cls) -> dict:
        """获取配置 schema"""
        return copy.deepcopy(cls.DEFAULT_SCHEMA)

    @classmethod
    def validate_value(cls, key: str, value: Any, schema: dict) -> tuple[bool, str]:
        """验证配置值是否符合 schema"""
        if key not in schema:
            return False, f"未知配置项: {key}"

        field_schema = schema[key]
        value_type = field_schema.get("type")

        # 类型检查
        type_map = {
            "string": str,
            "number": (int, float),
            "boolean": bool,
            "object": dict,
            "array": list
        }

        expected_type = type_map.get(value_type)
        if expected_type and not isinstance(value, expected_type):
            return False, f"{key} 应为 {value_type} 类型，实际为 {type(value).__name__}"

        # 枚举检查
        if "allowed" in field_schema:
            if value not in field_schema["allowed"]:
                return False, f"{key} 只能为 {field_schema['allowed']} 之一"

        return True, "OK"


class ConfigManager:
    """配置管理器"""

    def __init__(self, config_path: Optional[str] = None):
        """
        初始化配置管理器

        Args:
            config_path: 配置文件路径（支持 .yaml/.yml/.json）
                        如果为 None，使用默认路径
        """
        if config_path is None:
            base_dir = Path(__file__).parent.parent
            config_path = base_dir / 'config.json'

        self.config_path = Path(config_path)
        self.schema = ConfigSchema.get_schema()
        self._config: Optional[dict] = None
        self._load()

    def _load(self):
        """加载配置"""
        if self.config_path.exists():
            try:
                with open(self.config_path, 'r', encoding='utf-8') as f:
                    if self.config_path.suffix in ['.yaml', '.yml']:
                        self._config = yaml.safe_load(f) or {}
                    else:
                        self._config = json.load(f) or {}
            except (json.JSONDecodeError, yaml.YAMLError) as e:
                raise ConfigError(f"配置文件解析失败: {e}")
        else:
            self._config = {}

    def _save(self):
        """保存配置"""
        with open(self.config_path, 'w', encoding='utf-8') as f:
            if self.config_path.suffix in ['.yaml', '.yml']:
                yaml.safe_dump(self._config, f, allow_unicode=True, indent=2)
            else:
                json.dump(self._config, f, ensure_ascii=False, indent=2)

    def get(self, key: str, default: Any = None) -> Any:
        """
        获取配置值

        Args:
            key: 配置键（支持点号分隔的路径，如 'thresholds.major'）
            default: 默认值

        Returns:
            配置值
        """
        if self._config is None:
            return default

        keys = key.split('.')
        value = self._config

        for k in keys:
            if isinstance(value, dict) and k in value:
                value = value[k]
            else:
                return default

        return value

    def set(self, key: str, value: Any, validate: bool = True) -> bool:
        """
        设置配置值

        Args:
            key: 配置键（支持点号分隔的路径）
            value: 配置值
            validate: 是否验证

        Returns:
            是否成功
        """
        if validate:
            valid, msg = ConfigSchema.validate_value(key, value, self.schema)
            if not valid:
                raise ConfigError(msg)

        keys = key.split('.')
        config = self._config

        # 遍历到倒数第二层
        for k in keys[:-1]:
            if k not in config:
                config[k] = {}
            config = config[k]

        # 设置最后一层的值
        config[keys[-1]] = value
        self._save()
        return True

    def get_all(self) -> dict:
        """获取所有配置"""
        return copy.deepcopy(self._config) if self._config else {}

    def update(self, updates: dict, validate: bool = True) -> dict:
        """
        批量更新配置

        Args:
            updates: 要更新的配置项字典
            validate: 是否验证

        Returns:
            更新结果 {"success": bool, "failed": list}
        """
        failed = []
        for key, value in updates.items():
            try:
                self.set(key, value, validate=validate)
            except ConfigError as e:
                failed.append({"key": key, "error": str(e)})

        return {"success": len(failed) == 0, "failed": failed}

    def reset(self, key: Optional[str] = None):
        """
        重置配置

        Args:
            key: 要重置的键（None 表示重置所有配置）
        """
        if key is None:
            self._config = {}
        else:
            keys = key.split('.')
            config = self._config
            for k in keys[:-1]:
                if k in config:
                    config = config[k]
                else:
                    return

            if keys[-1] in config:
                del config[keys[-1]]

        self._save()

    def validate(self) -> tuple[bool, list]:
        """
        验证配置

        Returns:
            (是否有效, 错误列表)
        """
        errors = []

        if self._config is None:
            return True, []

        for key, value in self._config.items():
            if key not in self.schema:
                errors.append(f"未知配置项: {key}")
                continue

            valid, msg = ConfigSchema.validate_value(key, value, self.schema)
            if not valid:
                errors.append(f"{key}: {msg}")

        return len(errors) == 0, errors

    def generate_default_config(self) -> dict:
        """
        生成默认配置

        Returns:
            默认配置字典
        """
        default_config = {}
        for key, field_schema in self.schema.items():
            default_config[key] = field_schema.get("default")

        return default_config

    def save_default_config(self):
        """保存默认配置到文件"""
        self._config = self.generate_default_config()
        self._save()


def create_default_config_file(config_path: Optional[str] = None) -> str:
    """
    创建默认配置文件

    Args:
        config_path: 配置文件路径

    Returns:
        创建的配置文件路径
    """
    manager = ConfigManager(config_path)
    manager.save_default_config()
    return str(manager.config_path)


def load_config(config_path: Optional[str] = None) -> ConfigManager:
    """
    加载配置

    Args:
        config_path: 配置文件路径

    Returns:
        ConfigManager 实例
    """
    return ConfigManager(config_path)


def main():
    """命令行入口"""
    import argparse

    parser = argparse.ArgumentParser(description='配置管理工具')
    parser.add_argument('--config', '-c', default=None, help='配置文件路径')
    parser.add_argument('--show', '-s', action='store_true', help='显示当前配置')
    parser.add_argument('--get', '-g', metavar='KEY', help='获取配置值')
    parser.add_argument('--set', nargs=2, metavar=('KEY', 'VALUE'), help='设置配置值')
    parser.add_argument('--reset', '-r', action='store_true', help='重置所有配置')
    parser.add_argument('--validate', '-v', action='store_true', help='验证配置')
    parser.add_argument('--default', '-d', action='store_true', help='生成默认配置')

    args = parser.parse_args()

    config_path = args.config
    manager = ConfigManager(config_path)

    if args.show:
        config = manager.get_all()
        print(json.dumps(config, ensure_ascii=False, indent=2))

    elif args.get:
        value = manager.get(args.get)
        if value is not None:
            print(f"{args.get} = {value}")
        else:
            print(f"{args.get} 未设置")

    elif args.set:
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
            manager.set(key, value)
            print(f"已设置 {key} = {value}")
        except ConfigError as e:
            print(f"设置失败: {e}")

    elif args.reset:
        manager.reset()
        print("配置已重置")

    elif args.validate:
        valid, errors = manager.validate()
        if valid:
            print("配置验证通过")
        else:
            print("配置验证失败:")
            for err in errors:
                print(f"  - {err}")

    elif args.default:
        default_config = manager.generate_default_config()
        print(json.dumps(default_config, ensure_ascii=False, indent=2))

    else:
        parser.print_help()


if __name__ == '__main__':
    main()