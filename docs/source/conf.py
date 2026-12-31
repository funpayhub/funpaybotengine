# Configuration file for the Sphinx documentation builder.
#
# For the full list of built-in configuration values, see the documentation:
# https://www.sphinx-doc.org/en/master/usage/configuration.html

# -- Project information -----------------------------------------------------
# https://www.sphinx-doc.org/en/master/usage/configuration.html#project-information
from __future__ import annotations


project = 'funpaybotengine'
copyright = '2026, qvvonk'
author = 'qvvonk'
release = '0.11.0'

# -- General configuration ---------------------------------------------------
# https://www.sphinx-doc.org/en/master/usage/configuration.html#general-configuration

extensions = ['sphinx.ext.autodoc', 'sphinx_design', 'sphinx_iconify', 'sphinx_contributors']

templates_path = ['_templates']
exclude_patterns = []

language = 'ru'

# -- Options for HTML output -------------------------------------------------
# https://www.sphinx-doc.org/en/master/usage/configuration.html#options-for-html-output

html_static_path = ['_static']
html_css_files = [
    'css/fonts.css',
    'css/signatures.css',
    'css/colors.css',
    'css/code.css',
    'css/contributors.css',
    'css/player.css',
]
html_title = f'{project} {release}'
html_js_files = ['/titlebar.js', 'js/player.js']


# --- Theme ---
html_theme = 'shibuya'
html_theme_options = {
    'accent_color': 'blue',
    'light_logo': '_static/svg/title-light.svg',
    'dark_logo': '_static/svg/title-dark.svg',
}


# --- custom ---
import re
import ast
import inspect
import textwrap
import importlib
from typing import Any
from html import escape
from pathlib import Path

from sphinx import addnodes
from docutils import nodes
from sphinx.util import logging
from sphinx.application import Sphinx
from sphinx.util.typing import restify
from docutils.parsers.rst import directives
from sphinx.util.docutils import SphinxDirective
from funpaybotengine.methods import FunPayMethod
from funpaybotengine.dispatching.events import Event


autodoc_preserve_defaults = True


def show_source_value(
    app: Sphinx,
    domain: str,
    objtype: str,
    contentnode: addnodes.desc_content,
) -> None:
    if domain != 'py' or objtype != 'attribute' or contentnode.parent is None:
        return
    for sig in contentnode.parent.findall(addnodes.desc_signature):
        value = sig.children[-1] if sig.children else None
        if (
            not sig.get('module')
            or not isinstance(value, addnodes.desc_annotation)
            or not value.astext().strip().startswith('=')
        ):
            continue
        *path, name = sig['fullname'].split('.')
        obj: Any = importlib.import_module(sig['module'])
        for part in path:
            obj = getattr(obj, part)
        cls: type | None = next((c for c in getattr(obj, '__mro__', ()) if name in vars(c)), None)
        if cls is None or not issubclass(cls, FunPayMethod):
            continue
        try:
            source = textwrap.dedent(inspect.getsource(cls))
        except (OSError, TypeError):
            continue
        class_def = ast.parse(source).body[0]
        if not isinstance(class_def, ast.ClassDef):
            continue
        for node in class_def.body:
            targets: list[ast.expr]
            if isinstance(node, ast.Assign):
                targets = node.targets
            elif isinstance(node, ast.AnnAssign):
                targets = [node.target]
            else:
                continue
            if node.value and any(isinstance(t, ast.Name) and t.id == name for t in targets):
                value[-1] = nodes.Text(ast.get_source_segment(source, node.value) or '')


def link_generic_bases(app: Sphinx, name: str, obj: Any, options: Any, bases: list[Any]) -> None:
    for i, base in enumerate(bases):
        if not isinstance(base, type) or not issubclass(base, (FunPayMethod, Event)):
            continue
        meta = base.__pydantic_generic_metadata__
        if issubclass(base, Event) and not meta['origin']:
            continue
        origin = meta['origin'] or base
        package = origin.__module__.rpartition('.')[0]
        link = f':class:`~{package}.{origin.__name__}`'
        args = ', '.join(restify(arg, 'smart') for arg in meta['args'])
        bases[i] = rf'{link}\ [{args}]' if args else link


class PySource(SphinxDirective):
    """Show the source code of a class or function."""

    required_arguments = 1

    def run(self) -> list[nodes.Node]:
        module, name = self.arguments[0].rsplit('.', 1)
        obj = getattr(importlib.import_module(module), name)
        self.env.note_dependency(inspect.getfile(obj))
        code = inspect.getsource(obj)
        return [nodes.literal_block(code, code, language='python')]


class Animation(SphinxDirective):
    """Write an animated SVG into the page, so that ``player.js`` can control it.

    The argument is the path to the SVG, ``:narrow:`` is the path to its version for narrow screens.
    The paths work like in ``image``. Both versions must have the same steps and the same
    ``data-step-time``.
    """

    required_arguments = 1
    option_spec = {
        'alt': directives.unchanged_required,
        'narrow': directives.unchanged_required,
    }

    def read_svg(self, path: str) -> str:
        """Return the code of the SVG or an empty string if the file doesn't exist."""
        name, file = self.env.relfn2path(path)
        self.env.note_dependency(name)
        if not Path(file).is_file():
            self.warn(f'animation file not found: {path}')
            return ''
        svg = Path(file).read_text('utf-8')
        if 'data-step-time="' not in svg:
            self.warn(f'animation has no data-step-time: {path}')
        return svg

    def warn(self, message: str) -> None:
        logging.getLogger('animation').warning(message, location=self.get_location())

    def wrap(self, svg: str, css_class: str = '') -> str:
        """Return the SVG inside a shadow root, which keeps its styles and ids apart from the page."""
        alt = escape(self.options.get('alt', ''))
        return (
            f'<div class="{css_class}" role="img" aria-label="{alt}">'
            f'<template shadowrootmode="open">{svg}</template></div>'
        )

    def run(self) -> list[nodes.Node]:
        path = self.arguments[0]
        svg = self.read_svg(path)
        narrow = self.read_svg(self.options['narrow']) if 'narrow' in self.options else ''
        if not svg:
            return []

        if narrow:
            steps = 'data-step-time=".*?"|<step .*?>'
            if re.findall(steps, svg) != re.findall(steps, narrow):
                self.warn(f'versions of {path} have different steps or data-step-time')
            # player.css uses these classes to hide the version that is not needed now.
            html = self.wrap(svg, 'player-wide') + self.wrap(narrow, 'player-narrow')
        else:
            html = self.wrap(svg)
        return [nodes.raw('', f'<div data-player>{html}</div>', format='html')]


def setup(app: Sphinx) -> None:
    app.connect('object-description-transform', show_source_value)
    app.connect('autodoc-process-bases', link_generic_bases)
    app.add_directive('pysource', PySource)
    app.add_directive('animation', Animation)
