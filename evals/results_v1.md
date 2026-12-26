20 repos scored, 0 failed. Same model chain for both systems.

| metric | old single prompt | agent |
|---|---|---|
| faithfulness (supported claims / claims checked) | 91.2% | 100.0% |
| claims checked per README | 18.8 | 6.6 |
| unsupported claims per README | 1.6 | 0.0 |
| missing-section rate | 17.7% | 23.0% |
| tokens per README | 9,756 | 21,863 |
| LLM calls per README | 1.0 | 6.1 |
| latency, seconds (first run) | 9 | 52 |

Agent claims fixed by its revision pass: 1 of 1; lines removed by the final scrub: 0.

| repo | files | old: unsupported / claims | agent: unsupported / claims |
|---|---|---|---|
| pallets/itsdangerous | 46 | 2 / 28 | 0 / 7 |
| kennethreitz/records | 21 | 0 / 20 | 0 / 13 |
| tj/commander.js | 217 | 0 / 17 | 0 / 39 |
| sindresorhus/ky | 112 | 1 / 14 | 0 / 5 |
| gin-contrib/cors | 19 | 1 / 12 | 0 / 2 |
| cool-RR/PySnooper | 44 | 0 / 24 | 0 / 12 |
| jazzband/tablib | 69 | 4 / 23 | 0 / 8 |
| lepture/mistune | 143 | 3 / 21 | 0 / 2 |
| chalk/chalk | 25 | 2 / 21 | 0 / 3 |
| sindresorhus/p-limit | 15 | 0 / 15 | 0 / 2 |
| spf13/cast | 37 | 0 / 20 | 0 / 3 |
| rs/cors | 27 | 1 / 19 | 0 / 0 |
| kennethreitz/maya | 30 | 5 / 14 | 0 / 8 |
| tqdm/tqdm | 77 | 3 / 25 | 0 / 6 |
| jpadilla/pyjwt | 89 | 1 / 20 | 0 / 6 |
| Delgan/loguru | 318 | 3 / 25 | 0 / 3 |
| mahmoud/boltons | 114 | 0 / 11 | 0 / 6 |
| expressjs/cors | 17 | 3 / 15 | 0 / 5 |
| go-chi/cors | 9 | 0 / 17 | 0 / 1 |
| BurntSushi/toml | 1087 | 4 / 14 | 0 / 1 |
