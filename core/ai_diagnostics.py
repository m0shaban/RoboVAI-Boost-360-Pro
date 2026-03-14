"""
AI System Health Diagnostics - RoboVAI
Offline AI advisor that collects system metrics and generates smart tips.
No API keys needed - uses rule-based intelligence with weighted scoring.
"""
import os
import shutil
import platform
import psutil
import subprocess
from datetime import datetime
from pathlib import Path
from core.utils import format_size, get_available_drives, get_dir_size

# ===== Data Collection =====

def collect_system_info():
    """Collect comprehensive system information."""
    info = {}
    
    # OS Info
    info['os'] = platform.system()
    info['os_version'] = platform.version()
    info['os_release'] = platform.release()
    info['architecture'] = platform.machine()
    info['hostname'] = platform.node()
    
    # CPU
    try:
        info['cpu_name'] = platform.processor()
        info['cpu_cores_physical'] = psutil.cpu_count(logical=False)
        info['cpu_cores_logical'] = psutil.cpu_count(logical=True)
        info['cpu_usage_percent'] = psutil.cpu_percent(interval=1)
    except:
        info['cpu_usage_percent'] = 0
    
    # RAM
    try:
        ram = psutil.virtual_memory()
        info['ram_total'] = ram.total
        info['ram_used'] = ram.used
        info['ram_available'] = ram.available
        info['ram_percent'] = ram.percent
    except:
        info['ram_percent'] = 0
    
    # Disk per drive
    info['drives'] = []
    for drive in get_available_drives():
        try:
            usage = shutil.disk_usage(drive)
            info['drives'].append({
                'letter': drive,
                'total': usage.total,
                'used': usage.used,
                'free': usage.free,
                'percent_used': round((usage.used / usage.total) * 100, 1)
            })
        except:
            pass
    
    # Temp files size
    temp_paths = [
        os.environ.get('TEMP', ''),
        r"C:\Windows\Temp"
    ]
    total_temp = 0
    for tp in temp_paths:
        if tp and os.path.exists(tp):
            total_temp += get_dir_size(tp)
    info['temp_files_size'] = total_temp
    
    # Boot time
    try:
        boot_time = datetime.fromtimestamp(psutil.boot_time())
        uptime = datetime.now() - boot_time
        info['boot_time'] = boot_time.strftime("%Y-%m-%d %H:%M")
        info['uptime_hours'] = round(uptime.total_seconds() / 3600, 1)
    except:
        info['uptime_hours'] = 0
    
    # Running processes count
    try:
        info['process_count'] = len(psutil.pids())
    except:
        info['process_count'] = 0
    
    # Battery (laptops only)
    try:
        battery = psutil.sensors_battery()
        if battery is not None:
            info['battery_percent'] = round(battery.percent, 1)
            info['battery_plugged'] = battery.power_plugged
        else:
            info['battery_percent'] = None
            info['battery_plugged'] = None
    except (AttributeError, Exception):
        info['battery_percent'] = None
        info['battery_plugged'] = None

    # Internet connectivity via ping (5-second timeout, won't hang)
    try:
        result = subprocess.run(
            ["ping", "-n", "1", "-w", "3000", "8.8.8.8"],
            capture_output=True, text=True,
            timeout=5, creationflags=0x08000000  # CREATE_NO_WINDOW on Windows
        )
        output = result.stdout + result.returncode.__str__()
        info['internet_connected'] = result.returncode == 0
    except subprocess.TimeoutExpired:
        info['internet_connected'] = False
    except Exception:
        info['internet_connected'] = False

    # Temperatures (hardware-dependent, often unavailable on Windows)
    try:
        if hasattr(psutil, "sensors_temperatures"):
            temps = psutil.sensors_temperatures()
            info['temperatures'] = temps if temps else None
        else:
            info['temperatures'] = None
    except Exception:
        info['temperatures'] = None

    return info

# ===== AI Analysis Engine =====

def analyze_system(info):
    """
    Analyze collected system info and produce a health score (0-100)
    plus a list of findings and recommendations.
    """
    score = 100
    findings = []    # (severity, title, detail, recommendation)
    # severity: "critical", "warning", "info", "good"
    
    # --- RAM Analysis ---
    ram_pct = info.get('ram_percent', 0)
    if ram_pct > 90:
        score -= 25
        findings.append(("critical", "ذاكرة الوصول العشوائي (RAM) ممتلئة تقريباً",
                         f"الاستخدام الحالي: {ram_pct}%",
                         "أغلق البرامج غير الضرورية فوراً. فكر في زيادة الرام إذا كانت هذه المشكلة متكررة."))
    elif ram_pct > 75:
        score -= 10
        findings.append(("warning", "استخدام الرام مرتفع",
                         f"الاستخدام الحالي: {ram_pct}%",
                         "راقب البرامج المفتوحة وأغلق المتصفحات بالتبويبات الكثيرة."))
    else:
        findings.append(("good", "الرام في حالة جيدة",
                         f"الاستخدام الحالي: {ram_pct}%", ""))
    
    # --- CPU Analysis ---
    cpu_pct = info.get('cpu_usage_percent', 0)
    if cpu_pct > 90:
        score -= 20
        findings.append(("critical", "المعالج (CPU) تحت ضغط شديد",
                         f"الاستخدام الحالي: {cpu_pct}%",
                         "افحص مدير المهام (Task Manager) لمعرفة البرنامج المستهلك وأغلقه."))
    elif cpu_pct > 60:
        score -= 5
        findings.append(("warning", "استخدام المعالج متوسط-مرتفع",
                         f"الاستخدام الحالي: {cpu_pct}%",
                         "هذا طبيعي إذا كنت تشغل برامج ثقيلة. راقب الوضع."))
    else:
        findings.append(("good", "المعالج في حالة ممتازة",
                         f"الاستخدام الحالي: {cpu_pct}%", ""))
    
    # --- Disk Analysis ---
    for drive in info.get('drives', []):
        pct = drive['percent_used']
        letter = drive['letter']
        free_gb = drive['free'] / (1024**3)
        
        if pct > 95:
            score -= 20
            findings.append(("critical", f"القرص {letter} ممتلئ تقريباً!",
                             f"المساحة المتبقية: {free_gb:.1f} GB ({100-pct:.1f}% فقط)",
                             f"احذف ملفات غير ضرورية أو انقل البرامج من {letter} باستخدام أداة نقل البرامج."))
        elif pct > 85:
            score -= 10
            findings.append(("warning", f"مساحة القرص {letter} منخفضة",
                             f"المساحة المتبقية: {free_gb:.1f} GB ({100-pct:.1f}%)",
                             "فكر في تنظيف الملفات المؤقتة أو نقل الملفات الكبيرة."))
        elif pct > 70:
            score -= 3
            findings.append(("info", f"القرص {letter} مستخدم بشكل معتدل",
                             f"المستخدم: {pct}% | المتاح: {free_gb:.1f} GB", ""))
        else:
            findings.append(("good", f"القرص {letter} في حالة ممتازة",
                             f"المتاح: {free_gb:.1f} GB", ""))
    
    # --- Temp Files ---
    temp_mb = info.get('temp_files_size', 0) / (1024**2)
    if temp_mb > 500:
        score -= 10
        findings.append(("warning", "حجم الملفات المؤقتة كبير جداً",
                         f"الحجم: {temp_mb:.0f} MB",
                         "استخدم أداة التنظيف (Cleanup) لتوفير هذه المساحة فوراً."))
    elif temp_mb > 100:
        score -= 3
        findings.append(("info", "يوجد ملفات مؤقتة يمكن تنظيفها",
                         f"الحجم: {temp_mb:.0f} MB",
                         "يمكنك تنظيفها من تبويب التنظيف."))
    else:
        findings.append(("good", "الملفات المؤقتة قليلة", f"{temp_mb:.0f} MB", ""))
    
    # --- Uptime ---
    uptime_h = info.get('uptime_hours', 0)
    if uptime_h > 72:
        score -= 5
        findings.append(("warning", "الجهاز يعمل منذ فترة طويلة بدون إعادة تشغيل",
                         f"وقت التشغيل: {uptime_h:.0f} ساعة",
                         "إعادة تشغيل الجهاز تحسن الأداء وتحرر الذاكرة."))
    
    # --- Process Count ---
    proc_count = info.get('process_count', 0)
    if proc_count > 250:
        score -= 5
        findings.append(("warning", "عدد العمليات في الخلفية كبير",
                         f"العمليات الحالية: {proc_count}",
                         "أغلق البرامج غير المستخدمة. فكر في تعطيل برامج بدء التشغيل غير الضرورية."))
    
    # --- Battery ---
    bat = info.get('battery_percent')
    if bat is not None:
        plugged = info.get('battery_plugged', False)
        if bat < 20 and not plugged:
            score -= 5
            findings.append(("critical", "البطارية منخفضة جداً!",
                             f"مستوى البطارية: {bat}% (غير متصل بالشاحن)",
                             "قم بتوصيل الشاحن فوراً لتجنب إيقاف التشغيل المفاجئ."))
        elif bat > 0:
             findings.append(("info", "مستوى البطارية", f"{bat}% ({'متصل بالشاحن' if plugged else 'على البطارية'})", ""))

    # --- Internet Connectivity ---
    connected = info.get('internet_connected')
    if connected is False:
        score -= 5
        findings.append(("warning", "لا يوجد اتصال بالإنترنت",
                         "تعذر الوصول إلى خوادم DNS الأساسية.",
                         "تحقق من إعدادات الشبكة أو كابل الإنترنت الخاص بك."))
    elif connected is True:
        findings.append(("good", "الاتصال بالإنترنت مستقر", "أنت متصل بالشبكة بنجاح.", ""))

    # Clamp score
    score = max(0, min(100, score))
    
    return score, findings

# ===== Report Generation =====

def generate_health_report(info, score, findings):
    """Generate a formatted text report."""
    
    # Health grade
    if score >= 90: grade, grade_color = "ممتاز 🟢", "green"
    elif score >= 70: grade, grade_color = "جيد 🟡", "yellow"
    elif score >= 50: grade, grade_color = "متوسط 🟠", "orange"
    else: grade, grade_color = "ضعيف 🔴", "red"
    
    report = f"{'='*50}\n"
    report += f"   تقرير صحة النظام - RoboVAI AI Diagnostics\n"
    report += f"   التاريخ: {datetime.now().strftime('%Y-%m-%d %H:%M')}\n"
    report += f"{'='*50}\n\n"
    
    report += f"   النتيجة الإجمالية: {score}/100 ({grade})\n\n"
    
    # System Summary
    report += f"--- معلومات النظام ---\n"
    report += f"  نظام التشغيل: {info.get('os', '')} {info.get('os_release', '')} ({info.get('architecture', '')})\n"
    report += f"  المعالج: {info.get('cpu_name', 'N/A')}\n"
    report += f"  الأنوية: {info.get('cpu_cores_physical', '?')} فيزيائية / {info.get('cpu_cores_logical', '?')} منطقية\n"
    report += f"  الرام: {format_size(info.get('ram_total', 0))}\n"
    report += f"  وقت التشغيل: {info.get('uptime_hours', 0):.0f} ساعة\n"
    report += f"  العمليات النشطة: {info.get('process_count', 0)}\n"
    
    if info.get('internet_connected'):
         report += f"  الإنترنت: متصل 🌐\n"
    else:
         report += f"  الإنترنت: غير متصل ❌\n"
         
    bat = info.get('battery_percent')
    if bat is not None:
         status = "🔌 متصل" if info.get('battery_plugged') else "🔋 بطارية"
         report += f"  البطارية: {bat}% ({status})\n"
         
    report += "\n"
    
    # Drives
    report += f"--- حالة الأقراص ---\n"
    for d in info.get('drives', []):
        bar_len = 20
        filled = int(bar_len * d['percent_used'] / 100)
        bar = "█" * filled + "░" * (bar_len - filled)
        report += f"  {d['letter']}  [{bar}] {d['percent_used']}% (متاح: {format_size(d['free'])})\n"
    report += "\n"
    
    # Findings
    severity_icons = {"critical": "🔴", "warning": "🟡", "info": "🔵", "good": "🟢"}
    
    report += f"--- التشخيص والنصائح ---\n"
    for sev, title, detail, rec in findings:
        icon = severity_icons.get(sev, "⚪")
        report += f"\n  {icon} {title}\n"
        report += f"     {detail}\n"
        if rec:
            report += f"     💡 النصيحة: {rec}\n"
    
    report += f"\n{'='*50}\n"
    report += f"   Powered by RoboVAI.tech | @robovainova_bot\n"
    report += f"{'='*50}\n"
    
    return report, grade_color
