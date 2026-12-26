# itsdangerous

Various helpers to pass data to untrusted environments and ensure it has not been tampered with through cryptographic signing.

## Overview

ItsDangerous provides helpers to pass data to untrusted environments and to get it back safe and sound by cryptographically signing data to ensure that tokens have not been tampered with. It supports custom serialization, data compression, and adding or automatically verifying timestamps when loading tokens.

## Installation

Install and update using `pip`:

```text
pip install -U itsdangerous
```

## Usage

Here's how you could generate a token for transmitting a user's id and
name between web requests.

```python
from itsdangerous import URLSafeSerializer
auth_s = URLSafeSerializer("secret key", "auth")
token = auth_s.dumps({"id": 5, "name": "itsdangerous"})

print(token)
# eyJpZCI6NSwibmFtZSI6Iml0c2Rhbmdlcm91cyJ9.6YP6T0BaO67XP--9UzTrmurXSmg

data = auth_s.loads(token)
print(data["name"])
# itsdangerous
```

## Configuration

The code reads the following environment variable:

- `SECRET_KEY`: A long random string of bytes used to secure signatures. Read via `os.environ.get("SECRET_KEY")`.

## Project structure

Core source files and modules:

- `src/itsdangerous/signer.py`: Contains the `Signer` class and signing-related classes and algorithms (`HMACAlgorithm`, `NoneAlgorithm`, `SigningAlgorithm`).
- `src/itsdangerous/serializer.py`: Contains the `Serializer` class for serializing and signing data.
- `tests/test_itsdangerous/test_signer.py`: Test suite for the signer functionality.

## Testing

The test files available in the repository are:

* `tests/test_itsdangerous/test_timed.py`
* `tests/test_itsdangerous/test_signer.py`
* `tests/test_itsdangerous/test_url_safe.py`
* `tests/test_itsdangerous/test_serializer.py`

## License

LICENSE.txt
