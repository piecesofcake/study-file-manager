# 📚 学习文件管理器

根据文件的**最后打开时间**快速定位学习目录和文件。

## 功能特点

- ✅ 自动扫描应用所在目录及所有子目录
- ✅ 支持文档格式：PDF, DOCX, XLSX, PPTX, MD, TXT, EPUB 等
- ✅ 支持视频格式：MP4, AVI, MKV, MOV, WMV 等
- ✅ 启动时自动校验并更新文件索引
- ✅ 一键打开最后文件的文件夹
- ✅ 一键打开最后打开的文件
- ✅ **📖 每日阅读追踪** - 设置每日阅读目标，自动追踪进度，未完成自动流转到第二天

## 使用方法

### 直接运行（开发模式）

```bash
cd D:\python_Projects\study-file-manager
python main.py
```

### 使用可执行文件

双击运行 `dist/StudyFileManager.exe`

## 📖 每日阅读追踪功能

### 设置每日目标
1. 在"每日阅读追踪"区域输入目标数量（如：5）
2. 点击"设置"按钮

### 自动计算进度
- **系统自动扫描** 今天（00:00 后）访问过的文件
- **实时更新** 每次刷新或打开文件后自动更新进度
- **无需手动标记** 只要你打开过文件，系统会自动记录

### 进度显示
- 🟢 绿色：今日目标已完成
- 🔵 蓝色：进度超过 50%
- 🟠 橙色：进度低于 50%

### 查看统计
点击"📊 查看统计"按钮可查看：
- 追踪天数
- 完成天数
- 平均每天阅读数量
- 完成率

### 工作原理
系统根据文件的**最后访问时间**判断：
- 今天访问的文件 = 今日已读
- 每天零点自动重置
- 历史记录保存 30 天

## 项目结构

```
study-file-manager/
├── main.py              # 主程序入口（图形界面）
├── scanner.py           # 文件扫描模块
├── index_manager.py     # 索引管理模块
├── tracker.py           # 阅读追踪模块（新增）
├── requirements.txt     # 依赖列表
├── README.md            # 本文件
└── data/
    ├── index.json       # 文件索引数据（自动生成）
    └── reading_tracker.json  # 阅读追踪数据（自动生成）
```

## 打包成可执行文件

```bash
# 安装依赖
pip install -r requirements.txt

# 打包
pyinstaller --onefile --windowed --name StudyFileManager main.py
```

打包后的可执行文件位于 `dist/StudyFileManager.exe`

## 注意事项

- 应用会扫描**自身所在目录**及其所有子目录
- 跳过隐藏目录和常见无关目录（.git, __pycache__, node_modules 等）
- 每次启动都会重新校验并更新索引
- 索引数据保存在 `data/index.json`

## 技术栈

- Python 3.10+
- Tkinter（图形界面）
- PyInstaller（打包）

---

**版本**: v1.1  
**创建时间**: 2026-04-06  
**更新**: 2026-04-07 - 添加每日阅读追踪功能
