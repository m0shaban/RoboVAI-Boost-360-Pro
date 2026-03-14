import requests
import os

os.makedirs('E:/apps/organizer/assets', exist_ok=True)

urls = {
    "Cairo-Bold.ttf": "https://raw.githubusercontent.com/googlefonts/cairo/master/fonts/ttf/Cairo-Bold.ttf",
    "Cairo-Regular.ttf": "https://raw.githubusercontent.com/googlefonts/cairo/master/fonts/ttf/Cairo-Regular.ttf"
}

for name, url in urls.items():
    print(f"Downloading {name}...")
    try:
        r = requests.get(url, timeout=10)
        r.raise_for_status()
        with open(f"E:/apps/organizer/assets/{name}", "wb") as f:
            f.write(r.content)
        print(f"Saved {name}.")
    except Exception as e:
        print(f"Failed {name}: {e}")
