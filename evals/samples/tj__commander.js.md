# commander.js

The complete solution for node.js command-line interfaces.

## Overview

Commander is the complete solution for node.js command-line programs.

## Installation

```sh
npm install commander
```

## Usage

```js
import { Command } from 'commander';
const program = new Command();

program
  .name('deploy')
  .version('0.0.1')
  .option('-c, --config <path>', 'set config path', './deploy.conf');

program
  .command('setup [env]')
  .description('run setup commands for all envs')
  .option('-s, --setup_mode <mode>', 'Which setup mode to use', 'normal')
  .action((env, options) => {
    env = env || 'all';
    console.log('read config from %s', program.opts().config);
    console.log('setup for %s env(s) with %s mode', env, options.setup_mode);
  });

program
  .command('exec <script>')
  .alias('ex')
  .description('execute the given remote cmd')
  .option('-e, --exec_mode <mode>', 'Which exec mode to use', 'fast')
  .action((script, options) => {
    console.log('read config from %s', program.opts().config);
    console.log(
      'exec "%s" using %s mode and config %s',
      script,
      options.exec_mode,
      program.opts().config,
    );
  })
  .addHelpText(
    'after',
    `
Examples:
  $ deploy exec sequential
  $ deploy exec async`,
  );

program.parse(process.argv);
```

## Configuration

Options can be configured to check environment variables for option values using the `env()` method. An environment variable is only used if the current option value is undefined, or if the source of the current value is 'default', 'config', or 'env'.

Environment variables referenced in tests include:
- `SILENT`
- `JSON`
- `NO_COLOR`
- `DUAL`
- `NO_DUAL`

## API

The library exposes the following core classes, functions, and exports:

### Exports and Factory Functions

- `program`: A default global instance of `Command`.
- `createCommand(name)`: Factory function that returns a new `Command` instance.
- `createOption(flags, description)`: Factory function that returns a new `Option` instance.
- `createArgument(name, description)`: Factory function that returns a new `Argument` instance.
- `useColor()`: Function that checks environment variables (`NO_COLOR`, `FORCE_COLOR`, `CLICOLOR_FORCE`) to determine if color output should be enabled.

### Classes

- `Command`
- `Option`
- `Argument`
- `Help`
- `CommanderError`
- `InvalidArgumentError` (also exported as `InvalidOptionArgumentError`)

### Option Methods

The `Option` class provides methods for configuring options:

- `default(value, description)`: Sets the default value and optional description for help output.
- `preset(arg)`: Sets a preset value to use when the option is used without an option-argument.
- `conflicts(names)`: Adds option name(s) that conflict with the option.
- `implies(impliedOptionValues)`: Specifies implied option values for when the option is set.
- `env(name)`: Sets an environment variable to check for the option value.
- `argParser(fn)`: Sets a custom handler function for processing option arguments.
- `makeOptionMandatory(mandatory)`: Sets whether the option is mandatory and must have a value after parsing.
- `hideHelp(hide)`: Hides the option in help output.

## Testing

To run tests:

```bash
npm test
```

To run all tests and checks:

```bash
npm run test-all
```

## License

This repository is licensed under the MIT License. See the [LICENSE](LICENSE) file for details.
