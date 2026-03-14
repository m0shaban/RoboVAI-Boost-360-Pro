import os
import sys

sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from core.auth import CONFIG_FILE, load_config, save_config
from core.licensing import (
    apply_license_key,
    check_license_status,
    generate_license_key,
    get_machine_id,
)


def run_tests():
    print("--- Testing Licensing System ---\n")
    
    # 1. Machine ID
    mid1 = get_machine_id()
    mid2 = get_machine_id()
    print(f"Machine ID: {mid1}")
    assert mid1 == mid2, "Machine ID should be consistent"
    print("✅ Machine ID is consistent.")
    
    # 2. Trial Logic
    # Reset config for clean test
    config_path = str(CONFIG_FILE)
    if os.path.exists(config_path):
        os.remove(config_path)
        
    status = check_license_status()
    print(f"\nInitial Status (Fresh Install): {status['message']}")
    assert status['mode'] == 'trial', "Fresh install should be trial"
    assert status['is_active'] == True, "Trial should be active"
    print("✅ Trial activated correctly.")
    
    # Simulate expired trial
    config = load_config()
    config['trial_start_date'] = "2020-01-01"
    save_config(config)
    
    status = check_license_status()
    print(f"Status (Expired Trial): {status['message']}")
    assert status['mode'] == 'expired', "Expired trial should switch mode to expired"
    assert status['is_active'] == False, "Expired trial shouldn't be active"
    print("✅ Trial expiration handled correctly.")
    
    # 3. Activation Logic
    print("\n--- Testing Activation ---")
    valid_key = generate_license_key(mid1, "Pro", 365)
    print(f"Generated Key: {valid_key}")
    
    success, msg = apply_license_key(valid_key)
    print(f"Apply Key Result: {success} - {msg}")
    assert success == True, "Valid key should apply"
    
    status = check_license_status()
    print(f"Status After Activation: {status['message']}")
    assert status['mode'] == 'licensed', "Should be licensed now"
    assert status['is_active'] == True, "Should be active"
    print("✅ Activation handled correctly.")
    
    # 4. Invalid Machine ID
    invalid_key = generate_license_key("FAKE_ID", "Pro", 365)
    success, msg = apply_license_key(invalid_key)
    print(f"\nApply Invalid Key (Wrong PC): {success} - {msg}")
    assert success == False, "Key for another PC should fail"
    print("✅ Invalid Machine ID blocked.")
    
    print("\n🎉 ALL TESTS PASSED!")

if __name__ == "__main__":
    run_tests()
