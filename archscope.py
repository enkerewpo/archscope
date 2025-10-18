#!/usr/bin/env python3
"""
ArchScope - Arch Linux Repository Architecture Analysis Tool

This tool analyzes architecture support in Arch Linux repositories,
with special focus on loongarch compatibility.
"""

import click
import requests
import re
import json
from pathlib import Path
from urllib.parse import urljoin, urlparse
from bs4 import BeautifulSoup
from rich.console import Console
from rich.table import Table
from rich.progress import Progress, SpinnerColumn, TextColumn
from rich.panel import Panel
from rich import print as rprint
import yaml
from typing import Dict, List, Set, Optional, Tuple
import logging
import urllib3

# Suppress SSL warnings when we disable verification
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

console = Console()

class ArchRepositoryAnalyzer:
    """Analyzes Arch Linux repositories for architecture support."""
    
    def __init__(self, repo_url: str):
        self.repo_url = repo_url.rstrip('/')
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'ArchScope/1.0 (Arch Linux Repository Analyzer)'
        })
        # Configure session for better reliability
        self.session.timeout = 30
        # Add retry strategy
        from requests.adapters import HTTPAdapter
        from urllib3.util.retry import Retry
        
        retry_strategy = Retry(
            total=3,
            backoff_factor=1,
            status_forcelist=[429, 500, 502, 503, 504],
        )
        adapter = HTTPAdapter(max_retries=retry_strategy)
        self.session.mount("http://", adapter)
        self.session.mount("https://", adapter)
        
    def detect_architectures(self) -> List[str]:
        """Detect supported architectures by checking pacman database files."""
        architectures = []
        
        # Common Arch Linux architectures to check
        arch_list = ['x86_64', 'i686', 'aarch64', 'armv7h', 'loongarch64', 'loong64', 'riscv64']
        
        # Repository categories to check
        repos = ['core', 'extra', 'community', 'multilib']
        
        for arch in arch_list:
            arch_found = False
            
            # Check if this architecture exists by trying to access database files
            for repo in repos:
                db_urls = [
                    f"{self.repo_url.rstrip('/')}/archlinux/{repo}/os/{arch}/{repo}.db",
                    f"{self.repo_url.rstrip('/')}/{repo}/os/{arch}/{repo}.db",
                    f"{self.repo_url.rstrip('/')}/{arch}/{repo}.db",
                    f"{self.repo_url.rstrip('/')}/{repo}/{arch}/{repo}.db"
                ]
                
                for db_url in db_urls:
                    try:
                        response = self.session.head(db_url, timeout=10, verify=False)
                        if response.status_code == 200:
                            logger.info(f"Found architecture {arch} via {repo}.db")
                            architectures.append(arch)
                            arch_found = True
                            break
                    except:
                        continue
                
                if arch_found:
                    break
        
        return sorted(architectures)
    
    def _check_subdirectories_for_architectures(self) -> List[str]:
        """Check common subdirectories for architecture information."""
        architectures = []
        
        # Common subdirectory patterns for different mirror structures
        subdir_patterns = [
            'core/os/',
            'extra/os/',
            'community/os/',
            'multilib/os/'
        ]
        
        for pattern in subdir_patterns:
            try:
                subdir_url = f"{self.repo_url.rstrip('/')}/{pattern}"
                logger.debug(f"Checking subdirectory: {subdir_url}")
                
                try:
                    response = self.session.get(subdir_url, timeout=30, verify=True)
                    response.raise_for_status()
                except requests.exceptions.SSLError:
                    logger.debug(f"SSL error for {subdir_url}, trying without verification")
                    response = self.session.get(subdir_url, timeout=30, verify=False)
                    response.raise_for_status()
                
                soup = BeautifulSoup(response.content, 'html.parser')
                
                # Debug: log all links found
                all_links = [link.get('href', '') for link in soup.find_all('a', href=True)]
                logger.debug(f"Found links in {pattern}: {all_links[:10]}...")  # Show first 10 links
                
                for link in soup.find_all('a', href=True):
                    href = link['href']
                    if href.endswith('/') and href != '../' and href != './':
                        arch_name = href.rstrip('/')
                        logger.debug(f"Found directory: {arch_name}")
                        if arch_name in ['x86_64', 'i686', 'aarch64', 'armv7h', 'loongarch64', 'riscv64']:
                            if arch_name not in architectures:
                                architectures.append(arch_name)
                                logger.info(f"Added architecture: {arch_name}")
                
                # If we found architectures, we can stop checking other patterns
                if architectures:
                    break
                    
            except Exception as e:
                logger.debug(f"Error checking subdirectory {pattern}: {e}")
                continue
        
        logger.info(f"Final architectures found: {architectures}")
        return architectures
    
    def get_package_list(self, architecture: str) -> List[Dict]:
        """Get list of packages by parsing pacman database files."""
        packages = []
        
        # Repository categories to check
        repos = ['core', 'extra', 'community', 'multilib']
        
        for repo in repos:
            # Try different database file locations
            db_urls = [
                f"{self.repo_url.rstrip('/')}/archlinux/{repo}/os/{architecture}/{repo}.db",
                f"{self.repo_url.rstrip('/')}/{repo}/os/{architecture}/{repo}.db",
                f"{self.repo_url.rstrip('/')}/{architecture}/{repo}.db",
                f"{self.repo_url.rstrip('/')}/{repo}/{architecture}/{repo}.db"
            ]
            
            for db_url in db_urls:
                try:
                    response = self.session.get(db_url, timeout=30, verify=False)
                    if response.status_code == 200:
                        logger.info(f"Found {repo}.db for {architecture}")
                        # Parse the database file to extract package information
                        repo_packages = self._parse_database_file(response.content, architecture, repo)
                        packages.extend(repo_packages)
                        break
                except Exception as e:
                    logger.debug(f"Error accessing {db_url}: {e}")
                    continue
        
        logger.info(f"Found {len(packages)} packages for {architecture}")
        return packages
    
    def _parse_database_file(self, db_content: bytes, architecture: str, repo: str) -> List[Dict]:
        """Parse pacman database file to extract package information."""
        packages = []
        
        try:
            # Pacman database files are tar archives
            import tarfile
            import io
            
            with tarfile.open(fileobj=io.BytesIO(db_content), mode='r') as tar:
                for member in tar.getmembers():
                    if member.name.endswith('/desc'):
                        # Read the desc file
                        desc_file = tar.extractfile(member)
                        if desc_file:
                            desc_content = desc_file.read().decode('utf-8')
                            package_info = self._parse_desc_file(desc_content, architecture, repo)
                            if package_info:
                                packages.append(package_info)
        except Exception as e:
            logger.error(f"Error parsing database file: {e}")
        
        return packages
    
    def _parse_desc_file(self, desc_content: str, architecture: str, repo: str) -> Optional[Dict]:
        """Parse pacman desc file to extract package information."""
        lines = desc_content.strip().split('\n')
        package_info = {
            'name': '',
            'version': '',
            'architecture': architecture,
            'repository': repo,
            'filename': ''
        }
        
        current_field = None
        for line in lines:
            line = line.strip()
            if line == '%NAME%':
                current_field = 'name'
            elif line == '%VERSION%':
                current_field = 'version'
            elif line == '%FILENAME%':
                current_field = 'filename'
            elif line and current_field:
                package_info[current_field] = line
                current_field = None
        
        # Only return if we have essential information
        if package_info['name'] and package_info['version']:
            return package_info
        
        return None
    
    def _parse_package_filename(self, filename: str) -> Optional[Dict]:
        """Parse Arch Linux package filename to extract package information."""
        # Arch package format: name-version-release-arch.pkg.tar.zst
        pattern = r'^(.+)-(\d+(?:\.\d+)*-\d+)-(\w+)\.pkg\.tar\.(?:zst|xz)$'
        match = re.match(pattern, filename)
        
        if match:
            name, version, arch = match.groups()
            return {
                'name': name,
                'version': version,
                'architecture': arch,
                'filename': filename
            }
        return None
    
    def analyze_repository(self) -> Dict:
        """Perform comprehensive analysis of the repository."""
        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            console=console
        ) as progress:
            
            # Detect architectures
            task1 = progress.add_task("Detecting architectures...", total=None)
            architectures = self.detect_architectures()
            progress.update(task1, completed=True)
            
            if not architectures:
                return {'error': 'No architectures detected'}
            
            # Get packages for each architecture
            all_packages = {}
            package_stats = {}
            
            for arch in architectures:
                task2 = progress.add_task(f"Analyzing {arch} packages...", total=None)
                packages = self.get_package_list(arch)
                all_packages[arch] = packages
                package_stats[arch] = len(packages)
                progress.update(task2, completed=True)
            
            # Analyze package coverage
            package_coverage = self._analyze_package_coverage(all_packages)
            
            return {
                'repository_url': self.repo_url,
                'architectures': architectures,
                'package_counts': package_stats,
                'package_coverage': package_coverage,
                'total_packages': sum(package_stats.values())
            }
    
    def _analyze_package_coverage(self, all_packages: Dict[str, List[Dict]]) -> Dict:
        """Analyze which packages are available on which architectures."""
        package_coverage = {}
        
        # Create a mapping of package names to architectures
        for arch, packages in all_packages.items():
            for package in packages:
                pkg_name = package['name']
                if pkg_name not in package_coverage:
                    package_coverage[pkg_name] = {
                        'architectures': set(),
                        'versions': {}
                    }
                package_coverage[pkg_name]['architectures'].add(arch)
                package_coverage[pkg_name]['versions'][arch] = package['version']
        
        # Convert sets to lists for JSON serialization
        for pkg_name in package_coverage:
            package_coverage[pkg_name]['architectures'] = list(package_coverage[pkg_name]['architectures'])
        
        return package_coverage

class RepositoryComparator:
    """Compare multiple Arch Linux repositories."""
    
    def __init__(self):
        self.analyzers = {}
    
    def add_repository(self, name: str, url: str):
        """Add a repository for comparison."""
        self.analyzers[name] = ArchRepositoryAnalyzer(url)
    
    def compare_repositories(self) -> Dict:
        """Compare all added repositories."""
        results = {}
        
        for name, analyzer in self.analyzers.items():
            results[name] = analyzer.analyze_repository()
        
        return results
    
    def find_missing_packages(self, base_repo: str, target_repo: str, target_arch: str) -> List[Dict]:
        """Find packages missing in target repository/architecture."""
        if base_repo not in self.analyzers or target_repo not in self.analyzers:
            return []
        
        base_analysis = self.analyzers[base_repo].analyze_repository()
        target_analysis = self.analyzers[target_repo].analyze_repository()
        
        if 'package_coverage' not in base_analysis or 'package_coverage' not in target_analysis:
            return []
        
        missing_packages = []
        
        for pkg_name, pkg_info in base_analysis['package_coverage'].items():
            if target_arch in pkg_info['architectures']:
                # Package exists in target architecture
                continue
            
            # Check if package exists in target repo at all
            if pkg_name in target_analysis['package_coverage']:
                # Package exists but not for target architecture
                missing_packages.append({
                    'name': pkg_name,
                    'base_version': pkg_info['versions'].get('x86_64', 'unknown'),
                    'available_archs': target_analysis['package_coverage'][pkg_name]['architectures'],
                    'missing_arch': target_arch
                })
            else:
                # Package completely missing
                missing_packages.append({
                    'name': pkg_name,
                    'base_version': pkg_info['versions'].get('x86_64', 'unknown'),
                    'available_archs': [],
                    'missing_arch': target_arch
                })
        
        return missing_packages

def display_analysis_results(results: Dict):
    """Display analysis results in a formatted table."""
    if 'error' in results:
        console.print(f"[red]Error: {results['error']}[/red]")
        return
    
    # Repository info
    console.print(Panel(f"[bold blue]Repository Analysis: {results['repository_url']}[/bold blue]"))
    
    # Architecture summary
    arch_table = Table(title="Architecture Support")
    arch_table.add_column("Architecture", style="cyan")
    arch_table.add_column("Package Count", style="green")
    arch_table.add_column("Percentage", style="yellow")
    
    total_packages = results['total_packages']
    max_packages = max(results['package_counts'].values()) if results['package_counts'] else 0
    
    for arch in results['architectures']:
        count = results['package_counts'][arch]
        percentage = (count / max_packages * 100) if max_packages > 0 else 0
        arch_table.add_row(arch, str(count), f"{percentage:.1f}%")
    
    console.print(arch_table)
    
    # Package coverage summary
    if 'package_coverage' in results:
        coverage_table = Table(title="Package Coverage Analysis")
        coverage_table.add_column("Coverage Type", style="cyan")
        coverage_table.add_column("Count", style="green")
        
        coverage_stats = {}
        for pkg_name, pkg_info in results['package_coverage'].items():
            arch_count = len(pkg_info['architectures'])
            if arch_count not in coverage_stats:
                coverage_stats[arch_count] = 0
            coverage_stats[arch_count] += 1
        
        for arch_count in sorted(coverage_stats.keys(), reverse=True):
            arch_list = ', '.join(results['architectures'][:arch_count])
            coverage_table.add_row(f"{arch_count} architectures ({arch_list})", str(coverage_stats[arch_count]))
        
        console.print(coverage_table)

def display_comparison_results(results: Dict):
    """Display comparison results."""
    console.print(Panel("[bold blue]Repository Comparison Results[/bold blue]"))
    
    comparison_table = Table(title="Repository Comparison")
    comparison_table.add_column("Repository", style="cyan")
    comparison_table.add_column("Architectures", style="green")
    comparison_table.add_column("Total Packages", style="yellow")
    
    for repo_name, repo_results in results.items():
        if 'error' in repo_results:
            comparison_table.add_row(repo_name, "Error", "N/A")
        else:
            archs = ', '.join(repo_results['architectures'])
            total = repo_results['total_packages']
            comparison_table.add_row(repo_name, archs, str(total))
    
    console.print(comparison_table)

def display_missing_packages(missing_packages: List[Dict], limit: int = 20):
    """Display missing packages."""
    if not missing_packages:
        console.print("[green]No missing packages found![/green]")
        return
    
    console.print(Panel(f"[bold red]Missing Packages (showing top {min(limit, len(missing_packages))})[/bold red]"))
    
    missing_table = Table(title="Missing Packages")
    missing_table.add_column("Package Name", style="cyan")
    missing_table.add_column("Base Version", style="green")
    missing_table.add_column("Available Architectures", style="yellow")
    missing_table.add_column("Missing Architecture", style="red")
    
    for pkg in missing_packages[:limit]:
        available_archs = ', '.join(pkg['available_archs']) if pkg['available_archs'] else 'None'
        missing_table.add_row(
            pkg['name'],
            pkg['base_version'],
            available_archs,
            pkg['missing_arch']
        )
    
    console.print(missing_table)

@click.group()
def cli():
    """ArchScope - Arch Linux Repository Architecture Analysis Tool"""
    pass

@cli.command()
@click.argument('repo_url')
@click.option('--output', '-o', help='Output file for results (JSON format)')
@click.option('--verbose', '-v', is_flag=True, help='Verbose output')
def analyze(repo_url: str, output: Optional[str], verbose: bool):
    """Analyze a single Arch Linux repository."""
    if verbose:
        logging.getLogger().setLevel(logging.DEBUG)
    
    analyzer = ArchRepositoryAnalyzer(repo_url)
    results = analyzer.analyze_repository()
    
    display_analysis_results(results)
    
    if output:
        with open(output, 'w') as f:
            json.dump(results, f, indent=2)
        console.print(f"[green]Results saved to {output}[/green]")

@cli.command()
@click.argument('repo1')
@click.argument('repo2')
@click.option('--output', '-o', help='Output file for comparison results')
def compare(repo1: str, repo2: str, output: Optional[str]):
    """Compare two Arch Linux repositories."""
    comparator = RepositoryComparator()
    comparator.add_repository("Repository 1", repo1)
    comparator.add_repository("Repository 2", repo2)
    
    results = comparator.compare_repositories()
    display_comparison_results(results)
    
    if output:
        with open(output, 'w') as f:
            json.dump(results, f, indent=2)
        console.print(f"[green]Comparison results saved to {output}[/green]")

@cli.command()
@click.option('--base-repo', required=True, help='Base repository URL (usually x86_64)')
@click.option('--target-repo', required=True, help='Target repository URL')
@click.option('--arch', default='loongarch64', help='Target architecture to check')
@click.option('--limit', default=20, help='Maximum number of missing packages to display')
@click.option('--output', '-o', help='Output file for missing packages list')
def missing(base_repo: str, target_repo: str, arch: str, limit: int, output: Optional[str]):
    """Find packages missing in target repository/architecture."""
    comparator = RepositoryComparator()
    comparator.add_repository("base", base_repo)
    comparator.add_repository("target", target_repo)
    
    missing_packages = comparator.find_missing_packages("base", "target", arch)
    display_missing_packages(missing_packages, limit)
    
    if output:
        with open(output, 'w') as f:
            json.dump(missing_packages, f, indent=2)
        console.print(f"[green]Missing packages list saved to {output}[/green]")

if __name__ == '__main__':
    cli()
