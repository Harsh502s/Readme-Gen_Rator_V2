# cors

Official CORS middleware for the Gin framework.

## Overview

**CORS (Cross-Origin Resource Sharing)** middleware for [Gin](https://github.com/gin-gonic/gin).

- Enables flexible CORS handling for your Gin-based APIs.
- Highly configurable: origins, methods, headers, credentials, and more.

## Installation

To install the package, run:

```bash
go get github.com/gin-contrib/cors
```

## Usage

```go
package main

import (
	"time"

	"github.com/gin-contrib/cors"

	"github.com/gin-gonic/gin"
)

func main() {
	router := gin.Default()
	// CORS for https://foo.com and https://github.com origins, allowing:
	// - PUT and PATCH methods
	// - Origin header
	// - Credentials share
	// - Preflight requests cached for 12 hours
	router.Use(cors.New(cors.Config{
		AllowOrigins:     []string{"https://foo.com"},
		AllowMethods:     []string{"PUT", "PATCH"},
		AllowHeaders:     []string{"Origin"},
		ExposeHeaders:    []string{"Content-Length"},
		AllowCredentials: true,
		AllowOriginFunc: func(origin string) bool {
			return origin == "https://github.com"
		},
		MaxAge: 12 * time.Hour,
	}))

	if err := router.Run(); err != nil {
		panic(err)
	}
}
```

## Configuration

The `Config` struct provides the following options:

- `AllowAllOrigins`: bool
- `AllowOrigins`: []string (A list of origins a cross-domain request can be executed from. If the special "*" value is present in the list, all origins will be allowed. Default value is [])
- `AllowOriginFunc`: func(origin string) bool (A custom function to validate the origin. It takes the origin as an argument and returns true if allowed or false otherwise. If this option is set, the content of AllowOrigins is ignored.)
- `AllowOriginWithContextFunc`: func(c *gin.Context, origin string) bool (Same as AllowOriginFunc except also receives the full request context. This function should use the context as a read only source and not have any side effects on the request, such as aborting or injecting values on the request.)
- `AllowMethods`: []string (A list of methods the client is allowed to use with cross-domain requests. Default value is simple methods (GET, POST, PUT, PATCH, DELETE, HEAD, and OPTIONS))
- `AllowPrivateNetwork`: bool (Indicates whether the response should include allow private network header)
- `AllowHeaders`: []string (List of non simple headers the client is allowed to use with cross-domain requests.)
- `AllowCredentials`: bool (Indicates whether the request can include user credentials like cookies, HTTP authentication or client side SSL certificates.)
- `ExposeHeaders`: []string (Indicates which headers are safe to expose to the API of a CORS API specification)
- `MaxAge`: time.Duration (Indicates how long (with second-precision) the results of a preflight request can be cached)
- `AllowWildcard`: bool (Allows to add origins like http://some-domain/*, https://api.* or http://some.*.subdomain.com)
- `AllowBrowserExtensions`: bool (Allows usage of popular browser extensions schemas)
- `CustomSchemas`: []string (Allows to add custom schema like tauri://)
- `AllowWebSockets`: bool (Allows usage of WebSocket protocol)
- `AllowFiles`: bool (Allows usage of file:// schema (dangerous!) use it only when you 100% sure it's needed)
- `OptionsResponseStatusCode`: int (Allows to pass custom OPTIONS response status code for old browsers / clients)

## Testing

To run the test suite, use the following command:

```bash
make test
```

To view test coverage in a browser, run:

```bash
make coverage
```

## License

MIT License

Copyright (c) 2016 Gin-Gonic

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
