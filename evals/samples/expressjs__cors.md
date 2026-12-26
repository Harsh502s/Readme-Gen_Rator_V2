# cors

Express middleware that adds CORS response headers to HTTP requests.

## Overview

`cors` is a Node.js middleware designed for **Express** and **Connect** applications.  
When added to a request handling chain, it automatically adds the appropriate **CORS** (Cross‑Origin Resource Sharing) response headers so that browsers can determine whether a response may be accessed by client‑side JavaScript.

Key characteristics demonstrated by the source code:

* **Middleware function** – exported from `./lib/index.js` as `module.exports = middlewareWrapper;`. It can be used globally (`app.use(cors())`) or on individual routes (`app.get('/path', cors(), handler)`).

* **Static or dynamic configuration** – the wrapper accepts either an options object or a function that receives the request and a callback, allowing per‑request CORS settings.

* **Pre‑flight handling** – for `OPTIONS` requests the middleware:
  * Generates `Access-Control-Allow-Origin`, `Access-Control-Allow-Credentials`, `Access-Control-Allow-Methods`, `Access-Control-Allow-Headers`, `Access-Control-Max-Age`, and `Access-Control-Expose-Headers` headers.
  * Sends a response with a configurable status (`options.optionsSuccessStatus`) unless `options.preflightContinue` is true, in which case control is passed to the next handler.

* **Actual response handling** – for non‑`OPTIONS` requests it adds the origin, credentials, and exposed‑headers headers before calling `next()`.

* **Dependency on `object-assign` and `vary`** – used to merge default options and to set the `Vary` header when needed.

By integrating this middleware, an Express/Connect server can safely expose resources to browsers from other origins while leaving non‑browser clients unaffected.

## Installation

This package is published to the npm registry. Install it in your project with npm:

```sh
npm install cors
```

## Basic Usage

```javascript
var express = require('express')
var cors = require('cors')
var app = express()

// Enable CORS for every route
app.use(cors())

// Example route – CORS headers are added automatically
app.post('/four-oh-four', function (req, res, next) {
  next()
})
```

## Configuration Options

- **`origin`**: Configures the `Access-Control-Allow-Origin` header. Can be set to:
  - `*`: Allow any origin (default).
  - A string: Set a fixed origin (e.g., `'http://example.com'`).
  - A boolean (`true`/`false`): Reflects the request origin when `true`, or disables CORS when `false`.
  - An array: An array of valid strings and/or regular expressions.
  - A regular expression: Matches the request origin against the expression.
  - A function: A callback function with the signature `function(origin, callback)` where `origin` is the request origin and `callback` has the signature `function(err, allowed)`.
- **`methods`**: Configures the `Access-Control-Allow-Methods` header. Default is `'GET,HEAD,PUT,PATCH,POST,DELETE'`.
- **`preflightContinue`**: Passes the CORS preflight response to the next handler. Default is `false`.
- **`optionsSuccessStatus`**: Provides a status code to use for successful `OPTIONS` requests, for legacy browsers (IE11, various SmartTVs) that choke on `204`. Default is `204`.
- **`credentials`**: Configures the `Access-Control-Allow-Credentials` header.
- **`maxAge`**: Configures the `Access-Control-Max-Age` header.

## API Reference

### Exported function

```js
const cors = require('cors');
```

**Signature**

```ts
cors([optionsOrDelegate]) => (req, res, next) => void
```

| Parameter | Type | Description |
|-----------|------|-------------|
| `optionsOrDelegate` *(optional)* | `Object` | A static configuration object that defines the CORS policy for every request. |
| | `Function` | A delegate that is called for each incoming request. The delegate receives the Express `req` object and a callback `callback(err, options)`. It must invoke the callback with either an error or an options object that will be used for that request. |
| | *omitted* | If no argument is supplied the middleware uses the library’s default configuration (equivalent to `cors({})`). |

The function returns an Express/Connect middleware. The middleware has the standard signature `(req, res, next)` and can be used with `app.use()`, `app.get()`, `app.options()`, etc.

---

### Options object shape

The options object is merged with the library defaults. Only the properties that are referenced in the source code and test suite are documented here.

| Property | Type | Required? | Description |
|----------|------|-----------|-------------|
| `origin` | `string` \| `boolean` \| `RegExp` \| `Array` \| `Function` | optional | Determines the value of the **`Access-Control-Allow-Origin`** response header. * If a function, it is called as `originCallback(requestOrigin, cb)` where `cb(err, resolvedOrigin)` must be invoked. * If any other truthy value, the middleware creates a callback that always returns that value. |
| `methods` | `Array` | optional | List of HTTP methods that are allowed for pre‑flight requests. Used to set **`Access-Control-Allow-Methods`**. |
| `credentials` | `boolean` | optional | When `true`, the **`Access-Control-Allow-Credentials`** header is set to `true`. |
| `maxAge` | `number` | optional | Number of seconds the results of a pre‑flight request can be cached. Sets **`Access-Control-Max-Age`**. |
| `optionsSuccessStatus` | `number` | optional | HTTP status code used for successful OPTIONS (pre‑flight) responses. The default is `204`. |

> **Note:** The middleware merges the supplied options with its internal defaults (`assign({}, defaults, options)`). Any property not listed above will be ignored by the current implementation.

---

### Example usages

```js
// 1. Enable CORS with default settings (allows any origin)
app.use(cors());

// 2. Static configuration object
app.get('/products/:id', cors({
  origin: 'http://example.com',
  methods: ['GET', 'POST'],
  credentials: true,
  maxAge: 3600,
  optionsSuccessStatus: 200
}), handler);

// 3. Dynamic configuration per request
function dynamicOptions(req, cb) {
  if (req.path.startsWith('/private')) {
    cb(null, { origin: 'https://trusted.com', credentials: true });
  } else {
    cb(null, { origin: '*' });
  }
}
app.use(cors(dynamicOptions));
```

The exported `cors` function can therefore be used as:

* `app.use(cors())` – global middleware with defaults.  
* `app.get('/route', cors(options), handler)` – route‑specific static options.  
* `app.use(cors(delegateFunction))` – per‑request dynamic options.

## Testing

The test suite validates the middleware behavior using Mocha, Supertest, and code coverage reporting via NYC. It executes linting and runs tests against example Express applications, issue reproductions, error response handling, and various configuration options.

To run the test suite and code linting:

```bash
npm test
```

To run tests in CI mode with code coverage reporting:

```bash
npm run test-ci
```

To run the linter:

```bash
npm run lint
```

## License

(The MIT License)

Copyright (c) 2013 Troy Goode 

Permission is hereby granted, free of charge, to any person obtaining
a copy of this software and associated documentation files (the
'Software'), to deal in the Software without restriction, including
without limitation the rights to use, copy, modify, merge, publish,
distribute, sublicense, and/or sell copies of the Software, and to
permit persons to whom the Software is furnished to do so, subject to
the following conditions:

The above copyright notice and this permission notice shall be
included in all copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED 'AS IS', WITHOUT WARRANTY OF ANY KIND,
EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF
MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT.
IN NO EVENT SHALL THE AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY
CLAIM, DAMAGES OR OTHER LIABILITY, WHETHER IN AN ACTION OF CONTRACT,
TORT OR OTHERWISE, ARISING FROM, OUT OF OR IN CONNECTION WITH THE
SOFTWARE OR THE USE OR OTHER DEALINGS IN THE SOFTWARE.
