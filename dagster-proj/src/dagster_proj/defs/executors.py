import dagster as dg

@dg.definitions
def executors() -> dg.Definitions:
    return dg.Definitions(
        executor=dg.in_process_executor
    )
