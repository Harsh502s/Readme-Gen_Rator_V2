# mistune

Mistune is a fast, extensible Python Markdown parser with multiple renderers and plugins.

## Overview

Mistune is a **fast, CommonMark‑compatible Markdown parser** written in pure Python.  
It provides a modular architecture that separates parsing, rendering, and extensibility.

### Core components

| Component | Purpose |
|-----------|---------|
| `mistune.Markdown` | Main entry point that parses Markdown text and produces output using a renderer. |
| `mistune.renderers.html.HTMLRenderer` | Default renderer that converts parsed tokens to HTML. |
| `mistune.renderers.markdown.MarkdownRenderer` | Renderer that re‑formats parsed tokens back to Markdown. |
| `mistune.block_parser.BlockParser` | Parses block‑level syntax (headings, lists, tables, etc.). |
| `mistune.inline_parser.InlineParser` | Parses inline syntax (emphasis, links, code spans, etc.). |
| `mistune.core.BlockState` / `mistune.core.InlineState` | Hold parsing state and environment for block and inline processing. |
| `mistune.core.BaseRenderer` | Abstract base class for custom renderers. |
| Utility functions | `mistune.util.escape`, `mistune.util.escape_url`, `mistune.util.safe_entity`, `mistune.util.unikey` – helpers for safe output handling. |
| Plugin system | `mistune.plugins.Plugin`, `mistune.plugins.PluginRef`, `mistune.plugins.import_plugin` and the `_plugins` registry in `mistune/plugins/__init__.py` provide built‑in extensions such as `speedup`, `strikethrough`, `table`, `footnotes`, `math`, `task_lists`, and many others. |
| Convenience API | `mistune.markdown()` – a functional shortcut that creates a cached `Markdown` instance when only built‑in plugins and the built‑in HTML/AST renderers are used. |
| Version & homepage | `mistune.__version__ = "3.4.0"` and `mistune.__homepage__ = "https://mistune.lepture.com/"`. |

Together these pieces allow developers to parse Markdown, render it to HTML (or other formats), and extend the parser with a rich set of optional plugins.

## Installation

### From PyPI

The package is published on PyPI under the name **mistune**. Install it with pip:

```bash
pip install mistune
```

You can also install a specific version, e.g.:

```bash
pip install mistune==<version>
```

### From source

If you prefer to install directly from the source repository:

```bash
git clone https://github.com/lepture/mistune.git
cd mistune
pip install .
```

For an editable (development) install:

```bash
pip install -e .
```

The project uses a standard `setuptools` build configuration defined in `pyproject.toml`, so the above commands will build and install the package from the source tree.

## Usage

```python
# Import the core Markdown class and a renderer.
# The HTMLRenderer converts the parsed tokens to HTML.
from mistune import Markdown, HTMLRenderer

# Create a Markdown instance with the HTML renderer.
# The `escape=False` argument disables HTML escaping (optional).
md = Markdown(renderer=HTMLRenderer(escape=False))

# Render a Markdown string to HTML.
html = md('hello **world**')

print(html)
# Output: <p>hello <strong>world</strong></p>
```

## Configuration

### Parser limits
- **`BlockParser.max_nested_level`** – Controls the maximum nesting depth for block‑level constructs. The default value is **20**.
- **`InlineParser.max_nested_level`** – Controls the maximum nesting depth for inline constructs (emphasis, links, images, etc.). The default value is **20** and it shares the same budget as `BlockParser.max_nested_level`.
- **`max_emphasis_depth`** and **`max_image_depth`** – Legacy aliases for the shared inline nesting limit. Setting either of these adjusts the same underlying limit.

These limits are supplied when constructing a parser, e.g.:

```python
from mistune import BlockParser, HTMLRenderer, Markdown

markdown = Markdown(
    renderer=HTMLRenderer(),
    block=BlockParser(max_nested_level=12),
)
assert markdown.inline.max_nested_level == 12
```

### HTML escaping
- **`escape`** – When creating a markdown parser via `mistune.create_markdown()` or `HTMLRenderer()`, the `escape` flag defaults to **`True`**, which escapes raw HTML and filters unsafe URL schemes.

### Environment variables (documentation build)
The Sphinx documentation makefile reads the following environment variables, which can be overridden from the command line:

- **`SPHINXOPTS`** – Additional options passed to `sphinx-build`.
- **`SPHINXBUILD`** – The command used to invoke Sphinx (defaults to `sphinx-build`).

These variables are used only for building the project documentation and do not affect the runtime behavior of the Mistune parser.

## Features

- **Fast parsing** – the core parsers include the paragraph and inline‑text fast paths that were originally provided by the `speedup` plugin (see `_plugins` in `src/mistune/plugins/__init__.py`).

- **Multiple built‑in renderers**  
  - `mistune.renderers.html.HTMLRenderer` – renders Markdown to HTML.  
  - `mistune.renderers.markdown.MarkdownRenderer` – reformats Markdown text.  
  - `mistune.renderers.rst.RSTRenderer` – converts Markdown to reStructuredText.  

- **Renderer customization** – you can subclass any renderer (e.g., `HTMLRenderer` or `MarkdownRenderer`) and override methods such as `codespan`, `table`, `strikethrough`, etc., to change the output.

- **Extensive built‑in plugins** (listed in `src/mistune/plugins/__init__.py`):  
  - `speedup` (kept for compatibility)  
  - `strikethrough`  
  - `mark`  
  - `insert`  
  - `superscript`  
  - `subscript`  
  - `footnotes`  
  - `table`  
  - `url`  
  - `abbr`  
  - `def_list`  
  - `math`  
  - `ruby`  
  - `task_lists`  
  - `spoiler`  

- **Plugin‑driven syntax extensions** – each plugin adds its own rendering methods (e.g., `footnote_ref`, `table`, `block_math`, `inline_math`, `def_list`, etc.) that can be overridden in a custom renderer.

- **Simple plugin activation** – enable plugins when creating a Markdown instance:

  ```python
  markdown = mistune.create_markdown(plugins=['strikethrough', 'table'])
  ```

  or pass the plugin function directly:

  ```python
  from mistune.plugins.table import table
  markdown = mistune.Markdown(renderer, plugins=[table])
  ```

- **Default renderer method set** – `MarkdownRenderer` provides a comprehensive list of default methods for both inline and block tokens (see the “Default methods” section in `docs/renderers.rst`). This makes it straightforward to understand which methods are available for overriding.

## Extending with Plugins and Directives

Mistune can be extended in two ways:

* **Plugins** – functions that register additional block or inline parsers and, optionally, renderer callbacks.
* **Directives** – objects that implement a directive style (reStructuredText or fenced) and provide custom parsing and rendering for block‑level constructs.

Below is a concise guide on how to add functionality using the `mistune.plugins` and `mistune.directives` packages that are shipped with the library.

### Adding a Plugin

A plugin is a callable that receives a `Markdown` instance (`md`) and registers new parsing rules or renderer callbacks.

#### Example: Abbreviation plugin (`abbr`)

```python
# src/mistune/plugins/abbr.py
def abbr(md: "Markdown") -> None:
    """Register abbreviation support."""
    # Register a block parser that looks for reference definitions.
    md.block.register("ref_abbr", REF_ABBR, parse_ref_abbr, before="paragraph")

    # Replace the inline text processor so that abbreviations are rendered.
    md.inline.process_text = types.MethodType(process_text, md.inline)  # type: ignore[method-assign]

    # Register the HTML renderer for the <abbr> tag if the renderer is HTML.
    if md.renderer and md.renderer.NAME == "html":
        md.renderer.register("abbr", render_abbr)
```

* `md.block.register` adds a new block rule named `"ref_abbr"` that uses the regular expression `REF_ABBR` and the callback `parse_ref_abbr`.
* `md.inline.process_text` is overridden with `process_text` so that inline abbreviation syntax is recognized.
* When the renderer is the built‑in HTML renderer, `md.renderer.register("abbr", render_abbr)` makes the renderer aware of the `"abbr"` token and calls `render_abbr` to produce `` elements.

#### Example: Definition list plugin (`def_list`)

```python
# src/mistune/plugins/def_list.py
def def_list(md: "Markdown") -> None:
    """Register definition‑list support."""
    md.block.register("def_list", DEF_PATTERN, parse_def_list, before="paragraph")
    if md.renderer and md.renderer.NAME == "html":
        md.renderer.register("def_list", render_def_list)
        md.renderer.register("def_list_head", render_def_list_head)
        md.renderer.register("def_list_item", render_def_list_item)
```

* The plugin registers a block rule `"def_list"` that matches the pattern `DEF_PATTERN` and parses it with `parse_def_list`.
* Three renderer callbacks (`render_def_list`, `render_def_list_head`, `render_def_list_item`) are added for HTML output.

#### Using plugins

Plugins are passed to `mistune.create_markdown` via the `plugins` argument. Both built‑in plugin functions and custom callables can be listed:

```python
import mistune
from mistune.plugins import abbr, def_list

markdown = mistune.create_markdown(plugins=[
    abbr,          # abbreviation support
    def_list,      # definition‑list support
    # other plugins …
])
```

### Adding a Directive

Directives are more structured than simple plugins. They are classes derived from `DirectivePlugin` that implement a `parse` method and optionally register renderer callbacks. Directives must be wrapped in a directive‑style container (`RSTDirective` for reStructuredText style or `FencedDirective` for fenced style) before being supplied to `create_markdown`.

#### Example: Admonition directive

```python
# src/mistune/directives/admonition.py
class Admonition(DirectivePlugin):
    SUPPORTED_NAMES = {
        "attention", "caution", "danger", "error", "hint",
        "important", "note", "tip", "warning",
    }

    def parse(self, block, m, state):
        name = self.parse_type(m)
        attrs = {"name": name}
        options = dict(self.parse_options(m))
        if "class" in options:
            attrs["class"] = options["class"]

        title = self.parse_title(m) or name.capitalize()
        content = self.parse_content(m)

        children = [
            {"type": "admonition_title", "text": title},
            {"type": "admonition_content",
             "children": self.parse_tokens(block, content, state)},
        ]
        return {"type": "admonition", "children": children, "attrs": attrs}

    def __call__(self, directive, md):
        for name in self.SUPPORTED_NAMES:
            directive.register(name, self.parse)

        assert md.renderer is not None
        if md.renderer.NAME == "html":
            md.renderer.register("admonition", render_admonition)
            md.renderer.register("admonition_title", render_admonition_title)
            md.renderer.register("admonition_content", render_admonition_content)
```

* `SUPPORTED_NAMES` lists the directive names that this plugin handles (e.g., `.. note::`).
* `parse` builds a token tree consisting of a title token and a content token.
* In `__call__`, each supported name is registered with the surrounding `directive` object, and HTML renderer callbacks are added.

Renderer callbacks (shown in the same file) generate the final HTML:

```python
def render_admonition(self, text, name, **attrs):
    html = '<section class="admonition ' + name
    _cls = attrs.get("class")
    if _cls:
        html += " " + escape_text(_cls)
    return html + '">\n' + text + "</section>\n"

def render_admonition_title(self, text):
    return '<p class="admonition-title">' + text + "</p>\n"

def render_admonition_content(self, text):
    return text
```

#### Using a directive

Directives must be placed inside a directive‑style container. The container determines the syntax that the parser will recognize.

* **reStructuredText style** – uses `RSTDirective`.
* **Fenced style** – uses `FencedDirective`.

Both containers accept a list of directive instances.

```python
import mistune
from mistune.directives import RSTDirective, FencedDirective, Admonition

# ReStructuredText style
markdown_rst = mistune.create_markdown(plugins=[
    # other plugins …
    RSTDirective([Admonition()]),
])

# Fenced style
markdown_fenced = mistune.create_markdown(plugins=[
    # other plugins …
    FencedDirective([Admonition()]),
])
```

The `FencedDirective` class (see `src/mistune/directives/_fenced.py`) parses fenced‑style directives that look like:

````markdown
```{note} Title
:option-key: value

Content of the directive.
```
````

The constructor signature is:

```python
FencedDirective(plugins: List[DirectivePlugin], markers: str = "`~")
```

* `plugins` – a list of directive objects (e.g., `[Admonition()]`).
* `markers` – characters that start the fence; the default is backtick and tilde. Changing `markers` changes the fence character (e.g., using `:`).

#### Adding other directives

Other directive implementations (e.g., `TableOfContents`, `Include`) follow the same pattern:

1. Implement a subclass of `DirectivePlugin` with a `parse` method.
2. Register the directive names in `__call__`.
3. Provide renderer callbacks for the desired output format.
4. Wrap the directive instance in either `RSTDirective` or `FencedDirective` and include it in the `plugins` list passed to `create_markdown`.

### Summary

* **Plugins** (`abbr`, `def_list`, …) are simple callables that register block/inline parsers and optional renderer callbacks.
* **Directives** (`Admonition`, `TableOfContents`, …) are objects that parse a named block, produce a token tree, and register renderer callbacks. They must be wrapped in a directive‑style container (`RSTDirective` or `FencedDirective`) before being added to the `plugins` list.
* Both mechanisms are composable: you can mix any number of plugins and directives in a single `mistune.create_markdown` call to tailor the Markdown processor to your needs.

## Testing

The test suite resides in the **`tests`** directory and includes the following test modules:

- `tests/test_directives.py`
- `tests/test_commonmark.py`
- `tests/test_syntax.py`
- `tests/test_renderers.py`
- `tests/test_security_formatting.py`
- `tests/test_security_inline.py`
- `tests/test_def_list.py`
- `tests/test_inline_limits.py`

Utility code for performance measurements is provided in **`tests/perf_utils.py`**.

The tests are executed with **`pytest`**. Configuration for the test runner is defined in `pyproject.toml` under `[tool.pytest.ini_options]`, which sets:

```toml
pythonpath = ["src", "."]
testpaths = ["tests"]
```

To run the full test suite, simply execute:

```bash
pytest
```

## License

Copyright (c) 2014, Hsiaoming Yang

All rights reserved.

Redistribution and use in source and binary forms, with or without modification, are permitted provided that the following conditions are met:

* Redistributions of source code must retain the above copyright notice, this list of conditions and the following disclaimer.

* Redistributions in binary form must reproduce the above copyright notice, this list of conditions and the following disclaimer in the documentation and/or other materials provided with the distribution.

* Neither the name of the creator nor the names of its contributors may be used to endorse or promote products derived from this software without specific prior written permission.


THIS SOFTWARE IS PROVIDED BY THE COPYRIGHT HOLDERS AND CONTRIBUTORS "AS IS" AND ANY EXPRESS OR IMPLIED WARRANTIES, INCLUDING, BUT NOT LIMITED TO THE IMPLIED WARRANTIES OF MERCHANTABILITY AND FITNESS FOR A PARTICULAR PURPOSE ARE DISCLAIMED. IN NO EVENT SHALL THE COPYRIGHT HOLDER OR CONTRIBUTORS BE LIABLE FOR ANY DIRECT, INDIRECT, INCIDENTAL, SPECIAL, EXEMPLARY, OR CONSEQUENTIAL DAMAGES (INCLUDING, BUT NOT LIMITED TO, PROCUREMENT OF SUBSTITUTE GOODS OR SERVICES; LOSS OF USE, DATA, OR PROFITS; OR BUSINESS INTERRUPTION) HOWEVER CAUSED AND ON ANY THEORY OF LIABILITY, WHETHER IN CONTRACT, STRICT LIABILITY, OR TORT (INCLUDING NEGLIGENCE OR OTHERWISE) ARISING IN ANY WAY OUT OF THE USE OF THIS SOFTWARE, EVEN IF ADVISED OF THE POSSIBILITY OF SUCH DAMAGE.
