"""Minimal SD read helpers adapted from Ounce2NX. See LICENSE.Ounce2NX."""
import os
import shutil
import tempfile


class CardError(Exception):
    pass


class Card:
    def read(self, path):
        """A small file's bytes, None if there is none."""
        if self.size(path) is None:
            return None
        d = tempfile.mkdtemp(prefix="o2n-card-")
        try:
            local = os.path.join(d, "file")
            self.get(path, local)
            with open(local, "rb") as f:
                return f.read()
        finally:
            shutil.rmtree(d, ignore_errors=True)
