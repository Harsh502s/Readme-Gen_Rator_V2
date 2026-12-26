20 repos scored, 0 failed. Same model chain for both systems.

| metric | old single prompt | agent |
|---|---|---|
| faithfulness (supported claims / claims checked) | 91.2% | 97.4% |
| claims checked per README | 18.8 | 13.4 |
| unsupported claims per README | 1.6 | 0.3 |
| missing-section rate | 17.7% | 0.0% |
| tokens per README | 9,756 | 31,635 |
| LLM calls per README | 1.0 | 8.6 |
| latency, seconds (first run) | 0 | 98 |

Agent claims fixed by its revision pass: 7 of 14; lines removed by the final scrub: 7.

| repo | files | old: unsupported / claims | agent: unsupported / claims |
|---|---|---|---|
| pallets/itsdangerous | 46 | 2 / 28 | 0 / 9 |
| kennethreitz/records | 21 | 0 / 20 | 1 / 10 |
| tj/commander.js | 217 | 0 / 17 | 0 / 8 |
| gin-contrib/cors | 19 | 1 / 12 | 0 / 3 |
| sindresorhus/ky | 112 | 1 / 14 | 4 / 51 |
| cool-RR/PySnooper | 44 | 0 / 24 | 0 / 7 |
| jazzband/tablib | 69 | 4 / 23 | 0 / 18 |
| lepture/mistune | 143 | 3 / 21 | 1 / 26 |
| expressjs/cors | 17 | 3 / 15 | 0 / 5 |
| chalk/chalk | 25 | 2 / 21 | 0 / 18 |
| sindresorhus/p-limit | 15 | 0 / 15 | 1 / 8 |
| spf13/cast | 37 | 0 / 20 | 0 / 10 |
| go-chi/cors | 9 | 0 / 17 | 0 / 5 |
| rs/cors | 27 | 1 / 19 | 0 / 3 |
| BurntSushi/toml | 1087 | 4 / 14 | 0 / 27 |
| kennethreitz/maya | 30 | 5 / 14 | 0 / 9 |
| tqdm/tqdm | 77 | 3 / 25 | 0 / 17 |
| jpadilla/pyjwt | 89 | 1 / 20 | 0 / 9 |
| Delgan/loguru | 318 | 3 / 25 | 0 / 7 |
| mahmoud/boltons | 114 | 0 / 11 | 0 / 19 |
