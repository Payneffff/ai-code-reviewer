#!/usr/bin/env python3
"""
检查所有 Python 模块导入是否正确
"""
import ast
import os
import sys
from pathlib import Path


def check_imports_in_file(file_path: str) -> list[str]:
    """检查文件中的导入语句"""
    errors = []
    
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()
        
        tree = ast.parse(content)
        
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    module_name = alias.name
                    if module_name.startswith('src.'):
                        try:
                            __import__(module_name)
                        except ImportError as e:
                            errors.append(f"{file_path}:{node.lineno}: Cannot import '{module_name}': {e}")
            
            elif isinstance(node, ast.ImportFrom):
                module_name = node.module
                if module_name and module_name.startswith('src.'):
                    try:
                        module = __import__(module_name)
                        for alias in node.names:
                            if not hasattr(module, alias.name):
                                actual_module = sys.modules.get(module_name)
                                if actual_module and not hasattr(actual_module, alias.name):
                                    errors.append(f"{file_path}:{node.lineno}: '{module_name}' has no attribute '{alias.name}'")
                    except ImportError as e:
                        errors.append(f"{file_path}:{node.lineno}: Cannot import from '{module_name}': {e}")
    
    except SyntaxError as e:
        errors.append(f"{file_path}: Syntax error: {e}")
    except Exception as e:
        errors.append(f"{file_path}: Error: {e}")
    
    return errors


def main():
    """主函数"""
    project_root = Path(__file__).parent.parent
    errors = []
    
    python_dirs = ['src', 'routes']
    
    for dir_name in python_dirs:
        dir_path = project_root / dir_name
        if not dir_path.exists():
            continue
        
        for py_file in dir_path.rglob('*.py'):
            file_errors = check_imports_in_file(str(py_file))
            errors.extend(file_errors)
    
    if errors:
        print(f"\n❌ Found {len(errors)} import errors:\n")
        for error in errors:
            print(f"  {error}")
        sys.exit(1)
    else:
        print("✅ All imports are valid")
        sys.exit(0)


if __name__ == '__main__':
    main()
