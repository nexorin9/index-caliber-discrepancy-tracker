# Medical Record Index Caliber Discrepancy Tracker

## Project Overview

This tool compares statistical indicator definitions between **medical insurance and medical record reporting systems** (e.g., average hospital stay, surgery ratio, etc.), using visual comparison ledgers to help the medical insurance office and medical records room explain the sources of discrepancies and eliminate cross-department communication barriers.

## Core Features

- **Caliber Definition Library**: Unified management of statistical definition rules for both medical insurance and medical record indicator systems
- **Discrepancy Calculation Engine**: Automatically calculates differences between the two indicator systems, outputting structured discrepancy reports
- **ECharts Visualization Reports**: Radar charts, heatmaps, and other intuitive displays of the full discrepancy picture
- **Rich Colorful CLI Tools**: Fast query and report export via command line

## Tech Stack

- Python 3.9+
- Rich (colorful CLI output)
- Jinja2 (HTML templates)
- PyYAML (configuration management)
- ECharts (visualization charts)

## Quick Start

### Install Dependencies

```bash
pip install -r requirements.txt
```

### CLI Commands

```bash
# List all indicators and their discrepancy levels
python main.py list

# View details for a single indicator
python main.py detail "Average Hospital Stay"

# Generate discrepancy summary statistics
python main.py summary

# Export text report
python main.py export --output report.txt

# Health check
python main.py health
```

### Data Files

- `data/indicators.json` - Indicator caliber definition data
- `data/caliber_schema.json` - JSON Schema definition

## Project Structure

```
index-caliber-discrepancy-tracker/
├── data/                  # Indicator caliber definition data
├── templates/             # HTML report templates
├── src/                   # Core engine
├── tools/                 # Utility scripts
├── tests/                 # Test cases
├── buymeacoffee.png       # Donation image
├── README.md              # This file
└── requirements.txt       # Python dependencies
```

## Supported Indicators

- Average Hospital Stay
- Surgery Ratio
- Antibiotic Usage Rate
- DRG Grouping Rate
- Per-Visit Average Cost
- Bed Occupancy Rate

## Detailed User Guide

### Environment Requirements

- Python 3.9 or higher
- pip package management tool

### Installation Steps

1. **Clone the Project**
   ```bash
   git clone <repository-url>
   cd index-caliber-discrepancy-tracker
   ```

2. **Create Virtual Environment (Recommended)**
   ```bash
   python -m venv venv
   # Windows
   venv\Scripts\activate
   # Linux/macOS
   source venv/bin/activate
   ```

3. **Install Dependencies**
   ```bash
   pip install -r requirements.txt
   ```

### CLI Complete Examples

#### 1. Health Check

Check project status to confirm data files and dependencies are working properly:

```bash
python main.py health
```

Sample output (table format):
```
┌─────────────────┬────────┬─────────────────────────────────┐
│ Check Item       │ Status │ Details                          │
├─────────────────┼────────┼─────────────────────────────────┤
│ Data Files       │ ✓      │ 6 indicators loaded             │
│ rich library     │ ✓      │ Version 13.7.0                   │
│ jinja2 library   │ ✓      │ Version 3.1.3                    │
│ pyyaml library   │ ✓      │ Version 6.0.1                   │
│ Data Loading     │ ✓      │ Caliber library contains 6 definitions │
└─────────────────┴────────┴─────────────────────────────────┘
```

Machine-readable output (JSON format):
```bash
python main.py health --json
```

#### 2. List All Indicators

```bash
python main.py list
```

Sample output (colorful table):
```
┌────────────────┬──────────┬────────────────────────────────────────────────┐
│ Indicator Name │ Level    │ Discrepancy Description                      │
├────────────────┼──────────┼────────────────────────────────────────────────┤
│ Average Hospital Stay │ Major │ Calculation start point differs: insurance starts │
│                      │        │ from admission day, records start from next day │
│ Surgery Ratio        │ General │ Surgery classification standards differ: insurance │
│                      │        │ includes procedure surgeries, records only... │
│ Antibiotic Usage Rate │ Minor │ Statistical caliber differs: insurance counts by │
│                      │        │ prescription, records by patient ID           │
│ DRG Grouping Rate    │ Major  │ Grouper version differs: insurance uses local, │
│                      │        │ records use national...                      │
│ Per-Visit Avg Cost   │ Major  │ Whether to include self-pay items: insurance │
│                      │        │ includes self-pay, records only insurance... │
│ Bed Occupancy Rate   │ Minor  │ Statistical period differs: insurance uses │
│                      │        │ actual occupied bed-days, records by discharge │
└────────────────┴──────────┴────────────────────────────────────────────────┘
```

#### 3. View Single Indicator Details

```bash
python main.py detail "Average Hospital Stay"
```

Sample output:
```
╔══════════════════════════════════════════════════════════════════════╗
║ Indicator Details: Average Hospital Stay                            ║
╠══════════════════════════════════════════════════════════════════════╣
║ Discrepancy Level: Major                                             ║
║                                                                          ║
║ Medical Insurance Caliber Definition:                                  ║
║   Calculated from the day of admission (including admission day),      ║
║   until the day of discharge                                           ║
║                                                                          ║
║ Medical Record Caliber Definition:                                      ║
║   Calculated from the day after admission (excluding admission day),  ║
║   until the day of discharge                                           ║
║                                                                          ║
║ Discrepancy Explanation:                                               ║
║   Different calculation start points cause average hospital stay       ║
║   under insurance caliber to be typically 0.5-1 days longer than        ║
║   under medical record caliber                                        ║
║                                                                          ║
║ Calculation Formulas:                                                   ║
║   Insurance: Total hospital bed-days / Number of discharged patients    ║
║              (Admission day counts as day 1)                          ║
║   Records: Total hospital bed-days / Number of discharged patients     ║
║            (Admission day not counted)                                 ║
║                                                                          ║
║ Policy Reference:                                                       ║
║   "DRG/DIP Payment Method Reform Three-Year Action Plan"               ║
╚══════════════════════════════════════════════════════════════════════╝
```

#### 4. Generate Discrepancy Summary Statistics

```bash
python main.py summary
```

#### 5. Export Text Report

```bash
python main.py export --output report.txt
```

Specify configuration file and output format:
```bash
python main.py --config config.json export --output report.txt --format text
```

#### 6. Generate HTML Visualization Report

```bash
python main.py html --output output/report.html
```

Batch generation (multiple indicators):
```bash
python main.py html --indicators "Average Hospital Stay","Surgery Ratio" --output output/
```

#### 7. Use Configuration File

Create `config.json`:
```json
{
  "data_dir": "data",
  "output_dir": "output",
  "log_level": "INFO",
  "cache_enabled": true,
  "thresholds": {
    "Major": 0.15,
    "General": 0.05,
    "Minor": 0.01
  }
}
```

Use configuration file:
```bash
python main.py --config config.json list
python main.py --config config.json summary
```

### HTML Report Description

The generated HTML report contains:

- **Indicator Cards**: Each indicator displays both medical insurance and medical record caliber definitions
- **Discrepancy Comparison Table**: Side-by-side display of core discrepancy points between the two systems
- **Radar Chart**: Visualizes multi-indicator discrepancy degrees with dual-layer overlay comparison
- **Heatmap**: Color intensity indicates discrepancy degree for quick identification of largest gaps

Report effect description:
```
┌──────────────────────────────────────────────────┐
│           Indicator Caliber Discrepancy Radar Chart    │
│                                                        │
│                    Bed Occupancy Rate               │
│                       ▲                               │
│                       │                               │
│        Antibiotics ◄────┼────► Surgery Ratio        │
│                       │                               │
│                       │                               │
│                  Average Hospital Stay             │
│                                                        │
│           Blue: Insurance Caliber  Red: Record Caliber  │
└──────────────────────────────────────────────────┘
```

### Data File Format

#### Indicator Caliber Definition (data/indicators.json)

```json
{
  "indicators": [
    {
      "name": "Average Hospital Stay",
      "medical_insurance_definition": "Calculated from the day of admission (including admission day), until the day of discharge",
      "medical_record_definition": "Calculated from the day after admission (excluding admission day), until the day of discharge",
      "difference_points": [
        {
          "field": "Calculation Start Point",
          "insurance_value": "Admission day",
          "record_value": "Day after admission",
          "description": "Different start points cause discrepancy"
        }
      ],
      "formulas": {
        "insurance": "Total hospital bed-days / Number of discharged patients",
        "record": "(Total hospital bed-days - Admission day) / Number of discharged patients"
      },
      "policy_reference": "DRG/DIP Payment Method Reform Three-Year Action Plan"
    }
  ]
}
```

#### Threshold Configuration (data/thresholds.json)

```json
{
  "thresholds": {
    "Major": 0.15,
    "General": 0.05,
    "Minor": 0.01
  }
}
```

## Troubleshooting

### Common Issues

**Q: Runtime error `ModuleNotFoundError: No module named 'rich'`**

A: Virtual environment not activated or dependencies not installed. Run:
```bash
pip install -r requirements.txt
```

**Q: Health check shows data loading failed**

A: Check if `data/indicators.json` exists and format is correct:
```bash
python main.py health --json
```

**Q: HTML report cannot be opened after generation**

A: Some browsers (such as Chrome) require HTTP server to access local files. Recommend using:
```bash
python -m http.server 8000
# Then visit http://localhost:8000/output/report.html
```

**Q: Cached data is inconsistent**

A: Clear cache and regenerate:
```bash
python main.py clear-cache  # if CLI supports it
# or manually delete cache files in src/__pycache__/
```

### Get Help

```bash
# View all available commands
python main.py --help

# View specific command help
python main.py <command> --help
```

---

## Support the Author

If you find this project helpful, your donations are welcome!
Wechat:gdgdmp
![Buy Me a Coffee](buymeacoffee.png)

**Buy me a coffee (crypto)**

| Currency | Address |
|----------|---------|
| BTC | `bc1qc0f5tv577z7yt59tw8sqaq3tey98xehy32frzd` |
| ETH / USDT | `0x3b7b6c47491e4778157f0756102f134d05070704` |
| SOL | `6Xuk373zc6x6XWcAAuqvbWW92zabJdCmN3CSwpsVM6sd` |
