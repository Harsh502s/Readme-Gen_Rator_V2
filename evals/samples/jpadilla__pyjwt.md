# pyjwt

A Python implementation of JSON Web Token (JWT).

## Overview

PyJWT is a Python implementation of JSON Web Tokens. The package provides modules and functions for handling JSON Web Tokens (JWT), JSON Web Signatures (JWS), JSON Web Keys (JWK), and JWK sets. 

The package exports the following core components through `jwt/__init__.py`:
- Classes: `PyJWT`, `PyJWS`, `PyJWKClient`, `PyJWK`, and `PyJWKSet`
- Functions: `encode`, `decode`, `decode_complete`, `get_unverified_header`, `register_algorithm`, `unregister_algorithm`, and `get_algorithm_by_name`
- Warnings: `InsecureKeyLengthWarning`
- Exceptions: `DecodeError`, `ExpiredSignatureError`, `ImmatureSignatureError`, `InvalidAlgorithmError`, `InvalidAudienceError`, `InvalidIssuedAtError`, `InvalidIssuerError`, `InvalidKeyError`, `InvalidSignatureError`, `InvalidTokenError`, `MissingRequiredClaimError`, `PyJWKClientConnectionError`, `PyJWKClientError`, `PyJWKError`, `PyJWKSetError`, and `PyJWTError`

## Installation

You can install ``PyJWT`` with ``pip``:

```console
$ pip install pyjwt
```

Cryptographic Dependencies (Optional)
-------------------------------------

If you are planning on encoding or decoding tokens using certain digital signature algorithms (like RSA or ECDSA), you will need to install the cryptography library. This can be installed explicitly, or as a required extra in the ``pyjwt`` requirement:

```console
$ pip install pyjwt[crypto]
```

The ``pyjwt[crypto]`` format is recommended in requirements files in projects using ``PyJWT``, as a separate ``cryptography`` requirement line may later be mistaken for an unused requirement and removed.

## Usage

Encoding & Decoding Tokens with HS256:

```python
>>> import jwt
>>> key = "secret"
>>> encoded = jwt.encode({"some": "payload"}, key, algorithm="HS256")
>>> jwt.decode(encoded, key, algorithms="HS256")
{'some': 'payload'}
```

Encoding & Decoding Tokens with RS256 (RSA):

```python
>>> import jwt
>>> encoded = jwt.encode({"some": "payload"}, private_key, algorithm="RS256")
>>> jwt.decode(encoded, public_key, algorithms=["RS256"])
{'some': 'payload'}
```

## Configuration

The following environment variables are read by the provided configuration files:

- `PIP_DISABLE_PIP_VERSION_CHECK`
- `PYTHONDONTWRITEBYTECODE`

## Project structure

The repository is organized into the following main directories and modules:

- `jwt`: The main package containing core implementation files such as `jwt/api_jwt.py`.
- `tests`: Contains test files including `tests/test_api_jwt.py` and `tests/test_api_jws.py`.

## Testing

You can run tests from the project root after cloning with:

```
$ tox
```

## License

This project is licensed under the MIT License. See the `LICENSE` file for details.
