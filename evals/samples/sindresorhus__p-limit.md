# p-limit

Limit the number of concurrently running async functions.

## Overview

p-limit provides a function to control concurrency of promise-returning or async functions.

## Installation

```sh
npm install p-limit
```

## Usage

```js
import pLimit from 'p-limit';

// Create a limiter that allows at most 3 promises to run concurrently
const limit = pLimit(3);

// Wrap async calls with the limiter
const tasks = [
	limit(() => fetch('https://example.com/first')),
	limit(() => fetch('https://example.com/second')),
	limit(() => fetch('https://example.com/third')),
	limit(() => fetch('https://example.com/fourth')),
];

// Only three fetches are active at any time
const results = await Promise.all(tasks);
console.log(results);
```

## Configuration

`pLimit` can be configured in two ways when it is created.

### 1. Pass a numeric concurrency value  

```js
const limit = pLimit(5);
```

* `concurrency` must be an integer greater than 0 or `Infinity`.
* If the value does not satisfy this requirement a `TypeError` is thrown with the message  
  `Expected \`concurrency\` to be a number from 1 and up`.

### 2. Pass an options object  

```js
const limit = pLimit({
    concurrency: 5,
    rejectOnClear: true,   // optional, defaults to false
});
```

| Property          | Type      | Description |
|-------------------|-----------|-------------|
| `concurrency`     | `number`  | Same validation rules as the numeric form – an integer ≥ 1 or `Infinity`. |
| `rejectOnClear`   | `boolean` | Determines the behaviour of `limit.clearQueue()`.* `false` (default): the queue is emptied silently.* `true`: each pending task is rejected with an `AbortError` (`AbortSignal.abort().reason`). |

If `rejectOnClear` is provided but is not a boolean, a `TypeError` is thrown with the message  
`Expected \`rejectOnClear\` to be a boolean`.

These are the only configuration options supported by the exported function.

## API

### pLimit(concurrency)

Returns the `limit` function.

#### concurrency

Type: `number | object`  
Minimum: `1`

Concurrency limit. You can pass a number or an options object with a `concurrency` property.

#### rejectOnClear

Type: `boolean`  
Default: `false`

Reject pending promises with an `AbortError` when `clearQueue()` is called.

### limit(fn, ...args)

The `limit` function accepts a promise-returning or async function `fn`, along with any arguments `...args` to pass to it, and returns a `promise` for its result.

### limit.clearQueue()

Discards all queued functions that have not yet started running.

## Testing

The repository ships a test suite in **`test.js`**.  
The tests are written with **AVA** and are lint‑checked with **XO**; type‑definition correctness is verified with **TSD**.

### Running the tests locally

```bash
npm install
npm test
```

The `npm test` script defined in **`package.json`** executes the three tools in sequence:

```json
{
  "scripts": {
    "test": "xo && ava && tsd"
  }
}
```

### Continuous‑integration

## License

MIT License

Copyright (c) Sindre Sorhus  (https://sindresorhus.com)

Permission is hereby granted, free of charge, to any person obtaining a copy of this software and associated documentation files (the "Software"), to deal in the Software without restriction, including without limitation the rights to use, copy, modify, merge, publish, distribute, sublicense, and/or sell copies of the Software, and to permit persons to whom the Software is furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM, OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE SOFTWARE.
