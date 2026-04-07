"""
阅读追踪模块 - 追踪每日阅读进度和目标
通过时间聚集性判断：系统扫描会在短时间内更新大量文件，人工打开时间较分散
"""
import json
from pathlib import Path
from datetime import datetime, timedelta
from collections import defaultdict


class ReadingTracker:
    """每日阅读追踪器（时间聚集性分析模式）"""
    
    def __init__(self, data_dir: str = None):
        if data_dir is None:
            script_dir = Path(__file__).parent
            self.data_dir = script_dir / 'data'
        else:
            self.data_dir = Path(data_dir)
        
        self.tracker_file = self.data_dir / 'reading_tracker.json'
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.data = self._load_data()
    
    def _load_data(self) -> dict:
        """加载追踪数据"""
        if self.tracker_file.exists():
            with open(self.tracker_file, 'r', encoding='utf-8') as f:
                return json.load(f)
        
        return {
            'dailyGoal': None,
            'state': {
                'date': datetime.now().strftime('%Y-%m-%d'),
                'completedGoals': 0,
                'totalDays': 0,
                'todayReadFiles': [],
                'fileSnapshot': {}
            },
            'history': []
        }
    
    def _save_data(self) -> None:
        """保存追踪数据"""
        with open(self.tracker_file, 'w', encoding='utf-8') as f:
            json.dump(self.data, f, ensure_ascii=False, indent=2)
    
    def _check_new_day(self) -> None:
        """检查是否是新的一天"""
        today = datetime.now().strftime('%Y-%m-%d')
        
        if self.data['state']['date'] != today:
            read_count = len(self.data['state'].get('todayReadFiles', []))
            yesterday_state = {
                'date': self.data['state']['date'],
                'readCount': read_count,
                'goal': self.data['dailyGoal']
            }
            self.data['history'].append(yesterday_state)
            
            if len(self.data['history']) > 30:
                self.data['history'] = self.data['history'][-30:]
            
            goal = self.data['dailyGoal']
            if goal is not None and read_count >= goal:
                self.data['state']['completedGoals'] += 1
            
            old_snapshot = self.data['state'].get('fileSnapshot', {})
            self.data['state'] = {
                'date': today,
                'completedGoals': self.data['state']['completedGoals'],
                'totalDays': len(self.data['history']),  # 追踪天数 = 历史记录天数
                'todayReadFiles': [],
                'fileSnapshot': old_snapshot
            }
            self._save_data()
    
    def set_daily_goal(self, goal: int) -> bool:
        """设置每日阅读目标"""
        if goal <= 0:
            return False
        self.data['dailyGoal'] = goal
        self._save_data()
        return True
    
    def get_daily_goal(self) -> int | None:
        """获取每日阅读目标"""
        self._check_new_day()
        return self.data['dailyGoal']
    
    def _is_system_scan(self, access_time_str: str, all_files: list[dict], threshold_seconds: int = 60) -> bool:
        """
        判断某个访问时间是否是系统扫描导致的
        
        原理：
        1. 如果在短时间内（如 1 分钟）有大量文件被访问
        2. 并且这些文件在同一个目录下
        则认为是系统扫描
        
        阈值：同一目录下 1 分钟内超过 10 个文件
        """
        try:
            target_time = datetime.fromisoformat(access_time_str)
        except:
            return False
        
        # 按目录分组统计
        dir_files = defaultdict(list)
        for f in all_files:
            try:
                file_time = datetime.fromisoformat(f['last_access_time'])
                diff = abs((file_time - target_time).total_seconds())
                if diff <= threshold_seconds:
                    file_dir = str(Path(f['path']).parent)
                    dir_files[file_dir].append(f)
            except:
                continue
        
        # 检查是否有任何目录在短时间内有大量文件被访问
        for dir_path, files in dir_files.items():
            if len(files) > 10:  # 降低敏感度，10 个以上才算系统扫描
                return True
        
        return False
    
    def calculate_today_read(self, all_files: list[dict]) -> list[dict]:
        """
        计算今日已读文件（快照对比 + 时间聚集性分析）
        
        1. 只统计比上次快照时间更新的文件
        2. 排除系统扫描导致的批量访问
        """
        self._check_new_day()
        
        snapshot = self.data['state'].get('fileSnapshot', {})
        today_files = []
        new_snapshot = {}
        
        for file_info in all_files:
            file_path = file_info['path']
            current_access = file_info.get('last_access_time', '')
            previous_access = snapshot.get(file_path, '')
            
            # 只统计比上次记录时间更新的文件
            if current_access > previous_access:
                # 判断是否是系统扫描导致的
                if not self._is_system_scan(current_access, all_files):
                    today_files.append(file_info)
            
            new_snapshot[file_path] = current_access
        
        # 按访问时间排序
        today_files.sort(key=lambda f: f['last_access_time'], reverse=True)
        
        self.data['state']['todayReadFiles'] = [f['path'] for f in today_files]
        self.data['state']['fileSnapshot'] = new_snapshot
        self._save_data()
        
        return today_files
    
    def get_progress(self, today_files: list[dict]) -> dict:
        """获取当前阅读进度"""
        self._check_new_day()
        
        today = datetime.now().strftime('%Y-%m-%d')
        goal = self.data['dailyGoal']
        read_count = len(today_files)
        
        if goal is None:
            return {'has_goal': False, 'message': '未设置每日目标'}
        
        progress_percent = (read_count / goal * 100) if goal > 0 else 0
        remaining = max(0, goal - read_count)
        completed_today = read_count >= goal
        
        if completed_today:
            already_recorded = any(h.get('date') == today for h in self.data['history'])
            if not already_recorded:
                self.data['state']['completedGoals'] += 1
                self._save_data()
        
        return {
            'has_goal': True,
            'goal': goal,
            'read_today': read_count,
            'remaining': remaining,
            'progress_percent': round(progress_percent, 1),
            'completed_today': completed_today,
            'total_days': self.data['state']['totalDays'],
            'completed_goals': self.data['state']['completedGoals']
        }
    
    def get_read_files(self, today_files: list[dict]) -> list[dict]:
        """获取今日已读文件列表"""
        self._check_new_day()
        return today_files
    
    def reset_today(self) -> None:
        """重置今日数据"""
        self.data['state'] = {
            'date': datetime.now().strftime('%Y-%m-%d'),
            'completedGoals': 0,
            'totalDays': 0,
            'todayReadFiles': [],
            'fileSnapshot': {}
        }
        self.data['history'] = []
        self._save_data()
    
    def get_statistics(self) -> dict:
        """获取统计数据"""
        self._check_new_day()
        
        goal = self.data['dailyGoal']
        history = self.data['history']
        
        # 追踪天数 = 历史记录中的天数
        total_days = len(history)
        
        # 完成天数 = 历史记录中达到目标的天数
        if history and goal:
            completed = sum(1 for h in history if h.get('readCount', 0) >= goal)
            total_read = sum(h.get('readCount', 0) for h in history)
            avg_per_day = total_read / total_days if total_days > 0 else 0
            completion_rate = (completed / total_days * 100) if total_days > 0 else 0
        else:
            completed = self.data['state']['completedGoals']
            avg_per_day = 0
            completion_rate = 0
        
        return {
            'daily_goal': goal,
            'total_days_tracked': total_days,
            'goals_completed': completed,
            'average_files_per_day': round(avg_per_day, 1),
            'completion_rate': round(completion_rate, 1)
        }
