# loguru

Loguru is a Python library that aims to bring enjoyable logging with a single pre-configured logger object.

## Overview

The Loguru library provides a pre-instanced logger to facilitate dealing with logging in Python, imported simply via `from loguru import logger`. 

The core components of loguru include:
- `loguru/__init__.py`: Initializes the library, defines the pre-configured `logger` instance using `_Logger` and `_Core`, handles auto-initialization to `sys.stderr`, and registers an exit handler.
- `loguru/_logger.py`: Contains the `Logger` class, which dispatches logging messages to configured handlers and provides methods such as `add` and `catch`.
- `loguru/__init__.pyi`: Provides type definitions and protocols for records, handlers, and configuration dictionaries used throughout the library.

## Installation

To install loguru, configure your `pyproject.toml` with the required build system and project dependencies:

```toml
[build-system]
build-backend = "flit_core.buildapi"
requires = ["flit_core>=3,<5"]

[project]
name = "loguru"
requires-python = ">=3.5"
dependencies = [
  "colorama>=0.3.4 ; sys_platform=='win32'",
  "aiocontextvars>=0.2.0 ; python_version<'3.7'",
  "win32-setctime>=1.0.0 ; sys_platform=='win32'",
]
```

## Usage

```python
from loguru import logger

logger.info("Test")
```

## Configuration

Handlers manage log outputs with settings such as:
- Sinks (targets for log messages)
- Formatting (supporting dynamic or static formatting, colorization, and serialization)
- Filtering and level thresholds
- Enqueuing for asynchronous or multi-process safety (supporting custom multiprocessing contexts)

File sinks support path formatting (including time-based fields using `{"time": FileDateFormatter()}`), automatic directory creation, file watching, and rotation based on conditions like size, frequency, daytime, or duration, alongside retention management via glob patterns.

## API

### Main Modules and Classes

- `loguru`
- `loguru.logger`
- `Logger`

### Type Hints and Internal Types

- `Logger`
- `Message`
- `Record`
- `Level`
- `Catcher`
- `Contextualizer`
- `AwaitableCompleter`
- `RecordFile`
- `RecordLevel`
- `RecordThread`
- `RecordProcess`
- `RecordException`

## Testing

Tests can be run by executing `python -m pip install --upgrade pip` followed by testing dependencies. 

Environment variables starting with `LOGURU_` are checked during testing (`check_env_variables` in `tests/conftest.py`), and a `RuntimeWarning` is issued if any are detected as they may interfere with the tests.

## License

This project is licensed under the MIT License - see the `LICENSE` file for details.
