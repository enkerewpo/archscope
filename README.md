# ArchScope - Arch Linux Repository Architecture Analysis Tool

ArchScope is a tool for analyzing architecture support in Arch Linux repositories, with special focus on loongarch compatibility.

## Features

- 🔍 Automatically detect supported architectures in Arch Linux repositories
- 📊 Statistics on packages in repositories
- 🏗️ Analyze software support across different architectures
- 🎯 Identify popular packages missing on specific architectures (especially loongarch)
- 📈 Generate detailed architecture support reports
- 🔄 Compare multiple Arch Linux repositories

## Installation

```bash
pip install -r requirements.txt
```

## Usage

```bash
python archscope.py analyze https://mirrors.pku.edu.cn/loongarch-lcpu/
```

## Examples

Analyze a standard Arch Linux repository:
```bash
python archscope.py analyze https://mirrors.tuna.tsinghua.edu.cn/archlinux/
```

Compare multiple repositories:
```bash
python archscope.py compare https://mirrors.tuna.tsinghua.edu.cn/archlinux/ https://mirror.archlinux.org/
```

Find missing packages on specific architecture:
```bash
python archscope.py missing --base-repo https://mirror.archlinux.org/ --target-repo https://mirrors.tuna.tsinghua.edu.cn/archlinux/ --arch x86_64
```

**Note**: The tool now correctly detects architectures by accessing pacman database files (.db files) directly, just like pacman does. Some loongarch repositories may be temporarily unavailable or require special configuration.
