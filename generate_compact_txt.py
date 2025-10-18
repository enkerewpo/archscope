#!/usr/bin/env python3
"""
Generate Compact TXT Reports
Converts JSON data to compact TXT format for easy reading
"""

import json
import sys
from datetime import datetime

def generate_compact_txt():
    """Generate compact TXT report from JSON data"""
    
    # Read the JSON file
    try:
        with open('loongarch_missing_packages.json', 'r', encoding='utf-8') as f:
            data = json.load(f)
    except FileNotFoundError:
        print("Error: loongarch_missing_packages.json not found!")
        print("Please run export_missing_packages.py first.")
        return
    
    packages = data['packages']
    total_packages = len(packages)
    
    print(f"Generating compact TXT report for {total_packages} missing packages...")
    
    # Generate compact TXT report
    with open('loongarch_missing_packages_compact.txt', 'w', encoding='utf-8') as f:
        # Header
        f.write("LoongArch Missing Packages Report\n")
        f.write("=" * 50 + "\n")
        f.write(f"Analysis Date: {data['analysis_date']}\n")
        f.write(f"Total Packages Analyzed: {data['total_packages_analyzed']}\n")
        f.write(f"Missing Packages: {total_packages}\n")
        f.write(f"LoongArch Repository: {data['loongarch_repository']}\n")
        f.write(f"x86_64 Repository: {data['x86_64_repository']}\n")
        f.write("\n")
        
        # Package list (one per line)
        f.write("Missing Packages:\n")
        f.write("-" * 30 + "\n")
        
        for i, pkg in enumerate(packages, 1):
            f.write(f"{i:5d}. {pkg['name']:<30} {pkg['base_version']}\n")
    
    print("Compact TXT report saved to: loongarch_missing_packages_compact.txt")
    
    # Generate summary by category
    with open('loongarch_missing_packages_summary.txt', 'w', encoding='utf-8') as f:
        f.write("LoongArch Missing Packages Summary\n")
        f.write("=" * 40 + "\n")
        f.write(f"Total Packages Analyzed: {data['total_packages_analyzed']}\n")
        f.write(f"Missing Packages: {total_packages}\n\n")
        
        # Categorize packages
        core_packages = []
        dev_packages = []
        desktop_packages = []
        media_packages = []
        other_packages = []
        
        core_keywords = ['linux', 'systemd', 'glibc', 'gcc', 'binutils', 'coreutils', 'util-linux']
        dev_keywords = ['dev', 'git', 'svn', 'hg', 'python', 'nodejs', 'rust', 'go', 'java']
        desktop_keywords = ['gnome', 'kde', 'xfce', 'lxde', 'mate', 'cinnamon', 'i3', 'awesome']
        media_keywords = ['vlc', 'ffmpeg', 'gstreamer', 'pulseaudio', 'alsa', 'gimp', 'blender']
        
        for pkg in packages:
            name_lower = pkg['name'].lower()
            
            if any(keyword in name_lower for keyword in core_keywords):
                core_packages.append(pkg['name'])
            elif any(keyword in name_lower for keyword in dev_keywords):
                dev_packages.append(pkg['name'])
            elif any(keyword in name_lower for keyword in desktop_keywords):
                desktop_packages.append(pkg['name'])
            elif any(keyword in name_lower for keyword in media_keywords):
                media_packages.append(pkg['name'])
            else:
                other_packages.append(pkg['name'])
        
        # Write categories
        f.write("Core System Packages:\n")
        f.write("-" * 20 + "\n")
        for pkg in sorted(core_packages):
            f.write(f"  {pkg}\n")
        f.write(f"\nTotal: {len(core_packages)} packages\n\n")
        
        f.write("Development Packages:\n")
        f.write("-" * 20 + "\n")
        for pkg in sorted(dev_packages):
            f.write(f"  {pkg}\n")
        f.write(f"\nTotal: {len(dev_packages)} packages\n\n")
        
        f.write("Desktop Environment Packages:\n")
        f.write("-" * 30 + "\n")
        for pkg in sorted(desktop_packages):
            f.write(f"  {pkg}\n")
        f.write(f"\nTotal: {len(desktop_packages)} packages\n\n")
        
        f.write("Media Packages:\n")
        f.write("-" * 15 + "\n")
        for pkg in sorted(media_packages):
            f.write(f"  {pkg}\n")
        f.write(f"\nTotal: {len(media_packages)} packages\n\n")
        
        f.write("Other Packages:\n")
        f.write("-" * 15 + "\n")
        f.write(f"Total: {len(other_packages)} packages\n")
        if len(other_packages) <= 50:
            for pkg in sorted(other_packages):
                f.write(f"  {pkg}\n")
        else:
            f.write("(Too many to list individually)\n")
    
    print("Summary TXT report saved to: loongarch_missing_packages_summary.txt")

if __name__ == "__main__":
    generate_compact_txt()
