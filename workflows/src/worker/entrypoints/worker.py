"""Worker gestionado: descubre los workflows del paquete `worker.workflows` y los sirve."""

import asyncio
import signal

import mistralai.workflows as workflows


async def main() -> None:
    classes = workflows.discover_all_workflows_in_package("worker.workflows")
    served = asyncio.current_task()
    stopped_by: signal.Signals | None = None

    def _stop(stop_signal: signal.Signals) -> None:
        nonlocal stopped_by
        if stopped_by is not None:
            return
        stopped_by = stop_signal
        if served is not None:
            served.cancel()

    loop = asyncio.get_running_loop()
    for stop_signal in (signal.SIGTERM, signal.SIGINT):
        loop.add_signal_handler(stop_signal, _stop)
    try:
        await workflows.run_worker(classes)
    except asyncio.CancelledError:
        if stopped_by is None:
            raise


if __name__ == "__main__":
    asyncio.run(main())
