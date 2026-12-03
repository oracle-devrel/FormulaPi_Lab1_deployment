#!/usr/bin/env python3
"""Optional large 3D models: pinned upstream revision, verified before installation."""
import hashlib
from pathlib import Path
import urllib.request

ASSETS = [{'path': 'web/static/images/F1RB16B_v44.glb', 'url': 'https://raw.githubusercontent.com/jlowe000/FormulaPi_Lab1_deployment/bfcd3bb6d1738c1cf9ae0bf4df0b1a4ffdcfbf32/l2dataingest/scripts/web/static/images/F1RB16B_v44.glb', 'sha256': '0093f6e0facbebba10f060517a66c57338858181892d11a7d1f9b51b05281862'}, {'path': 'web/static/images/F1RB16B_v44.usdz', 'url': 'https://raw.githubusercontent.com/jlowe000/FormulaPi_Lab1_deployment/bfcd3bb6d1738c1cf9ae0bf4df0b1a4ffdcfbf32/l2dataingest/scripts/web/static/images/F1RB16B_v44.usdz', 'sha256': '5e79145512b749ee836c37e41f5fc371c4d5939a0717373ddf2a9f4069e5bacf'}, {'path': 'web/static/images/RB_18_Max_v05.glb', 'url': 'https://raw.githubusercontent.com/jlowe000/FormulaPi_Lab1_deployment/bfcd3bb6d1738c1cf9ae0bf4df0b1a4ffdcfbf32/l2dataingest/scripts/web/static/images/RB_18_Max_v05.glb', 'sha256': '1cd745170b3550d424eb3d44a12bca71ac85ae98ddee0cc57a1ca3f71c569cd5'}, {'path': 'web/static/images/RB_18_Max_v05.usdz', 'url': 'https://raw.githubusercontent.com/jlowe000/FormulaPi_Lab1_deployment/bfcd3bb6d1738c1cf9ae0bf4df0b1a4ffdcfbf32/l2dataingest/scripts/web/static/images/RB_18_Max_v05.usdz', 'sha256': '9b041e472fdeb13d81322784dd1ab596db4b50647fe396f98a7f1eda89121c57'}]

def main():
    root = Path(__file__).resolve().parents[1]
    for asset in ASSETS:
        target = root / asset['path']
        if target.exists() and hashlib.sha256(target.read_bytes()).hexdigest() == asset['sha256']:
            continue
        with urllib.request.urlopen(asset['url'], timeout=120) as response:
            data = response.read()
        if hashlib.sha256(data).hexdigest() != asset['sha256']:
            raise SystemExit('Checksum mismatch: ' + asset['path'])
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
        print('Installed', asset['path'])

if __name__ == '__main__':
    main()
