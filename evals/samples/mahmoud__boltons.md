# boltons

Boltons is a set of over 230 pure-Python utilities complementing the standard library.

## Overview

The repository contains the source code, tests, documentation configuration, and release automation scripts for the `boltons` library. 

File layout and structure:
- `boltons/`: Contains the package source code, including `__init__.py` which defines the package version (`__version__`).
- `tests/`: Contains the test suite, including test files such as `test_dictutils.py`.
- `docs/`: Contains documentation files, a Sphinx `Makefile`, and `requirements-rtd.txt` for Read The Docs.
- `pyproject.toml`: Defines project metadata, dependencies, classifiers, build system (`flit_core`), and pytest options.
- `CHANGELOG.md`: Tracks version history and changes.
- `LICENSE`: Contains the license terms for the project.
- `README.md`: Provides general project information, installation instructions, and development commands.

## Installation

Boltons can be added to a project in a few ways. There's the obvious one:

```bash
pip install boltons
```

On macOS, it can also be installed via MacPorts:

```bash
sudo port install py-boltons
```

## Usage

To get a coverage report, run from the project directory:

```
pytest --doctest-modules --cov=boltons --cov-report html --cov-config tests/.coveragerc tests/ boltons/
```

To build documentation, use the Makefile in the `docs` directory:

```
make html
```

Examples of using specific boltons modules:

```python
from boltons.iterutils import backoff

backoff(1, 10)
```

```python
from boltons.funcutils import update_wrapper

def print_return(func):
    def wrapper(*args, **kwargs):
        ret = func(*args, **kwargs)
        print(ret)
        return ret
    return update_wrapper(wrapper, func)

@print_return
def example():
    '''docstring'''
    return 'example return value'

val = example()
```

```python
from boltons.strutils import multi_replace

new = multi_replace(
    'The foo bar cat ate a bat',
    {'foo': 'zoo', 'cat': 'hat', 'bat': 'kraken'}
)
```

```python
from boltons.urlutils import URL

url = URL('foo://example.com:8042/over/there?name=ferret#nose')
print(url.host)
print(url.get_authority())
print(url.qp['name'])
```

## Configuration

The documentation build process (configured via `docs/Makefile` and `docs/make.bat`) uses the following variables and environment variables:

- `SPHINXBUILD`: Path to the `sphinx-build` executable.
- `SPHINXOPTS`: Command-line options passed to Sphinx.
- `PAPER`: Paper size for LaTeX builds (`a4` or `letter`).
- `BUILDDIR`: Directory for build outputs (defaults to `_build`).

## Features

* [fileutils][fileutils]: Atomic file saving, directory creation, file finding, copying, rotation, and permissions helpers.
* [dictutils][dictutils]: Mapping types such as OrderedMultiDict (`OMD`), `OneToOne`, `ManyToMany`, and `FrozenDict`.
* [queueutils][queueutils]: Priority queue implementations including `HeapPriorityQueue` and `SortedPriorityQueue`.
* [iterutils][iterutils]: Iteration utilities including chunked and windowed iteration, recursive iteration and merging (`remap`), and exponential backoff functionality.
* [tbutils][tbutils]: TracebackInfo type for representing stack traces.

## Project structure

The `boltons` package consists of self-contained pure-Python utility modules. Key modules include:

* `boltons.queueutils`
* `boltons.iterutils`
* `boltons.timeutils`
* `boltons.fileutils`
* `boltons.namedutils`
* `boltons.strutils`
* `boltons.dictutils`
* `boltons.setutils`
* `boltons.listutils`
* `boltons.tableutils`
* `boltons.debugutils`
* `boltons.gcutils`
* `boltons.tbutils`
* `boltons.ecoutils`
* `boltons.funcutils`

## Testing

Tests are organized using pytest and can be run via tox. 

To run the test suite (including doctests) for a specific Python version:

```bash
uvx --with tox-uv tox -e py314
```

To run all environments in parallel:

```bash
uvx --with tox-uv tox -p auto
```

Tests that end with `_pyX` (where `X` does not equal the current interpreter's major version) are automatically ignored during collection.

To generate a coverage report, run the following command from the project directory:

```bash
pytest --doctest-modules --cov=boltons --cov-report html --cov-config tests/.coveragerc tests/ boltons/
```

## License

This project is licensed under the BSD License. See the [LICENSE](LICENSE) file for details.
