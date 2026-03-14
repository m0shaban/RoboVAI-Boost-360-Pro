from PIL import Image
import os

png_path = "robovai boost.png"
ico_path = "icon.ico"

print(f"Converting {png_path} to {ico_path}...")

try:
    img = Image.open(png_path)
    # Ensure it's square and has an alpha channel
    img = img.convert("RGBA")
    
    # Save as ICO with multiple sizes for best Windows compatibility
    img.save(ico_path, format="ICO", sizes=[(256, 256), (128, 128), (64, 64), (32, 32), (16, 16)])
    print("Conversion successful!")
except Exception as e:
    print(f"Error during conversion: {e}")
