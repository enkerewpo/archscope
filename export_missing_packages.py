#!/usr/bin/env python3
"""
Export Missing Packages Script
Quickly exports missing packages data to JSON format
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from archscope import RepositoryComparator
from datetime import datetime
import json

def export_missing_packages():
    """Export missing packages data to JSON"""
    print("Starting LoongArch missing packages analysis...")
    
    # Setup repositories
    loongarch_repo = "https://mirrors.pku.edu.cn/loongarch-lcpu/"
    x86_64_repo = "https://mirrors.tuna.tsinghua.edu.cn/archlinux/"
    
    comparator = RepositoryComparator()
    comparator.add_repository("loongarch", loongarch_repo)
    comparator.add_repository("x86_64", x86_64_repo)
    
    print("Finding missing packages...")
    missing_packages = comparator.find_missing_packages("x86_64", "loongarch", "loong64")
    
    print(f"Found {len(missing_packages)} missing packages")
    
    # Filter only missing packages (available_archs is empty)
    missing_only = [pkg for pkg in missing_packages if not pkg['available_archs']]
    
    print(f"Missing packages: {len(missing_only)}")
    
    # Create comprehensive results
    results = {
        "analysis_date": datetime.now().isoformat(),
        "total_packages_analyzed": len(missing_packages),
        "missing_packages": len(missing_only),
        "loongarch_repository": loongarch_repo,
        "x86_64_repository": x86_64_repo,
        "packages": missing_only
    }
    
    # Save to JSON file
    output_file = "loongarch_missing_packages.json"
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(results, f, ensure_ascii=False, indent=2)
    
    print(f"Results saved to: {output_file}")
    print(f"Total packages analyzed: {len(missing_packages)}")
    print(f"Missing packages: {len(missing_only)}")
    
    return results

if __name__ == "__main__":
    export_missing_packages()
