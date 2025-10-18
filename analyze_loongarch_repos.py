#!/usr/bin/env python3
"""
LoongArch Repository Analysis Script
Analyzes all LoongArch repositories for package information and update timestamps
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from archscope import ArchRepositoryAnalyzer, console
import requests
from datetime import datetime
import json

def get_repository_timestamp(repo_url):
    """Get repository update timestamp"""
    try:
        # Try to access lastsync file
        lastsync_urls = [
            f"{repo_url.rstrip('/')}/lastsync",
            f"{repo_url.rstrip('/')}/archlinux/lastsync",
            f"{repo_url.rstrip('/')}/lastsync.txt"
        ]
        
        for url in lastsync_urls:
            try:
                response = requests.get(url, timeout=10, verify=False)
                if response.status_code == 200:
                    timestamp = response.text.strip()
                    try:
                        # Try to parse timestamp
                        dt = datetime.fromtimestamp(int(timestamp))
                        return dt.strftime('%Y-%m-%d %H:%M:%S')
                    except:
                        return timestamp
            except:
                continue
        
        # If lastsync is not available, try to get time from database file
        try:
            db_url = f"{repo_url.rstrip('/')}/archlinux/core/os/loong64/core.db"
            response = requests.head(db_url, timeout=10, verify=False)
            if response.status_code == 200:
                last_modified = response.headers.get('Last-Modified')
                if last_modified:
                    return last_modified
        except:
            pass
            
        return "Unknown"
        
    except Exception as e:
        return f"Error: {e}"

def analyze_loongarch_repositories():
    """Analyze all LoongArch repositories"""
    
    # List of LoongArch repositories
    repositories = [
        {
            "name": "PKU LoongArch LCPU",
            "url": "https://mirrors.pku.edu.cn/loongarch-lcpu/",
            "description": "北京大学龙架构LCPU仓库"
        },
        {
            "name": "WSYU LoongArch",
            "url": "https://mirrors.wsyu.edu.cn/loongarch/",
            "description": "武昌首义学院镜像仓库"
        },
        {
            "name": "NJU LoongArch",
            "url": "https://mirrors.nju.edu.cn/loongarch/",
            "description": "南京大学龙架构仓库"
        },
        {
            "name": "ISCAS LoongArch",
            "url": "https://mirror.iscas.ac.cn/loongarch/",
            "description": "中科院软件所龙架构仓库"
        },
        {
            "name": "PKU LoongArch",
            "url": "https://mirrors.pku.edu.cn/loongarch/",
            "description": "北京大学龙架构仓库"
        },
        {
            "name": "LoongArch Linux LCPU",
            "url": "https://loongarchlinux.lcpu.dev/loongarch/",
            "description": "龙架构Linux LCPU官方仓库"
        }
    ]
    
    console.print("[bold blue]LoongArch Repository Analysis Report[/bold blue]")
    console.print("=" * 60)
    
    results = []
    
    for i, repo in enumerate(repositories, 1):
        console.print(f"\n[cyan]{i}. Analyzing {repo['name']}[/cyan]")
        console.print(f"URL: {repo['url']}")
        console.print(f"Description: {repo['description']}")
        
        try:
            # Analyze repository
            analyzer = ArchRepositoryAnalyzer(repo['url'])
            analysis_result = analyzer.analyze_repository()
            
            if 'error' in analysis_result:
                console.print(f"[red]Error: {analysis_result['error']}[/red]")
                results.append({
                    'name': repo['name'],
                    'url': repo['url'],
                    'status': 'error',
                    'error': analysis_result['error']
                })
                continue
            
            # Get update timestamp
            console.print("[yellow]Getting update timestamp...[/yellow]")
            timestamp = get_repository_timestamp(repo['url'])
            
            # Display results
            architectures = analysis_result.get('architectures', [])
            package_counts = analysis_result.get('package_counts', {})
            total_packages = analysis_result.get('total_packages', 0)
            
            console.print(f"[green]✓ Supported architectures: {', '.join(architectures)}[/green]")
            console.print(f"[green]✓ Total packages: {total_packages:,}[/green]")
            console.print(f"[green]✓ Last update: {timestamp}[/green]")
            
            # Display package counts by architecture
            for arch, count in package_counts.items():
                console.print(f"  - {arch}: {count:,} packages")
            
            results.append({
                'name': repo['name'],
                'url': repo['url'],
                'description': repo['description'],
                'status': 'success',
                'architectures': architectures,
                'package_counts': package_counts,
                'total_packages': total_packages,
                'last_update': timestamp
            })
            
        except Exception as e:
            console.print(f"[red]Analysis failed: {e}[/red]")
            results.append({
                'name': repo['name'],
                'url': repo['url'],
                'status': 'error',
                'error': str(e)
            })
    
    # Generate summary report
    console.print("\n[bold blue]Summary Report[/bold blue]")
    console.print("=" * 60)
    
    successful_repos = [r for r in results if r['status'] == 'success']
    failed_repos = [r for r in results if r['status'] == 'error']
    
    console.print(f"[green]Successfully analyzed: {len(successful_repos)} repositories[/green]")
    console.print(f"[red]Analysis failed: {len(failed_repos)} repositories[/red]")
    
    if successful_repos:
        console.print("\n[bold cyan]Repository Comparison Table[/bold cyan]")
        
        # Create comparison table
        from rich.table import Table
        table = Table(title="LoongArch Repository Comparison")
        table.add_column("Repository Name", style="cyan")
        table.add_column("Architecture", style="green")
        table.add_column("Package Count", style="yellow")
        table.add_column("Last Update", style="magenta")
        
        for repo in successful_repos:
            archs = ', '.join(repo['architectures'])
            table.add_row(
                repo['name'],
                archs,
                f"{repo['total_packages']:,}",
                repo['last_update']
            )
        
        console.print(table)
        
        # Statistics
        total_packages = sum(r['total_packages'] for r in successful_repos)
        avg_packages = total_packages / len(successful_repos) if successful_repos else 0
        
        console.print(f"\n[bold green]Statistics:[/bold green]")
        console.print(f"Average packages: {avg_packages:,.0f}")
        console.print(f"Maximum packages: {max(r['total_packages'] for r in successful_repos):,}")
        console.print(f"Minimum packages: {min(r['total_packages'] for r in successful_repos):,}")
    
    if failed_repos:
        console.print("\n[bold red]Failed Repositories:[/bold red]")
        for repo in failed_repos:
            console.print(f"- {repo['name']}: {repo.get('error', 'Unknown error')}")
    
    # Save results to JSON file
    output_file = "loongarch_repositories_analysis.json"
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(results, f, ensure_ascii=False, indent=2)
    
    console.print(f"\n[green]Detailed results saved to: {output_file}[/green]")
    
    return results

if __name__ == "__main__":
    analyze_loongarch_repositories()
