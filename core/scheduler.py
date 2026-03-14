import subprocess
from core.utils import is_admin

def schedule_task(task_name, script_path, schedule_type="WEEKLY", day="SUN", time="03:00", log_callback=None):
    """
    Schedule a Windows Task using schtasks.
    schedule_type: DAILY, WEEKLY, MONTHLY
    day: MON, TUE, WED, THU, FRI, SAT, SUN (for WEEKLY)
    time: HH:MM format
    """
    if not is_admin():
        return False, "يتطلب تشغيل البرنامج كمسؤول لإنشاء مهمة مجدولة."

    cmd = (
        f'schtasks /Create /TN "{task_name}" '
        f'/TR "python \\"{script_path}\\"" '
        f'/SC {schedule_type} '
        f'/ST {time} '
        f'/F'
    )
    
    if schedule_type == "WEEKLY":
        cmd += f' /D {day}'

    if log_callback:
        log_callback(f"Creating scheduled task: {task_name}")
        log_callback(f"Command: {cmd}")

    result = subprocess.run(cmd, shell=True, capture_output=True, text=True)
    
    if result.returncode == 0:
        if log_callback:
            log_callback(f"Task '{task_name}' created successfully.")
        return True, f"تم إنشاء المهمة المجدولة '{task_name}' بنجاح."
    else:
        if log_callback:
            log_callback(f"Failed: {result.stderr}")
        return False, f"فشل إنشاء المهمة: {result.stderr}"

def delete_task(task_name, log_callback=None):
    """Delete a scheduled task."""
    cmd = f'schtasks /Delete /TN "{task_name}" /F'
    result = subprocess.run(cmd, shell=True, capture_output=True, text=True)
    
    if result.returncode == 0:
        if log_callback: log_callback(f"Task '{task_name}' deleted.")
        return True, f"تم حذف المهمة '{task_name}'."
    else:
        if log_callback: log_callback(f"Failed: {result.stderr}")
        return False, f"فشل حذف المهمة: {result.stderr}"

def check_task_exists(task_name):
    """Check if a Windows scheduled task already exists."""
    cmd = f'schtasks /Query /TN "{task_name}" /FO CSV'
    result = subprocess.run(cmd, shell=True, capture_output=True, text=True)
    return result.returncode == 0
