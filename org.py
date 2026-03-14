import ctypes
import os
import shutil
import string
import subprocess
import threading
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

# ==========================================
# إعدادات التكوين (Configuration)
# ==========================================

FILE_TYPES = {
    'Images': ['.jpg', '.jpeg', '.png', '.gif', '.bmp', '.svg', '.webp', '.ico'],
    'Videos': ['.mp4', '.mkv', '.avi', '.mov', '.wmv', '.flv', '.webm'],
    'Documents': ['.pdf', '.docx', '.doc', '.xlsx', '.xls', '.pptx', '.ppt', '.txt', '.csv', '.rtf'],
    'Archives': ['.zip', '.rar', '.7z', '.tar', '.gz', '.iso'],
    'Executables': ['.exe', '.msi', '.bat', '.cmd'],
    'Audio': ['.mp3', '.wav', '.aac', '.flac', '.ogg', '.m4a'],
    'Code': ['.py', '.js', '.html', '.css', '.cpp', '.c', '.java', '.json', '.xml']
}

IGNORED_DIRS = {
    '.git', '.svn', '.vscode', '.idea', 'node_modules', 'venv', 'env', '__pycache__',
    'Windows', 'Program Files', 'Program Files (x86)', 'AppData', 'ProgramData', 'System Volume Information', '$RECYCLE.BIN'
}

MARKER_FILES = {'package.json', 'requirements.txt', 'pom.xml', 'index.html', 'main.py', '.gitignore', 'docker-compose.yml'}

def is_admin():
    """التحقق مما إذا كان البرنامج يعمل بصلاحيات مسؤول"""
    try:
        return ctypes.windll.shell32.IsUserAnAdmin()
    except:
        return False

class SystemOptimizerApp:
    def __init__(self, root):
        self.root = root
        self.root.title("System Organizer & Optimizer")
        self.root.geometry("900x700")
        self.root.configure(padx=20, pady=20)
        
        # إعدادات المظهر (Style)
        style = ttk.Style()
        if 'clam' in style.theme_names():
            style.theme_use('clam')
        style.configure('TButton', font=('Helvetica', 11), padding=5)
        style.configure('TLabel', font=('Helvetica', 11))
        style.configure('Header.TLabel', font=('Helvetica', 16, 'bold'))
        
        # العنوان الرئيسي
        header = ttk.Label(root, text="نظام إدارة وتنظيف الملفات الشامل", style='Header.TLabel', anchor='center')
        header.pack(fill='x', pady=(0, 20))
        
        # التبويبات (Tabs)
        self.notebook = ttk.Notebook(root)
        self.notebook.pack(fill='both', expand=True)
        
        self.tab_organize = ttk.Frame(self.notebook, padding=15)
        self.tab_cleanup = ttk.Frame(self.notebook, padding=15)
        self.tab_analyze = ttk.Frame(self.notebook, padding=15)
        self.tab_mover = ttk.Frame(self.notebook, padding=15)
        
        self.notebook.add(self.tab_organize, text="تنظيم الملفات (Organize)")
        self.notebook.add(self.tab_cleanup, text="توفير مساحة (Cleanup)")
        self.notebook.add(self.tab_analyze, text="تحليل شامل (Analyze)")
        self.notebook.add(self.tab_mover, text="نقل البرامج (App Mover)")
        
        self.setup_organize_tab()
        self.setup_cleanup_tab()
        self.setup_analyze_tab()
        self.setup_mover_tab()
        
        # منطقة السجل (Log Area)
        log_frame = ttk.LabelFrame(root, text="سجل العمليات (Log)", padding=10)
        log_frame.pack(fill='x', pady=(20, 0))
        
        self.log_text = tk.Text(log_frame, height=8, state='disabled', font=('Consolas', 10))
        self.log_text.pack(side='left', fill='both', expand=True)
        
        scrollbar = ttk.Scrollbar(log_frame, command=self.log_text.yview)
        scrollbar.pack(side='right', fill='y')
        self.log_text.config(yscrollcommand=scrollbar.set)

    def log(self, message):
        """إضافة رسالة إلى سجل العمليات"""
        self.log_text.config(state='normal')
        self.log_text.insert('end', message + '\n')
        self.log_text.see('end')
        self.log_text.config(state='disabled')
        self.root.update_idletasks()

    # ==========================================
    # تبويب تنظيم الملفات
    # ==========================================
    def setup_organize_tab(self):
        lbl = ttk.Label(self.tab_organize, text="اختر المجلد لتنظيم الملفات المتناثرة فيه:")
        lbl.pack(anchor='w', pady=(0, 10))
        
        frame = ttk.Frame(self.tab_organize)
        frame.pack(fill='x', pady=5)
        
        self.org_path_var = tk.StringVar()
        entry = ttk.Entry(frame, textvariable=self.org_path_var, width=50)
        entry.pack(side='left', padx=(0, 10), fill='x', expand=True)
        
        btn_browse = ttk.Button(frame, text="استعراض...", command=self.browse_org_path)
        btn_browse.pack(side='left')
        
        btn_start = ttk.Button(self.tab_organize, text="بدء تنظيم المجلد المحدد", command=self.start_organize)
        btn_start.pack(pady=10, fill='x')
        
        ttk.Separator(self.tab_organize, orient='horizontal').pack(fill='x', pady=15)
        
        lbl_all = ttk.Label(self.tab_organize, text="تنظيم شامل لجميع الأقراص (Partitions):", font=('Helvetica', 11, 'bold'))
        lbl_all.pack(anchor='w', pady=(0, 5))
        
        lbl_all_desc = ttk.Label(self.tab_organize, text="سيقوم هذا الخيار بالبحث عن الملفات المتناثرة في جذور جميع الأقراص (مثل C:\, D:\) وتنظيمها.")
        lbl_all_desc.pack(anchor='w', pady=(0, 10))
        
        btn_org_all = ttk.Button(self.tab_organize, text="تنظيم جذور كل البارتيشنز", command=self.organize_all_partitions)
        btn_org_all.pack(fill='x')

    def browse_org_path(self):
        path = filedialog.askdirectory()
        if path:
            self.org_path_var.set(path)

    def get_available_drives(self):
        """الحصول على قائمة بجميع الأقراص المتاحة في النظام"""
        drives = []
        bitmask = ctypes.windll.kernel32.GetLogicalDrives()
        for letter in string.ascii_uppercase:
            if bitmask & 1:
                drives.append(f"{letter}:\\")
            bitmask >>= 1
        return drives

    def organize_all_partitions(self):
        if messagebox.askyesno("تأكيد", "هل أنت متأكد من تنظيم الملفات المتناثرة في جذور جميع البارتيشنز؟\nلن يتم المساس بمجلدات النظام أو المشاريع."):
            threading.Thread(target=self._organize_all_thread, daemon=True).start()

    def _organize_all_thread(self):
        drives = self.get_available_drives()
        for drive in drives:
            self.log(f"جاري فحص وتنظيم البارتيشن: {drive}")
            self._organize_folder(drive)
        self.log("تم الانتهاء من تنظيم جميع البارتيشنز.")
        messagebox.showinfo("نجاح", "تم تنظيم جميع البارتيشنز بنجاح.")

    def start_organize(self):
        path = self.org_path_var.get()
        if not path or not os.path.exists(path):
            messagebox.showerror("خطأ", "يرجى اختيار مسار صحيح.")
            return
        
        threading.Thread(target=self._organize_single_thread, args=(path,), daemon=True).start()

    def _organize_single_thread(self, path):
        if not self.is_safe_to_touch(path):
            self.log(f"تحذير: المجلد {path} قد يحتوي على ملفات نظام أو مشاريع.")
            self.log("تم تخطي المجلد لحماية الملفات.")
            messagebox.showwarning("تحذير", "يبدو أن هذا المجلد يحتوي على ملفات نظام أو مشاريع برمجية. تم إيقاف العملية لحماية ملفاتك.")
            return
            
        self._organize_folder(path)
        self.log("تم الانتهاء من التنظيم.")
        messagebox.showinfo("نجاح", "تم تنظيم المجلد بنجاح.")

    def is_safe_to_touch(self, folder_path):
        """التحقق من أمان المجلد لتجنب العبث بملفات النظام والمشاريع"""
        path = Path(folder_path)
        for part in path.parts:
            if part in IGNORED_DIRS:
                return False
        try:
            files_in_dir = {f.name for f in path.iterdir() if f.is_file()}
            if not files_in_dir.isdisjoint(MARKER_FILES):
                return False
        except (PermissionError, OSError):
            return False
        return True

    def _organize_folder(self, target_dir):
        target_path = Path(target_dir)
        if not target_path.exists():
            return

        self.log(f"بدء التنظيم في: {target_dir}")
        files_moved = 0
        
        try:
            for item in target_path.iterdir():
                if item.is_file():
                    if item.name == os.path.basename(__file__):
                        continue

                    file_ext = item.suffix.lower()
                    destination_folder = None

                    for category, extensions in FILE_TYPES.items():
                        if file_ext in extensions:
                            destination_folder = category
                            break
                    
                    if destination_folder:
                        dest_path = target_path / destination_folder
                        dest_path.mkdir(exist_ok=True)
                        
                        new_path = dest_path / item.name
                        if new_path.exists():
                            base = new_path.stem
                            ext = new_path.suffix
                            counter = 1
                            while new_path.exists():
                                new_path = dest_path / f"{base}_{counter}{ext}"
                                counter += 1
                        
                        try:
                            shutil.move(str(item), str(new_path))
                            self.log(f"نقل: {item.name} -> {destination_folder}")
                            files_moved += 1
                        except Exception as e:
                            self.log(f"فشل نقل {item.name}: {e}")
        except Exception as e:
            self.log(f"خطأ أثناء الوصول للمسار {target_dir}: {e}")

        self.log(f"تم نقل {files_moved} ملف في {target_dir}.")

    # ==========================================
    # تبويب توفير المساحة (Cleanup)
    # ==========================================
    def setup_cleanup_tab(self):
        lbl = ttk.Label(self.tab_cleanup, text="توفير مساحة عن طريق حذف الملفات المؤقتة والمهملة:")
        lbl.pack(anchor='w', pady=(0, 10))
        
        self.chk_temp_var = tk.BooleanVar(value=True)
        chk_temp = ttk.Checkbutton(self.tab_cleanup, text="ملفات النظام المؤقتة (Windows Temp)", variable=self.chk_temp_var)
        chk_temp.pack(anchor='w', pady=5)
        
        self.chk_user_temp_var = tk.BooleanVar(value=True)
        chk_user_temp = ttk.Checkbutton(self.tab_cleanup, text="ملفات المستخدم المؤقتة (User Temp)", variable=self.chk_user_temp_var)
        chk_user_temp.pack(anchor='w', pady=5)
        
        self.chk_prefetch_var = tk.BooleanVar(value=True)
        chk_prefetch = ttk.Checkbutton(self.tab_cleanup, text="ملفات الجلب المسبق (Prefetch - قد يتطلب صلاحيات مسؤول)", variable=self.chk_prefetch_var)
        chk_prefetch.pack(anchor='w', pady=5)
        
        btn_cleanup = ttk.Button(self.tab_cleanup, text="بدء التنظيف وتوفير المساحة", command=self.start_cleanup)
        btn_cleanup.pack(pady=20, fill='x')

    def start_cleanup(self):
        if messagebox.askyesno("تأكيد", "هل أنت متأكد من حذف الملفات المؤقتة؟ لا يمكن التراجع عن هذه العملية."):
            threading.Thread(target=self._cleanup_thread, daemon=True).start()

    def _cleanup_thread(self):
        total_freed = 0
        
        paths_to_clean = []
        if self.chk_temp_var.get():
            paths_to_clean.append(r"C:\Windows\Temp")
        if self.chk_user_temp_var.get():
            paths_to_clean.append(os.environ.get('TEMP', ''))
        if self.chk_prefetch_var.get():
            paths_to_clean.append(r"C:\Windows\Prefetch")
            
        for path in paths_to_clean:
            if path and os.path.exists(path):
                self.log(f"جاري تنظيف: {path}")
                freed = self._clean_directory(path)
                total_freed += freed
                
        size_mb = total_freed / (1024 * 1024)
        self.log(f"تم الانتهاء من التنظيف. تم توفير {size_mb:.2f} MB.")
        messagebox.showinfo("نجاح", f"تم التنظيف بنجاح!\nالمساحة الموفرة: {size_mb:.2f} MB")

    def _clean_directory(self, dir_path):
        freed_space = 0
        try:
            for item in os.listdir(dir_path):
                item_path = os.path.join(dir_path, item)
                try:
                    size = os.path.getsize(item_path) if os.path.isfile(item_path) else self._get_dir_size(item_path)
                    if os.path.isfile(item_path):
                        os.remove(item_path)
                    elif os.path.isdir(item_path):
                        shutil.rmtree(item_path)
                    freed_space += size
                except Exception:
                    pass # تجاهل الملفات قيد الاستخدام
        except Exception as e:
            self.log(f"خطأ في الوصول إلى {dir_path}: {e}")
        return freed_space

    def _get_dir_size(self, path):
        """حساب حجم المجلد بطريقة أسرع باستخدام os.scandir بدلاً من os.walk"""
        total = 0
        try:
            with os.scandir(path) as it:
                for entry in it:
                    if entry.is_file(follow_symlinks=False):
                        total += entry.stat().st_size
                    elif entry.is_dir(follow_symlinks=False):
                        total += self._get_dir_size(entry.path)
        except:
            pass
        return total

    # ==========================================
    # تبويب تحليل المساحة الشامل (Analyze)
    # ==========================================
    def setup_analyze_tab(self):
        lbl = ttk.Label(self.tab_analyze, text="اختر المجلد أو البارتيشن لتحليل شامل (مساحة، أنواع ملفات، أكبر الملفات):")
        lbl.pack(anchor='w', pady=(0, 10))
        
        frame = ttk.Frame(self.tab_analyze)
        frame.pack(fill='x', pady=5)
        
        self.analyze_path_var = tk.StringVar()
        entry = ttk.Entry(frame, textvariable=self.analyze_path_var, width=50)
        entry.pack(side='left', padx=(0, 10), fill='x', expand=True)
        
        btn_browse = ttk.Button(frame, text="استعراض...", command=self.browse_analyze_path)
        btn_browse.pack(side='left')
        
        btn_analyze = ttk.Button(self.tab_analyze, text="بدء التحليل الشامل", command=self.start_analyze)
        btn_analyze.pack(pady=10, fill='x')
        
        # معلومات القرص
        self.lbl_drive_info = ttk.Label(self.tab_analyze, text="", font=('Helvetica', 10, 'bold'), foreground="blue")
        self.lbl_drive_info.pack(anchor='w', pady=5)
        
        # Notebook for results
        self.analyze_notebook = ttk.Notebook(self.tab_analyze)
        self.analyze_notebook.pack(fill='both', expand=True, pady=5)
        
        # Tab: Largest Folders
        self.tab_large_folders = ttk.Frame(self.analyze_notebook)
        self.analyze_notebook.add(self.tab_large_folders, text="أكبر المجلدات")
        self.tree_folders = ttk.Treeview(self.tab_large_folders, columns=('size', 'path'), show='headings')
        self.tree_folders.heading('size', text='الحجم')
        self.tree_folders.heading('path', text='المسار')
        self.tree_folders.column('size', width=100, anchor='center')
        self.tree_folders.column('path', width=500, anchor='w')
        self.tree_folders.pack(fill='both', expand=True)
        
        # Tab: Largest Files
        self.tab_large_files = ttk.Frame(self.analyze_notebook)
        self.analyze_notebook.add(self.tab_large_files, text="أكبر الملفات")
        self.tree_files = ttk.Treeview(self.tab_large_files, columns=('size', 'path'), show='headings')
        self.tree_files.heading('size', text='الحجم')
        self.tree_files.heading('path', text='المسار')
        self.tree_files.column('size', width=100, anchor='center')
        self.tree_files.column('path', width=500, anchor='w')
        self.tree_files.pack(fill='both', expand=True)
        
        # Tab: File Types
        self.tab_file_types = ttk.Frame(self.analyze_notebook)
        self.analyze_notebook.add(self.tab_file_types, text="أنواع الملفات")
        self.tree_types = ttk.Treeview(self.tab_file_types, columns=('type', 'size'), show='headings')
        self.tree_types.heading('type', text='النوع')
        self.tree_types.heading('size', text='الحجم الإجمالي')
        self.tree_types.column('type', width=200, anchor='w')
        self.tree_types.column('size', width=200, anchor='center')
        self.tree_types.pack(fill='both', expand=True)

    def browse_analyze_path(self):
        path = filedialog.askdirectory()
        if path:
            self.analyze_path_var.set(path)

    def start_analyze(self):
        path = self.analyze_path_var.get()
        if not path or not os.path.exists(path):
            messagebox.showerror("خطأ", "يرجى اختيار مسار صحيح.")
            return
            
        self.log(f"جاري التحليل الشامل في: {path} ... (قد يستغرق بعض الوقت)")
        self.lbl_drive_info.config(text="جاري التحليل... يرجى الانتظار")
        threading.Thread(target=self._analyze_thread, args=(path,), daemon=True).start()

    def _analyze_thread(self, path):
        # Drive info
        try:
            total, used, free = shutil.disk_usage(path)
            drive_info = f"إحصائيات القرص: الإجمالي: {total/(1024**3):.1f} GB | المستخدم: {used/(1024**3):.1f} GB | المتاح: {free/(1024**3):.1f} GB"
            self.root.after(0, lambda: self.lbl_drive_info.config(text=drive_info))
        except:
            pass

        dir_sizes = []
        file_sizes = []
        type_sizes = {k: 0 for k in FILE_TYPES.keys()}
        type_sizes['Others'] = 0

        try:
            # Scan top level dirs for folder sizes
            with os.scandir(path) as it:
                for entry in it:
                    if entry.is_dir(follow_symlinks=False):
                        try:
                            size = self._get_dir_size(entry.path)
                            dir_sizes.append((entry.path, size))
                        except PermissionError:
                            continue
                            
            # Deep scan for files and types
            for root_dir, _, files in os.walk(path):
                for f in files:
                    fp = os.path.join(root_dir, f)
                    if not os.path.islink(fp):
                        try:
                            size = os.path.getsize(fp)
                            file_sizes.append((fp, size))
                            
                            # Categorize
                            ext = os.path.splitext(f)[1].lower()
                            categorized = False
                            for cat, exts in FILE_TYPES.items():
                                if ext in exts:
                                    type_sizes[cat] += size
                                    categorized = True
                                    break
                            if not categorized:
                                type_sizes['Others'] += size
                        except:
                            continue
                            
        except Exception as e:
            self.log(f"خطأ أثناء التحليل: {e}")
            return

        dir_sizes.sort(key=lambda x: x[1], reverse=True)
        file_sizes.sort(key=lambda x: x[1], reverse=True)
        sorted_types = sorted(type_sizes.items(), key=lambda x: x[1], reverse=True)
        
        self.root.after(0, self._update_analysis_ui, dir_sizes[:15], file_sizes[:15], sorted_types)
        self.log("تم الانتهاء من التحليل الشامل.")

    def _update_analysis_ui(self, top_dirs, top_files, sorted_types):
        for tree in (self.tree_folders, self.tree_files, self.tree_types):
            for item in tree.get_children():
                tree.delete(item)
                
        def format_size(d_size):
            if d_size >= 1024**3: return f"{d_size / (1024**3):.2f} GB"
            if d_size >= 1024**2: return f"{d_size / (1024**2):.2f} MB"
            if d_size >= 1024: return f"{d_size / 1024:.2f} KB"
            return f"{d_size} B"

        for d_path, d_size in top_dirs:
            self.tree_folders.insert('', 'end', values=(format_size(d_size), d_path))
            
        for f_path, f_size in top_files:
            self.tree_files.insert('', 'end', values=(format_size(f_size), f_path))
            
        for t_name, t_size in sorted_types:
            if t_size > 0:
                self.tree_types.insert('', 'end', values=(t_name, format_size(t_size)))

    # ==========================================
    # تبويب نقل البرامج (App Mover)
    # ==========================================
    def setup_mover_tab(self):
        lbl = ttk.Label(self.tab_mover, text="نقل البرامج من قرص C إلى قرص آخر مع إنشاء ارتباط رمزي (Junction):", font=('Helvetica', 11, 'bold'))
        lbl.pack(anchor='w', pady=(0, 10))
        
        lbl_desc = ttk.Label(self.tab_mover, text="هذه الأداة تقوم بنقل مجلد البرنامج بالكامل إلى قرص آخر، ثم تخدع الويندوز بإنشاء اختصار\nوهمي في مكانه الأصلي، مما يوفر مساحة في قرص C دون أن يتعطل البرنامج.")
        lbl_desc.pack(anchor='w', pady=(0, 10))
        
        lbl_warn = ttk.Label(self.tab_mover, text="⚠️ تحذير: هذه العملية تتطلب تشغيل البرنامج كمسؤول (Run as Administrator).", foreground="red")
        lbl_warn.pack(anchor='w', pady=(0, 10))
        
        # Source
        frame_src = ttk.Frame(self.tab_mover)
        frame_src.pack(fill='x', pady=5)
        ttk.Label(frame_src, text="مسار البرنامج الأصلي (مثال: C:\\Program Files\\App):", width=45).pack(side='left')
        self.mover_src_var = tk.StringVar()
        ttk.Entry(frame_src, textvariable=self.mover_src_var).pack(side='left', fill='x', expand=True, padx=5)
        ttk.Button(frame_src, text="استعراض...", command=lambda: self.mover_src_var.set(filedialog.askdirectory())).pack(side='left')
        
        # Destination
        frame_dest = ttk.Frame(self.tab_mover)
        frame_dest.pack(fill='x', pady=5)
        ttk.Label(frame_dest, text="المسار الجديد (مثال: D:\\Apps\\App):", width=45).pack(side='left')
        self.mover_dest_var = tk.StringVar()
        ttk.Entry(frame_dest, textvariable=self.mover_dest_var).pack(side='left', fill='x', expand=True, padx=5)
        ttk.Button(frame_dest, text="استعراض...", command=lambda: self.mover_dest_var.set(filedialog.askdirectory())).pack(side='left')
        
        btn_move = ttk.Button(self.tab_mover, text="نقل البرنامج وإنشاء ارتباط", command=self.start_move_program)
        btn_move.pack(pady=20, fill='x')

    def start_move_program(self):
        src = self.mover_src_var.get()
        dest = self.mover_dest_var.get()
        
        if not src or not dest:
            messagebox.showerror("خطأ", "يرجى تحديد المسار الأصلي والمسار الجديد.")
            return
            
        if not os.path.exists(src):
            messagebox.showerror("خطأ", "المسار الأصلي غير موجود.")
            return
            
        if os.path.exists(dest) and os.listdir(dest):
            messagebox.showerror("خطأ", "المسار الجديد يجب أن يكون مجلداً فارغاً أو غير موجود بعد.")
            return
            
        if not is_admin():
            messagebox.showerror("صلاحيات مفقودة", "يرجى تشغيل البرنامج كمسؤول (Run as Administrator) لتتمكن من إنشاء الارتباط الرمزي.")
            return
            
        if messagebox.askyesno("تأكيد", f"سيتم نقل البرنامج من:\n{src}\nإلى:\n{dest}\nهل أنت متأكد؟"):
            threading.Thread(target=self._move_program_thread, args=(src, dest), daemon=True).start()

    def _move_program_thread(self, src, dest):
        self.log(f"بدء نقل البرنامج من {src} إلى {dest}...")
        try:
            # 1. Copy
            self.log("جاري نسخ الملفات... (قد يستغرق وقتاً)")
            shutil.copytree(src, dest, dirs_exist_ok=True)
            
            # 2. Delete original
            self.log("جاري حذف المجلد الأصلي...")
            shutil.rmtree(src)
            
            # 3. Create Junction
            self.log("جاري إنشاء الارتباط الرمزي (Junction)...")
            cmd = f'mklink /J "{src}" "{dest}"'
            result = subprocess.run(cmd, shell=True, capture_output=True, text=True)
            
            if result.returncode == 0:
                self.log("تم نقل البرنامج وإنشاء الارتباط بنجاح!")
                messagebox.showinfo("نجاح", "تم نقل البرنامج بنجاح. سيعمل البرنامج الآن وكأنه لا يزال في قرص C.")
            else:
                self.log(f"خطأ في إنشاء الارتباط: {result.stderr}")
                messagebox.showerror("خطأ", f"تم النقل ولكن فشل إنشاء الارتباط:\n{result.stderr}")
                
        except Exception as e:
            self.log(f"حدث خطأ أثناء النقل: {e}")
            messagebox.showerror("خطأ", f"حدث خطأ:\n{e}")

if __name__ == "__main__":
    root = tk.Tk()
    app = SystemOptimizerApp(root)
    root.mainloop()
