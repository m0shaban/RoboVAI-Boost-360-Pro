import urllib.request
import os

urls = {
    "Cairo-Bold.ttf": "https://raw.githubusercontent.com/googlefonts/cairo/master/fonts/ttf/Cairo-Bold.ttf",
    "Cairo-Regular.ttf": "https://raw.githubusercontent.com/googlefonts/cairo/master/fonts/ttf/Cairo-Regular.ttf"
}

os.makedirs(r"E:\apps\organizer\assets", exist_ok=True)

for name, url in urls.items():
    dest = rf"E:\apps\organizer\assets\{name}"
    print(f"Downloading {name}...")
    urllib.request.urlretrieve(url, dest)
    print(f"Saved to {dest}")
