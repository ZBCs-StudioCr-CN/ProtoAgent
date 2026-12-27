"""Offline review bundles and versioned, data-only feedback for artboards."""
from __future__ import annotations

import json
import subprocess
from pathlib import Path
from typing import Literal

from pydantic import Field, model_validator
from jsonpointer import resolve_pointer

from .model import Key, Strict, atomic, label_pointer
from .session import ROOT


class Location(Strict):
    page: Key
    node: str = Field(min_length=1, max_length=1100)


class Change(Location):
    before: str = Field(max_length=800)
    after: str = Field(min_length=1, max_length=800)

    @model_validator(mode='after')
    def single_line(self):
        value = self.after
        if not value.strip() or value.startswith(('~','$','=')) or value.splitlines()!=[value]:
            raise ValueError('expected plain single-line text')
        return self


class Note(Strict):
    page: Key
    node: str | None = Field(default=None, max_length=1100)
    body: str = Field(min_length=1, max_length=1500)


class Feedback(Strict):
    kind: Literal['protoagent.review/1']
    revision: str
    changes: list[Change] = Field(max_length=250)
    notes: list[Note] = Field(max_length=250)


def editable(g, page, name, atom):
    if atom.kind not in ('text','button','check') or not atom.label:
        return None
    path = label_pointer(g,page,name)
    # A token reference is not a literal label and cannot be replaced as one.
    if path and resolve_pointer(g.raw,path,None)==atom.label:
        return path
    return None


def proposal(g, feedback, *, session=None):
    """Reconstruct pointers from the current graph, never from client input."""
    review = Feedback.model_validate(feedback)
    if review.revision != g.rev:
        raise ValueError('revision conflict: export a fresh review')
    for note in review.notes:
        if (not note.body.strip() or note.page not in g.layers or
                (note.node is not None and note.node not in g.layers[note.page])):
            raise ValueError('unknown review target or blank note')

    changes = {}
    for entry in review.changes:
        atom = g.layers.get(entry.page,{}).get(entry.node)
        if not atom or atom.label != entry.before:
            raise ValueError('unknown review target or changed text')
        path = editable(g,entry.page,entry.node,atom)
        if not path or path in changes or entry.before==entry.after:
            raise ValueError('invalid or duplicate text edit')
        changes[path] = entry
    ops = []
    for path,entry in changes.items():
        ops.extend([dict(op='test',path=path,value=entry.before),
                    dict(op='replace',path=path,value=entry.after)])
    result = dict(expected=g.rev,operations=ops,affected=[],nodes=[],flows=[],
                  notes=[n.model_dump() for n in review.notes])
    if not ops:
        return result
    candidate = session.candidate(g,ops) if session else g.patched(ops)
    result['affected'] = g.diff(candidate)['affected']
    result['after'] = candidate.rev
    for page in result['affected']:
        old, new = g.layers[page], candidate.layers[page]
        if list(old)!=list(new):
            raise ValueError('label parameter also changes structure')
        for name,atom in old.items():
            other = new[name]
            if atom == other:
                continue
            entry = changes.get(editable(g,page,name,atom))
            if not entry or atom.model_copy(update={'label':entry.after})!=other:
                raise ValueError('label parameter also changes a non-text field')
            result['nodes'].append(dict(page=page,node=name))
    affected = set(result['affected'])
    result['flows'] = [k for k,v in g.model.flows.items() if affected.intersection(v)]
    return result


def review_data(g):
    data = g.dev()
    # The offline player simulates event controls. It never calls business actions.
    data.pop('flows',None)
    data['events'] = {key:key for key in data['events']}
    fields = {}
    for page, atoms in data['pages'].items():
        for item in atoms:
            name = item['id']
            pointer = editable(g,page,name,g.layers[page][name])
            if pointer:
                # Opaque indices link instances without shipping project internals.
                item['field'] = fields.setdefault(pointer,len(fields))
    data.update(name=g.model.name,revision=g.rev,order=g.order,
                titles={k:p.title for k,p in g.model.pages.items()})
    return data


def build_review(g, target: Path):
    data = review_data(g)
    built = subprocess.run(['node','studio/review.mjs'], cwd=ROOT, capture_output=True,
                           input=json.dumps(data,ensure_ascii=False,separators=(',',':')),
                           encoding='utf-8',timeout=120)
    if built.returncode:
        raise ValueError(built.stderr[:1500])
    atomic(target,built.stdout)
    return target
