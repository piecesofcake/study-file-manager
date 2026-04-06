"""
索引管理模块 - 管理文件索引数据的存储和读取
"""
import json
import os
from pathlib import Path
from datetime import datetime


class IndexManager:
    """文件索引管理器"""
    
    def __init__(self, data_dir: str = None):
        """
        初始化索引管理器
        
        Args:
            data_dir: 数据存储目录，默认为脚本所在目录的 data 文件夹
        """
        if data_dir is None:
            # 获取脚本所在目录
            script_dir = Path(__file__).parent
            self.data_dir = script_dir / 'data'
        else:
            self.data_dir = Path(data_dir)
        
        self.index_file = self.data_dir / 'index.json'
        self.meta_file = self.data_dir / 'meta.json'
        
        # 确保数据目录存在
        self.data_dir.mkdir(parents=True, exist_ok=True)
    
    def save_index(self, files: list[dict], base_path: str) -> None:
        """
        保存文件索引
        
        Args:
            files: 文件信息列表
            base_path: 扫描的基础路径
        """
        # 保存索引数据
        with open(self.index_file, 'w', encoding='utf-8') as f:
            json.dump(files, f, ensure_ascii=False, indent=2)
        
        # 保存元数据
        meta = {
            'base_path': base_path,
            'file_count': len(files),
            'last_updated': datetime.now().isoformat()
        }
        with open(self.meta_file, 'w', encoding='utf-8') as f:
            json.dump(meta, f, ensure_ascii=False, indent=2)
    
    def load_index(self) -> tuple[list[dict], dict | None]:
        """
        加载文件索引
        
        Returns:
            (文件列表，元数据) 的元组
        """
        files = []
        meta = None
        
        if self.index_file.exists():
            with open(self.index_file, 'r', encoding='utf-8') as f:
                files = json.load(f)
        
        if self.meta_file.exists():
            with open(self.meta_file, 'r', encoding='utf-8') as f:
                meta = json.load(f)
        
        return files, meta
    
    def get_latest_file(self) -> dict | None:
        """
        获取最后访问的文件
        
        Returns:
            最后访问的文件信息，如果没有则返回 None
        """
        files, _ = self.load_index()
        
        if not files:
            return None
        
        return max(files, key=lambda f: f['last_access_time'])
    
    def get_recent_files(self, limit: int = 5) -> list[dict]:
        """
        获取最近访问的文件列表
        
        Args:
            limit: 返回的文件数量限制
            
        Returns:
            最近访问的文件列表
        """
        files, _ = self.load_index()
        
        if not files:
            return []
        
        # 按最后访问时间降序排序
        sorted_files = sorted(files, key=lambda f: f['last_access_time'], reverse=True)
        return sorted_files[:limit]


if __name__ == '__main__':
    # 测试
    manager = IndexManager()
    files, meta = manager.load_index()
    print(f"索引中有 {len(files)} 个文件")
    
    if meta:
        print(f"最后更新：{meta['last_updated']}")
    
    latest = manager.get_latest_file()
    if latest:
        print(f"最后打开：{latest['name']}")
