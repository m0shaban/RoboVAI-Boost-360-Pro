import PyInstaller.__main__
import os

print("Starting custom PyInstaller build...")
PyInstaller.__main__.run([
    'main.py',
    '--noconfirm',
    '--onedir',
    '--windowed',
    '--icon=icon.ico',
    '--name=RoboVAI_Organizer',
    '--add-data=assets;assets/',
    '--add-data=locales;locales/'
])
print("Build complete!")
