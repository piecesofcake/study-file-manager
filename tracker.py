"""
阅读追踪模块 - 追踪每日阅读进度和目标
基于快照对比：记录文件访问时间，统计比上次更新的文件
"""
import json
from pathlib import Path
from datetime import datetime


class ReadingTracker:
    """每日阅读追踪器"""
    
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
            'pendingGoal': 0,  # 结转的待完成目标
            'state': {
                'date': datetime.now().strftime('%Y-%m-%d'),
                'completedGoals': 0,
                'totalDays': 0,
                'fileSnapshot': {}  # {path: last_access_time}
            },
            'history': []
        }
    
    def _save_data(self) -> None:
        """保存追踪数据"""
        with open(self.tracker_file, 'w', encoding='utf-8') as f:
            json.dump(self.data, f, ensure_ascii=False, indent=2)
    
    def _check_new_day(self) -> None:
        """检查是否是新的一天，处理结转"""
        today = datetime.now().strftime('%Y-%m-%d')
        
        if self.data['state']['date'] != today:
            # 记录历史
            snapshot = self.data['state'].get('fileSnapshot', {})
            read_count = len(snapshot)
            
            yesterday_state = {
                'date': self.data['state']['date'],
                'readCount': read_count,
                'goal': self.data['dailyGoal'],
                'pendingGoal': self.data['pendingGoal']
            }
            self.data['history'].append(yesterday_state)
            
            if len(self.data['history']) > 30:
                self.data['history'] = self.data['history'][-30:]
            
            # 计算未完成的目标，流转到第二天
            goal = self.data['dailyGoal']
            if goal is not None:
                total_goal = goal + self.data['pendingGoal']
                if read_count < total_goal:
                    # 未完成，结转剩余
                    self.data['pendingGoal'] = total_goal - read_count
                else:
                    # 完成了
                    self.data['pendingGoal'] = 0
                    self.data['state']['completedGoals'] += 1
            
            # 重置今日状态，保留快照
            old_snapshot = self.data['state'].get('fileSnapshot', {})
            self.data['state'] = {
                'date': today,
                'completedGoals': self.data['state']['completedGoals'],
                'totalDays': self.data['state']['totalDays'] + 1,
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
    
    def get_daily_goal(self) -> int:
        """获取今日目标（包括结转的）"""
        self._check_new_day()
        base_goal = self.data['dailyGoal'] or 0
        pending = self.data['pendingGoal'] or 0
        return base_goal + pending
    
    def calculate_today_read(self, all_files: list[dict]) -> list[dict]:
        """
        计算今日已读文件（对比快照，统计访问时间更新的文件）
        """
        self._check_new_day()
        
        snapshot = self.data['state'].get('fileSnapshot', {})
        today_files = []
        new_snapshot = {}
        
        for file_info in all_files:
            file_path = file_info['path']
            current_access = file_info.get('last_access_time', '')
            previous_access = snapshot.get(file_path, '')
            
            # 访问时间比上次记录更新，说明是新打开的
            if current_access > previous_access:
                today_files.append(file_info)
            
            new_snapshot[file_path] = current_access
        
        # 按访问时间排序
        today_files.sort(key=lambda f: f['last_access_time'], reverse=True)
        
        # 更新快照
        self.data['state']['fileSnapshot'] = new_snapshot
        self._save_data()
        
        return today_files
    
    def get_progress(self, today_files: list[dict]) -> dict:
        """获取当前阅读进度"""
        self._check_new_day()
        
        goal = self.get_daily_goal()
        base_goal = self.data['dailyGoal'] or 0
        pending = self.data['pendingGoal'] or 0
        read_count = len(today_files)
        
        if goal <= 0:
            return {'has_goal': False, 'message': '未设置每日目标'}
        
        progress_percent = (read_count / goal * 100) if goal > 0 else 0
        remaining = max(0, goal - read_count)
        completed_today = read_count >= goal
        
        return {
            'has_goal': True,
            'base_goal': base_goal,
            'pending': pending,
            'goal': goal,
            'read_today': read_count,
            'remaining': remaining,
            'progress_percent': round(progress_percent, 1),
            'completed_today': completed_today
        }
    
    def reset_today(self) -> None:
        """重置今日记录（清空快照，但不重置目标）"""
        self._check_new_day()
        # 只清空快照，目标和结转保留
        self.data['state']['fileSnapshot'] = {}
        self._save_data()
    
    def get_statistics(self) -> dict:
        """获取统计数据"""
        self._check_new_day()
        
        goal = self.data['dailyGoal']
        history = self.data['history']
        
        if history and goal:
            total_read = sum(h.get('readCount', 0) for h in history)
            completed = sum(1 for h in history if h.get('readCount', 0) >= (h.get('goal', 0) + h.get('pendingGoal', 0)))
            total_days = len(history)
            avg_per_day = total_read / total_days if total_days > 0 else 0
            completion_rate = (completed / total_days * 100) if total_days > 0 else 0
        else:
            avg_per_day = 0
            completion_rate = 0
            total_days = 0
            completed = 0
        
        return {
            'daily_goal': goal,
            'total_days_tracked': total_days,
            'goals_completed': completed,
            'average_files_per_day': round(avg_per_day, 1),
            'completion_rate': round(completion_rate, 1)
        }
