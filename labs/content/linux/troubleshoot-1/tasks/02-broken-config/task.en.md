# A config file with a syntax error

The app reads its settings from `~/app/settings.json`, and it refuses to start because the file is broken. The file should hold four settings: `service` is `orders`, `workers` is `4`, `log_level` is `info` and `debug` is `false`.

Do not guess. Ask the tool that reads JSON: `jq . ~/app/settings.json` prints the parse error, with a line number. Find the mistake and fix it, and keep the four values as they are.

Hint: the error names the place where `jq` got lost, and the real mistake is often on that line or just before it.
