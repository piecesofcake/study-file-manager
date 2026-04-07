"""
阅读追踪模块 - 追踪每日阅读进度和目标（自动计算模式）
根据文件的最后访问时间自动判断今日已读文件
"""
import json
from pathlib import Path
from datetime import datetime, timedelta


class ReadingTracker:
    """每日阅读追踪器（自动计算模式）"""
    
    def __init__(self, data_dir: str = None):
        """
        初始化阅读追踪器
        
        Args:
            data_dir: 数据存储目录，默认为脚本所在目录的 data 文件夹
        """
        if data_dir is None:
            script_dir = Path(__file__).parent
            self.data_dir = script_dir / 'data'
        else:
            self.data_dir = Path(data_dir)
        
        self.tracker_file = self.data_dir / 'reading_tracker.json'
        
        # 确保数据目录存在
        self.data_dir.mkdir(parents=True, exist_ok=True)
        
        # 加载或初始化数据
        self.data = self._load_data()
    
    def _load_data(self) -> dict:
        """加载追踪数据"""
        if self.tracker_file.exists():
            with open(self.tracker_file, 'r', encoding='utf-8') as f:
                return json.load(f)
        
        # 默认数据结构
        return {
            'dailyGoal': None,  # 每日目标数量
            'state': {
                'date': datetime.now().strftime('%Y-%m-%d'),
                'lastCheckTime': None,  # 上次检查时间
                'completedGoals': 0,  # 完成目标的天数
                'totalDays': 0,  # 总追踪天数
                'knownFiles': {}  # 已知的文件访问时间记录 {path: last_access_time}
            },
            'history': []  # 历史记录
        }
    
    def _save_data(self) -> None:
        """保存追踪数据"""
        with open(self.tracker_file, 'w', encoding='utf-8') as f:
            json.dump(self.data, f, ensure_ascii=False, indent=2)
    
    def _check_new_day(self) -> None:
        """检查是否是新的一天，如果是则处理结转"""
        today = datetime.now().strftime('%Y-%m-%d')
        
        if self.data['state']['date'] != today:
            # 记录前一天的历史
            yesterday_state = self.data['state'].copy()
            yesterday_state['date'] = self.data['state']['date']
            self.data['history'].append(yesterday_state)
            
            # 保持历史记录在最近 30 天
            if len(self.data['history']) > 30:
                self.data['history'] = self.data['history'][-30:]
            
            # 检查昨天是否完成目标（根据历史记录中的已读数量）
            goal = self.data['dailyGoal']
            if goal is not None and yesterday_state.get('readCount', 0) >= goal:
                self.data['state']['completedGoals'] += 1
            
            # 重置今日状态
            self.data['state'] = {
                'date': today,
                'lastCheckTime': None,
                'completedGoals': self.data['state']['completedGoals'],
                'totalDays': self.data['state']['totalDays'] + 1
            }
            
            self._save_data()
    
    def set_daily_goal(self, goal: int) -> bool:
        """
        设置每日阅读目标
        
        Args:
            goal: 每日要阅读的文件数量
            
        Returns:
            是否设置成功
        """
        if goal <= 0:
            return False
        
        self.data['dailyGoal'] = goal
        self._save_data()
        return True
    
    def get_daily_goal(self) -> int | None:
        """获取每日阅读目标"""
        self._check_new_day()
        return self.data['dailyGoal']
    
    def calculate_today_read(self, all_files: list[dict]) -> list[dict]:
        """
        自动计算今日已读文件（对比上次扫描，找出新访问的文件）
        
        Args:
            all_files: 所有文件信息列表（包含 last_access_time）
            
        Returns:
            今日新访问的文件列表
        """
        self._check_new_day()
        
        today = datetime.now().strftime('%Y-%m-%d')
        today_new_files = []
        known_files = self.data['state'].get('knownFiles', {})
        
        for file_info in all_files:
            file_path = file_info['path']
            current_access = file_info.get('last_access_time', '')
            previous_access = known_files.get(file_path, '')
            
            # 如果是今天新访问的（当前访问时间是今天，且比上次记录更新）
            if current_access.startswith(today):
                if current_access > previous_access:
                    today_new_files.append(file_info)
        
        # 按访问时间排序
        today_new_files.sort(key=lambda f: f['last_access_time'], reverse=True)
        
        # 更新已知文件记录
        for file_info in all_files:
            known_files[file_info['path']] = file_info.get('last_access_time', '')
        
        self.data['state']['knownFiles'] = known_files
        self._save_data()
        
        return today_new_files
    
    def get_progress(self, today_files: list[dict]) -> dict:
        """
        获取当前阅读进度
        
        Args:
            today_files: 今日已读文件列表
            
        Returns:
            进度信息字典
        """
        self._check_new_day()
        
        today = datetime.now().strftime('%Y-%m-%d')
        goal = self.data['dailyGoal']
        read_count = len(today_files)
        
        if goal is None:
            return {
                'has_goal': False,
                'message': '未设置每日目标'
            }
        
        progress_percent = (read_count / goal * 100) if goal > 0 else 0
        remaining = max(0, goal - read_count)
        completed_today = read_count >= goal
        
        # 如果今天完成了目标且还未记录，更新完成计数
        if completed_today:
            # 检查是否已经记录过今天
            already_recorded = any(h.get('date') == today for h in self.data['history'])
            if not already_recorded and self.data['state'].get('lastCheckTime') != today:
                self.data['state']['completedGoals'] += 1
                self.data['state']['lastCheckTime'] = today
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
        """
        获取今日已读文件列表
        
        Args:
            today_files: 今日已读文件列表（由 calculate_today_read 返回）
            
        Returns:
            今日已读文件列表
        """
        self._check_new_day()
        return today_files
    
    def clear_known_files(self) -> None:
        """清空已知文件记录（用于重置）"""
        self.data['state']['knownFiles'] = {}
        self._save_data()
    
    def get_statistics(self) -> dict:
        """
        获取统计数据
        
        Returns:
            统计数据字典
        """
        self._check_new_day()
        
        goal = self.data['dailyGoal']
        total_days = self.data['state']['totalDays']
        completed = self.data['state']['completedGoals']
        
        # 计算历史平均
        history = self.data['history']
        if history and goal:
            total_read = sum(len(h.get('readToday', [])) for h in history)
            avg_per_day = total_read / len(history) if history else 0
            completion_rate = sum(1 for h in history if len(h.get('readToday', [])) >= goal) / len(history) * 100 if history else 0
        else:
            avg_per_day = 0
            completion_rate = 0
        
        return {
            'daily_goal': goal,
            'total_days_tracked': total_days,
            'goals_completed': completed,
            'average_files_per_day': round(avg_per_day, 1),
            'completion_rate': round(completion_rate, 1)
        }
