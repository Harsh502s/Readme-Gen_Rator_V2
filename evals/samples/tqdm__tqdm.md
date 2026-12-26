# tqdm

A fast, extensible progress bar for Python and CLI.

## Overview

`tqdm` is a fast, extensible progress meter that decorates iterable objects, returning an iterator which acts exactly like the original iterable while printing a dynamically updating progress bar every time a value is requested. It includes thin wrappers around common functions and subpackages containing potentially unstable extensions under `tqdm.contrib`.

## Installation

To set up the environment using the provided configuration files:

- For `environment.yml`, the environment is named `tqdm` and requires Python >=3.10. It includes channels `conda-forge` and `defaults`, along with base dependencies (`pip`, `ipykernel`, `ipywidgets`, `setuptools`, `setuptools_scm`, `toml`), test environment managers, native testing tools, and optional extras.
- For `pyproject.toml`, the build system requires `setuptools>=42` and `setuptools_scm[toml]>=3.4` with the `setuptools.build_meta` build backend. It specifies a Python requirement of `requires-python = '>=3.10'` and includes optional dependencies for `discord`, `slack`, `telegram`, and `notebook`.

## Usage

```python
import tqdm
for i in tqdm.trange(int(1e8)):
    pass
```

```python
import tqdm
for i in tqdm.trange(int(1e8), miniters=int(1e6), ascii=True,
                     desc="cool", dynamic_ncols=True):
    pass
```

```python
from tqdm import trange
for i in trange(10):
    for j in trange(int(1e7), leave=False, unit_scale=True):
        pass
```

```python
import tqdm
for i in tqdm.tgrange(int(1e8)):
    pass
```

```python
from tqdm import trange
for i in trange(int(1e8), miniters=None, mininterval=0.1, smoothing=0):
    pass
```

```python
from tqdm import trange
for i in trange(int(1e8), miniters=4500000, mininterval=0.1, smoothing=0):
    pass
```

```python
from tqdm import trange

for _ in trange(16, leave=True):
    sleep(0.1)
```

```python
from tqdm.auto import tqdm
with tqdm(
    unit='B', unit_scale=True, unit_divisor=1024, miniters=1,
    desc=eg_file, total=int(response.headers.get('content-length', 0))
) as pbar:
    for chunk in response.iter_content(chunk_size=4096):
        fout.write(chunk)
        pbar.update(len(chunk))
```

```python
with tqdm.wrapattr(
    open(eg_out, "wb"), "write",
    unit='B', unit_scale=True, unit_divisor=1024, miniters=1,
    desc=eg_file, total=int(response.headers.get('content-length', 0))
) as fout:
    for chunk in response.iter_content(chunk_size=4096):
        fout.write(chunk)
```

## Configuration

`tqdm` reads environment variables as configuration parameters using prefixes based on the function name and application name. 

Environment variables are matched by converting the prefix and parameter names to uppercase, separated by underscores. Values are automatically cast to match the parameter types expected by the function.

## Project structure

The repository contains the following main modules and files under the `tqdm` layout:

- `tqdm/std.py`: Core progress bar implementation (`tqdm`, `trange`, formatting helpers, pandas integration, and environment variable configuration).
- `tqdm/asyncio.py`: Asynchronous progress bar decorator and utilities (`tqdm_asyncio`, `tarange`, `tqdm`, `trange`).

## Testing

Tests can be run using the Makefile and the tests directory. 

To install test requirements:
```
python -m pip install -r .meta/requirements-test.txt
pre-commit install
```
Or via the Makefile target:
```
make install_test
```

### Makefile Targets

The Makefile provides several targets for running tests and checks:

- `make test`: Runs tox across environments, skipping missing interpreters and running performance tests.
- `make alltests`: Runs `testcoverage`, `testperf`, `flake8`, and `testsetup`.
- `make pytest`: Runs `pytest`.
- `make testnb`: Runs notebook tests against `tests_notebook.ipynb` using pytest and nbval.
- `make testcoverage`: Cleans coverage data, runs notebook tests with coverage, and runs pytest with XML and terminal coverage reports, failing if coverage is under 80%.
- `make testperf`: Runs pytest for performance tests (`-k perf`).
- `make testtimer`: Runs pytest.
- `make testasv`: Runs benchmarks via asv for the last 3 commits.
- `make testasvfull`: Runs benchmarks via asv for all commits since v4.4.1.

## License

This product is released under the MIT licence and Mozilla Public License, v. 2.0 (MPL-2.0). See the [LICENCE](LICENCE) file for details.
