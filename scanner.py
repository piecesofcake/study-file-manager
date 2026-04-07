"""
文件扫描模块 - 扫描指定目录下的文档和视频文件
使用 os.stat() 只读取元数据，不更新文件访问时间
"""
import os
from datetime import datetime
from pathlib import Path


# 支持的文件扩展名
DOCUMENT_EXTENSIONS = {'.pdf', '.docx', '.doc', '.xlsx', '.xls', '.pptx', '.ppt', '.md', '.txt', '.epub', '.mobi'}
VIDEO_EXTENSIONS = {'.mp4', '.avi', '.mkv', '.mov', '.wmv', '.flv', '.webm'}
SUPPORTED_EXTENSIONS = DOCUMENT_EXTENSIONS | VIDEO_EXTENSIONS

def scan_directory(base_path: str) -> list[dict]:
    """
    递归扫描目录，获取所有支持文件的最后访问时间
    使用 os.stat() 只读取元数据，不会更新文件访问时间
    
    Args:
        base_path: 要扫描的基础目录路径
        
    Returns:
        文件信息列表，每个元素包含：path, name, last_access_time, extension
    """
    files = []
    base = Path(base_path)
    
    if not base.exists():
        return files
    
    for root, dirs, filenames in os.walk(base):
        # 跳过隐藏目录和常见无关目录
        dirs[:] = [d for d in dirs if not d.startswith('.') and d not in {'__pycache__', 'node_modules', 'venv', '.git'}]
        
        for filename in filenames:
            file_path = Path(root) / filename
            ext = file_path.suffix.lower()
            
            if ext in SUPPORTED_EXTENSIONS:
                try:
                    # 使用 os.stat() 而不是 file_path.stat()，确保不更新 atime
                    stat_info = os.stat(file_path)
                    last_access = datetime.fromtimestamp(stat_info.st_atime)
                    
                    files.append({
                        'path': str(file_path),
                        'name': filename,
                        'last_access_time': last_access.isoformat(),
                        'extension': ext,
                        'size': stat_info.st_size
                    })
                except (OSError, PermissionError):
                    # 跳过无法访问的文件
                    continue
    
    return files


def get_latest_file(files: list[dict]) -> dict | None:
    """
    获取最后访问的文件
    
    Args:
        files: 文件信息列表
        
    Returns:
        最后访问的文件信息，如果列表为空则返回 None
    """
    if not files:
        return None
    
    return max(files, key=lambda f: f['last_access_time'])


if __name__ == '__main__':
    # 测试扫描
    import json
    test_path = input("请输入要扫描的目录：")
    files = scan_directory(test_path)
    print(f"扫描到 {len(files)} 个文件")
    
    if files:
        latest = get_latest_file(files)
        print(f"\n最后打开的文件：{latest['name']}")
        print(f"路径：{latest['path']}")
        print(f"时间：{latest['last_access_time']}")
