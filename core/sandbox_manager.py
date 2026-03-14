import os
import xml.etree.ElementTree as ET
import subprocess

def create_wsb_file(output_path, vgpu="Disable", networking="Disable", mapped_folders=None):
    """
    Generates a .wsb configuration file for Windows Sandbox.
    
    vgpu: 'Enable' or 'Disable'
    networking: 'Enable' or 'Disable'
    mapped_folders: List of dicts, e.g., [{'HostFolder': 'C:\\test', 'ReadOnly': 'true'}]
    """
    root = ET.Element("Configuration")
    
    # vGPU
    vgpu_el = ET.SubElement(root, "VGpu")
    vgpu_el.text = vgpu
    
    # Networking
    net_el = ET.SubElement(root, "Networking")
    net_el.text = networking
    
    # Mapped Folders
    if mapped_folders:
        mapped_el = ET.SubElement(root, "MappedFolders")
        for folder in mapped_folders:
            folder_el = ET.SubElement(mapped_el, "MappedFolder")
            
            host_el = ET.SubElement(folder_el, "HostFolder")
            host_el.text = folder.get('HostFolder', '')
            
            ro_el = ET.SubElement(folder_el, "ReadOnly")
            ro_el.text = folder.get('ReadOnly', 'true').lower()
            
    # Pretty write XML string
    xml_str = ET.tostring(root, encoding="utf-8", method="xml")
    
    with open(output_path, 'wb') as f:
        f.write(xml_str)
        
    return output_path

def launch_sandbox(wsb_path):
    """Launches the given WSB file using the system handler."""
    if not os.path.exists(wsb_path):
        return False, "ملف التكوين غير موجود."
    
    try:
        # Start detached process
        os.startfile(wsb_path)
        return True, "تم تشغيل بيئة Sandbox بنجاح."
    except Exception as e:
        return False, f"فشل تشغيل Sandbox: {str(e)}"
