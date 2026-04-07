"""
文件扫描模块 - 扫描指定目录下的文档和视频文件
使用 Windows API 获取文件时间，确保不更新文件访问时间
"""
import os
import ctypes
from datetime import datetime
from pathlib import Path


# 支持的文件扩展名
DOCUMENT_EXTENSIONS = {'.pdf', '.docx', '.doc', '.xlsx', '.xls', '.pptx', '.ppt', '.md', '.txt', '.epub', '.mobi'}
VIDEO_EXTENSIONS = {'.mp4', '.avi', '.mkv', '.mov', '.wmv', '.flv', '.webm'}
SUPPORTED_EXTENSIONS = DOCUMENT_EXTENSIONS | VIDEO_EXTENSIONS

# Windows API 常量
INVALID_HANDLE_VALUE = -1
FILE_READ_ATTRIBUTES = 0x0080
FILE_SHARE_READ = 0x00000001
FILE_SHARE_WRITE = 0x00000002
FILE_SHARE_DELETE = 0x00000004
OPEN_EXISTING = 3
FILE_FLAG_BACKUP_SEMANTICS = 0x02000000

# 加载 Windows API
kernel32 = ctypes.windll.kernel32

class FILETIME(ctypes.Structure):
    _fields_ = [
        ("dwLowDateTime", ctypes.c_ulong),
        ("dwHighDateTime", ctypes.c_ulong)
    ]

def get_file_times_without_update(file_path: str) -> datetime | None:
    """
    使用 Windows API 获取文件访问时间，不更新 atime
    
    Args:
        file_path: 文件路径
        
    Returns:
        最后访问时间，失败返回 None
    """
    # 使用 CreateFile 打开文件，只读取属性，不更新 atime
    handle = kernel32.CreateFileW(
        file_path,
        FILE_READ_ATTRIBUTES,
        FILE_SHARE_READ | FILE_SHARE_WRITE | FILE_SHARE_DELETE,
        None,
        OPEN_EXISTING,
        FILE_FLAG_BACKUP_SEMANTICS,
        None
    )
    
    if handle == INVALID_HANDLE_VALUE:
        return None
    
    try:
        creation_time = FILETIME()
        last_access_time = FILETIME()
        last_write_time = FILETIME()
        
        if kernel32.GetFileTime(handle, ctypes.byref(creation_time), 
                                ctypes.byref(last_access_time), 
                                ctypes.byref(last_write_time)):
            # 转换 FILETIME 为 Python datetime
            # FILETIME 是从 1601-01-01 开始的 100 纳秒间隔
            windows_epoch = datetime(1601, 1, 1)
            high = last_access_time.dwHighDateTime
            low = last_access_time.dwLowDateTime
            timestamp_100ns = (high << 32) + low
            timestamp_seconds = timestamp_100ns / 10000000 - 11644473600  # 转换为 Unix 时间戳
            return datetime.fromtimestamp(timestamp_seconds)
    finally:
        kernel32.CloseHandle(handle)
    
    return None

def scan_directory(base_path: str) -> list[dict]:
    """
    递归扫描目录，获取所有支持文件的最后访问时间
    使用 Windows API 确保不更新文件访问时间
    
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
                    # 使用 Windows API 获取访问时间，不更新 atime
                    last_access = get_file_times_without_update(str(file_path))
                    
                    if last_access:
                        stat_info = os.stat(file_path)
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
