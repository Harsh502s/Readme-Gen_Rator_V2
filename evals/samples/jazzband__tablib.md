# tablib

Tablib provides a format‑agnostic API for handling tabular data in Python.

## Overview

Tablib is a Python library that provides a format‑agnostic API for working with tabular data.  
It defines core objects – `Dataset` for a single table and `Databook` for a collection of tables – that store rows and columns in a uniform way.  

Through a lazy registration system, Tablib discovers and loads format handlers for many data representations, including:

- CSV, TSV, JSON, YAML
- Excel files (`xls`, `xlsx`)
- OpenDocument Spreadsheet (`ods`)
- DBF, SQL
- HTML, Jira, LaTeX
- Pandas `DataFrame`
- Command‑line table output (`cli`)

A dataset can be imported from or exported to any of these formats via simple method calls (e.g., `dataset.get_json()`, `dataset.set_csv(...)`). This abstracts away the details of each file type, allowing developers to read, manipulate, and write tabular data without writing format‑specific code. The library therefore solves the common problem of handling multiple tabular data formats in a single, consistent interface.

## Installation

To install Tablib, use pip:

```bash
pip install tablib
```

You can also choose to install more dependencies to have more import/export formats available:

```bash
pip install "tablib[xlsx]"
```

Or all possible formats:

```bash
pip install "tablib[all]"
```

which is equivalent to:

```bash
pip install "tablib[html, pandas, ods, xls, xlsx, yaml]"
```

### Download the Source

To install Tablib from the current source checkout, clone the repository with Git and install it with pip:

```bash
git clone https://github.com/jazzband/tablib.git
cd tablib
python -m pip install .
```

## Usage

### Creating a dataset

```python
import tablib

# Empty dataset
data = tablib.Dataset()

# Set column headers
data.headers = ('first_name', 'last_name', 'gpa')

# Append rows
data.append(('John', 'Adams', 90))
data.append(('George', 'Washington', 67))
data.append(('Thomas', 'Jefferson', 50))
```

The same can be done at instantiation:

```python
headers = ('first_name', 'last_name')
rows = [('John', 'Adams'), ('George', 'Washington')]
data = tablib.Dataset(*rows, headers=headers)
```

### Adding columns

```python
# Add a new column with a header
data.append_col((90, 67, 50), header='gpa')
```

### Exporting data

#### CLI table formats (requires the optional `tabulate` dependency)

```python
# GitHub‑flavored markdown table
print(tablib.Dataset(['a', 'b', 'c']).export('cli', tablefmt='github'))
# → |---|---|---|
#   | a | b | c |

# Simple space‑separated table
print(tablib.Dataset(['a', 'b', 'c']).export('cli', tablefmt='simple'))
# → -  -  -
#   a  b  c
#   -  -  -

# Grid table
print(tablib.Dataset(['a', 'b', 'c']).export('cli', tablefmt='grid'))
# → +---+---+---+
#   | a | b | c |
#   +---+---+---+
```

#### Jira table format

```python
# Export with headers
print(data.jira)
# → ||first_name||last_name||gpa||
#   |John|Adams|90|
#   |George|Washington|67|
#   |Thomas|Jefferson|50|

# Export without headers
print(tablib.Dataset(['a', 'b', 'c']).jira)
# → |a|b|c|
```

#### LaTeX format

```python
# Export a dataset as a LaTeX table
print(data.latex)
# → % Note: add \usepackage{booktabs} to your preamble
#   \begin{table}[!htbp]
#     \centering
#     \caption{Founders}
#     \begin{tabular}{lrr}
#       \toprule
#         first_name & last_name & gpa \\
#       \cmidrule(r){1-1} \cmidrule(lr){2-2} \cmidrule(l){3-3}
#         John & Adams & 90 \\
#         George & Washington & 67 \\
#         Thomas & Jefferson & 50 \\
#       \bottomrule
#     \end{tabular}
#   \end{table}
```

These examples show the core workflow: create a `Dataset`, populate it with rows or columns, and export it to the desired format using either the generic `export` method (for CLI tables) or format‑specific properties (`jira`, `latex`). Additional formats are available through the same `export` interface or dedicated properties.

## Configuration

Tablib does not read any environment variables or external configuration files at runtime. Its behavior is controlled entirely through the API and by the optional dependencies declared in **pyproject.toml** (e.g., `yaml`, `xls`, `xlsx`, `ods`, `pandas`, `cli`). No additional settings need to be provided by the user.

## Features

- **Multiple tabular data formats**
  - **CSV** – full import and export support, custom delimiter, header handling, line‑skipping, and automatic format detection.
  - **JSON** – import and export for both single `Dataset` objects and multi‑sheet `Databook` objects, with proper handling of Python objects via a custom serializer and detection of valid JSON streams.
  - **TSV** – format class is registered (`TSVFormat`) and available through the same import/export API as CSV and JSON.

- **Dataset and Databook serialization**
  - Export a `Dataset` to CSV, JSON, or TSV strings or file‑like objects.
  - Import data from CSV or JSON streams directly into a `Dataset`.
  - Export an entire `Databook` to JSON and import a JSON representation back into a `Databook`.

- **Automatic format detection**
  - Each format provides a `detect` class method that inspects a stream and returns `True` when the content matches the expected format (e.g., CSV sniffing, JSON parsing).

- **Flexible import options**
  - CSV import can specify:
    - `headers` (boolean, default `True`) to treat the first row as column names.
    - `skip_lines` to ignore a configurable number of leading rows.
    - Any additional parameters accepted by `csv.reader`/`csv.writer` (e.g., `delimiter`, `dialect`, `quotechar`).

- **Lazy loading of heavy dependencies**
  - Formats declare required modules in `__lazy_modules__` (e.g., `csv`, `json`, `io`, `decimal`, `uuid`) which are imported only when the format is used, reducing initial import overhead.

- **Extensible format registry**
  - Core formats are registered in the library’s format registry.
  - Users can add custom formats by registering a new class with the same interface (`export_set`, `import_set`, `detect`, etc.).

- **Optional extra formats**
  - The library defines messages for additional formats that become available when installing extra dependencies (e.g., `cli`, `df`, `ods`, `xls`, `xlsx`, `yaml`). These can be enabled via the corresponding extra package names.

## API

### Functions

- **`load_format_class(dotted_path)`** – Dynamically import a format class given its dotted module path. Raises `ImportError` if the path cannot be resolved.

- **`import_set(stream, format=None, **kwargs)`** – Create a `Dataset` from a stream (file‑like object, string, or bytestring). The stream is loaded using `Dataset.load`. Returns a `Dataset` instance.

- **`import_book(stream, format=None, **kwargs)`** – Create a `Databook` from a stream. The stream is loaded using `Databook.load`. Returns a `Databook` instance.

### Classes

#### `Dataset`
The core container for tabular data.

**Constructor**
```python
Dataset(*args, **kwargs)
```
- `*args` – optional rows to populate the dataset.
- `headers` – optional list of column header strings.
- `title` – optional title string.

**Key methods**

| Method | Description |
|--------|-------------|
| `insert(index, row, tags=())` | Insert a row at the given index, applying any dynamic column callbacks. |
| `rpush(row, tags=())` | Append a row to the end of the dataset (calls `insert` with `self.height`). |
| `lpush(row, tags=())` | Insert a row at the beginning of the dataset (calls `insert` with index `0`). |
| `append(row, tags=())` | Alias for `rpush`. |
| `extend(rows, tags=())` | Append an iterable of rows, using `append` for each. |
| `lpop()` | Remove and return the first row. |
| `rpop()` | Remove and return the last row. |
| `pop()` | Alias for `rpop`. |
| `get(index)` | Return the row at the specified index. |
| `insert_col(index, col, header=None)` | Insert a column at the given index, optionally providing a header. |
| `rpush_col(col, header=None)` | Append a column to the end of the dataset. |
| `lpush_col(col, header=None)` | Insert a column at the beginning of the dataset. |
| `append_col(col, header=None)` | Alias for `rpush_col`. |
| `get_col(index)` | Return the column at the specified index. |
| `insert_separator(index, text='-')` | Add a separator row at the given index. |
| `append_separator(text='-')` | Append a separator after the data (or after headers if present). |

**Attributes (referenced in the code)**
- `headers` – column header list; used by column‑related methods.
- `title` – optional dataset title.
- `height` – number of rows (derived from internal data).
- `width` – number of columns (derived from internal data).

#### `Databook`
A collection of one or more `Dataset` objects.

**Constructor**
```python
Databook(sets=None)
```
- `sets` – optional initial list of `Dataset` objects.

**Key methods**

| Method | Description |
|--------|-------------|
| `wipe()` | Remove all datasets from the book. |
| `sheets()` | Return the internal list of datasets. |
| `add_sheet(dataset)` | Append a `Dataset` to the book; raises `InvalidDatasetType` if the argument is not a `Dataset`. |
| `_package()` | Internal helper that builds a serializable representation of each dataset (title and packaged data). |
| `load(in_stream, format, **kwargs)` | Import data from a stream into the `Databook` using the specified format. Detects format automatically if omitted. |
| `export(format, **kwargs)` | Export the `Databook` to the given format. |
| `size` (property) | Number of `Dataset` objects contained in the book. |

**Attributes (referenced in the code)**
- `title` – optional title used when packaging datasets.

### Descriptors (used internally for format handling)

- **`ImportExportSetDescriptor`** – Provides `__get__` and `__set__` that delegate to a format’s `export_set` and `import_set` methods after ensuring the format is loaded.

- **`ImportExportBookDescriptor`** – Provides `__get__` and `__set__` that delegate to a format’s `export_book` and `import_book` methods after ensuring the format is loaded.

These descriptors are attached to the `Dataset` and `Databook` classes to expose format‑specific import/export properties.

## Testing

The test suite resides in the **tests/** directory and uses a combination of `unittest.TestCase` classes and plain `pytest` functions.

Typical test classes (e.g. `tests/test_tablib.py`) include:

* **DocTests** – runs doctests on format modules with `doctest.testmod`.
* **CliTests**, **JiraTests**, **LatexTests** – verify the various export formats by asserting on `tablib.Dataset` objects.

### Test configuration

**pytest.ini** – configures the default `pytest` invocation:

```ini
[pytest]
norecursedirs = .git .*
addopts = -rsxX --showlocals --tb=native \
          --cov=tablib --cov=tests \
          --cov-report xml --cov-report term --cov-report html
```

* Skips recursion into version‑control directories.  
* Enables detailed tracebacks, local‑variable display, and coverage collection for the library code and the test suite.  
* Produces coverage reports in XML, terminal, and HTML formats.

**tox.ini** – defines the environments used to run the tests:

```ini
[tox]
usedevelop = true
requires =
    tox>=4.32
env_list =
    docs
    lint
    py{311-315}

[testenv]
deps =
    -rtests/requirements.txt
commands_pre =
    - {envpython} -m pip install --only-binary :all: pandas
pass_env =
    FORCE_COLOR
commands =
    pytest {posargs:tests}
```

* `py311` … `py315` – run the test suite under Python 3.11 through 3.15.  
* `docs` – builds the documentation (not a test run).  
* `lint` – runs pre‑commit checks, builds the distribution, and validates it with `twine`.

The core test environment installs the runtime dependencies listed in `tests/requirements.txt` and forces a binary‑only installation of **pandas** before the tests are executed.

### Running the tests locally

1. **Via tox (recommended)**  

   ```bash
   # Run the full matrix (docs, lint, and all supported Python versions)
   tox

   # Run only the Python‑specific test suite, e.g. for Python 3.12
   tox -e py312
   ```

   This installs the required test dependencies, executes `pytest` with the options from `pytest.ini`, and generates coverage reports (`.coverage`, `coverage.xml`, and an HTML report).

2. **Directly with pytest**  

   If you prefer to use the current interpreter without the tox wrapper:

   ```bash
   pip install -r tests/requirements.txt
   pip install pandas   # binary wheel required
   pytest
   ```

   The same `pytest.ini` settings are applied, so you obtain identical coverage output.

### Test dependencies

The test environment pulls in the following packages (as listed in `tests/requirements.txt`):

* `odfpy`
* `openpyxl>=2.6.0`
* `pytest`
* `pytest-cov`
* `pyyaml`
* `tabulate`
* `xlrd`
* `xlwt`

These are installed automatically by tox; when running `pytest` manually you must install them yourself.

### Coverage reports

After a test run, coverage data is available in three formats:

* **HTML** – an HTML report is generated (the location is determined by `pytest‑cov`).  
* **XML** – written to `coverage.xml` (useful for CI services).  
* **Terminal** – printed as part of the pytest output.

The reports reflect the configuration from `pytest.ini` and cover both the library code and the test code.

## License

Tablib is released under the terms of the MIT License.
