from PIL import Image, ImageDraw

def create_robovai_icon():
    # Create a 256x256 image with transparent background
    img = Image.new('RGBA', (256, 256), color=(0, 0, 0, 0))
    d = ImageDraw.Draw(img)

    # Draw a colored circle as background
    d.ellipse([10, 10, 246, 246], fill=(46, 204, 113)) # Emerald Green

    # Draw a stylized "R" for RoboVAI
    d.rectangle([80, 60, 110, 190], fill=(255, 255, 255)) # vertical stem
    d.rectangle([110, 60, 160, 90], fill=(255, 255, 255)) # top bar
    d.rectangle([150, 60, 180, 130], fill=(255, 255, 255)) # right loop
    d.rectangle([110, 110, 160, 140], fill=(255, 255, 255)) # middle bar
    d.polygon([(110, 130), (140, 130), (180, 190), (145, 190)], fill=(255, 255, 255)) # leg

    # Save as ICO with multiple sizes for Windows
    img.save('icon.ico', format='ICO', sizes=[(256, 256), (128, 128), (64, 64), (32, 32), (16, 16)])
    print("icon.ico created successfully!")

if __name__ == "__main__":
    create_robovai_icon()
