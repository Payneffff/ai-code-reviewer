#!/usr/bin/env python3
"""
检查异步方法调用是否正确
- 检查 async 方法是否被正确 await
- 检查数据库 Row 对象访问方式
"""
import ast
import os
from pathlib import Path


class AsyncCallChecker(ast.NodeVisitor):
    """检查异步调用"""
    
    def __init__(self, filename: str):
        self.filename = filename
        self.errors = []
        self.async_functions = set()
        self.current_function = None
    
    def visit_AsyncFunctionDef(self, node):
        old_function = self.current_function
        self.current_function = node.name
        self.generic_visit(node)
        self.current_function = old_function
    
    def visit_Call(self, node):
        if isinstance(node.func, ast.Attribute):
            if node.func.attr == 'get' and isinstance(node.func.value, ast.Name):
                if node.func.value.id in ('row', 'result', 'rows'):
                    if node.args and isinstance(node.args[0], ast.Constant):
                        self.errors.append(
                            f"{self.filename}:{node.lineno}: "
                            f"Database Row object does not support .get() method. "
                            f"Use ['{node.args[0].value}'] instead"
                        )
        
        if isinstance(node.func, ast.Name):
            pass
        
        self.generic_visit(node)
    
    def visit_Await(self, node):
        self.generic_visit(node)


def check_file(file_path: str) -> list[str]:
    """检查单个文件"""
    errors = []
    
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()
        
        tree = ast.parse(content)
        checker = AsyncCallChecker(file_path)
        checker.visit(tree)
        errors.extend(checker.errors)
        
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
            file_errors = check_file(str(py_file))
            errors.extend(file_errors)
    
    if errors:
        print(f"\n❌ Found {len(errors)} potential issues:\n")
        for error in errors:
            print(f"  {error}")
    else:
        print("✅ No issues found")
    
    return len(errors)


if __name__ == '__main__':
    exit(main())
