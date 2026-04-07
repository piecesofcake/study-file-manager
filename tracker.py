"""
阅读追踪模块 - 基于文件访问时间统计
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
        if self.tracker_file.exists():
            with open(self.tracker_file, 'r', encoding='utf-8') as f:
                return json.load(f)
        
        return {
            'dailyGoal': None,
            'pendingGoal': 0,
            'state': {
                'date': datetime.now().strftime('%Y-%m-%d'),
                'completedGoals': 0,
                'totalDays': 0,
                'fileSnapshot': {},  # 重置时记录的基准快照
                'resetTime': None  # 重置记录的时间（ISO 格式）
            },
            'history': []
        }
    
    def _save_data(self) -> None:
        with open(self.tracker_file, 'w', encoding='utf-8') as f:
            json.dump(self.data, f, ensure_ascii=False, indent=2)
    
    def _check_new_day(self) -> None:
        today = datetime.now().strftime('%Y-%m-%d')
        
        if self.data['state']['date'] != today:
            # 清空快照，新的一天重新开始
            old_snapshot = self.data['state'].get('fileSnapshot', {})
            read_count = len(old_snapshot)
            
            yesterday_state = {
                'date': self.data['state']['date'],
                'readCount': read_count,
                'goal': self.data['dailyGoal'],
                'pendingGoal': self.data['pendingGoal']
            }
            self.data['history'].append(yesterday_state)
            
            if len(self.data['history']) > 30:
                self.data['history'] = self.data['history'][-30:]
            
            goal = self.data['dailyGoal']
            if goal is not None:
                total_goal = goal + self.data['pendingGoal']
                if read_count < total_goal:
                    self.data['pendingGoal'] = total_goal - read_count
                else:
                    self.data['pendingGoal'] = 0
                    self.data['state']['completedGoals'] += 1
            
            self.data['state'] = {
                'date': today,
                'completedGoals': self.data['state']['completedGoals'],
                'totalDays': self.data['state']['totalDays'] + 1,
                'fileSnapshot': {}  # 新的一天清空快照
            }
            self._save_data()
    
    def set_daily_goal(self, goal: int) -> bool:
        if goal <= 0:
            return False
        self.data['dailyGoal'] = goal
        self._save_data()
        return True
    
    def get_daily_goal(self) -> int:
        self._check_new_day()
        base_goal = self.data['dailyGoal'] or 0
        pending = self.data['pendingGoal'] or 0
        return base_goal + pending
    
    def reset_snapshot(self, all_files: list[dict]) -> None:
        """
        重置快照（记录当前所有文件状态作为基准）
        """
        self._check_new_day()
        snapshot = {}
        for file_info in all_files:
            snapshot[file_info['path']] = file_info.get('last_access_time', '')
        self.data['state']['fileSnapshot'] = snapshot
        self.data['state']['resetTime'] = datetime.now().isoformat()  # 记录重置时间
        self._save_data()
    
    def update_snapshot(self, all_files: list[dict]) -> None:
        """
        更新快照（记录最近访问的 10 个文件）
        """
        self._check_new_day()
        
        # 按访问时间排序，取最近 10 个
        sorted_files = sorted(all_files, key=lambda f: f['last_access_time'], reverse=True)[:10]
        
        snapshot = {}
        for file_info in sorted_files:
            snapshot[file_info['path']] = file_info.get('last_access_time', '')
        
        self.data['state']['fileSnapshot'] = snapshot
        self._save_data()
    
    def calculate_from_recent(self, all_files: list[dict], limit: int = 10) -> list[dict]:
        """
        从最近访问的文件中计算今日已读
        
        Args:
            all_files: 所有文件信息
            limit: 取最近访问的文件数量（默认 10）
        
        Returns:
            今日已读文件列表
        """
        self._check_new_day()
        
        # 按访问时间排序，取最近 limit 个
        sorted_files = sorted(all_files, key=lambda f: f['last_access_time'], reverse=True)[:limit]
        
        snapshot = self.data['state'].get('fileSnapshot', {})
        reset_time_str = self.data['state'].get('resetTime', '')
        today_files = []
        now = datetime.now()
        
        for file_info in sorted_files:
            file_path = file_info['path']
            current_access = file_info.get('last_access_time', '')
            previous_access = snapshot.get(file_path, '')
            
            # 必须同时满足：
            # 1. 访问时间比快照中的记录新
            # 2. 访问时间在重置记录之后（如果有重置时间）
            if current_access > previous_access:
                # 如果有重置时间，还需要在重置之后
                if reset_time_str and current_access <= reset_time_str:
                    continue
                try:
                    current_time = datetime.fromisoformat(current_access)
                    time_diff = (now - current_time).total_seconds()
                    # 过滤 5 秒内的系统访问
                    if time_diff > 5:
                        today_files.append(file_info)
                except:
                    today_files.append(file_info)
        
        today_files.sort(key=lambda f: f['last_access_time'], reverse=True)
        return today_files
    
    def get_progress(self, today_files: list[dict]) -> dict:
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
    
    def reset_today(self, all_files: list[dict]) -> None:
        """重置今日记录（更新快照为当前状态）"""
        self.reset_snapshot(all_files)
    
    def get_statistics(self) -> dict:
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
