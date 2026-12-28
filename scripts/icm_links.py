from fnmatch import fnmatch
from importlib import import_module
import os
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / '_tools'))
links = import_module('links')

SKIPPED = links.SKIP | {name for flag, name in zip(sys.argv, sys.argv[1:]) if flag == '--skip'}


class Tree(Path):
    def rglob(self, pattern, **_):
        for folder, below, names in os.walk(self):
            below[:] = [name for name in below if not name.startswith('.') and name not in SKIPPED]
            yield from (Tree(folder, name) for name in names if fnmatch(name, pattern))


links.Path = Tree
links.main()
