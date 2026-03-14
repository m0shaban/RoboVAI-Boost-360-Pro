import hashlib
import hmac
import base64
import json
import uuid
import winreg
from datetime import datetime, timedelta
from .auth import load_config, save_config

# A secret key used to sign the license. In a real application, 
# this would be obfuscated to make reverse engineering harder.
SECRET_KEY = b"RoboVAI_Boost_360_Super_Secret_Key_2026!"

def get_machine_id():
    """Generates a unique hardware identifier for the current Windows machine."""
    try:
        # Try to get Windows MachineGuid from registry
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Microsoft\Cryptography", 0, winreg.KEY_READ | winreg.KEY_WOW64_64KEY) as key:
            machine_guid = winreg.QueryValueEx(key, "MachineGuid")[0]
            
        # Combine with MAC address (UUID) for better uniqueness
        mac_addr = str(uuid.getnode())
        
        # Hash them together
        raw_id = f"{machine_guid}_{mac_addr}".encode('utf-8')
        return hashlib.sha256(raw_id).hexdigest()[:16].upper()
    except Exception:
        # Fallback if registry access fails
        mac_addr = str(uuid.getnode())
        return hashlib.sha256(mac_addr.encode('utf-8')).hexdigest()[:16].upper()

def generate_license_key(machine_id, plan_name, days_valid):
    """
    Generates a cryptographically signed license key.
    This function is primarily for the Admin generator tool.
    """
    expiry_date = (datetime.now() + timedelta(days=days_valid)).strftime("%Y-%m-%d")
    
    payload = {
        "m": machine_id,
        "p": plan_name,
        "e": expiry_date,
        "g": datetime.now().strftime("%Y-%m-%d") # generation date
    }
    
    # 1. Serialize payload to JSON and encode to base64
    payload_json_b64 = base64.urlsafe_b64encode(json.dumps(payload).encode('utf-8')).decode('ascii').rstrip("=")
    
    # 2. Create HMAC signature
    signature = hmac.new(SECRET_KEY, payload_json_b64.encode('utf-8'), hashlib.sha256).digest()
    signature_b64 = base64.urlsafe_b64encode(signature).decode('ascii').rstrip("=")
    
    # 3. Combine them
    license_key = f"{payload_json_b64}.{signature_b64}"
    return license_key

def parse_and_verify_key(license_key):
    """
    Verifies the signature of the key and returns the payload if valid.
    Does NOT check machine ID or expiry here, just mathematical validity.
    Returns (is_valid, payload_dict_or_error_msg).
    """
    if not license_key or "." not in license_key:
        return False, "C" # Invalid key format
        
    parts = license_key.split(".")
    if len(parts) != 2:
        return False, "C"
        
    payload_b64, signature_b64 = parts[0], parts[1]
    
    # Re-calculate signature
    expected_signature = hmac.new(SECRET_KEY, payload_b64.encode('utf-8'), hashlib.sha256).digest()
    expected_signature_b64 = base64.urlsafe_b64encode(expected_signature).decode('ascii').rstrip("=")
    
    if not hmac.compare_digest(signature_b64, expected_signature_b64):
        return False, "M" # Signature mismatch
        
    # Decode payload
    try:
        # Add padding back if needed
        padding = 4 - (len(payload_b64) % 4)
        if padding != 4:
            payload_b64 += "=" * padding
            
        payload_json = base64.urlsafe_b64decode(payload_b64).decode('utf-8')
        payload = json.loads(payload_json)
        return True, payload
    except Exception:
        return False, "C" # Corrupted payload

def check_license_status():
    """
    Checks the overall status of the application license.
    Returns a dict with status details:
    {
        'is_active': bool,       # Can they use the app?
        'mode': 'trial' | 'licensed' | 'expired',
        'plan': 'Trial' | 'Basic' | 'Pro' | 'Ultimate' | 'None',
        'days_left': int,
        'message': str,
        'machine_id': str
    }
    """
    config = load_config()
    current_machine_id = get_machine_id()
    
    status = {
        'is_active': False,
        'mode': 'expired',
        'plan': 'None',
        'days_left': 0,
        'message': 'النسخة غير مفعلة',
        'machine_id': current_machine_id
    }
    
    # 1. Check Full License First
    license_key = config.get('license_key')
    if license_key:
        is_valid, payload = parse_and_verify_key(license_key)
        if is_valid and isinstance(payload, dict):
            # Verify Machine ID
            if payload.get('m') == current_machine_id:
                # Verify Expiry
                expiry_str = payload.get('e')
                try:
                    expiry_date = datetime.strptime(expiry_str, "%Y-%m-%d")
                    now = datetime.now()
                    
                    if expiry_date > now:
                        days_left = (expiry_date - now).days
                        status.update({
                            'is_active': True,
                            'mode': 'licensed',
                            'plan': payload.get('p', 'Unknown'),
                            'days_left': days_left,
                            'message': f"مفعل - {payload.get('p', 'Unknown')} (متبقي {days_left} يوم)"
                        })
                        return status
                    else:
                        status['message'] = 'انتهت صلاحية التفعيل'
                except Exception:
                    status['message'] = 'خطأ في تاريخ الصلاحية'
            else:
                status['message'] = 'الكود غير صالح لهذا الجهاز'
        else:
            status['message'] = 'كود التفعيل غير صحيح أو تالف'
            
    # 2. Check Trial Status if not fully licensed
    trial_start_str = config.get('trial_start_date')
    if not trial_start_str:
        # First time running, start trial
        trial_start_str = datetime.now().strftime("%Y-%m-%d")
        config['trial_start_date'] = trial_start_str
        save_config(config)
        
    try:
        trial_start = datetime.strptime(trial_start_str, "%Y-%m-%d")
        now = datetime.now()
        trial_end = trial_start + timedelta(days=14)
        
        if now < trial_end:
            days_left = (trial_end - now).days
            status.update({
                'is_active': True,
                'mode': 'trial',
                'plan': 'تجريبي (Trial)',
                'days_left': days_left,
                'message': f"نسخة تجريبية (متبقي {days_left} يوم)"
            })
        else:
            status['message'] = 'انتهت الفترة التجريبية. يرجى التفعيل.'
    except Exception:
        status['message'] = 'خطأ في الفترة التجريبية'
        
    return status

def apply_license_key(key):
    """
    Validates and saves the license key to config.
    Returns (success, message).
    """
    is_valid, result = parse_and_verify_key(key)
    
    if not is_valid:
        if result == "M":
            return False, "توقيع الكود غير مطابق، الكود مزيف."
        return False, "صيغة الكود غير صحيحة."
        
    payload = result
    
    # Check Hardware
    current_machine_id = get_machine_id()
    if payload.get('m') != current_machine_id:
        return False, "هذا الكود مخصص لجهاز آخر."
        
    # Check Expiry
    expiry_str = payload.get('e')
    try:
        expiry_date = datetime.strptime(expiry_str, "%Y-%m-%d")
        if expiry_date < datetime.now():
            return False, "هذا الكود منتهي الصلاحية."
    except Exception:
        return False, "تاريخ الكود غير صالح."
        
    # Valid! Save it.
    config = load_config()
    config['license_key'] = key
    save_config(config)
    
    plan_name = payload.get('p', 'Unknown')
    return True, f"تم التفعيل بنجاح! الباقة: {plan_name}"
