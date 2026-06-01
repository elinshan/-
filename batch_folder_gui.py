#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import os
import re
import shutil
from pathlib import Path
import tkinter as tk
from tkinter import ttk, filedialog, messagebox, scrolledtext

# 尝试导入 pandas
try:
    import pandas as pd
    PANDAS_AVAILABLE = True
except ImportError:
    PANDAS_AVAILABLE = False

# ---------- 辅助函数 ----------
def sanitize_name(name: str) -> str:
    illegal_chars = r'[\\/*?:"<>|]'
    safe_name = re.sub(illegal_chars, '_', name)
    safe_name = safe_name.strip('. ')
    if not safe_name:
        safe_name = "_empty_name_"
    return safe_name

def create_folders(names, base_dir, log_callback=None):
    """批量创建文件夹，返回 (成功数, 跳过数, 失败数, 成功创建的路径列表)"""
    base_path = Path(base_dir).resolve()
    success = 0
    skip = 0
    fail = 0
    created_paths = []
    for raw_name in names:
        if PANDAS_AVAILABLE and pd.isna(raw_name):
            continue
        if not raw_name:
            continue
        name = sanitize_name(str(raw_name))
        folder_path = base_path / name
        try:
            if folder_path.exists():
                if log_callback:
                    log_callback(f"跳过（已存在）: {folder_path}", 'skip')
                skip += 1
            else:
                folder_path.mkdir(parents=True, exist_ok=False)
                if log_callback:
                    log_callback(f"创建成功: {folder_path}", 'info')
                success += 1
                created_paths.append(folder_path)
        except Exception as e:
            if log_callback:
                log_callback(f"创建失败: {folder_path}  错误: {e}", 'error')
            fail += 1
    return success, skip, fail, created_paths

def move_matched_files(folder_paths, source_dir, log_callback=None):
    """移动匹配的文件（供选项卡2、3使用）"""
    if not source_dir or not Path(source_dir).exists():
        if log_callback:
            log_callback("移动失败：文件来源目录不存在", 'error')
        return 0, 0
    src_path = Path(source_dir).resolve()
    moved = 0
    failed = 0
    for folder_path in folder_paths:
        folder_name = folder_path.name
        matched = False
        for file_path in src_path.iterdir():
            if file_path.is_file() and file_path.stem == folder_name:
                dest = folder_path / file_path.name
                try:
                    shutil.move(str(file_path), str(dest))
                    if log_callback:
                        log_callback(f"移动文件: {file_path} -> {dest}", 'info')
                    moved += 1
                    matched = True
                    break
                except Exception as e:
                    if log_callback:
                        log_callback(f"移动失败 {file_path} : {e}", 'error')
                    failed += 1
        if not matched and log_callback:
            log_callback(f"未找到匹配文件: {folder_name}", 'skip')
    return moved, failed

def copy_matched_files(folder_paths, source_dir, log_callback=None):
    """
    将 source_dir 中的文件复制到匹配的文件夹中（保留原文件）。
    匹配规则：文件名的茎（不含扩展名）与文件夹名完全一致。
    如果目标已存在同名文件，自动添加序号 (1), (2)...
    返回 (成功复制数, 失败数)
    """
    if not source_dir or not Path(source_dir).exists():
        if log_callback:
            log_callback("复制失败：文件来源目录不存在", 'error')
        return 0, 0
    src_path = Path(source_dir).resolve()
    copied = 0
    failed = 0
    for folder_path in folder_paths:
        folder_name = folder_path.name
        matched = False
        for file_path in src_path.iterdir():
            if file_path.is_file() and file_path.stem == folder_name:
                dest_file = folder_path / file_path.name
                # 处理重名：添加序号
                if dest_file.exists():
                    base = dest_file.stem
                    ext = dest_file.suffix
                    counter = 1
                    while True:
                        new_name = f"{base} ({counter}){ext}"
                        new_dest = dest_file.parent / new_name
                        if not new_dest.exists():
                            dest_file = new_dest
                            break
                        counter += 1
                try:
                    shutil.copy2(str(file_path), str(dest_file))
                    if log_callback:
                        log_callback(f"复制文件: {file_path} -> {dest_file}", 'info')
                    copied += 1
                    matched = True
                    break
                except Exception as e:
                    if log_callback:
                        log_callback(f"复制失败 {file_path} : {e}", 'error')
                    failed += 1
        if not matched and log_callback:
            log_callback(f"未找到匹配文件: {folder_name}", 'skip')
    return copied, failed

def copy_files_from_folders(src_root, dst_root, keep_structure=False, log_callback=None):
    """
    将 src_root 下所有文件夹中的文件复制到 dst_root。
    如果 keep_structure=True，则在 dst_root 中保持相对路径结构。
    返回 (成功复制数, 失败数, 重名处理数)
    """
    src_path = Path(src_root).resolve()
    dst_path = Path(dst_root).resolve()
    if not src_path.exists():
        if log_callback:
            log_callback("错误：源文件夹不存在", 'error')
        return 0, 0, 0
    if not dst_path.exists():
        dst_path.mkdir(parents=True)
        if log_callback:
            log_callback(f"创建目标文件夹: {dst_path}", 'info')

    success = 0
    fail = 0
    renamed = 0

    for root, dirs, files in os.walk(src_path):
        for file in files:
            src_file = Path(root) / file
            if keep_structure:
                rel_path = src_file.relative_to(src_path)
                dest_file = dst_path / rel_path
            else:
                dest_file = dst_path / file
            try:
                if dest_file.exists():
                    base = dest_file.stem
                    ext = dest_file.suffix
                    counter = 1
                    while True:
                        new_name = f"{base} ({counter}){ext}"
                        new_dest = dest_file.parent / new_name
                        if not new_dest.exists():
                            dest_file = new_dest
                            renamed += 1
                            break
                        counter += 1
                dest_file.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(src_file, dest_file)
                if log_callback:
                    log_callback(f"复制: {src_file} -> {dest_file}", 'info')
                success += 1
            except Exception as e:
                if log_callback:
                    log_callback(f"复制失败: {src_file} - {e}", 'error')
                fail += 1
    return success, fail, renamed

# ---------- GUI 应用 ----------
class MacaronFolderCreator:
    def __init__(self, root):
        self.root = root
        self.root.title("⭐ 批量文件夹、文件管理 Pro  QQ:359587859 制作人：elinshan ⭐")
        width = 700 if PANDAS_AVAILABLE else 650
        self.root.geometry(f"{width}x620")
        self.root.resizable(False, False)

        # 马卡龙色板
        self.bg_main = "#FDF6E3"
        self.bg_tab = "#FFF9F0"
        self.fg_text = "#5D5B5B"
        self.color_pink = "#F5B7B7"
        self.color_mint = "#C1E6CF"
        self.color_peach = "#FFD8B1"
        self.color_lavender = "#D9D2FF"
        self.root.configure(bg=self.bg_main)

        # 全局文件夹创建根目录（前三个模式共用）
        self.setup_top_frame()

        # Notebook
        style = ttk.Style()
        style.theme_use('clam')
        style.configure("TNotebook", background=self.bg_main, borderwidth=0)
        style.configure("TNotebook.Tab", background=self.color_peach, padding=[12,4], font=("微软雅黑",9))
        style.map("TNotebook.Tab", background=[("selected", self.color_mint), ("active", self.color_pink)])
        self.notebook = ttk.Notebook(root)
        self.notebook.pack(fill=tk.BOTH, expand=True, padx=8, pady=5)

        # 四个选项卡
        self.tab_list = tk.Frame(self.notebook, bg=self.bg_tab)
        self.tab_excel = tk.Frame(self.notebook, bg=self.bg_tab)
        self.tab_seq = tk.Frame(self.notebook, bg=self.bg_tab)
        self.tab_copy = tk.Frame(self.notebook, bg=self.bg_tab)

        self.notebook.add(self.tab_list, text="📁 文件列表模式")
        self.notebook.add(self.tab_excel, text="📎 Excel名单模式")
        self.notebook.add(self.tab_seq, text="🔢 序号范围模式")
        self.notebook.add(self.tab_copy, text="📋 复制文件模式")

        self.setup_list_tab()
        self.setup_excel_tab()
        self.setup_seq_tab()
        self.setup_copy_tab()

        # 底部日志
        self.setup_log_area()

        if not PANDAS_AVAILABLE:
            self.notebook.tab(self.tab_excel, state="disabled")
            self.log("⚠️ 未安装 pandas/openpyxl，Excel功能不可用。", 'error')

    # ---------- 顶部：全局文件夹根目录 ----------
    def setup_top_frame(self):
        top = tk.Frame(self.root, bg=self.bg_main, pady=6)
        top.pack(fill=tk.X, padx=10)
        tk.Label(top, text="📁 新建文件夹根目录:", bg=self.bg_main, fg=self.fg_text, font=("微软雅黑",9)).pack(side=tk.LEFT, padx=(0,5))
        self.global_dir = tk.StringVar(value=os.getcwd())
        entry = tk.Entry(top, textvariable=self.global_dir, width=45, relief=tk.FLAT, font=("Consolas",9), bg="#FFFFFF")
        entry.pack(side=tk.LEFT, padx=5, fill=tk.X, expand=True)
        btn_browse = tk.Button(top, text="📂 浏览", command=self.browse_global_dir, bg=self.color_peach, fg="#4A4A4A",
                               relief=tk.FLAT, padx=8, pady=1, font=("微软雅黑",9))
        btn_browse.pack(side=tk.LEFT, padx=5)

    def browse_global_dir(self):
        d = filedialog.askdirectory(initialdir=self.global_dir.get())
        if d:
            self.global_dir.set(d)

    # ---------- 选项卡1：文件列表模式（复制文件） ----------
    def setup_list_tab(self):
        frame = self.tab_list
        # 使用说明
        info_label = tk.Label(frame, text="💡 使用说明：选择「文件来源目录」自动生成文件夹名称。"
                              "勾选「自动复制文件至对应文件夹」。",
                              bg=self.bg_tab, fg="#8B7D6B", font=("微软雅黑",8), anchor="w", justify=tk.LEFT)
        info_label.pack(fill=tk.X, padx=12, pady=(5,0))

        row_src = tk.Frame(frame, bg=self.bg_tab)
        row_src.pack(fill=tk.X, padx=12, pady=8)
        tk.Label(row_src, text="📂 文件来源目录:", bg=self.bg_tab, fg=self.fg_text).pack(side=tk.LEFT)
        self.list_source_dir = tk.StringVar()
        tk.Entry(row_src, textvariable=self.list_source_dir, width=40, relief=tk.FLAT, bg="white").pack(side=tk.LEFT, padx=5, fill=tk.X, expand=True)
        tk.Button(row_src, text="浏览", command=self.browse_list_source, bg=self.color_peach, relief=tk.FLAT).pack(side=tk.LEFT)

        btn_frame = tk.Frame(frame, bg=self.bg_tab)
        btn_frame.pack(pady=5)
        tk.Button(btn_frame, text="🔍 扫描文件并生成文件夹名称", command=self.scan_files_and_preview,
                  bg=self.color_lavender, relief=tk.FLAT, padx=10).pack(side=tk.LEFT, padx=5)
        self.preview_list_text = scrolledtext.ScrolledText(frame, height=6, font=("Consolas",9), relief=tk.FLAT, borderwidth=1)
        self.preview_list_text.pack(fill=tk.BOTH, expand=True, padx=12, pady=5)

        self.copy_list_var = tk.BooleanVar(value=False)  # 改为复制
        tk.Checkbutton(frame, text="✅ 自动复制文件至对应文件夹",
                       variable=self.copy_list_var, bg=self.bg_tab, fg=self.fg_text).pack(anchor="w", padx=12, pady=2)

        tk.Button(frame, text="✨ 开始创建并复制", command=self.create_from_list,
                  bg=self.color_mint, fg="#2C3E2C", font=("微软雅黑",9,"bold"), padx=15, pady=3).pack(pady=8)

    def browse_list_source(self):
        d = filedialog.askdirectory(initialdir=self.list_source_dir.get())
        if d:
            self.list_source_dir.set(d)
            self.scan_files_and_preview()

    def scan_files_and_preview(self):
        source = self.list_source_dir.get().strip()
        if not source or not os.path.isdir(source):
            self.preview_list_text.delete(1.0, tk.END)
            self.preview_list_text.insert(tk.END, "请先选择一个有效的文件来源目录")
            return
        files = [f for f in os.listdir(source) if os.path.isfile(os.path.join(source, f))]
        if not files:
            self.preview_list_text.delete(1.0, tk.END)
            self.preview_list_text.insert(tk.END, "该目录下没有文件")
            return
        folder_names = sorted(set(Path(f).stem for f in files))
        self.preview_list_text.delete(1.0, tk.END)
        self.preview_list_text.insert(tk.END, f"共扫描到 {len(folder_names)} 个文件（去重后待建文件夹）：\n" + "\n".join(folder_names[:30]))
        if len(folder_names) > 30:
            self.preview_list_text.insert(tk.END, f"\n... 共 {len(folder_names)} 个")

    def create_from_list(self):
        source_dir = self.list_source_dir.get().strip()
        if not source_dir or not os.path.isdir(source_dir):
            messagebox.showerror("错误", "请先选择有效的文件来源目录")
            return
        files = [f for f in os.listdir(source_dir) if os.path.isfile(os.path.join(source_dir, f))]
        if not files:
            messagebox.showwarning("警告", "来源目录中没有文件")
            return
        folder_names = sorted(set(Path(f).stem for f in files))
        if not folder_names:
            messagebox.showwarning("警告", "无法从文件名生成有效文件夹名")
            return

        base_dir = self.global_dir.get().strip()
        if not base_dir:
            base_dir = "."

        self.log(f"🚀 开始创建 {len(folder_names)} 个文件夹...", 'info')
        succ, skip, fail, created_paths = create_folders(folder_names, base_dir, log_callback=self.log)

        copied = 0
        copy_fail = 0
        if self.copy_list_var.get() and created_paths:
            self.log("📋 开始复制匹配的文件到对应文件夹...", 'info')
            copied, copy_fail = copy_matched_files(created_paths, source_dir, self.log)

        self.log(f"✅ 完成：创建成功 {succ}，跳过 {skip}，失败 {fail}；复制成功 {copied}，失败 {copy_fail}", 'info')
        messagebox.showinfo("完成", f"创建完成\n成功创建：{succ}\n跳过：{skip}\n失败：{fail}\n\n复制文件成功：{copied}\n复制失败：{copy_fail}")

    # ---------- 选项卡2：Excel 模式 ----------
    def setup_excel_tab(self):
        frame = self.tab_excel
        # 使用说明
        info_label = tk.Label(frame, text="💡 使用说明：选择Excel文件，填写工作表名和列索引（0开始）。可勾选「跳过首行」。勾选「移动文件」需指定文件来源目录。",
                              bg=self.bg_tab, fg="#8B7D6B", font=("微软雅黑",8), anchor="w", justify=tk.LEFT)
        info_label.pack(fill=tk.X, padx=12, pady=(5,0))

        r1 = tk.Frame(frame, bg=self.bg_tab)
        r1.pack(fill=tk.X, padx=12, pady=6)
        tk.Label(r1, text="📂 Excel文件:", bg=self.bg_tab).pack(side=tk.LEFT)
        self.excel_path = tk.StringVar()
        tk.Entry(r1, textvariable=self.excel_path, width=35, relief=tk.FLAT).pack(side=tk.LEFT, padx=5, fill=tk.X, expand=True)
        tk.Button(r1, text="浏览", command=self.browse_excel, bg=self.color_peach, relief=tk.FLAT).pack(side=tk.LEFT)

        r2 = tk.Frame(frame, bg=self.bg_tab)
        r2.pack(fill=tk.X, padx=12, pady=4)
        tk.Label(r2, text="工作表:", bg=self.bg_tab).pack(side=tk.LEFT)
        self.sheet_name = tk.StringVar()
        tk.Entry(r2, textvariable=self.sheet_name, width=20, relief=tk.FLAT).pack(side=tk.LEFT, padx=5)
        tk.Label(r2, text="列索引(0开始):", bg=self.bg_tab).pack(side=tk.LEFT, padx=(10,0))
        self.col_idx = tk.StringVar(value="0")
        tk.Entry(r2, textvariable=self.col_idx, width=5, relief=tk.FLAT).pack(side=tk.LEFT)
        self.skip_header = tk.BooleanVar(value=True)
        tk.Checkbutton(r2, text="跳过首行", variable=self.skip_header, bg=self.bg_tab).pack(side=tk.LEFT, padx=10)

        tk.Button(frame, text="👀 预览名单", command=self.preview_excel, bg=self.color_lavender, relief=tk.FLAT).pack(pady=4)
        self.preview_excel_text = scrolledtext.ScrolledText(frame, height=5, font=("Consolas",9), relief=tk.FLAT)
        self.preview_excel_text.pack(fill=tk.BOTH, expand=True, padx=12, pady=5)

        row_src = tk.Frame(frame, bg=self.bg_tab)
        row_src.pack(fill=tk.X, padx=12, pady=5)
        tk.Label(row_src, text="📂 文件来源目录(可选):", bg=self.bg_tab).pack(side=tk.LEFT)
        self.excel_source_dir = tk.StringVar()
        tk.Entry(row_src, textvariable=self.excel_source_dir, width=35, relief=tk.FLAT).pack(side=tk.LEFT, padx=5, fill=tk.X, expand=True)
        tk.Button(row_src, text="浏览", command=lambda: self.browse_source_dir(self.excel_source_dir), bg=self.color_peach, relief=tk.FLAT).pack(side=tk.LEFT)

        self.move_excel_var = tk.BooleanVar(value=False)
        tk.Checkbutton(frame, text="✅ 创建后自动移动匹配文件（源文件将被移动）",
                       variable=self.move_excel_var, bg=self.bg_tab).pack(anchor="w", padx=12, pady=2)

        tk.Button(frame, text="🌟 开始创建并移动", command=self.create_from_excel,
                  bg=self.color_mint, fg="#2C3E2C", font=("微软雅黑",9,"bold"), padx=15, pady=3).pack(pady=8)

    def browse_excel(self):
        f = filedialog.askopenfilename(filetypes=[("Excel", "*.xlsx *.xls")])
        if f:
            self.excel_path.set(f)
            try:
                xl = pd.ExcelFile(f)
                if xl.sheet_names:
                    self.sheet_name.set(xl.sheet_names[0])
            except:
                pass

    def browse_source_dir(self, var):
        d = filedialog.askdirectory()
        if d:
            var.set(d)

    def preview_excel(self):
        if not PANDAS_AVAILABLE:
            messagebox.showerror("错误", "未安装pandas")
            return
        path = self.excel_path.get().strip()
        if not path or not os.path.isfile(path):
            messagebox.showerror("错误", "请选择有效Excel文件")
            return
        sheet = self.sheet_name.get().strip()
        if not sheet:
            messagebox.showwarning("提示", "请输入工作表名")
            return
        try:
            col = int(self.col_idx.get())
        except:
            messagebox.showerror("错误", "列索引须整数")
            return
        try:
            df = pd.read_excel(path, sheet_name=sheet, header=None)
            if col >= df.shape[1]:
                messagebox.showerror("错误", f"列索引超出范围")
                return
            data = df.iloc[:, col].dropna()
            if self.skip_header.get() and len(data) > 0:
                data = data.iloc[1:]
            names = [str(v).strip() for v in data if str(v).strip() != ""]
            self.preview_excel_text.delete(1.0, tk.END)
            self.preview_excel_text.insert(tk.END, f"共 {len(names)} 条，前30条：\n" + "\n".join(names[:30]))
        except Exception as e:
            messagebox.showerror("预览失败", str(e))

    def create_from_excel(self):
        if not PANDAS_AVAILABLE:
            messagebox.showerror("错误", "请安装 pandas 和 openpyxl")
            return
        path = self.excel_path.get().strip()
        sheet = self.sheet_name.get().strip()
        try:
            col = int(self.col_idx.get())
        except:
            messagebox.showerror("错误", "列索引须整数")
            return
        if not path or not os.path.isfile(path) or not sheet:
            messagebox.showerror("错误", "请完整填写Excel文件和工作表名")
            return
        try:
            df = pd.read_excel(path, sheet_name=sheet, header=None)
            if col >= df.shape[1]:
                messagebox.showerror("错误", f"列索引超出范围")
                return
            data = df.iloc[:, col].dropna()
            if self.skip_header.get() and len(data) > 0:
                data = data.iloc[1:]
            names = [str(v).strip() for v in data if str(v).strip() != ""]
            if not names:
                messagebox.showwarning("警告", "未找到有效名称")
                return
        except Exception as e:
            messagebox.showerror("读取错误", str(e))
            return

        base_dir = self.global_dir.get().strip() or "."
        self.log(f"📎 从Excel读取 {len(names)} 个名称，开始创建...", 'info')
        succ, skip, fail, created_paths = create_folders(names, base_dir, self.log)

        moved = 0
        move_fail = 0
        if self.move_excel_var.get() and created_paths:
            src_dir = self.excel_source_dir.get().strip()
            if src_dir and os.path.isdir(src_dir):
                self.log("📦 开始移动匹配的文件...", 'info')
                moved, move_fail = move_matched_files(created_paths, src_dir, self.log)
            else:
                self.log("⚠️ 未指定有效的文件来源目录，跳过移动", 'skip')

        self.log(f"✅ 完成：创建成功 {succ}，跳过 {skip}，失败 {fail}；移动成功 {moved}，失败 {move_fail}", 'info')
        messagebox.showinfo("完成", f"创建完成\n成功：{succ}\n跳过：{skip}\n失败：{fail}\n\n移动成功：{moved}\n移动失败：{move_fail}")

    # ---------- 选项卡3：序号范围模式 ----------
    def setup_seq_tab(self):
        frame = self.tab_seq
        # 使用说明
        info_label = tk.Label(frame, text="💡 使用说明：设置起始/结束序号、名称前缀，可自动补零。勾选「移动文件」需指定文件来源目录，将匹配的文件移入对应文件夹。",
                              bg=self.bg_tab, fg="#8B7D6B", font=("微软雅黑",8), anchor="w", justify=tk.LEFT)
        info_label.pack(fill=tk.X, padx=12, pady=(5,0))

        row1 = tk.Frame(frame, bg=self.bg_tab)
        row1.pack(pady=6, anchor="w", padx=20)
        tk.Label(row1, text="起始序号:", bg=self.bg_tab, width=10, anchor="w").pack(side=tk.LEFT)
        self.start_var = tk.StringVar(value="1")
        tk.Entry(row1, textvariable=self.start_var, width=8, relief=tk.FLAT).pack(side=tk.LEFT)

        row2 = tk.Frame(frame, bg=self.bg_tab)
        row2.pack(pady=6, anchor="w", padx=20)
        tk.Label(row2, text="结束序号:", bg=self.bg_tab, width=10, anchor="w").pack(side=tk.LEFT)
        self.end_var = tk.StringVar(value="10")
        tk.Entry(row2, textvariable=self.end_var, width=8, relief=tk.FLAT).pack(side=tk.LEFT)

        row3 = tk.Frame(frame, bg=self.bg_tab)
        row3.pack(pady=6, anchor="w", padx=20)
        tk.Label(row3, text="名称前缀:", bg=self.bg_tab, width=10, anchor="w").pack(side=tk.LEFT)
        self.prefix_var = tk.StringVar()
        tk.Entry(row3, textvariable=self.prefix_var, width=20, relief=tk.FLAT).pack(side=tk.LEFT)

        self.zero_pad = tk.BooleanVar(value=True)
        tk.Checkbutton(frame, text="🔢 自动补零", variable=self.zero_pad, bg=self.bg_tab).pack(anchor="w", padx=30, pady=2)

        tk.Button(frame, text="🔍 预览文件夹名", command=self.preview_seq, bg=self.color_lavender, relief=tk.FLAT).pack(pady=5)
        self.preview_seq_text = scrolledtext.ScrolledText(frame, height=5, font=("Consolas",9), relief=tk.FLAT)
        self.preview_seq_text.pack(fill=tk.BOTH, expand=True, padx=12, pady=5)

        row_src = tk.Frame(frame, bg=self.bg_tab)
        row_src.pack(fill=tk.X, padx=12, pady=5)
        tk.Label(row_src, text="📂 文件来源目录(可选):", bg=self.bg_tab).pack(side=tk.LEFT)
        self.seq_source_dir = tk.StringVar()
        tk.Entry(row_src, textvariable=self.seq_source_dir, width=35, relief=tk.FLAT).pack(side=tk.LEFT, padx=5, fill=tk.X, expand=True)
        tk.Button(row_src, text="浏览", command=lambda: self.browse_source_dir(self.seq_source_dir), bg=self.color_peach, relief=tk.FLAT).pack(side=tk.LEFT)

        self.move_seq_var = tk.BooleanVar(value=False)
        tk.Checkbutton(frame, text="✅ 创建后自动移动匹配文件（源文件将被移动）",
                       variable=self.move_seq_var, bg=self.bg_tab).pack(anchor="w", padx=12, pady=2)

        tk.Button(frame, text="🎲 开始创建并移动", command=self.create_from_seq,
                  bg=self.color_mint, fg="#2C3E2C", font=("微软雅黑",9,"bold"), padx=15, pady=3).pack(pady=8)

    def preview_seq(self):
        try:
            start = int(self.start_var.get())
            end = int(self.end_var.get())
            if start > end:
                self.preview_seq_text.delete(1.0, tk.END)
                self.preview_seq_text.insert(tk.END, "起始不能大于结束")
                return
        except:
            self.preview_seq_text.delete(1.0, tk.END)
            self.preview_seq_text.insert(tk.END, "序号必须为整数")
            return
        prefix = self.prefix_var.get()
        zero = self.zero_pad.get()
        maxd = len(str(end)) if zero else 0
        names = [f"{prefix}{str(i).zfill(maxd) if zero else str(i)}" for i in range(start, end+1)]
        self.preview_seq_text.delete(1.0, tk.END)
        self.preview_seq_text.insert(tk.END, f"共 {len(names)} 个文件夹，示例：\n" + "\n".join(names[:20]))

    def create_from_seq(self):
        try:
            start = int(self.start_var.get())
            end = int(self.end_var.get())
            if start > end:
                messagebox.showerror("错误", "起始序号不能大于结束序号")
                return
        except:
            messagebox.showerror("错误", "请输入整数序号")
            return
        prefix = self.prefix_var.get()
        zero = self.zero_pad.get()
        maxd = len(str(end)) if zero else 0
        names = [f"{prefix}{str(i).zfill(maxd) if zero else str(i)}" for i in range(start, end+1)]

        base_dir = self.global_dir.get().strip() or "."
        self.log(f"🔢 按序号创建 {len(names)} 个文件夹...", 'info')
        succ, skip, fail, created_paths = create_folders(names, base_dir, self.log)

        moved = 0
        move_fail = 0
        if self.move_seq_var.get() and created_paths:
            src_dir = self.seq_source_dir.get().strip()
            if src_dir and os.path.isdir(src_dir):
                self.log("📦 开始移动匹配的文件...", 'info')
                moved, move_fail = move_matched_files(created_paths, src_dir, self.log)
            else:
                self.log("⚠️ 未指定有效的文件来源目录，跳过移动", 'skip')

        self.log(f"✅ 完成：创建成功 {succ}，跳过 {skip}，失败 {fail}；移动成功 {moved}，失败 {move_fail}", 'info')
        messagebox.showinfo("完成", f"创建完成\n成功：{succ}\n跳过：{skip}\n失败：{fail}\n\n移动成功：{moved}\n移动失败：{move_fail}")

    # ---------- 选项卡4：复制文件模式 ----------
    def setup_copy_tab(self):
        frame = self.tab_copy
        # 使用说明
        info_label = tk.Label(frame, text="💡 使用说明：选择源文件夹（含子文件夹）和目标文件夹。勾选「保持目录结构」则在目标文件夹中重建相对路径，否则所有文件平铺。重名自动添加序号。",
                              bg=self.bg_tab, fg="#8B7D6B", font=("微软雅黑",8), anchor="w", justify=tk.LEFT)
        info_label.pack(fill=tk.X, padx=12, pady=(5,0))

        row_src = tk.Frame(frame, bg=self.bg_tab)
        row_src.pack(fill=tk.X, padx=12, pady=8)
        tk.Label(row_src, text="📂 源文件夹（含子文件夹）:", bg=self.bg_tab, fg=self.fg_text).pack(side=tk.LEFT)
        self.copy_source_dir = tk.StringVar()
        tk.Entry(row_src, textvariable=self.copy_source_dir, width=40, relief=tk.FLAT, bg="white").pack(side=tk.LEFT, padx=5, fill=tk.X, expand=True)
        tk.Button(row_src, text="浏览", command=self.browse_copy_source, bg=self.color_peach, relief=tk.FLAT).pack(side=tk.LEFT)

        row_dst = tk.Frame(frame, bg=self.bg_tab)
        row_dst.pack(fill=tk.X, padx=12, pady=5)
        tk.Label(row_dst, text="📂 目标文件夹（收集所有文件）:", bg=self.bg_tab, fg=self.fg_text).pack(side=tk.LEFT)
        self.copy_dest_dir = tk.StringVar()
        tk.Entry(row_dst, textvariable=self.copy_dest_dir, width=40, relief=tk.FLAT, bg="white").pack(side=tk.LEFT, padx=5, fill=tk.X, expand=True)
        tk.Button(row_dst, text="浏览", command=self.browse_copy_dest, bg=self.color_peach, relief=tk.FLAT).pack(side=tk.LEFT)

        self.keep_structure = tk.BooleanVar(value=False)
        tk.Checkbutton(frame, text="📁 保持子文件夹目录结构（在目标文件夹中重建相对路径）",
                       variable=self.keep_structure, bg=self.bg_tab, fg=self.fg_text).pack(anchor="w", padx=12, pady=2)

        tk.Button(frame, text="📋 开始复制文件", command=self.start_copy_files,
                  bg=self.color_mint, fg="#2C3E2C", font=("微软雅黑",9,"bold"), padx=20, pady=4).pack(pady=10)

    def browse_copy_source(self):
        d = filedialog.askdirectory(initialdir=self.copy_source_dir.get())
        if d:
            self.copy_source_dir.set(d)

    def browse_copy_dest(self):
        d = filedialog.askdirectory(initialdir=self.copy_dest_dir.get())
        if d:
            self.copy_dest_dir.set(d)

    def start_copy_files(self):
        src = self.copy_source_dir.get().strip()
        dst = self.copy_dest_dir.get().strip()
        if not src or not os.path.isdir(src):
            messagebox.showerror("错误", "请选择有效的源文件夹")
            return
        if not dst:
            messagebox.showerror("错误", "请选择目标文件夹")
            return
        keep = self.keep_structure.get()
        self.log(f"📂 开始从源文件夹 [{src}] 复制文件到 [{dst}]，保持结构：{keep}", 'info')
        success, fail, renamed = copy_files_from_folders(src, dst, keep_structure=keep, log_callback=self.log)
        self.log(f"✅ 复制完成：成功 {success} 个，失败 {fail} 个，重命名处理 {renamed} 个", 'info')
        messagebox.showinfo("完成", f"复制完成\n成功：{success}\n失败：{fail}\n重命名：{renamed}")

    # ---------- 日志区域 ----------
    def setup_log_area(self):
        bottom = tk.Frame(self.root, bg=self.bg_main)
        bottom.pack(fill=tk.BOTH, expand=True, padx=10, pady=(0,8))
        tk.Label(bottom, text="📋 运行日志", bg=self.bg_main, fg=self.fg_text, anchor="w").pack(anchor="w")
        self.log_text = scrolledtext.ScrolledText(bottom, height=6, bg="#FFFFFF", fg="#3A3A3A", font=("Consolas",8), relief=tk.FLAT)
        self.log_text.pack(fill=tk.BOTH, expand=True)

    def log(self, msg, msg_type='info'):
        self.log_text.insert(tk.END, msg + "\n")
        self.log_text.see(tk.END)
        self.root.update_idletasks()

# ---------- 启动 ----------
if __name__ == "__main__":
    root = tk.Tk()
    app = MacaronFolderCreator(root)
    root.mainloop()
