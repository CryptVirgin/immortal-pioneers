"""
Embed all local portrait images into the HTML as base64 data URIs.
Resizes to 800px wide and compresses to JPEG quality 85 for reasonable file size.
Also downloads and embeds the Wikimedia images so EVERYTHING is self-contained.
"""
import base64, io, re, os, urllib.request
from PIL import Image

HTML_PATH = os.path.join(os.path.dirname(__file__), "immortal_pioneers.html")
IMG_DIR = os.path.dirname(__file__)
WIDTH = 800
JPEG_QUALITY = 85

def compress_image(img_bytes):
    img = Image.open(io.BytesIO(img_bytes))
    if img.mode == 'RGBA':
        bg = Image.new('RGB', img.size, (14, 14, 24))
        bg.paste(img, mask=img.split()[3])
        img = bg
    elif img.mode != 'RGB':
        img = img.convert('RGB')
    ratio = WIDTH / img.width
    new_h = int(img.height * ratio)
    img = img.resize((WIDTH, new_h), Image.LANCZOS)
    buf = io.BytesIO()
    img.save(buf, format='JPEG', quality=JPEG_QUALITY, optimize=True)
    return buf.getvalue()

def to_data_uri(jpeg_bytes):
    b64 = base64.b64encode(jpeg_bytes).decode('ascii')
    return f"data:image/jpeg;base64,{b64}"

with open(HTML_PATH, 'r', encoding='utf-8') as f:
    html = f.read()

pattern = re.compile(r'src="([^"]+?\.(?:png|jpg))"')
matches = pattern.findall(html)
unique_srcs = list(dict.fromkeys(matches))

print(f"Found {len(unique_srcs)} image sources to embed:")
total_b64_size = 0

for src in unique_srcs:
    print(f"  Processing: {src} ...", end=" ", flush=True)
    try:
        if src.startswith("http"):
            req = urllib.request.Request(src, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=15) as resp:
                raw = resp.read()
        else:
            local_path = os.path.join(IMG_DIR, src)
            with open(local_path, 'rb') as f:
                raw = f.read()

        jpeg = compress_image(raw)
        data_uri = to_data_uri(jpeg)
        html = html.replace(f'src="{src}"', f'src="{data_uri}"')
        size_kb = len(data_uri) // 1024
        total_b64_size += size_kb
        print(f"OK ({len(raw)//1024}KB -> {size_kb}KB base64)")
    except Exception as e:
        print(f"FAILED: {e}")

out_path = HTML_PATH.replace(".html", "_eternal.html")
with open(out_path, 'w', encoding='utf-8') as f:
    f.write(html)

total_mb = total_b64_size / 1024
print(f"\nTotal embedded image data: {total_mb:.1f} MB")
print(f"Saved to: {out_path}")
