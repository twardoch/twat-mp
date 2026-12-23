# Plan

## Async worker errors

`aiomultiprocess` returns a worker failure as a traceback string, so `AsyncMultiPool` raises
`RuntimeError` whatever the original type was. Either wrap the worker to return the exception
object, or state this in the API reference.
