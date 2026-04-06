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
        self.root.geometry("500x450")
        self.root.resizable(False, False)
        
        # 获取应用所在目录（exe 或脚本所在目录）
        self.app_dir = get_app_directory()
        self.index_manager = IndexManager(str(self.app_dir / 'data'))
        
        # 当前索引的文件列表
        self.files = []
        self.meta = None
        
        # 创建界面
        self._create_widgets()
        
        # 启动时自动扫描
        self._scan_and_update()
    
    def _create_widgets(self):
        """创建界面组件"""
        # 主框架
        main_frame = ttk.Frame(self.root, padding="20")
        main_frame.pack(fill=tk.BOTH, expand=True)
        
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
            command=self._scan_and_update,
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
            height=8, 
            wrap=tk.WORD,
            font=("Microsoft YaHei UI", 9)
        )
        self.recent_text.pack(fill=tk.BOTH, expand=True)
        
        # 进度条（扫描时使用）
        self.progress = ttk.Progressbar(main_frame, mode='indeterminate')
        self.progress.pack(fill=tk.X, pady=5)
    
    def _scan_and_update(self):
        """扫描目录并更新索引"""
        self.progress.start(10)
        self.root.update()
        
        try:
            # 扫描应用所在目录
            self.files = scan_directory(str(self.app_dir))
            
            # 保存索引
            self.index_manager.save_index(self.files, str(self.app_dir))
            
            # 更新界面
            self._update_status()
            self._update_recent_files()
            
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


def main():
    """主函数"""
    root = tk.Tk()
    app = StudyFileManagerApp(root)
    root.mainloop()


if __name__ == '__main__':
    main()
