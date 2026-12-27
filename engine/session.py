"""Per-server artboard state. Disk is authoritative, including external edits."""
import json
import os
from collections import OrderedDict
from pathlib import Path
from threading import RLock

from .model import Graph

ROOT = Path(__file__).resolve().parents[1]
ICONS = ROOT / 'icons'


class ArtboardSession:
    def __init__(self, path):
        self.path = Path(path)
        self._source = self._graph = None
        self._candidate = None
        self._images = OrderedDict()
        self._lock = RLock()
        self._assets = {}

    @staticmethod
    def _check_icons(graph):
        # Includes icons pruned behind overlays during expansion.
        for name in graph.icon_names:
            if not (ICONS / (name+'.png')).is_file():
                raise ValueError('unknown icon '+name)

    def __call__(self):
        with self._lock:
            source = self.path.read_bytes()
            if source != self._source:
                graph = Graph(json.loads(source.decode('utf-8-sig')))
                self._source, self._graph = source, graph
                self._candidate = None
            else:
                self._check_icons(self._graph)
            return self._graph

    def candidate(self, base, operations):
        """Reuse one preview only for the identical ordered JSON on the same snapshot."""
        key = json.dumps(operations, ensure_ascii=False, separators=(',', ':'), allow_nan=False)
        with self._lock:
            if self._graph is not base or len(key)>512*1024:
                return base.patched(operations)
            if self._candidate and self._candidate[0]==key:
                graph = self._candidate[1]
                self._check_icons(graph)
                return graph
            graph = base.patched(operations)
            self._candidate = key, graph
            return graph

    def adopt(self, source, graph):
        with self._lock:
            self._source, self._graph = source, graph
            self._candidate = None

    def preview(self, page, renderer):
        with self._lock:
            g = self()
            if page not in g.layers:
                raise ValueError('unknown page')
            # Reuse unaffected pages across revisions. A renderer restart clears
            # this small in-memory cache; no images are trusted from project files.
            names = {a.icon for a in g.layers[page].values() if a.kind=='icon'}
            if any(a.kind=='select' for a in g.layers[page].values()):
                names.add('chevron-down')
            assets = [ICONS / (name+'.png') for name in sorted(names)]
            fonts = Path(os.environ.get('WINDIR','C:/Windows'))/'Fonts'
            assets.extend(Path(os.environ.get('PROTO_FONT_'+weight,fonts/file))
                          for weight,file in [('REGULAR','msyh.ttc'),('BOLD','msyhbd.ttc')])
            stamps = []
            for asset in assets:
                stat = asset.stat()
                stamp = (stat.st_size, stat.st_mtime_ns)
                if self._assets.get(asset,stamp)!=stamp:
                    if asset.parent == ICONS:
                        renderer.glyph.cache_clear()
                    else:
                        renderer.fonts.cache_clear()
                self._assets[asset] = stamp
                stamps.append((asset,stamp))
            key = page, g.fingerprint(page), tuple(stamps)
            if key not in self._images:
                self._images[key] = renderer.render_png(g,page)
                while len(self._images)>8 or (len(self._images)>1 and
                       sum(map(len,self._images.values()))>16*1024*1024):
                    self._images.popitem(last=False)
            self._images.move_to_end(key)
            return self._images[key]
