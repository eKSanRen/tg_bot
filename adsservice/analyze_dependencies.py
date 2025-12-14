#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
依赖分析脚本 - 检测项目中实际使用的库
"""

import os
import re
import ast
from pathlib import Path
from typing import Set, List

def extract_imports_from_file(file_path: str) -> Set[str]:
    """从Python文件中提取import语句"""
    imports = set()
    
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()
        
        # 使用AST解析import语句
        try:
            tree = ast.parse(content)
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    for alias in node.names:
                        imports.add(alias.name.split('.')[0])
                elif isinstance(node, ast.ImportFrom):
                    if node.module:
                        imports.add(node.module.split('.')[0])
        except SyntaxError:
            # 如果AST解析失败，使用正则表达式
            import_pattern = r'^(?:from\s+([a-zA-Z_][a-zA-Z0-9_.]*)\s+import|import\s+([a-zA-Z_][a-zA-Z0-9_.]*)(?:\s+as\s+[a-zA-Z_][a-zA-Z0-9_]*)?(?:\s*,\s*[a-zA-Z_][a-zA-Z0-9_]*(?:\s+as\s+[a-zA-Z_][a-zA-Z0-9_]*)?)*)'            
            for line in content.split('\n'):
                line = line.strip()
                match = re.match(import_pattern, line)
                if match:
                    module = match.group(1) or match.group(2)
                    if module:
                        imports.add(module.split('.')[0])
                        
    except Exception as e:
        print(f"Error reading {file_path}: {e}")
    
    return imports

def scan_project_imports(project_root: str) -> Set[str]:
    """扫描项目中所有Python文件的import语句"""
    all_imports = set()
    project_path = Path(project_root)
    
    # 扫描所有.py文件
    for py_file in project_path.rglob('*.py'):
        if 'venv' in str(py_file) or '__pycache__' in str(py_file):
            continue
        
        file_imports = extract_imports_from_file(str(py_file))
        all_imports.update(file_imports)
        print(f"Scanned: {py_file.relative_to(project_path)} - Found {len(file_imports)} imports")
    
    return all_imports

def load_requirements(requirements_file: str) -> List[str]:
    """加载requirements.txt文件"""
    requirements = []
    try:
        with open(requirements_file, 'r', encoding='utf-8') as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith('#'):
                    # 提取包名（去除版本号）
                    package_name = re.split(r'[>=<!=]', line)[0].strip()
                    requirements.append(line)
    except FileNotFoundError:
        print(f"Requirements file not found: {requirements_file}")
    
    return requirements

def get_package_name(requirement_line: str) -> str:
    """从requirements行中提取包名"""
    return re.split(r'[>=<!=]', requirement_line)[0].strip()

def map_import_to_package(import_name: str) -> str:
    """将import名称映射到包名"""
    # 常见的import名称到包名的映射
    mapping = {
        'cv2': 'opencv-python',
        'PIL': 'Pillow',
        'yaml': 'PyYAML',
        'sklearn': 'scikit-learn',
        'pymongo': 'pymongo',
        'pymysql': 'PyMySQL',
        'redis': 'redis',
        'flask': 'Flask',
        'pandas': 'pandas',
        'numpy': 'numpy',
        'matplotlib': 'matplotlib',
        'prophet': 'prophet',
        'opentelemetry': 'opentelemetry-api',
        'bson': 'pymongo',  # bson是pymongo的一部分
        'pytz': 'pytz',
        'requests': 'requests',
        'sqlalchemy': 'SQLAlchemy',
        'uvicorn': 'uvicorn',
        'socketio': 'python-socketio',
        'engineio': 'python-engineio',
        'bidict': 'bidict',
        'click': 'click',
        'jinja2': 'Jinja2',
        'werkzeug': 'Werkzeug',
        'itsdangerous': 'itsdangerous',
        'markupsafe': 'MarkupSafe',
        'blinker': 'blinker',
        'colorama': 'colorama',
        'certifi': 'certifi',
        'charset_normalizer': 'charset-normalizer',
        'urllib3': 'urllib3',
        'idna': 'idna',
        'six': 'six',
        'dateutil': 'python-dateutil',
        'pymc': 'pymc',
        'arviz': 'arviz',
        'aesara': 'aesara',
        'pytensor': 'pytensor',
        'scipy': 'scipy',
        'seaborn': 'seaborn',
        'joblib': 'joblib',
        'threadpoolctl': 'threadpoolctl',
        'tqdm': 'tqdm',
        'rich': 'rich',
        'pygments': 'Pygments',
        'h5py': 'h5py',
        'h5netcdf': 'h5netcdf',
        'xarray': 'xarray',
        'holidays': 'holidays',
        'cmdstanpy': 'cmdstanpy',
        'stanio': 'stanio',
        'protobuf': 'protobuf',
        'grpcio': 'grpcio',
        'packaging': 'packaging',
        'typing_extensions': 'typing_extensions',
        'importlib_metadata': 'importlib_metadata',
        'importlib_resources': 'importlib_resources',
        'zipp': 'zipp',
        'filelock': 'filelock',
        'cloudpickle': 'cloudpickle',
        'cachetools': 'cachetools',
        'dnspython': 'dnspython',
        'greenlet': 'greenlet',
        'h11': 'h11',
        'wsproto': 'wsproto',
        'simple_websocket': 'simple-websocket',
        'telegram': 'python-telegram-bot',
        'alembic': 'alembic',
        'mako': 'Mako',
        'sqlalchemy': 'SQLAlchemy'
    }
    
    return mapping.get(import_name.lower(), import_name)

def analyze_dependencies():
    """主分析函数"""
    project_root = os.getcwd()
    requirements_file = os.path.join(project_root, 'requirements.txt')
    
    print("=== 依赖分析开始 ===")
    print(f"项目根目录: {project_root}")
    print(f"Requirements文件: {requirements_file}")
    print()
    
    # 扫描项目import
    print("1. 扫描项目中的import语句...")
    used_imports = scan_project_imports(project_root)
    print(f"\n发现的import模块: {sorted(used_imports)}")
    print(f"总计: {len(used_imports)} 个模块\n")
    
    # 加载requirements
    print("2. 加载requirements.txt...")
    requirements = load_requirements(requirements_file)
    print(f"当前requirements中的包: {len(requirements)} 个\n")
    
    # 映射import到包名
    print("3. 映射import到包名...")
    used_packages = set()
    for import_name in used_imports:
        package_name = map_import_to_package(import_name)
        used_packages.add(package_name.lower())
    
    # 分析哪些包被使用
    used_requirements = []
    unused_requirements = []
    
    for req in requirements:
        package_name = get_package_name(req).lower()
        
        # 检查是否被使用
        is_used = False
        for used_pkg in used_packages:
            if used_pkg in package_name or package_name in used_pkg:
                is_used = True
                break
        
        # 特殊处理一些包
        if package_name in ['opentelemetry-api', 'opentelemetry-sdk', 'opentelemetry-exporter-otlp', 
                           'opentelemetry-exporter-otlp-proto-grpc', 'opentelemetry-proto',
                           'opentelemetry-semantic-conventions', 'opentelemetry-exporter-otlp-proto-common',
                           'opentelemetry-exporter-otlp-proto-http']:
            is_used = any('opentelemetry' in pkg.lower() for pkg in used_packages)
        
        if is_used:
            used_requirements.append(req)
        else:
            unused_requirements.append(req)
    
    # 输出结果
    print("\n=== 分析结果 ===")
    print(f"\n[OK] 使用中的包 ({len(used_requirements)} 个):")
    for req in sorted(used_requirements):
        print(f"  {req}")
    
    print(f"\n[UNUSED] 未使用的包 ({len(unused_requirements)} 个):")
    for req in sorted(unused_requirements):
        print(f"  {req}")
    
    # 生成清理后的requirements
    clean_requirements_file = os.path.join(project_root, 'requirements_clean.txt')
    with open(clean_requirements_file, 'w', encoding='utf-8') as f:
        for req in sorted(used_requirements):
            f.write(req + '\n')
    
    print(f"\n[SAVE] 已生成清理后的requirements文件: {clean_requirements_file}")
    print(f"\n[STATS] 可以节省的包数量: {len(unused_requirements)} 个")
    print(f"保留率: {len(used_requirements)}/{len(requirements)} = {len(used_requirements)/len(requirements)*100:.1f}%")
    
    print("\n=== 建议操作 ===")
    print("1. 检查上述'未使用的包'列表，确认是否真的不需要")
    print("2. 备份当前requirements.txt: cp requirements.txt requirements_backup.txt")
    print("3. 使用清理后的文件: cp requirements_clean.txt requirements.txt")
    print("4. 测试应用是否正常运行")
    print("5. 如有问题，可恢复备份: cp requirements_backup.txt requirements.txt")

if __name__ == '__main__':
    analyze_dependencies()