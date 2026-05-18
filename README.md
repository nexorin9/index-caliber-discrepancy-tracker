# 病案首页指标口径差异台账

## 项目简介

本工具用于对比**医保与病案两套报表**的统计指标口径差异（如平均住院日、手术占比等），用可视化对照台账让医保办和病案室"讲清楚"差异来源，消除跨部门沟通壁垒。

## 核心功能

- **口径定义库**：统一管理医保与病案两套指标的统计口径定义
- **差异计算引擎**：自动计算两套指标的差异，输出结构化差异报告
- **ECharts 可视化报告**：雷达图、热力图等直观展示差异全貌
- **Rich 彩色 CLI 工具**：命令行快速查询和导出报告

## 技术栈

- Python 3.9+
- Rich（彩色 CLI 输出）
- Jinja2（HTML 模板）
- PyYAML（配置管理）
- ECharts（可视化图表）

## 快速开始

### 安装依赖

```bash
pip install -r requirements.txt
```

### CLI 命令

```bash
# 列出所有指标及其差异等级
python main.py list

# 查看单指标详情
python main.py detail 平均住院日

# 生成差异统计摘要
python main.py summary

# 导出文本报告
python main.py export --output report.txt

# 健康检查
python main.py health
```

### 数据文件

- `data/indicators.json` - 指标口径定义数据
- `data/caliber_schema.json` - JSON Schema 定义

## 项目结构

```
index-caliber-discrepancy-tracker/
├── data/                  # 指标口径定义数据
├── templates/             # HTML 报告模板
├── src/                   # 核心引擎
├── tools/                 # 工具脚本
├── tests/                 # 测试用例
├── buymeacoffee.png       # 打赏图片
├── README.md              # 本文件
└── requirements.txt       # Python 依赖
```

## 支持的指标

- 平均住院日
- 手术占比
- 抗菌药物使用率
- DRG 入组率
- 次均费用
- 床位使用率

## 详细使用指南

### 环境要求

- Python 3.9 或更高版本
- pip 包管理工具

### 安装步骤

1. **克隆项目**
   ```bash
   git clone <repository-url>
   cd index-caliber-discrepancy-tracker
   ```

2. **创建虚拟环境（推荐）**
   ```bash
   python -m venv venv
   # Windows
   venv\Scripts\activate
   # Linux/macOS
   source venv/bin/activate
   ```

3. **安装依赖**
   ```bash
   pip install -r requirements.txt
   ```

### CLI 完整示例

#### 1. 健康检查

检查项目状态，确认数据文件和依赖是否正常：

```bash
python main.py health
```

输出示例（表格形式）：
```
┌─────────────────┬────────┬─────────────────────────────────┐
│ 检查项          │ 状态   │ 详情                            │
├─────────────────┼────────┼─────────────────────────────────┤
│ 数据文件        │ ✓      │ 6 个指标已加载                   │
│ rich 库         │ ✓      │ 版本 13.7.0                      │
│ jinja2 库       │ ✓      │ 版本 3.1.3                       │
│ pyyaml 库       │ ✓      │ 版本 6.0.1                       │
│ 数据加载        │ ✓      │ 口径库包含 6 个指标定义         │
└─────────────────┴────────┴─────────────────────────────────┘
```

机器可读输出（JSON 格式）：
```bash
python main.py health --json
```

#### 2. 列出所有指标

```bash
python main.py list
```

输出示例（彩色表格）：
```
┌────────────────┬──────────┬────────────────────────────────────────────────┐
│ 指标名称        │ 差异等级 │ 差异描述                                     │
├────────────────┼──────────┼────────────────────────────────────────────────┤
│ 平均住院日      │ 重大    │ 计算起点不同：医保从入院当日起算，病案从入院…│
│ 手术占比        │ 一般    │ 手术分级标准不同：医保含操作类手术，病案仅…│
│ 抗菌药物使用率  │ 轻微    │ 统计口径不同：医保按处方数，病案按患者ID     │
│ DRG入组率       │ 重大    │ 分组器版本不同：医保用本地分组器，病案用国…│
│ 次均费用        │ 重大    │ 是否含自费项目：医保含自费项目，病案仅医保…│
│ 床位使用率      │ 轻微    │ 统计周期不同：医保按实际占用床日，病案按出…│
└────────────────┴──────────┴────────────────────────────────────────────────┘
```

#### 3. 查看单指标详情

```bash
python main.py detail 平均住院日
```

输出示例：
```
╔══════════════════════════════════════════════════════════════════════╗
║ 指标详情：平均住院日                                                 ║
╠══════════════════════════════════════════════════════════════════════╣
║ 差异等级：重大                                                       ║
║                                                                            ║
║ 医保口径定义：                                                         ║
║   从入院当日起算（含入院当天），至出院当日止                          ║
║                                                                            ║
║ 病案口径定义：                                                         ║
║   从入院次日起算（不含入院当天），至出院当日止                        ║
║                                                                            ║
║ 差异点说明：                                                           ║
║   计算起点不同导致医保口径下的平均住院日通常比病案口径长 0.5~1 天      ║
║                                                                            ║
║ 计算公式：                                                             ║
║   医保：总住院床日 / 出院人数（入院当天计为第1天）                    ║
║   病案：总住院床日 / 出院人数（入院当天不计）                          ║
║                                                                            ║
║ 政策依据：                                                             ║
║   《DRG/DIP支付方式改革三年行动计划》                                  ║
╚══════════════════════════════════════════════════════════════════════╝
```

#### 4. 生成差异统计摘要

```bash
python main.py summary
```

#### 5. 导出文本报告

```bash
python main.py export --output report.txt
```

指定配置文件和输出格式：
```bash
python main.py --config config.json export --output report.txt --format text
```

#### 6. 生成 HTML 可视化报告

```bash
python main.py html --output output/report.html
```

批量生成（多指标）：
```bash
python main.py html --indicators 平均住院日,手术占比 --output output/
```

#### 7. 使用配置文件

创建 `config.json`：
```json
{
  "data_dir": "data",
  "output_dir": "output",
  "log_level": "INFO",
  "cache_enabled": true,
  "thresholds": {
    "重大": 0.15,
    "一般": 0.05,
    "轻微": 0.01
  }
}
```

使用配置文件：
```bash
python main.py --config config.json list
python main.py --config config.json summary
```

### HTML 报告说明

生成的 HTML 报告包含以下内容：

- **指标卡片**：每个指标显示医保和病案两套口径定义
- **差异对照表**：并排显示两套口径的核心差异点
- **雷达图**：将多指标差异程度可视化，双层叠加对比
- **热力图**：颜色深浅表示差异程度，快速定位最大差异点

报告效果描述：
```
┌──────────────────────────────────────────────────┐
│           指标口径差异雷达图                    │
│                                                  │
│                    床位使用率                   │
│                       ▲                         │
│                       │                         │
│        抗菌药物 ◄────┼────► 手术占比            │
│                       │                         │
│                       │                         │
│                  平均住院日                     │
│                                                  │
│           蓝色：医保口径  红色：病案口径        │
└──────────────────────────────────────────────────┘
```

### 数据文件格式

#### 指标口径定义（data/indicators.json）

```json
{
  "indicators": [
    {
      "name": "平均住院日",
      "medical_insurance_definition": "从入院当日起算（含入院当天），至出院当日止",
      "medical_record_definition": "从入院次日起算（不含入院当天），至出院当日止",
      "difference_points": [
        {
          "field": "计算起点",
          "insurance_value": "入院当天",
          "record_value": "入院次日",
          "description": "计算起点不同导致差异"
        }
      ],
      "formulas": {
        "insurance": "总住院床日 / 出院人数",
        "record": "(总住院床日 - 入院当天) / 出院人数"
      },
      "policy_reference": "《DRG/DIP支付方式改革三年行动计划》"
    }
  ]
}
```

#### 阈值配置（data/thresholds.json）

```json
{
  "thresholds": {
    "重大": 0.15,
    "一般": 0.05,
    "轻微": 0.01
  }
}
```

## 故障排除

### 常见问题

**Q: 运行时报错 `ModuleNotFoundError: No module named 'rich'`**

A: 虚拟环境未激活或依赖未安装。执行：
```bash
pip install -r requirements.txt
```

**Q: 健康检查显示数据加载失败**

A: 检查 `data/indicators.json` 文件是否存在且格式正确：
```bash
python main.py health --json
```

**Q: HTML 报告生成后无法打开**

A: 部分浏览器（如 Chrome）需要通过 HTTP 服务器访问本地文件。建议使用：
```bash
python -m http.server 8000
# 然后访问 http://localhost:8000/output/report.html
```

**Q: 缓存数据不一致**

A: 清除缓存后重新生成：
```bash
python main.py clear-cache  # 如果 CLI 支持
# 或手动删除 src/__pycache__/ 中的缓存文件
```

### 获取帮助

```bash
# 查看所有可用命令
python main.py --help

# 查看特定命令帮助
python main.py <command> --help
```

---

## 支持作者

如果您觉得这个项目对您有帮助，欢迎打赏支持！
Wechat:gdgdmp
![Buy Me a Coffee](buymeacoffee.png)

**Buy me a coffee (crypto)**

| 币种 | 地址 |
|------|------|
| BTC | `bc1qc0f5tv577z7yt59tw8sqaq3tey98xehy32frzd` |
| ETH / USDT | `0x3b7b6c47491e4778157f0756102f134d05070704` |
| SOL | `6Xuk373zc6x6XWcAAuqvbWW92zabJdCmN3CSwpsVM6sd` |