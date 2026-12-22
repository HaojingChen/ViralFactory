#!/bin/sh
# Download the display fonts the explainer styles use (all SIL Open Font License 1.1).
# They are large, so they are fetched once instead of shipped. Missing fonts fall back to Noto.
set -e
cd "$(dirname "$0")"
if [ ! -f SmileySans-Oblique.ttf ]; then   # 得意黑 Smiley Sans, https://github.com/atelier-anchor/smiley-sans
  curl -fsSL -o smiley.zip https://github.com/atelier-anchor/smiley-sans/releases/download/v2.0.1/smiley-sans-v2.0.1.zip
  python3 -c "import zipfile; z=zipfile.ZipFile('smiley.zip'); [open('SmileySans-Oblique.ttf','wb').write(z.read(n)) for n in z.namelist() if n.endswith('SmileySans-Oblique.ttf')]"
  curl -fsSL -o OFL-SmileySans.txt https://raw.githubusercontent.com/atelier-anchor/smiley-sans/main/LICENSE
  rm -f smiley.zip
fi
if [ ! -f LXGWWenKai-Medium.ttf ]; then    # 霞鹜文楷 LXGW WenKai, https://github.com/lxgw/LxgwWenKai
  curl -fsSL -o LXGWWenKai-Medium.ttf https://github.com/lxgw/LxgwWenKai/releases/download/v1.530/LXGWWenKai-Medium.ttf
  curl -fsSL -o OFL-LXGWWenKai.txt https://raw.githubusercontent.com/lxgw/LxgwWenKai/main/OFL.txt
fi
for f in mashanzheng/MaShanZheng-Regular zcoolkuaile/ZCOOLKuaiLe-Regular zcoolqingkehuangyou/ZCOOLQingKeHuangYou-Regular \
         pacifico/Pacifico-Regular bebasneue/BebasNeue-Regular longcang/LongCang-Regular vt323/VT323-Regular \
         courierprime/CourierPrime-Regular courierprime/CourierPrime-Bold; do
  name=$(basename "$f")                    # 马善政毛笔楷书, 站酷快乐体, 站酷庆科黄油体, Pacifico, Bebas Neue, 龙藏体, VT323, Courier Prime (Google Fonts' copies)
  if [ ! -f "$name.ttf" ]; then
    curl -fsSL -o "$name.ttf" "https://github.com/google/fonts/raw/main/ofl/$f.ttf"
    curl -fsSL -o "OFL-${name%-*}.txt" "https://github.com/google/fonts/raw/main/ofl/$(dirname "$f")/OFL.txt"
  fi
done
px=fusion-pixel-12px-proportional-zh_hans.ttf.woff2
if [ ! -f "$px" ]; then                    # 缝合像素 Fusion Pixel (the pixel theme), https://github.com/TakWolf/fusion-pixel-font
  curl -fsSL -o pixel.zip https://github.com/TakWolf/fusion-pixel-font/releases/download/2026.11.10/fusion-pixel-font-12px-proportional-ttf.woff2-v2026.11.10.zip
  python3 -c "import zipfile; z=zipfile.ZipFile('pixel.zip'); open('$px','wb').write(z.read('$px'))"
  curl -fsSL -o OFL-FusionPixel.txt https://raw.githubusercontent.com/TakWolf/fusion-pixel-font/master/LICENSE-OFL
  rm -f pixel.zip
fi
ls -la
