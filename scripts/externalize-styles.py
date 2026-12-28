#!/usr/bin/env python3
"""Move inline styles into /assets/style.css.

nginx sends `Content-Security-Policy: default-src 'self'`, so browsers ignore every style="..." attribute and
<style> block. This runs as the last build step, for every page: each distinct style becomes a class whose rule is kept
in a generated block at the end of style.css, and a <style> block becomes assets/css/<page>.css.
Running it again changes nothing.
"""
import hashlib
import re
import sys
from pathlib import Path

START = '/* externalize-styles.py: generated, do not edit below */'
SCRIPT = re.compile(r'(<script\b.*?</script>)', re.S | re.I)
TAG = re.compile(r'<[a-zA-Z][^<>]*?\sstyle="[^"]*"[^<>]*>')
STYLE_ATTR = re.compile(r'\sstyle="([^"]*)"')
CLASS_ATTR = re.compile(r'(\sclass=")([^"]*)(")')
# The idea pages were written for a white page; the site is dark.
THEME = {'#eee': 'var(--border)', '#222': 'var(--text)', '#007bff': 'var(--accent)'}
STYLE_BLOCK = re.compile(r'<style\b[^>]*>(.*?)</style>', re.S | re.I)


def themed(css):
    return re.sub(r'#(?:eee|222|007bff)\b', lambda m: THEME[m[0]], css)


def normal(css):
    parts = [p.strip() for p in css.replace('&quot;', '"').split(';')]
    return themed(';'.join(re.sub(r'\s*:\s*', ':', p, count=1) for p in parts if p))


def convert(html, page, rules):
    """Returns the new html and the text of its <style> blocks ('' if none)."""
    blocks = []

    def tag(match):
        text = match.group(0)
        css = normal(STYLE_ATTR.search(text).group(1))
        text = STYLE_ATTR.sub('', text, count=1)
        if not css:
            return text
        name = 'sx-' + hashlib.sha1(css.encode()).hexdigest()[:8]
        rules[name] = css
        if CLASS_ATTR.search(text):
            return CLASS_ATTR.sub(lambda m: f'{m[1]}{(m[2] + " " + name).strip()}{m[3]}', text, count=1)
        return re.sub(r'^(<[a-zA-Z][\w-]*)', rf'\1 class="{name}"', text)

    def block(match):
        blocks.append(themed(match.group(1).strip()))
        return f'<link rel="stylesheet" href="/assets/css/{page}.css">' if len(blocks) == 1 else ''

    out = []
    for part in SCRIPT.split(html):
        if not SCRIPT.fullmatch(part):
            part = TAG.sub(tag, STYLE_BLOCK.sub(block, part))
        out.append(part)
    return ''.join(out), '\n'.join(blocks)


def read_rules(css):
    return dict(re.findall(r'^\.(sx-[0-9a-f]{8})\.\1\.\1 \{ (.*) \}$', css.partition(START)[2], re.M))


def main(site):
    sheet = site / 'assets/style.css'
    css = sheet.read_text(encoding='utf-8')
    rules = read_rules(css)
    pages, changed = {}, 0
    for path in sorted([site / 'index.html', *site.glob('posts/*.html'), *site.glob('ideas/**/*.html')]):
        page = '-'.join(path.relative_to(site).with_suffix('').parts)
        old = path.read_text(encoding='utf-8')
        new, blocks = convert(old, page, rules)
        if blocks:
            (site / 'assets/css').mkdir(exist_ok=True)
            (site / f'assets/css/{page}.css').write_text(blocks + '\n', encoding='utf-8')
        pages[path] = (old, new)
    if rules:
        lines = [f'.{n}.{n}.{n} {{ {rules[n]} }}' for n in sorted(rules)]
        new_css = '\n'.join([css.partition(START)[0].rstrip(), '', START, *lines]) + '\n'
        if new_css != css:
            sheet.write_text(new_css, encoding='utf-8')
            css = new_css
    # The version in the link follows the content, so browsers and Cloudflare never serve an old style.css.
    link = f'/assets/style.css?v={hashlib.sha1(css.encode()).hexdigest()[:8]}"'
    for path, (old, new) in pages.items():
        new = re.sub(r'/assets/style\.css(?:\?v=\w+)?"', link, new)
        if new != old:
            path.write_text(new, encoding='utf-8')
            changed += 1
    print(f'Styles: {len(rules)} rules, {changed} pages changed')


if __name__ == '__main__':
    main(Path(sys.argv[1] if len(sys.argv) > 1 else '/var/www/guoliangchen.com'))
