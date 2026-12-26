# maya

Human-friendly datetimes for Python.

## Overview

Maya is a Python library that provides datetime and interval manipulation utilities, featuring the `MayaDT` datetime object and `MayaInterval` for handling time intervals, durations, splitting, quantization, and iCalendar output.

## Installation

Installation is easy, with:

    $ pip install maya

To install maya from the source code, you can clone the public repository:

    $ git clone git://github.com/kennethreitz/maya.git

Or, download the tarball:

    $ curl -OL https://github.com/kennethreitz/maya/tarball/master

Once you have a copy of the source, you can embed it in your own Python package, or install it into your site-packages easily:

    $ pip install .

## Usage

```python
import maya
import time
from datetime import datetime
from maya import MayaInterval

# Get current moment
maya.now()

# Parse human-readable datetimes
tomorrow = maya.when('tomorrow')
tomorrow.slang_date()
tomorrow.slang_time()

# Format outputs
tomorrow.iso8601()
tomorrow.rfc2822()
tomorrow.rfc3339()
tomorrow.datetime()

# Parse and convert timezones
scraped = '2016-12-16 18:23:45.423992+00:00'
maya.parse(scraped).datetime(to_timezone='US/Eastern', naive=True)
rand_day = maya.when('2011-02-07', timezone='US/Eastern')

# Create from standard Python types
maya.MayaDT.from_datetime(datetime.utcnow())
maya.MayaDT.from_struct(time.gmtime())
maya.MayaDT(time.time())

# Manipulate datetime properties and add time
rand_day.day
rand_day.add(days=10).day
rand_day.timezone

# Generate intervals
maya.intervals(start=maya.now(), end=maya.now().add(days=1), interval=60*60)

# Use snap modifiers
dt = maya.when('Mon, 21 Feb 1994 21:21:42 GMT')
dt.snap('@d+3h').rfc2822()

# Work with MayaInterval
event_start = maya.now()
event_end = event_start.add(hours=1)
MayaInterval(start=event_start, end=event_end)
```

## Configuration

The documentation build can be configured using the following environment variables:

- `SPHINXBUILD`: Points to the Sphinx build executable (defaults to `python -msphinx` on Windows).
- `SPHINXOPTS`: Additional command-line options passed to Sphinx.

## Testing

To test the maya source code against all supported python versions you should use *tox*:

```bash
cd ~/work/maya
pip install tox
tox
```

However, if you want to test your code on certain circumstances you can create a *virtualenv*:

```
cd ~/work/maya
virtualenv env
source env/bin/activate
pip install -e '.[dev]'
commands = coverage run --parallel -m pytest -s --failed-first
```

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.
