# cors

A Go net/http middleware that implements the CORS specification.

## Overview

Package cors provides a net/http handler to handle CORS related requests as defined by http://www.w3.org/TR/cors/. The resulting handler is a standard net/http handler.

## Installation

Install `cors`:

```bash
go get github.com/rs/cors
```

## Usage

```go
func main() {
	mux := http.NewServeMux()
	mux.HandleFunc("/", func(w http.ResponseWriter, r *http.Request) {
		w.Header().Set("Content-Type", "application/json")
		w.Write([]byte("{\"hello\": \"world\"}"))
	})

	// Use default options
	handler := cors.Default().Handler(mux)
	http.ListenAndServe(":8080", handler)
}
```

## Configuration

CORS behavior is controlled by passing an `Options` struct to `cors.New`. The following example demonstrates configuring options:

```go
	c := cors.New(cors.Options{
	    AllowedOrigins:   []string{"foo.com"},
	    AllowedMethods:   []string{http.MethodGet, http.MethodPost, http.MethodDelete},
	    AllowCredentials: true,
	})
```

## API

### Types

#### `Options`
`Options` is a struct used to configure the behavior of the CORS middleware.

Fields:
- `AllowedOrigins []string`: List of origins a cross-domain request can be executed from.
- `AllowOriginFunc func(origin string) bool`: Custom function to validate the origin.
- `AllowOriginRequestFunc func(r *http.Request, origin string) bool`: Custom function to validate the origin using the HTTP request object and origin. (Deprecated: use `AllowOriginVaryRequestFunc` instead).
- `AllowOriginVaryRequestFunc func(r *http.Request, origin string) (bool, []string)`: Custom function to validate the origin and return a list of Vary headers.
- `AllowedMethods []string`: List of methods the client is allowed to use with cross-domain requests.
- `AllowedHeaders []string`: List of non-simple headers the client is allowed to use.
- `ExposedHeaders []string`: Headers safe to expose to the API.
- `MaxAge int`: Duration in seconds that preflight results can be cached.
- `AllowCredentials bool`: Indicates whether requests can include user credentials.
- `AllowPrivateNetwork bool`: Indicates whether to accept cross-origin requests over a private network.
- `OptionsPassthrough bool`: Instructs preflight to let other next handlers process the OPTIONS method.
- `OptionsSuccessStatus int`: Status code to use for successful OPTIONS requests.
- `Debug bool`: Enables additional output to debug server-side CORS issues.
- `Logger Logger`: Custom logger implementation.

### Functions

#### `New`
```go
func New(options Options) *Cors
```
`New` creates a new `Cors` object with the provided `Options`.

### Methods (`*Cors`)

#### `Handler`
```go
func (c *Cors) Handler(h http.Handler) http.Handler
```
`Handler` wraps an `http.Handler` with CORS headers and handling.

#### `HandlerFunc`
```go
func (c *Cors) HandlerFunc(w http.ResponseWriter, r *http.Request)
```
`HandlerFunc` processes an HTTP request and writes CORS headers directly to the `http.ResponseWriter`.

#### `ServeHTTP`
```go
func (c *Cors) ServeHTTP(w http.ResponseWriter, r *http.Request, next http.HandlerFunc)
```
`ServeHTTP` handles CORS preflight and actual requests within a custom chain, calling `next` when appropriate.

## Testing

To run the test suite, use the following command:

```
go test ./itude
```

Dependencies can be retrieved using:

```
go get -v -t -d ./...
```

## License

All source code is licensed under the [MIT License](https://raw.github.com/rs/cors/master/LICENSE).
