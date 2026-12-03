#!/usr/bin/env python3
"""Build the manual APEXlang import diagram (SVG, optional PNG)."""
import argparse
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
INK, RED, TEAL, MUTED = '#172b3a', '#b43b32', '#087e8b', '#526572'

class Diagram:
    def __init__(self, width, height, title, subtitle):
        self.width, self.height = width, height
        self.parts = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-labelledby="title desc">',
            f'<title id="title">{escape(title)}</title><desc id="desc">{escape(subtitle)}</desc>',
            '<defs><marker id="arrow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="8" markerHeight="8" orient="auto-start-reverse"><path d="M0 0 L10 5 L0 10 Z" fill="#087e8b"/></marker></defs>',
            f'<rect width="{width}" height="{height}" fill="white"/>']
        self.text(35, 43, title, 30, INK, True)
        self.text(35, 76, subtitle, 18, MUTED)

    def text(self, x, y, value, size=18, color=INK, bold=False, anchor='start'):
        self.parts.append(f'<text x="{x}" y="{y}" font-family="Arial, sans-serif" font-size="{size}" font-weight="{700 if bold else 400}" text-anchor="{anchor}" fill="{color}">{escape(value)}</text>')

    def box(self, x, y, w, h, title, lines=(), fill='#f3f8fa', stroke='#c3d2db', dashed=False, size=18):
        dash = ' stroke-dasharray="8 6"' if dashed else ''
        self.parts.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="12" fill="{fill}" stroke="{stroke}" stroke-width="2"{dash}/>')
        self.text(x + 18, y + 31, title, size + 2, INK, True)
        for i, line in enumerate(lines): self.text(x + 18, y + 61 + i * 25, line, size, MUTED)

    def arrow(self, points, label=None, lx=0, ly=0, dashed=False):
        dash = ' stroke-dasharray="7 5"' if dashed else ''
        self.parts.append(f'<polyline points="{points}" fill="none" stroke="{TEAL}" stroke-width="2.5" marker-end="url(#arrow)"{dash}/>')
        if label: self.text(lx, ly, label, 17, TEAL)

    def finish(self): return ('\n'.join(self.parts) + '\n</svg>\n').encode('utf-8')


def apexlang():
    d = Diagram(1640, 465, 'LiveLaps manual application import', 'Workshop participants use App Builder to import the APEXlang ZIP; Lab 1 has already created the database model.')
    cards = [
        (30, 235, 'Download package', ['l3apex/files/', 'APEXapps.zip', 'Keep the ZIP intact']),
        (360, 235, 'Open App Builder', ['Open stack apex_url', 'Workspace: LIVELAPS', 'Developer: SIMUSER']),
        (690, 235, 'Import', ['App Builder > Import', 'Upload APEXapps.zip', 'REST enable if prompted']),
        (1020, 235, 'Install application', ['Select parsing schema', 'Choose unused app ID', 'Import Application']),
        (1350, 250, 'Run and customize', ['Run Application; sign in', 'Filters / desktop / mobile', 'App Builder CSS / SQL'])]
    for x,w,title,lines in cards: d.box(x,160,w,175,title,lines,size=17)
    for x in (265,595,925,1255): d.arrow(f'{x},245 {x+95},245')
    d.text(35, 395, 'The application includes its CSS and icons. A first-time workspace user changes their APEX password on login.', 18, MUTED)
    d.text(35, 433, 'Database tables are deployed in Lab 1; the application ZIP supplies the APEX definition and static files.', 18, MUTED)
    return d.finish()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--png', action='store_true', help='also refresh PNGs; requires resvg-py 0.5.0')
    parser.add_argument('--check', action='store_true', help='check generated SVG sources without changing files')
    args = parser.parse_args()
    for relative, content in [('l3apex/images/apexlang-workflow.svg', apexlang())]:
        path = ROOT / relative
        if args.check:
            if not path.exists() or path.read_bytes() != content: raise SystemExit('Stale diagram: ' + relative)
        else:
            path.write_bytes(content)
            if args.png:
                import resvg_py
                path.with_suffix('.png').write_bytes(resvg_py.svg_to_bytes(svg_string=content.decode('utf-8'), font_family='Arial'))
        print(('Checked ' if args.check else 'Built ') + relative)

if __name__ == '__main__': main()
