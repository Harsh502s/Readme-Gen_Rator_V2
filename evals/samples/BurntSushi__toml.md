# toml

A Go package for decoding and encoding TOML data using reflection.

## Overview

This repository provides a Go package that implements decoding and encoding of TOML files, featuring a reflection interface similar to Go's standard library `json` and `xml` packages. 

It supports TOML v1.0.0, as specified at https://toml.io.

## Installation

To install the `tomlv` tool, run:

```
$ go install github.com/BurntSushi/toml/cmd/tomlv@master
```

## Usage

To decode TOML data into Go structures, use `toml.DecodeFile`, `toml.Decode`, or `toml.Unmarshal`.

```go
type (
	example struct {
		Title      string
		Desc       string
		Integers   []int
		Floats     []float64
		Times      []fmtTime
		Duration   []time.Duration
		Distros    []distro
		Servers    map[string]server
		Characters map[string][]struct {
			Name string
			Rank string
		}
	}

	server struct {
		IP       string
		Hostname string
		Enabled  bool
	}

	distro struct {
		Name     string
		Packages string
	}

	fmtTime struct{ time.Time }
)

var config example
meta, err := toml.DecodeFile("example.toml", &config)
if err != nil {
	fmt.Fprintln(os.Stderr, err)
	os.Exit(1)
}
```

Decoding byte slices using `toml.Unmarshal`:

```go
o := &order{}

err := toml.Unmarshal([]byte(blob), o)
if err != nil {
	log.Fatal(err)
}
```

## Testing

The repository contains the following test and benchmark files:
- `decode_test.go`
- `encode_test.go`
- `bench_test.go`
- `lex_test.go`
- `fuzz_test.go`

## License

This software is licensed under the MIT License.

```
The MIT License (MIT)

Copyright (c) 2013 TOML authors

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in
all copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN
THE SOFTWARE.
```

Struct field handling in `type_fields.go` is adapted from code in `encoding/json`:

```
Copyright 2010 The Go Authors.  All rights reserved.
Use of this source code is governed by a BSD-style
license that can be found in the Go distribution.
```
