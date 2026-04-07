"""
学习文件管理器 - 主程序
根据文件的最后打开时间快速定位学习目录
"""
import tkinter as tk
from tkinter import ttk, messagebox
import subprocess
import sys
import os
from pathlib import Path
from scanner import scan_directory, get_latest_file
from index_manager import IndexManager
from tracker import ReadingTracker



def get_app_directory() -> Path:
    """
    获取应用所在目录
    - 打包后的 exe：返回 exe 文件所在目录
    - 源码运行：返回脚本所在目录
    """
    if getattr(sys, 'frozen', False):
        # 打包后的可执行文件
        return Path(sys.executable).parent
    else:
        # 源码运行
        return Path(__file__).parent


class StudyFileManagerApp:
    """学习文件管理器图形界面应用"""
    
    def __init__(self, root):
        self.root = root
        self.root.title("📚 学习文件管理器")
        self.root.geometry("500x750")
        self.root.resizable(False, False)
        
        # 获取应用所在目录（exe 或脚本所在目录）
        self.app_dir = get_app_directory()
        self.index_manager = IndexManager(str(self.app_dir / 'data'))
        self.tracker = ReadingTracker(str(self.app_dir / 'data'))
        
        # 当前索引的文件列表
        self.files = []
        self.meta = None
        
        # 创建界面
        self._create_widgets()
        
        # 启动时自动扫描
        self._scan_and_update()
        
        # 更新阅读追踪显示
        self._update_tracker_display()
    
    def _create_widgets(self):
        """创建界面组件"""
        # 创建 Canvas 和滚动条
        container = ttk.Frame(self.root)
        container.pack(fill=tk.BOTH, expand=True)
        
        self.main_canvas = tk.Canvas(container, width=500, height=750)
        scrollbar = ttk.Scrollbar(container, orient="vertical", command=self.main_canvas.yview)
        
        # 可滚动的主框架
        main_frame = ttk.Frame(self.main_canvas, padding="20")
        
        main_frame.bind(
            "<Configure>",
            lambda e: self.main_canvas.configure(scrollregion=self.main_canvas.bbox("all"))
        )
        
        self.canvas_window = self.main_canvas.create_window((0, 0), window=main_frame, anchor="nw")
        self.main_canvas.configure(yscrollcommand=scrollbar.set)
        
        # 绑定 Canvas 大小变化
        self.main_canvas.bind("<Configure>", self._on_canvas_configure)
        
        self.main_canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        
        # 绑定鼠标滚轮
        self.main_canvas.bind_all("<MouseWheel>", self._on_mousewheel)
        
        # 标题
        title_label = ttk.Label(
            main_frame, 
            text="📚 学习文件管理器", 
            font=("Microsoft YaHei UI", 16, "bold")
        )
        title_label.pack(pady=(0, 20))
        
        # 状态信息框架
        status_frame = ttk.LabelFrame(main_frame, text="状态信息", padding="10")
        status_frame.pack(fill=tk.X, pady=(0, 15))
        
        self.scan_path_label = ttk.Label(status_frame, text="扫描目录：-")
        self.scan_path_label.pack(anchor=tk.W, pady=2)
        
        self.file_count_label = ttk.Label(status_frame, text="已索引文件：0 个")
        self.file_count_label.pack(anchor=tk.W, pady=2)
        
        # 最后更新时间和刷新按钮在同一行
        update_frame = ttk.Frame(status_frame)
        update_frame.pack(anchor=tk.W, pady=2)
        
        self.last_update_label = ttk.Label(update_frame, text="最后更新：-")
        self.last_update_label.pack(side=tk.LEFT)
        
        refresh_btn = ttk.Button(
            update_frame,
            text="刷新",
            command=lambda: self._scan_and_update(refresh_only=True),
            width=6
        )
        refresh_btn.pack(side=tk.LEFT, padx=(10, 0))
        
        # 功能按钮框架
        button_frame = ttk.Frame(main_frame)
        button_frame.pack(fill=tk.X, pady=15)
        
        # 按钮 1：打开最后文件的文件夹
        self.open_folder_btn = ttk.Button(
            button_frame,
            text="📁 打开最后文件的文件夹",
            command=self._open_last_file_folder,
            width=25
        )
        self.open_folder_btn.pack(pady=5)
        
        # 按钮 2：打开最后打开的文件
        self.open_file_btn = ttk.Button(
            button_frame,
            text="📄 打开最后打开的文件",
            command=self._open_last_file,
            width=25
        )
        self.open_file_btn.pack(pady=5)
        
        # 最近文件列表框架
        recent_frame = ttk.LabelFrame(main_frame, text="最近打开的文件", padding="10")
        recent_frame.pack(fill=tk.BOTH, expand=True)
        
        # 使用 Text 组件显示最近文件列表
        self.recent_text = tk.Text(
            recent_frame, 
            height=6, 
            wrap=tk.WORD,
            font=("Microsoft YaHei UI", 9)
        )
        self.recent_text.pack(fill=tk.BOTH, expand=True)
        
        # 进度条（扫描时使用）
        self.progress = ttk.Progressbar(main_frame, mode='indeterminate')
        self.progress.pack(fill=tk.X, pady=5)
        
        # 阅读追踪框架
        tracker_frame = ttk.LabelFrame(main_frame, text="📖 每日阅读追踪", padding="10")
        tracker_frame.pack(fill=tk.X, pady=(10, 0))
        
        # 目标设置行
        goal_set_frame = ttk.Frame(tracker_frame)
        goal_set_frame.pack(fill=tk.X, pady=(0, 10))
        
        ttk.Label(goal_set_frame, text="每日目标:").pack(side=tk.LEFT)
        
        self.goal_var = tk.StringVar(value="")
        self.goal_spinbox = ttk.Spinbox(
            goal_set_frame,
            from_=1,
            to=100,
            textvariable=self.goal_var,
            width=5
        )
        self.goal_spinbox.pack(side=tk.LEFT, padx=5)
        
        ttk.Button(
            goal_set_frame,
            text="设置",
            command=self._set_goal,
            width=6
        ).pack(side=tk.LEFT, padx=5)
        
        # 进度显示
        self.tracker_progress_label = ttk.Label(
            tracker_frame,
            text="未设置目标",
            font=("Microsoft YaHei UI", 10, "bold")
        )
        self.tracker_progress_label.pack(anchor=tk.W, pady=5)
        
        self.tracker_detail_label = ttk.Label(
            tracker_frame,
            text=""
        )
        self.tracker_detail_label.pack(anchor=tk.W, pady=2)
        
        # 今日已读文件列表
        self.today_read_label = ttk.Label(
            tracker_frame,
            text="今日已读文件：-",
            font=("Microsoft YaHei UI", 9)
        )
        self.today_read_label.pack(anchor=tk.W, pady=(5, 0))
        
        # 按钮行
        button_frame = ttk.Frame(tracker_frame)
        button_frame.pack(fill=tk.X, pady=(5, 0))
        
        ttk.Button(
            button_frame,
            text="📊 查看统计",
            command=self._show_statistics,
            width=12
        ).pack(side=tk.LEFT)
        
        ttk.Button(
            button_frame,
            text="🔄 刷新进度",
            command=self._refresh_reading_progress,
            width=12
        ).pack(side=tk.LEFT, padx=(5, 0))
        
        ttk.Button(
            button_frame,
            text=" 重置记录",
            command=self._reset_tracker,
            width=12
        ).pack(side=tk.LEFT, padx=(5, 0))
    
    def _scan_and_update(self, refresh_only: bool = False):
        """
        扫描目录并更新索引
        
        Args:
            refresh_only: 是否仅刷新（不重新计算阅读追踪，避免刷新按钮重置已读数据）
        """
        self.progress.start(10)
        self.root.update()
        
        try:
            # 扫描应用所在目录
            self.files = scan_directory(str(self.app_dir))
            
            # 保存索引
            self.index_manager.save_index(self.files, str(self.app_dir))
            
            # 只有不是仅刷新时才重新计算阅读追踪
            if not refresh_only:
                self.today_files = self.tracker.calculate_today_read(self.files)
            
            # 更新界面
            self._update_status()
            self._update_recent_files()
            
            # 更新阅读追踪显示
            self._update_tracker_display()
            
        except Exception as e:
            messagebox.showerror("扫描错误", f"扫描文件时发生错误：\n{str(e)}")
        finally:
            self.progress.stop()
    
    def _update_status(self):
        """更新状态信息显示"""
        self.scan_path_label.config(text=f"扫描目录：{self.app_dir}")
        self.file_count_label.config(text=f"已索引文件：{len(self.files)} 个")
        
        if self.files:
            latest = get_latest_file(self.files)
            if latest:
                time_str = latest['last_access_time'].replace('T', ' ')[:16]
                self.last_update_label.config(text=f"最后访问：{time_str}")
    
    def _update_recent_files(self):
        """更新最近文件列表"""
        self.recent_text.delete(1.0, tk.END)
        
        recent = self.index_manager.get_recent_files(5)
        
        if not recent:
            self.recent_text.insert(tk.END, "暂无文件记录")
            return
        
        for i, file_info in enumerate(recent, 1):
            time_str = file_info['last_access_time'].replace('T', ' ')[:16]
            ext_type = "📄" if file_info['extension'] in {'.pdf', '.docx', '.doc', '.xlsx', '.xls', '.pptx', '.ppt', '.md', '.txt', '.epub', '.mobi'} else "🎬"
            line = f"{i}. {ext_type} {file_info['name']}\n   时间：{time_str}\n   路径：{file_info['path']}\n\n"
            self.recent_text.insert(tk.END, line)
    
    def _update_tracker_display(self):
        """更新阅读追踪显示"""
        # 使用已计算的今日已读文件列表
        today_files = getattr(self, 'today_files', [])
        
        progress = self.tracker.get_progress(today_files)
        goal = self.tracker.get_daily_goal()
        
        if not progress.get('has_goal'):
            self.tracker_progress_label.config(text="未设置目标", foreground="gray")
            self.tracker_detail_label.config(text="")
            self.goal_var.set("")
            self.today_read_label.config(text="今日已读文件：-")
            return
        
        # 更新 spinbox 显示当前目标
        self.goal_var.set(str(goal))
        
        # 进度显示
        read_count = progress['read_today']
        goal_count = progress['goal']
        remaining = progress['remaining']
        percent = progress['progress_percent']
        completed = progress['completed_today']
        
        if completed:
            status_text = f"✅ 今日已完成！({read_count}/{goal_count})"
            color = "green"
        else:
            status_text = f"📚 今日进度：{read_count}/{goal_count} ({percent}%)"
            color = "blue" if percent >= 50 else "orange"
        
        self.tracker_progress_label.config(text=status_text, foreground=color)
        
        # 详细信息
        detail_text = f"⏳ 还需阅读：{remaining} 个"
        self.tracker_detail_label.config(text=detail_text)
        
        # 显示今日已读文件列表（最多显示 5 个）
        if today_files:
            file_names = [f['name'] for f in today_files[:5]]
            if len(today_files) > 5:
                self.today_read_label.config(text=f"今日已读：{', '.join(file_names)}... 共{read_count}个")
            else:
                self.today_read_label.config(text=f"今日已读：{', '.join(file_names)}")
        else:
            self.today_read_label.config(text="今日已读文件：-（打开文件后自动记录）")
    
    def _set_goal(self):
        """设置每日阅读目标"""
        try:
            goal = int(self.goal_var.get())
            if goal <= 0:
                messagebox.showwarning("警告", "目标必须大于 0")
                return
            
            if self.tracker.set_daily_goal(goal):
                messagebox.showinfo("成功", f"✅ 每日目标已设置为 {goal} 个文件")
                self._update_tracker_display()
            else:
                messagebox.showerror("错误", "设置失败")
        except ValueError:
            messagebox.showwarning("警告", "请输入有效的数字")
    
    def _show_statistics(self):
        """显示统计信息"""
        stats = self.tracker.get_statistics()
        
        if not stats.get('daily_goal'):
            messagebox.showinfo("统计", "尚未设置每日目标")
            return
        
        stat_text = f"""📊 阅读统计

每日目标：{stats['daily_goal']} 个文件
追踪天数：{stats['total_days_tracked']} 天
完成天数：{stats['goals_completed']} 天
平均每天：{stats['average_files_per_day']} 个文件
完成率：{stats['completion_rate']}%
"""
        messagebox.showinfo("📊 阅读统计", stat_text)
    
    def _refresh_reading_progress(self):
        """刷新阅读进度（重新扫描并计算今日已读）"""
        self._scan_and_update(refresh_only=False)
    
    def _reset_tracker(self):
        """重置追踪记录"""
        if messagebox.askyesno("确认", "确定要清空所有阅读记录吗？\n\n点击【是】将清空今日已读数据，从下次打开文件开始重新统计。"):
            self.tracker.reset_today()
            self.today_files = []
            self._update_tracker_display()
            messagebox.showinfo("已重置", "记录已清空，从现在开始重新统计。")
    
    def _open_last_file_folder(self):
        """打开最后访问文件所在的文件夹"""
        latest = self.index_manager.get_latest_file()
        
        if not latest:
            messagebox.showinfo("提示", "没有找到任何文件记录")
            return
        
        file_path = Path(latest['path'])
        folder_path = file_path.parent
        
        if not folder_path.exists():
            messagebox.showerror("错误", f"文件夹不存在：{folder_path}")
            return
        
        # 使用资源管理器打开文件夹并选中文件
        subprocess.run(['explorer', '/select,', str(file_path)])
        
        # 延迟刷新索引（等待系统更新文件访问时间）
        self.root.after(1000, self._scan_and_update)
    
    def _open_last_file(self):
        """打开最后访问的文件"""
        latest = self.index_manager.get_latest_file()
        
        if not latest:
            messagebox.showinfo("提示", "没有找到任何文件记录")
            return
        
        file_path = Path(latest['path'])
        
        if not file_path.exists():
            messagebox.showerror("错误", f"文件不存在：{file_path}")
            return
        
        # 使用默认应用打开文件
        os.startfile(str(file_path))
        
        # 延迟刷新索引（等待系统更新文件访问时间）
        self.root.after(1000, self._scan_and_update)
    
    def _on_mousewheel(self, event):
        """处理鼠标滚轮事件"""
        self.main_canvas.yview_scroll(int(-1*(event.delta/120)), "units")
    
    def _on_canvas_configure(self, event):
        """当 Canvas 大小变化时，调整内部框架宽度"""
        self.main_canvas.itemconfig(self.canvas_window, width=event.width)


def main():
    """主函数"""
    root = tk.Tk()
    app = StudyFileManagerApp(root)
    root.mainloop()


if __name__ == '__main__':
    main()
