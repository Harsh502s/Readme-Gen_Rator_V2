# chalk

Terminal string styling with an expressive, dependency‑free API.

## Overview

`chalk` provides a programmatic API for styling terminal strings with ANSI escape codes. The library is built around a lightweight factory that creates a **chalk instance** whose prototype holds all style getters (e.g., `red`, `bgGreen`, `underline`). Because the `level` property lives on the prototype rather than on each instance, constructing a new `Chalk` object is inexpensive and the property does not appear in `Object.keys()`.

Key design points reflected in the source:

* **Factory‑based construction** – The exported `Chalk` class returns the result of `chalkFactory(options)` from its constructor, allowing the same underlying implementation to be reused for both the default export and custom instances (e.g., `chalkStderr`).

* **Prototype‑based style getters** – Style methods are installed on `createChalk.prototype` via `Object.defineProperties`. This makes the getters available on every instance without per‑instance overhead.

* **Configurable color level** – The `level` property determines which ANSI capabilities are used (basic, 256‑color, truecolor). It can be set directly (`chalk.level = 3`) or derived from environment detection (`supports-color` imports). Separate instances can have independent levels, as shown by `chalkStderr`.

* **Chainable and nestable API** – Styles can be chained (`chalk.red.bgGreen.underline`) and nested (`chalk.red('foo' + chalk.underline('bar') + 'baz')`). The implementation tracks open and close codes, correctly handling line breaks to avoid bleed on macOS.

* **Multiple arguments and automatic casting** – The base function accepts any number of arguments and automatically converts non‑string values (arrays, numbers) to strings before applying styles.

* **Zero side‑effects** – The package declares `"sideEffects": false` and installs style getters only once at module load, ensuring that importing the module does not modify global state.

* **Environment‑driven color support** – The library respects `FORCE_COLOR`, `COLORTERM`, `TERM`, and CI‑related variables to determine the effective color level, as exercised in the test suite.

Overall, `chalk` offers a fast, composable, and environment‑aware way to add ANSI styling to terminal output while keeping instance creation cheap and side‑effect free.

## Installation

Add Chalk to your project with npm:

```sh
npm install chalk
```

> **Note:** Chalk requires Node.js version **>=22** as specified in the `engines` field of `package.json`. The package is published as an ES module (`"type": "module"`).

## Usage

```javascript
import chalk, {Chalk} from '../source/index.js';

// Apply basic styles
console.log(chalk.red('foo'));
console.log(chalk.underline('foo'));
console.log(chalk.bgRed('foo'));

// Apply multiple styles at once
console.log(chalk.red.bgGreen.underline('foo'));

// Nest styles
console.log(chalk.red('foo' + chalk.underline.bgBlue('bar') + '!'));

// Create an isolated Chalk instance with custom options
const instance = new Chalk({level: 0});
console.log(instance.red('foo'));
```

## Configuration

### `chalk.level` / Options `level`

- The `level` property on the default `chalk` instance specifies the color support level.
- It can be set directly (`chalk.level = 2`) or passed when creating a new instance:

```js
import { Chalk } from 'chalk';

const customChalk = new Chalk({ level: 0 });
```

- Accepted values are integers **0‑3**:
  - `0` – all colors disabled  
  - `1` – basic 16‑color support  
  - `2` – 256‑color support  
  - `3` – truecolor (16 million colors) support
- Any value other than `undefined` or an integer from 0 to 3 throws an error.
- Omitting the option or passing `undefined` lets Chalk automatically detect the level.

### Environment variable `FORCE_COLOR`

- `FORCE_COLOR` can force a specific color level regardless of automatic detection.
- Accepted values:
  - `0` – forcefully disable color
  - `1` – force level 1 (basic colors)
  - `2` – force level 2 (256 colors)
  - `3` – force level 3 (truecolor)
  - `true` – enable color but keep the level detection logic
- When set to a numeric value, the level is fixed; the terminal cannot raise it to a higher level.
- Useful for CI environments or when output is not a TTY.

### CLI flags

- `--color` – enable color (equivalent to `FORCE_COLOR=true`).
- `--no-color` – disable color (equivalent to `FORCE_COLOR=0`).
- `--color=256` – explicitly enable 256‑color mode (overrides a non‑zero numeric `FORCE_COLOR`).
- `--color=16m` – explicitly enable truecolor mode (overrides a non‑zero numeric `FORCE_COLOR`).

These flags and the `FORCE_COLOR` environment variable affect both the default `chalk` instance and the `chalkStderr` instance, which is configured based on `stderr` detection.

## API Reference

### Default export
```ts
import chalk from 'chalk';
```
`chalk` is the primary **ChalkInstance**. It is a function that can be called with a string to apply the accumulated styles, and it also provides a large set of chainable style getters (e.g., `chalk.red`, `chalk.bold`, `chalk.bgBlue`, …).

### Named exports

| Export | Type | Description |
|--------|------|-------------|
| `chalkStderr` | `typeof chalk` | A Chalk instance that writes to *stderr* and respects the color level detected for `stderr`. |
| `supportsColor` | `ColorInfo` | Information about the color support of the current stdout stream (level, hasBasic, has256, has16m, …). |
| `supportsColorStderr` | `typeof supportsColor` | Same information but for the stderr stream. |
| `modifierNames` | `readonly ModifierName[]` | List of all supported modifier names (e.g., `"bold"`, `"dim"`, `"italic"`). |
| `foregroundColorNames` | `readonly ForegroundColorName[]` | List of all supported foreground color names (e.g., `"red"`, `"green"`). |
| `backgroundColorNames` | `readonly BackgroundColorName[]` | List of all supported background color names (e.g., `"bgRed"`, `"bgGreen"`). |
| `underlineColorNames` | `readonly UnderlineColorName[]` | List of all supported underline‑color names. |
| `colorNames` | `readonly ColorName[]` | List of all supported combined color names. |
| `modifiers` *(deprecated)* | `readonly ModifierName[]` | Alias of `modifierNames`. |
| `foregroundColors` *(deprecated)* | `readonly ForegroundColorName[]` | Alias of `foregroundColorNames`. |
| `backgroundColors` *(deprecated)* | `readonly BackgroundColorName[]` | Alias of `backgroundColorNames`. |
| `colors` *(deprecated)* | `readonly ColorName[]` | Alias of `colorNames`. |

### `Chalk` class
```ts
export class Chalk {
    constructor(options?: { level?: number });
}
```
Creates a new Chalk instance with an optional `level` (0 – no colors, 1 – basic 16 colors, 2 – 256 colors, 3 – Truecolor). The constructor returns a callable Chalk instance, identical to the one exported as the default.

### `ChalkInstance` (the shape of `chalk` and `chalkStderr`)

A `ChalkInstance` is both a function and an object.  
Calling it with a string returns the string wrapped in the currently accumulated ANSI codes:

```ts
chalk.red('hello'); // → "\u001b[31mhello\u001b[39m"
```

#### Chainable style getters
For every name exported from `modifierNames`, `foregroundColorNames`, `backgroundColorNames`, and `underlineColorNames` a corresponding getter exists on the instance. Examples:

* Modifiers: `chalk.bold`, `chalk.dim`, `chalk.italic`, `chalk.underline`, …
* Foreground colors: `chalk.red`, `chalk.green`, `chalk.yellow`, …
* Background colors: `chalk.bgRed`, `chalk.bgGreen`, `chalk.bgBlue`, …
* Underline colors: `chalk.underlineRgb`, `chalk.underlineHex`, …

These getters return the same `ChalkInstance`, allowing unlimited chaining (e.g., `chalk.bold.red.bgBlue`).

#### Explicit styling methods (defined in `source/index.d.ts`)

| Method | Signature | Returns | Description |
|--------|-----------|---------|-------------|
| `ansi256` | `(index: number) => this` | `this` | Apply an 8‑bit ANSI color (foreground). |
| `bgAnsi256` | `(index: number) => this` | `this` | Apply an 8‑bit ANSI color (background). |
| `rgb` | `(red: number, green: number, blue: number) => this` | `this` | Apply a true‑color (foreground) using RGB components. |
| `bgRgb` | `(red: number, green: number, blue: number) => this` | `this` | Apply a true‑color (background) using RGB components. |
| `hex` | `(color: string) => this` | `this` | Apply a true‑color (foreground) using a hexadecimal string (`#RRGGBB`). |
| `bgHex` | `(color: string) => this` | `this` | Apply a true‑color (background) using a hexadecimal string. |
| `underlineRgb` | `(red: number, green: number, blue: number) => this` | `this` | Set the underline color using RGB values (visible only when an underline style is also applied). |
| `underlineHex` | `(color: string) => this` | `this` | Set the underline color using a hexadecimal string. |

All methods are chainable and return the same `ChalkInstance`, so they can be combined with the style getters.

#### Example usage
```ts
import chalk, {chalkStderr, supportsColor} from 'chalk';

console.log(chalk.bold.rgb(255, 0, 0).underline('Error!'));
chalkStderr.bgHex('#00ff00')('Success on stderr');
console.log(`Color support level: ${supportsColor.level}`);
```

--- 

*All identifiers are exported exactly as they appear in the source files (`source/index.js`, `source/index.d.ts`).*

## Testing

The repository defines a **test** script in `package.json`:

```json
"scripts": {
    "test": "xo && c8 node --test 'test/[!_]*.js' && tsc --noEmit --types node source/index.d.ts"
}
```

Running `npm test` (or `yarn test`) performs three steps:

1. **Linting** – `xo` checks the source code for style and possible errors.
2. **Execution with coverage** – `c8 node --test 'test/[!_]*.js'` runs all test files in the `test` directory that do not start with an underscore and collects coverage information.
3. **Type checking** – `tsc --noEmit --types node source/index.d.ts` verifies that the TypeScript declaration file matches the Node type definitions without emitting compiled output.

### Test files

#### `test/level.js`

* Verifies that setting `chalk.level = 0` disables all color output.
* Confirms that the `.level` property on the base `chalk` instance and on derived color functions (e.g., `chalk.red`) stay in sync.
* Checks that changes to a child color’s `.level` propagate back to the parent and vice‑versa.
* Uses `execaNode` to run the fixture `_fixture.js` in an environment without `FORCE_COLOR`, asserting that no escape codes are emitted (`'testout testerr'`).

#### `test/chalk.js`

* Tests the base function behavior (`chalk('foo')`) and handling of multiple arguments.
* Ensures automatic string conversion for arrays, numbers, and objects with custom `valueOf`/`toString`.
* Validates individual style methods (`underline`, `red`, `bgRed`) and combinations (`chalk.red.bgGreen.underline`).
* Confirms correct nesting of styles, including nesting of the same style type (color, underline, background).
* Checks the `.reset()` method resets all styles.
* Verifies caching of style chains (e.g., `chalk.red.bold`).
* Confirms the alias `grey` works as `gray`.
* Tests variable numbers of arguments, handling of `null`, `undefined`, objects, numbers, booleans, and falsy values.
* Asserts that empty input produces an empty string and that `Function.prototype` methods remain usable on styled functions.
* Validates that line breaks (`\n` and `\r\n`) correctly open and close color codes.
* Tests RGB, HEX, and ANSI 256 conversions across different `level` settings (1, 2, 3) and ensures proper fallback to 16‑color codes when the terminal supports fewer colors.
* Confirms that when `level` is `0`, all color methods return the raw string without escape codes.

Together, these tests exercise the full public API of Chalk, covering level handling, style application, nesting, argument processing, and terminal capability detection. The coverage report generated by `c8` reflects how much of the source is exercised by these tests.

## License

MIT License

Copyright (c) Sindre Sorhus  (https://sindresorhus.com)

Permission is hereby granted, free of charge, to any person obtaining a copy of this software and associated documentation files (the "Software"), to deal in the Software without restriction, including without limitation the rights to use, copy, modify, merge, publish, distribute, sublicense, and/or sell copies of the Software, and to permit persons to whom the Software is furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM, OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE SOFTWARE.
