"""Use immutable URLs so GitHub cannot mix old and new cached graphics."""

import re
import sys
from pathlib import Path

BASE = 'https://raw.githubusercontent.com/masonhare/masonhare/'
FILES = ('atlas.svg', 'vortex.svg', 'activity.svg', 'streak.svg', 'radar.svg', 'code.svg', 'history.svg')


def update(text, sha):
    if not re.fullmatch('[0-9a-f]{40}', sha):
        raise ValueError('Expected full commit ID')
    for name in FILES:
        pattern = (r'(?:(?<=\()|(?<=src="))(?:\./|' + re.escape(BASE)
                   + r'(?:main|[0-9a-f]{40})/)' + re.escape(name) + r'(?=[ ")])')
        text, changes = re.subn(pattern, BASE + sha + '/' + name, text)
        if changes != 1:
            raise ValueError(f'Expected one README link for {name}')
    return text


if __name__ == '__main__':
    readme = Path('README.md')
    text = readme.read_text(encoding='utf-8')
    readme.write_text(update(text, sys.argv[1]), encoding='utf-8')
