import argparse
from base64 import b64encode
from collections import Counter
import hashlib
from html import escape, unescape
import json
import re
from pathlib import Path
from urllib.parse import quote


# Keep TikTok at the top of the index and download catalog.
POPULAR_APPS = ('TikTok',)

# App badges from the compact jump index in PR #189 and its follow-ups.
# Use named Simple Icons logos where available and self-contained pictograms
# elsewhere. See https://shields.io/docs/logos for custom logo support.
def icon_badge(label, path, color='475569'):
    svg = (
        '<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24">'
        f'<path d="{path}" fill="none" stroke="white" stroke-width="2" '
        'stroke-linecap="round" stroke-linejoin="round"/></svg>'
    )
    logo = quote('data:image/svg+xml;base64,' + b64encode(svg.encode()).decode(), safe='')
    label = quote(label.replace('-', '--').replace('_', '__'), safe='')
    return f'{label}-{color}?style=flat-square&logo={logo}'


APP_ICON = 'M3 3h7v7H3zM14 3h7v7h-7zM3 14h7v7H3zM14 14h7v7h-7z'


APP_BADGES = {
    'tiktok': 'TikTok-%23000000.svg?style=flat-square&logo=TikTok&logoColor=white',
}

ROOT = Path(__file__).resolve().parents[2]
INDEX = '  <summary><h2>List of available apps</h2></summary>'
CATALOG = '## TikTok builds'
END_CATALOG = '<!-- end-app-catalog -->'
APK_LINK = re.compile(r'\[([^\]\n]+)\]\(\.\./\.\./releases/download/all/([\w.-]+\.apk)[ \t]*\)')
APP_HEADING = re.compile(r'^### (\[([^\]]+)\]\([^\n]*\))$', re.MULTILINE)
APP_PANEL = re.compile(
    r'^<details>\n  <summary><a name="([a-z0-9-]+)"></a><strong>([^\n]+?)</strong>[^\n]*</summary>\n\n'
    r'Original app: (\[([^\]]+)\]\([^\n]*\))$', re.MULTILINE
)
BADGE = 'https://img.shields.io/badge/Add_to-Obtainium-2D7D46'
REDIRECT = 'https://apps.obtainium.imranr.dev/redirect?r='
GENERATED_BADGE = re.compile(r' *\[!\[Add to Obtainium\]\(' + re.escape(BADGE) + r'\)\]\(' + re.escape(REDIRECT) + r'[^\s)]+\)')


# Remove known ABI tokens from asset names.
ABI = re.compile(r'-(?:arm64-v8a|armeabi-v7a|x86_64|x86)(?=-|\.apk$)')


def asset_family(filename):
    return ABI.sub('', filename)


def obtainium_url(repository, filenames):
    url = f'https://github.com/{repository}'
    family = asset_family(filenames[0])
    name = family.removesuffix('.apk')
    # Match only documented assets within this family. Obtainium then filters
    # those candidates using Android's supported ABIs.
    alternatives = '|'.join(re.escape(filename) for filename in sorted(set(filenames)))
    settings = {
        'apkFilterRegEx': '^(?:' + alternatives + ')$',
        'autoApkFilterByArch': True,
        'useLatestAssetDateAsReleaseDate': True,
        'releaseDateAsVersion': True,
        'versionDetection': False,
        'appName': name,
    }
    config = {
        'id': hashlib.sha256(f'{url}/{family}'.encode()).hexdigest()[:12],
        'url': url,
        'author': repository.split('/')[0],
        'name': name,
        'additionalSettings': json.dumps(settings, separators=(',', ':')),
        'overrideSource': 'GitHub',
        'allowIdChange': True,
    }
    payload = quote(json.dumps(config, separators=(',', ':')), safe='')
    return f'{REDIRECT}obtainium://app/{payload}'


# Recognize the maintainer's generated HTML rows as well as original Markdown.
HTML_ROW = re.compile(
    r'  <tr>\n    <td><a href="(\.\./\.\./releases/download/all/[\w.-]+\.apk)[ \t]*">([^<]+)</a></td>\n'
    r'    <td>(?:<a href="' + re.escape(REDIRECT) + r'[^"\n]+"><img src="'
    + re.escape(BADGE) + r'" alt="Add to Obtainium"></a>)?</td>\n  </tr>\n'
)
TABLE = re.compile(r'(?:^\|[^\n]*\n?)+', re.MULTILINE)
HTML_TABLE = re.compile(r'^<table>\n(.*?)^</table>', re.MULTILINE | re.DOTALL)
STANDALONE = re.compile(r'^' + APK_LINK.pattern + r'[ \t]*$', re.MULTILINE)
APK_PATH = '../../releases/download/all/'


def obtainium_badge(repository, filenames):
    return f'[![Add to Obtainium]({BADGE})]({obtainium_url(repository, filenames)})'


def render_download_line(links, repository, title=''):
    # A single wrapping list item per download block.
    # Keep one badge per asset family, after that family's architecture links.
    groups = {}
    for label, filename in links:
        groups.setdefault(asset_family(filename), []).append((label, filename))
    parts = []
    for family in groups.values():
        family.sort(key=lambda link: link[0] != 'Universal')
        downloads = ' · '.join(f'[{label}]({APK_PATH}{filename})' for label, filename in family)
        parts.append(downloads + ' ' + obtainium_badge(repository, [filename for _, filename in family]))
    prefix = f'**{title}** — ' if title else ''
    return '- ' + prefix + ' · '.join(parts)


def render_downloads(body, repository):
    # Accept the compact format as well as legacy Markdown and HTML tables.
    # Strip only our own badges; keep notes, provider headings and nested details.
    def render_compact(match):
        line = match.group(0)
        if APK_PATH not in line:
            return line
        content = GENERATED_BADGE.sub('', line[2:])
        title = ''
        if content.startswith('**'):
            title, separator, content = content[2:].partition('** — ')
            if not separator:
                raise ValueError('Unexpected download list title')
        links = []
        for part in content.split(' · '):
            link = APK_LINK.fullmatch(part)
            if not link:
                raise ValueError('Unexpected download list item: ' + part)
            links.append(link.groups())
        return render_download_line(links, repository, title)

    body = re.sub(r'^- [^\n]+$', render_compact, body, flags=re.MULTILINE)

    def render_html(match):
        rows = list(HTML_ROW.finditer(match.group(1)))
        if not rows or ''.join(row.group(0) for row in rows) != match.group(1):
            if APK_PATH in match.group(0):
                raise ValueError('Unexpected HTML download table')
            return match.group(0)
        links = [(unescape(row.group(2)), row.group(1).removeprefix(APK_PATH).strip()) for row in rows]
        return render_download_line(links, repository)

    body = HTML_TABLE.sub(render_html, body)

    def split_cells(line):
        line = line.strip()
        return [cell.strip() for cell in line.removeprefix('|').removesuffix('|').split('|')]

    def render_markdown(match):
        block = match.group(0)
        if not APK_LINK.search(block):
            return block
        header, divider, *rows = map(split_cells, GENERATED_BADGE.sub('', block).splitlines())
        # Old tables contain one or two channels, or a channel and a badge column.
        if len(header) not in (1, 2) or len(divider) != len(header):
            raise ValueError('Unexpected download table header: ' + block.splitlines()[0])
        if any(not re.fullmatch(r':?-+:?', cell) for cell in divider):
            raise ValueError('Unexpected download table separator')
        lines = []
        for column, title in enumerate(header):
            if not title:
                if any(len(row) > column and row[column] for row in rows):
                    raise ValueError('Unexpected content in badge column')
                continue
            links = []
            for row in rows:
                if len(row) > len(header):
                    raise ValueError('Unexpected download table column')
                if column >= len(row) or not row[column]:
                    continue
                link = APK_LINK.fullmatch(row[column])
                if not link:
                    raise ValueError('Unexpected download table cell: ' + row[column])
                links.append(link.groups())
            if links:
                lines.append(render_download_line(links, repository, title))
        return '\n'.join(lines) + ('\n' if block.endswith('\n') else '')

    body = TABLE.sub(render_markdown, body)
    # Legacy standalone links may already have a generated Markdown badge.
    body = re.sub(r'^\[[^\n]+$', lambda match: GENERATED_BADGE.sub('', match.group(0))
                  if APK_LINK.match(match.group(0)) else match.group(0), body, flags=re.MULTILINE)
    group = re.compile(STANDALONE.pattern + r'(?:\n[ \t]*\n' + STANDALONE.pattern + r')*', re.MULTILINE)
    body = group.sub(lambda match: render_download_line(STANDALONE.findall(match.group(0)), repository), body)
    # Adjacent channel list items form a single compact Markdown list.
    return re.sub(r'(^- [^\n]*' + re.escape(APK_PATH) + r'[^\n]*)\n\n(?=- [^\n]*'
                  + re.escape(APK_PATH) + r')', r'\1\n', body, flags=re.MULTILINE)


BACK_TO_INDEX = '[↑ Back to app index](#app-index)'
PROVIDER = re.compile(
    r'^(?:#### (\[([^\]\n]+?):?\]\([^\n]+\))|\*\*(\[([^\]\n]+?):?\]\([^\n]+\))\*\*)$',
    re.MULTILINE,
)
# Generated provider panels never contain another details block; existing
# legacy/Lite panels are kept at their original nesting level.
PROVIDER_PANEL = re.compile(
    r'^<details>\n  <summary><strong>[^\n]+</strong></summary>\n\n'
    r'(\*\*\[[^\n]+\*\*\n(?:(?!^</?details\b)[\s\S])*?)\n\n</details>$', re.MULTILINE
)


def render_providers(body):
    # Unwrap our own panels before counting so regeneration and adding a new
    # provider both work. Plain bold provider links are also accepted.
    body = PROVIDER_PANEL.sub(r'\1', body)
    starts, ends = [], []
    depth = 0
    offset = 0
    for line in body.splitlines(keepends=True):
        if line.startswith('<details'):
            if depth == 0:
                ends.append(offset)
            depth += 1
        elif line.strip() == '</details>':
            depth -= 1
        elif depth == 0 and (match := PROVIDER.fullmatch(line.rstrip('\n'))):
            starts.append((offset, match.group(2) or match.group(4)))
            ends.append(offset)
        offset += len(line)
    if depth != 0:
        raise ValueError('Unbalanced details in app body')
    if len(starts) > 1:
        # Process backwards to keep the original offsets valid.
        for start, name in reversed(starts):
            end = next((position for position in ends if position > start), len(body))
            content = body[start:end].strip()
            content = PROVIDER.sub(lambda m: '**' + (m.group(1) or m.group(3)) + '**', content)
            panel = ('<details>\n  <summary><strong>' + escape(name) + '</strong></summary>\n\n'
                     + content + '\n\n</details>')
            body = body[:start] + panel + ('\n\n' if end < len(body) else '') + body[end:]
    body = PROVIDER.sub(lambda m: '**' + (m.group(1) or m.group(3)) + '**', body)
    return body, len(starts)


def app_anchor(name):
    return name.lower().replace(' ', '-').replace('.', '-')


def read_app_sections(catalog):
    panels = list(APP_PANEL.finditer(catalog))
    if panels:
        heading = catalog[:panels[0].start()].strip().removesuffix('---').strip()
        apps = []
        for i, panel in enumerate(panels):
            end = panels[i + 1].start() if i + 1 < len(panels) else len(catalog)
            body = catalog[panel.end():end].strip()
            if not body.endswith('\n</details>'):
                raise ValueError('Missing app panel closing tag: ' + panel.group(1))
            apps.append((panel.group(4).rstrip(':'), panel.group(3), body.removesuffix('\n</details>').strip()))
        return heading, apps

    heading, *sections = re.split(r'^---[ \t]*$', catalog, flags=re.MULTILINE)
    apps = []
    for section in sections:
        section = section.strip()
        if not section:
            continue
        heading = APP_HEADING.match(section)
        if not heading or APK_PATH not in section:
            raise ValueError('Unexpected app section: ' + section.splitlines()[0])
        body = APP_HEADING.sub(lambda match: '#' + match.group(0), section[heading.end():]).strip()
        apps.append((heading.group(2).rstrip(':'), heading.group(1), body))
    return heading.strip(), apps


def generate_readme(readme, repository):
    # Keep introductory text and credits intact.
    index_start = readme.index(INDEX) + len(INDEX)
    catalog_start = readme.index(CATALOG, index_start)
    index_end = readme.rindex('</details>', index_start, catalog_start)
    catalog_end = readme.index(END_CATALOG, catalog_start)
    heading, apps = read_app_sections(readme[catalog_start:catalog_end])
    priority = {name.casefold(): position for position, name in enumerate(POPULAR_APPS)}
    apps.sort(key=lambda app: (priority.get(app[0].casefold(), len(priority)), app[0].casefold()))

    popular, other, panels = [], [], []
    letters = {}
    anchors = set()
    for name, original, body in apps:
        anchor = app_anchor(name)
        if not re.fullmatch(r'[a-z0-9-]+', anchor) or anchor in anchors or APK_PATH not in body:
            raise ValueError('Unexpected or duplicate app anchor: ' + anchor)
        anchors.add(anchor)
        badge = APP_BADGES.get(anchor)
        if badge is None:
            badge = icon_badge(name, APP_ICON)
        (popular if name.casefold() in priority else other).append(
            f'[![{name}](https://img.shields.io/badge/{badge})](#{anchor})'
        )
        if name.casefold() not in priority:
            letter = name[0].upper() if name[0].isalpha() else '0–9'
            letters.setdefault(letter, anchor)
        body = body.removesuffix('\n\n' + BACK_TO_INDEX).strip()
        body, provider_count = render_providers(render_downloads(body, repository))
        suffix = f' · {provider_count} providers' if provider_count > 1 else ''
        if provider_count == 0 and '<summary>Outdated patches</summary>' in body:
            suffix = ' · Outdated patches only'
        panels.append('\n'.join((
            '<details>',
            f'  <summary><a name="{anchor}"></a><strong>{escape(name)}</strong>{suffix}</summary>', '',
            'Original app: ' + original, '',
            body, '', BACK_TO_INDEX, '', '</details>',
        )))

    index = [
        f'**Jump to an app** ({len(apps)} downloadable apps)',
        '**Popular:**\n\n' + '\n'.join(popular),
    ]
    if letters:
        index.append('**Browse A–Z:** ' + ' · '.join(
            f'[{letter}](#{anchor})' for letter, anchor in letters.items()))
    if other:
        index.append(f'**All other app icons (A–Z) · {len(other)}:**\n\n' + '\n'.join(other))
    index.append('**Help:** [FAQ](docs/Frequently%20Asked%20Questions.md)')
    index.extend((
        '**Quick start:** Download the stable HushFeed TikTok APK below.',
        'Use the Add to Obtainium badge to track stable builds automatically.',
    ))
    intro = readme[:index_start].replace('<details>\n' + INDEX, '<details open>\n' + INDEX)
    if '<a name="app-index"></a>' not in intro:
        intro = intro.replace('<details open>\n' + INDEX, '<a name="app-index"></a>\n\n<details open>\n' + INDEX)
    intro += '\n\n' + '\n\n'.join(index) + '\n\n' + readme[index_end:catalog_start]
    catalog = heading + '\n\n' + '\n\n'.join(panels)
    result = intro + catalog + '\n\n' + readme[catalog_end:]
    # Check that every download path survives the layout conversion exactly once
    # per original occurrence (including any repeated asset names).
    paths = re.compile(re.escape(APK_PATH) + r'[\w.-]+\.apk')
    if Counter(paths.findall(readme)) != Counter(paths.findall(result)):
        raise ValueError('Download paths changed while generating the catalog')
    return result


def main():
    parser = argparse.ArgumentParser(description='Refresh the README app catalog and Obtainium badges.')
    parser.add_argument('--repository', default='Safuez/Patched-TikTok')
    parser.add_argument('--input', type=Path, default=ROOT / 'README.md')
    destination = parser.add_mutually_exclusive_group()
    destination.add_argument('--output', type=Path)
    destination.add_argument('--check', action='store_true', help='Fail if the input README needs regeneration.')
    args = parser.parse_args()
    if not re.fullmatch(r'[\w.-]+/[\w.-]+', args.repository):
        parser.error('--repository must be OWNER/REPO')
    original = args.input.read_text(encoding='utf-8')
    result = generate_readme(original, args.repository)
    if args.check:
        if result != original:
            parser.exit(1, 'README needs regeneration.\n')
    elif args.output:
        args.output.write_text(result, encoding='utf-8')
    else:
        print(result, end='')


if __name__ == '__main__':
    main()
