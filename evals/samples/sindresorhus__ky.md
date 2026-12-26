# ky

A tiny and elegant HTTP client based on the Fetch API.

## Overview

Ky is a tiny and elegant HTTP client based on the Fetch API supporting multiple runtimes.

## Installation

This package requires Node.js version >=22.

## Usage

```js
import ky from 'ky';

const json = await ky.post('https://example.com', {json: {foo: true}}).json();

console.log(json);
//=> {data: '🦄'}
```

With plain `fetch`, it would be:

```js
class HTTPError extends Error {}

const response = await fetch('https://example.com', {
	method: 'POST',
	body: JSON.stringify({foo: true}),
	headers: {
		'content-type': 'application/json'
	}
});

if (!response.ok) {
	throw new HTTPError(`Fetch error: ${response.statusText}`);
}

const json = await response.json();

console.log(json);
//=> {data: '🦄'}
```

If you are using [Deno](https://github.com/denoland/deno), import Ky from a URL. For example, using a CDN:

```js
import ky from 'https://esm.sh/ky';
```

## Configuration

### Proxy support (Node.js)

#### Native proxy support

Node.js 24.5+ supports automatic proxy configuration via environment variables. Set `NODE_USE_ENV_PROXY=1` or use the `--use-env-proxy` CLI flag.

```sh
NODE_USE_ENV_PROXY=1 HTTP_PROXY=http://proxy.example.com:8080 node app.js
```

Or:

```sh
```

Supported environment variables:
- `HTTP_PROXY` / `http_proxy`: Proxy URL for HTTP requests
- `HTTPS_PROXY` / `https_proxy`: Proxy URL for HTTPS requests
- `NO_PROXY` / `no_proxy`: Comma-separated list of hosts to bypass the proxy

#### Using ProxyAgent

For more control, use `ProxyAgent` or `EnvHttpProxyAgent` with the `dispatcher` option.

```js
import ky from 'ky';
import {ProxyAgent} from 'undici';

const proxyAgent = new ProxyAgent('http://proxy.example.com:8080');

const response = await ky('https://example.com', {
	dispatcher: proxyAgent
}).json();
```

Using `EnvHttpProxyAgent` to automatically read proxy settings from environment variables:

```js
import ky from 'ky';
import {EnvHttpProxyAgent} from 'undici';

const proxyAgent = new EnvHttpProxyAgent();

const api = ky.extend({
	dispatcher: proxyAgent
});

const response = await api('https://example.com').json();
```

### Library options (passed to `ky.create` or request calls)

##### fetch

Type: `Function`\
Default: `fetch`

User-defined `fetch` function.
Has to be fully compatible with the [Fetch API](https://developer.mozilla.org/en-US/docs/Web/API/Fetch_API) standard. It must resolve with a `Response`, or a `TypeError` is thrown.

Use-cases:
1. Use the `fetch` wrapper function provided by some frameworks that use server-side rendering (SSR).
2. Add custom instrumentation or logging to all requests.

```js
import ky from 'ky';

const api = ky.create({
	fetch: async (request, init) => {
		const start = performance.now();
		const response = await fetch(request, init);
		const duration = performance.now() - start;
		console.log(`${request.method} ${request.url} - ${response.status} (${Math.round(duration)}ms)`);
		return response;
	}
});

const json = await api('https://example.com').json();
```

##### context

Type: `object`\
Default: `{}`

User-defined data passed to hooks.

This option allows you to pass arbitrary contextual data to hooks without polluting the request itself. The context is available in all hooks and is **guaranteed to always be an object** (never `undefined`), so you can safely access properties without optional chaining.

Use cases:
- Pass authentication tokens or API keys to hooks
- Attach request metadata for logging or debugging
- Implement conditional logic in hooks based on the request context
- Pass serverless environment bindings (e.g., Cloudflare Workers)

**Note:** Context is shallow merged. Top-level properties are merged, but nested objects are replaced. Only enumerable properties are copied.

```js
import ky from 'ky';

// Pass data to hooks
const api = ky.create({
	hooks: {
		beforeRequest: [
			({request, options}) => {
				const {token} = options.context;
				if (token) {
					request.headers.set('Authorization', `Bearer ${token}`);
				}
			}
		]
	}
});

await api('https://example.com', {
	context: {
		token: 'secret123'
	}
}).json();

// Shallow merge: only top-level properties are merged
const instance = ky.create({
	context: {
		a: 1,
		b: {
			nested: true
		}
	}
});

const extended = instance.extend({
	context: {
		b: {
			updated: true
		},
		c: 3
	}
});
// Result: {a: 1, b: {updated: true}, c: 3}
// Note: The original `b.nested` is gone (shallow merge)
```

## Features

- **Hook system** – `Ky.create` runs user‑provided hooks (`init`, `beforeRequest`, `beforeRetry`, `beforeError`) that can modify options, abort the request, or return a custom `Response`.
- **Automatic JSON handling** – When the `json` option is set, the body is stringified, the `Content‑Type: application/json` header is added (unless the user supplied one), and a convenient `.json()` response method parses the response.
- **Schema validation for JSON** – The `.json()` method can accept a `StandardSchemaV1` schema; the parsed JSON is validated against the schema before being returned.
- **Timeout management** – Individual request timeout (`options.timeout`) and a total timeout budget are validated. The internal `raceWithTimeout` utility races the fetch promise against a timer and abort signal, converting a timeout into a `TimeoutError`.
- **AbortController integration** – When the environment supports `AbortController` and `AbortSignal`, Ky creates its own controller, merges it with any user‑provided `signal`, and exposes a managed signal that can cancel the request at any time.
- **Retry support** – A configurable retry limit (`options.retry.limit`) is stored and used to automatically retry failed requests. The `stop` method (exposed via `ky.stop` in a `beforeRetry` hook) can abort the retry cycle.
- **Request and response streaming** – If the runtime supports request streams (`supportsRequestStreams`) Ky sets `options.duplex = 'half'`. It also detects support for response streams (`supportsResponseStreams`) and request bodies that are `ReadableStream`s, allowing cancellation of streaming bodies.
- **FormData and URLSearchParams handling** – When the request body is a `FormData` or `URLSearchParams` instance, Ky removes any automatically added `content‑type` header (unless the user explicitly set one) to let the browser generate the correct multipart boundary.
- **URL helpers** – Input URLs are resolved through `resolveInput` using the `prefix` and `baseUrl` options, providing flexible base‑URL handling. Additional `searchParams` can be merged into the final request URL.
- **Response type shortcuts** – For each supported response type (`json`, `text`, `blob`, `arrayBuffer`, `bytes`), Ky adds a method on the returned promise (e.g., `responsePromise.json()`). These methods automatically set an appropriate `Accept` header on the request if not already present.
- **Maximum response size enforcement** – The `maxResponseSize` option can be set to limit the size of the response body; values must be a non‑negative safe integer or `Infinity`.
- **Error handling enhancements** – Errors are processed through `#throwProcessedError`, preserving abort reasons and converting timeout cases into `TimeoutError`. The library also respects user‑provided abort reasons.
- **Body cancellation** – After a request completes (or fails), Ky cancels both the original request body and any cloned request bodies used for retries, preventing resource leaks.
- **Compatibility checks** – Feature flags (`supportsAbortController`, `supportsAbortSignal`, `supportsFormData`, `supportsResponseStreams`, `supportsRequestStreams`) guard functionality based on the runtime’s capabilities.

## API

### Default export

```ts
import ky from 'ky';
```

The package’s default export is a **KyInstance** – a callable function that performs a request and also provides shortcut methods, factory helpers, and control utilities.

### Request function

```ts
ky(input: Input, options?: Options): ResponsePromise;
```

* **`input`** – a URL string, `URL` object, or `Request` instance.  
* **`options`** – request configuration (see the `Options` type export).

The call returns a **`ResponsePromise`**, which resolves to a `Response`‑like object with convenience body methods (`json()`, `text()`, `blob()`, …). Errors that occur while setting up the request are rejected as a promise, matching the behaviour of the native `fetch()` API.

### Shortcut request methods

All HTTP verbs listed in the internal `requestMethods` constant are exposed as methods on the instance, for example:

```ts
ky.get(input, options);
ky.post(input, options);
ky.put(input, options);
// …and so on for every method in `requestMethods`
```

Each shortcut has the same signature as the main `ky()` function and internally forces the corresponding HTTP method.

### Instance factories

#### `ky.create`

```ts
const newKy = ky.create(newDefaults?: Partial<Options>);
```

Creates a new **KyInstance** whose default options are the result of merging the current instance’s defaults with `newDefaults`. The returned instance inherits all request methods, `create`, `extend`, `stop`, and `retry`.

#### `ky.extend`

```ts
const extendedKy = ky.extend(
    newDefaults?: Partial<Options> |
    ((parentDefaults: Partial<Options>) => Partial<Options>)
);
```

Creates a new **KyInstance** with defaults derived from the current instance’s defaults merged with `newDefaults`. If `newDefaults` is a function, it receives a deep‑cloned copy of the parent defaults, allowing safe mutation inside the callback.

### Control utilities


Both are attached to the instance and can be used to manually stop a request or trigger a retry. Their exact signatures are defined in the library’s internal constants module.

### Exported types (re‑exported for consumers)

| Export | Description |
|--------|-------------|
| `KyInstance` | The callable instance type. |
| `Input` | Accepted request input (`string`, `URL`, or `Request`). |
| `Options` | Full request configuration object. |
| `NormalizedOptions` | Options after internal normalization. |
| `RetryOptions` | Configuration for automatic retries. |
| `ShouldRetryState` | State passed to `shouldRetry` callbacks. |
| `SearchParamsOption` | Type for the `searchParams` option. |
| `Progress` | Shape of progress events. |
| `Hooks` and related hook types (`InitHook`, `BeforeRequestHook`, `BeforeRequestState`, `BeforeRetryHook`, `BeforeRetryState`, `BeforeRetryUpdate`, `BeforeErrorHook`, `BeforeErrorState`, `AfterResponseHook`, `AfterResponseState`) | Types for request/response lifecycle hooks. |
| `ResponsePromise` | Promise returned by request calls, augmented with body methods. |
| `StandardSchemaV1`, `StandardSchemaV1InferOutput`, `StandardSchemaV1Issue` | Types for the built‑in validation schema. |
| `KyRequest` | Internal request representation. |
| `KyResponse` | Internal response representation. |

### Error classes

All error classes are exported directly from the library and can be imported individually.

| Export | Extends | Description |
|--------|---------|-------------|
| `KyError` | `Error` | Base class for all Ky‑specific errors. Has `name = 'KyError'` and a getter `isKyError` that returns `true`. |
| `HTTPError` | `KyError` | Thrown when a response has a non‑2xx status and `throwHttpErrors` is enabled. Contains `response`, `request`, `options`, and a pre‑parsed `data` property (if available). |
| `NetworkError` | `KyError` | Thrown for network‑level failures (e.g., DNS errors, connection refused). Includes the original `request` and the underlying error via the `cause` property. |
| `TimeoutError` | `KyError` | Thrown when a request exceeds the configured timeout. |
| `ResponseSizeError` | `KyError` | Thrown when the response body exceeds `maxResponseSize`. |
| `ForceRetryError` | `KyError` | Used internally to force a retry of the request. |
| `SchemaValidationError` | *none* | Represents validation failures of user‑provided schemas. It does **not** extend `KyError`. |

### Type‑guard helpers

```ts
isKyError(error: unknown): error is KyError;
isHTTPError(error: unknown): error is HTTPError;
isNetworkError(error: unknown): error is NetworkError;
isTimeoutError(error: unknown): error is TimeoutError;
isResponseSizeError(error: unknown): error is ResponseSizeError;
isForceRetryError(error: unknown): error is ForceRetryError;
```

These functions provide reliable runtime checks (including cross‑realm scenarios) and narrow the TypeScript type of the supplied value to the corresponding error class.

## Project Structure

- `source/index.ts`: Main entry point exporting the `ky` instance, types, and error classes.
- `source/core/Ky.ts`: Core implementation containing the main request logic, timeout handling, and options processing.
- `source/core/constants.ts`: Shared constants and helper configuration values.
- `source/types/`: TypeScript type definition files (`ky.ts`, `options.ts`, `ResponsePromise.ts`, `hooks.ts`, `standard-schema.ts`, `request.ts`, `response.ts`).
- `source/errors/`: Error classes (`KyError.ts`, `HTTPError.ts`, `SchemaValidationError.ts`, `NetworkError.ts`, `TimeoutError.ts`, `ResponseSizeError.ts`, `ForceRetryError.ts`, `NonError.ts`).
- `source/utils/`: Utility functions for merging, type guarding, and other internal operations (`merge.ts`, `types.ts`, `type-guards.ts`).
- `test/helpers/`: Test utility helpers (`create-http-test-server.ts`, `parse-body.ts`, `with-page.ts`, `create-large-file.ts`).

## Testing

The project uses **AVA** as the test runner. All test files are located under the `test/` directory.

### Running the test suite locally

1. Install dependencies  

   ```bash
   npm install
   ```

2. Execute the `test` script defined in **package.json**  

   ```bash
   npm test
   ```

   The script performs the following steps:

   * Lint the code with **xo** (`xo`).
   * Build the distribution (`npm run build`).
   * Compile the test TypeScript files (`tsc --project tsconfig.test.json`).
   * Run the AVA test runner (`ava`), which picks up all `test/**/*.ts` files.

   The same command can be used to run only the Node‑only tests:

   ```bash
   npx ava 'test/**' '!test/browser.ts'
   ```

### Browser tests

Browser‑specific tests are located in `test/browser.ts`. They require Playwright and the bundled distribution files.

1. Install Playwright browsers  

   ```bash
   npx playwright install --with-deps
   ```

2. Run the browser test file  

   ```bash
   npm test -- test/browser.ts
   ```

   (The `npm test` script ultimately invokes `ava`, and the file argument is passed directly to AVA.)

### Continuous Integration

The repository’s CI workflow is defined in **.github/workflows/main.yml**. It runs on macOS and tests against three Node.js versions (`latest`, `24`, `22`). The workflow steps are:

1. Checkout the repository.
2. Set up the specified Node.js version.
3. Install dependencies (`npm install`).
4. Run the Node test suite (`npx ava 'test/**' '!test/browser.ts'`).
5. Install Playwright browsers.
6. Run the browser test (`npm test -- test/browser.ts`).

### Environment variables

* `CI` – When set (as in the CI environment), the helper `test/helpers/with-performance.ts` uses a larger tolerance (`allowedOffset = 700`) for timing‑related assertions. Locally the offset is `400`.

These are the only commands, scripts, and environment variables required to execute the test suite.

## License

MIT License

Copyright (c) Sindre Sorhus  (https://sindresorhus.com)

Permission is hereby granted, free of charge, to any person obtaining a copy of this software and associated documentation files (the "Software"), to deal in the Software without restriction, including without limitation the rights to use, copy, modify, merge, publish, distribute, sublicense, and/or sell copies of the Software, and to permit persons to whom the Software is furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM, OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE SOFTWARE.
