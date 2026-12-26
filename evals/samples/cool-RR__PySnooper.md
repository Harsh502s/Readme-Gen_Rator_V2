# PySnooper

## Overview

PySnooper is a poor man's debugger for Python.

## Installation

The best way to install **PySnooper** is with Pip:

```console
$ pip install pysnooper
```

## Other installation options

Conda with conda-forge channel:

```console
$ conda install -c conda-forge pysnooper
```

Arch Linux:

```console
$ yay -S python-pysnooper
```

Fedora Linux:

```console
$ dnf install python3-pysnooper
```

## Usage

### Basic tracing

```python
import pysnooper

@pysnooper.snoop()
def my_function(x, y):
    result = x + y
    return result

my_function(2, 3)
```

The `@pysnooper.snoop()` decorator prints a line‑by‑line trace of the decorated function, showing variable values, line numbers, and timestamps.

### Controlling output

* **Prefix** – add a custom prefix to each trace line:

```python
@pysnooper.snoop(prefix='ZZZ ')
def foo():
    a = 1
    b = 2
    return a + b
```

* **Normalize** – remove machine‑specific data (paths, timestamps, memory addresses) to make traces comparable:

```python
@pysnooper.snoop(normalize=True)
def bar():
    ...
```

* **Thread information** – include the thread identifier in multi‑threaded programs:

```python
@pysnooper.snoop(thread_info=True)
def worker():
    ...
```

* **Relative timestamps** – show time elapsed since the start of the traced call instead of wall‑clock time:

```python
@pysnooper.snoop(relative_time=True)
def baz():
    ...
```

* **Color** – enable or disable colored output (disabled by default on Windows):

```python
@pysnooper.snoop(color=False)
def qux():
    ...
```

* **Variable length limit** – change the maximum length of printed variable representations (default 100 characters). Use `None` to disable truncation:

```python
@pysnooper.snoop(max_variable_length=200)
def long_vars():
    ...

@pysnooper.snoop(max_variable_length=None)
def unlimited():
    ...
```

### Watching specific expressions

* **Explode values** – automatically expand attributes or items of collections:

```python
@pysnooper.snoop(watch_explode=('foo', 'self'))
def func():
    ...
```

* **Fine‑grained watches** – specify exactly what to watch and how to expand it:

```python
import pysnooper

@pysnooper.snoop(watch=(
    pysnooper.Attrs('x'),    # show attributes of `x`
    pysnooper.Keys('y'),     # show dict keys/values of `y`
    pysnooper.Indices('z'),  # show list/tuple items of `z`
))
def func():
    ...
```

You can exclude particular attributes, keys, or indices:

```python
@pysnooper.snoop(watch=(
    pysnooper.Attrs('x', exclude=('_foo', '_bar')),
))
```

Slices can be applied to `Indices`:

```python
@pysnooper.snoop(watch=(
    pysnooper.Indices('z')[-3:],
))
```

### Custom representations

Define custom `repr` functions for specific types or conditions:

```python
import numpy

def large(l):
    return isinstance(l, list) and len(l) > 5

def print_list_size(l):
    return f'list(size={len(l)})'

def print_ndarray(a):
    return f'ndarray(shape={a.shape}, dtype={a.dtype})'

@pysnooper.snoop(custom_repr=(
    (large, print_list_size),
    (numpy.ndarray, print_ndarray),
))
def sum_to_x(x):
    l = list(range(x))
    a = numpy.zeros((10, 10))
    return sum(l)

sum_to_x(10000)
```

The first matching condition is used; subsequent conditions are ignored.

### Generators and classes

* **Generators** – `@pysnooper.snoop` works with generator functions:

```python
@pysnooper.snoop()
def count_up_to(n):
    i = 0
    while i < n:
        yield i
        i += 1
```

* **Classes** – decorating a class applies the tracer to all its methods (excluding properties and special cases):

```python
@pysnooper.snoop()
class MyClass:
    def method(self, x):
        return x * 2
```

### Disabling tracing globally

Set the environment variable `PYSNOOPER_DISABLED` to `1` to turn off all tracing without changing the code:

```bash
export PYSNOOPER_DISABLED=1
```

## Configuration

The `pysnooper.snoop` decorator can be configured through its keyword arguments. The tests demonstrate the following settings:

| Parameter | Type | Description (as inferred from tests) |
|-----------|------|---------------------------------------|
| `max_variable_length` | `int` or `None` | Limits the length of the string representation of variables shown in the trace. In `test_long_variable_with_custom_max_variable_length` it is set to `200`, causing the output to be truncated to 200 characters. In `test_long_variable_with_infinite_max_variable_length` it is set to `None`, which disables truncation and allows the full representation. |
| `normalize` | (unspecified) | Passed through to the snoop decorator and later to the output‑checking helpers. The exact effect is not shown in the provided code, but the tests use it to control output normalization. |
| `color` | `bool` | Enables or disables colored output. The tests set `color=False` to produce plain (non‑colored) trace lines. |

No environment variables are read by the library in the supplied source files. All configuration is performed by passing arguments directly to `pysnooper.snoop`.

## Testing

Unit tests are run using pytest.

## License

MIT License

Copyright (c) 2019 Ram Rachum and collaborators

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
