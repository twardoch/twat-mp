# TODO

- [ ] Preserve the original exception type from async workers, or document `RuntimeError` in the API reference.

Before twat 3.0.0 is published, run the suite from this plugin checkout in an
environment with the test and aio extras installed.

```bash
PYTHONPATH="$PWD/../../../src:$PWD/src" python -m pytest
```
