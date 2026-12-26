# cast

A Go library for easy and safe type casting.

## Overview

The **cast** package supplies a collection of functions that convert a value of any Go type (`any`) to a specific target type.  
Its primary goal is to make these conversions **easy** to use while keeping them **safe**—invalid conversions result in a zero value (or an error) rather than a panic.

### Core design points

* **Simple API** – Functions are named `To` (e.g., `ToBool`, `ToString`, `ToInt64`) and return the converted value directly.  
  Parallel `ToE` variants return the value **and** an `error` so callers can distinguish a successful conversion from a zero‑value fallback.

* **Generic number conversion** – `ToNumber[T]` uses the generic constraint `Basic` (declared in `cast.go`) to support all basic numeric types.

* **Consistent error handling** – Two format strings are defined:
  ```go
  const errorMsg  = "unable to cast %#v of type %T to %T"
  const errorMsgWith = "unable to cast %#v of type %T to %T: %w"
  ```
  These are used throughout the package to produce uniform error messages.

* **Helper for panic on error** – The `Must` helper (commented in `cast.go`) wraps a cast call and panics if the returned error is non‑nil, giving callers a concise way to enforce successful conversion.

* **Broad type coverage** – Conversions are provided for:
  * Primitive scalars (`bool`, `string`, numeric types, `time.Duration`)
  * Slices of those primitives (`ToBoolSlice`, `ToStringSlice`, `ToIntSlice`, …)
  * Time values via `ToTimeInDefaultLocationE`, which accepts `time.Time`, strings, `json.Number`, signed/unsigned integers, and `nil`, converting each to a `time.Time` in a specified location.

* **Performance awareness** – The benchmark suite (`BenchmarkCast` in `cast_test.go`) measures the cost of each conversion function, indicating that the library is intended to be efficient for repeated use.

Together, these elements form a small, focused toolkit for reliably converting dynamic data (such as values read from JSON, YAML, or other loosely typed sources) into concrete Go types.

## Installation

Add the library to your module by running:

```sh
go get github.com/spf13/cast@latest
```

or by adding the import directly in a source file; the next `go build` or `go test` will automatically add the requirement to your `go.mod`:

```go
import "github.com/spf13/cast"
```

The module declares compatibility with Go 1.21 and later:

```go
module github.com/spf13/cast

go 1.21.0
```

## Usage

Below are basic examples that illustrate how to convert between common Go types using the functions provided by **cast**.

### Convert to `string`

```go
fmt.Println(cast.ToString("example"))          // "example"
fmt.Println(cast.ToString(42))                 // "42"
fmt.Println(cast.ToString(3.14))               // "3.14"
fmt.Println(cast.ToString([]byte("bytes")))    // "bytes"
fmt.Println(cast.ToString(nil))                // ""
```

### Convert to `int`

```go
fmt.Println(cast.ToInt("52"))          // 52
fmt.Println(cast.ToInt(52.0))          // 52
fmt.Println(cast.ToInt(uint64(52)))    // 52
```

### Convert to `bool`

```go
fmt.Println(cast.ToBool(true))               // true
fmt.Println(cast.ToBool("true"))             // true
fmt.Println(cast.ToBool(1))                  // true
fmt.Println(cast.ToBool([]string{"yes"}))    // true
```

### Convert a map to `map[string]string`

```go
input := map[string]any{
    "name": "Alice",
    "age":  30,
}
m, err := cast.ToStringMapStringE(input)
if err != nil {
    log.Fatalf("conversion failed: %v", err)
}
fmt.Println(m) // map[age:30 name:Alice]
```

### Convert a map to `map[string][]string`

```go
input := map[string]any{
    "tags": []any{"go", "cast"},
    "ids":  []int{1, 2, 3},
}
m, err := cast.ToStringMapStringSliceE(input)
if err != nil {
    log.Fatalf("conversion failed: %v", err)
}
fmt.Println(m) // map[ids:[1 2 3] tags:[go cast]]
```

### Convert a map to `map[string]int`

```go
input := map[any]any{
    "one":   "1",
    "two":   2,
    "three": float64(3),
}
m, err := cast.ToStringMapIntE(input)
if err != nil {
    log.Fatalf("conversion failed: %v", err)
}
fmt.Println(m) // map[one:1 three:3 two:2]
```

### Convert a map to `map[string]bool`

```go
input := map[string]any{
    "enabled":  "true",
    "debug":    false,
    "verbose":  1,
}
m, err := cast.ToStringMapBoolE(input)
if err != nil {
    log.Fatalf("conversion failed: %v", err)
}
fmt.Println(m) // map[debug:false enabled:true verbose:true]
```

### Convert a slice to `[]bool`

```go
input := []any{"true", 0, 1, "false"}
b := cast.ToBoolSlice(input)
fmt.Println(b) // [true false true false]
```

These snippets demonstrate the most common conversion patterns. All `To…` functions return the zero value of the target type on failure, while the `To…E` variants also return an error that can be inspected for conversion problems.

## API Reference

| Function | Signature |
|----------|-----------|
| `ToString` | `func ToString(i any) string` |
| `ToStringMapStringE` | `func ToStringMapStringE(i any) (map[string]string, error)` |
| `ToStringMapStringSliceE` | `func ToStringMapStringSliceE(i any) (map[string][]string, error)` |
| `ToInt` | `func ToInt(i any) int` |
| `ToBool` | `func ToBool(i any) bool` |
| `ToBoolSlice` | `func ToBoolSlice(i any) []bool` |
| `ToStringMapBoolE` | `func ToStringMapBoolE(i any) (map[string]bool, error)` |
| `ToStringMapIntE` | `func ToStringMapIntE(i any) (map[string]int, error)` |

## Testing

The package includes unit tests and benchmarks located in test files across the repository, such as:
- `basic_test.go`
- `indirect_test.go`
- `map_test.go`
- `number_internal_test.go`
- `number_test.go`
- `slice_test.go`

## License

The MIT License (MIT)

Copyright (c) 2014 Steve Francia

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
