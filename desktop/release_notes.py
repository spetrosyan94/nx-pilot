"""Render the exact version section for a GitHub release."""
from pathlib import Path
import re
import sys


def notes(tag, repository):
    if not re.fullmatch(r'v?\d+\.\d+(?:\.\d+)?', tag):
        raise ValueError('Expected a version tag')
    version = tag.removeprefix('v')
    client = Path('desktop/client.py').read_text(encoding='utf8')
    if f"VERSION = '{version}'" not in client.splitlines():
        raise ValueError('Tag does not match Desktop version')
    changelog = Path('CHANGELOG.md').read_text(encoding='utf8')
    sections = re.split(r'^## ', changelog, flags=re.M)[1:]
    matches = [s.partition('\n')[2].strip() for s in sections if s.splitlines()[0].strip() == version]
    if len(matches) != 1 or not matches[0]:
        raise ValueError('Expected one nonempty changelog section')
    base = f'https://github.com/{repository}/blob/{tag}/'
    return re.sub(r'\]\((?!(?:[a-z]+:|#|/))', '](' + base, matches[0])


if __name__ == '__main__':
    print(notes(*sys.argv[1:]))
