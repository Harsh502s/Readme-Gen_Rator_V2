# records

Records is a Python library for making raw SQL queries to relational databases.

## Overview

Records is a library for Python intended for developers, providing SQL for Humans.

## Installation

Of course, the recommended installation method is [pipenv](http://pipenv.org):

    $ pipenv install records[pandas]
    ✨🍰✨

## Usage

```python
import records

DATABASE_URL = 'sqlite:///users.db'

db = records.Database(DATABASE_URL)

rows = db.query('SELECT * FROM persons')
print(rows.export('csv'))
```

## Configuration

- **`DATABASE_URL`** – Environment variable used by Records to obtain the database connection URL when a connection string is not supplied directly in code. The library reads this variable at runtime to configure the underlying SQLAlchemy engine.

## Project structure

- `Makefile`
- `README.rst`
- `HISTORY.rst`
- `records.py`
- `setup.py`
- `tests/__init__.py`
- `tox.ini`

## Testing

To run the test suite, you can use tox or pipenv.

To run tests across multiple Python versions using tox, run:
```
tox
```

To run the tests locally with pipenv, run:
```
make test
```

To run all tests via tox using the Makefile, run:
```
make testall
```

## License

This project is distributed under the ISC License.
