# Configuration file for the Sphinx documentation builder.
#
# For the full list of built-in configuration values, see the documentation:
# https://www.sphinx-doc.org/en/master/usage/configuration.html

# -- Project information -----------------------------------------------------
# https://www.sphinx-doc.org/en/master/usage/configuration.html#project-information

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
html_css_files = ['signatures.css', 'colors.css', 'images.css', 'contributors.css']
html_title = f'{project} {release}'
html_js_files = ['/titlebar.js']


# --- Theme ---
html_theme = 'shibuya'
html_theme_options = {
    'light_logo': '_static/title-light.svg',
    'dark_logo': '_static/title-dark.svg',
}


# --- custom ---
import ast
import importlib
import inspect
import textwrap
from typing import Any

from docutils import nodes
from sphinx import addnodes
from sphinx.application import Sphinx
from sphinx.util.docutils import SphinxDirective
from funpaybotengine.methods import FunPayMethod
from funpaybotengine.dispatching.events import Event
from sphinx.util.typing import restify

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
        cls: type | None = next(
            (c for c in getattr(obj, '__mro__', ()) if name in vars(c)), None
        )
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


def link_generic_bases(
    app: Sphinx, name: str, obj: Any, options: Any, bases: list[Any]
) -> None:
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


def setup(app: Sphinx) -> None:
    app.connect('object-description-transform', show_source_value)
    app.connect('autodoc-process-bases', link_generic_bases)
    app.add_directive('pysource', PySource)