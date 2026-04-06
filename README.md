# 📚 学习文件管理器

根据文件的**最后打开时间**快速定位学习目录和文件。

## 功能特点

- ✅ 自动扫描应用所在目录及所有子目录
- ✅ 支持文档格式：PDF, DOCX, XLSX, PPTX, MD, TXT, EPUB 等
- ✅ 支持视频格式：MP4, AVI, MKV, MOV, WMV 等
- ✅ 启动时自动校验并更新文件索引
- ✅ 一键打开最后文件的文件夹
- ✅ 一键打开最后打开的文件

## 使用方法

### 直接运行（开发模式）

```bash
cd D:\python_Projects\study-file-manager
python main.py
```

### 使用可执行文件

双击运行 `dist/StudyFileManager.exe`

## 项目结构

```
study-file-manager/
├── main.py              # 主程序入口（图形界面）
├── scanner.py           # 文件扫描模块
├── index_manager.py     # 索引管理模块
├── requirements.txt     # 依赖列表
├── README.md            # 本文件
└── data/
    └── index.json       # 文件索引数据（自动生成）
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

**版本**: v1.0  
**创建时间**: 2026-04-06
