"""Loopback-only TCP shaping for reproducible client transport benchmarks."""

import argparse
import asyncio
from dataclasses import dataclass
from math import isfinite


@dataclass
class Pacing:
    kbps: float
    one_way_ms: float
    wire_free_at: float = 0.0

    def delivery_at(self, arrival: float, size: int) -> float:
        self.wire_free_at = max(arrival, self.wire_free_at)
        if self.kbps:
            self.wire_free_at += size * 8 / (self.kbps * 1000)
        return self.wire_free_at + self.one_way_ms / 1000


async def relay(reader, writer, pacing):
    loop = asyncio.get_running_loop()
    pending = asyncio.Queue(maxsize=16)

    async def receive():
        while block := await reader.read(1024):
            await pending.put((loop.time(), block))
        await pending.put(None)

    async def send():
        while (entry := await pending.get()) is not None:
            arrival, block = entry
            wait = pacing.delivery_at(arrival, len(block)) - loop.time()
            if wait > 0:
                await asyncio.sleep(wait)
            writer.write(block)
            await writer.drain()
        if writer.can_write_eof():
            writer.write_eof()

    async with asyncio.TaskGroup() as group:
        group.create_task(receive())
        group.create_task(send())


async def run(listen_port, target_port, upload_kbps, download_kbps, one_way_ms):
    async def connection(client_reader, client_writer):
        target_writer = None
        try:
            async with asyncio.timeout(330):
                target_reader, target_writer = await asyncio.open_connection("127.0.0.1", target_port)
                async with asyncio.TaskGroup() as group:
                    group.create_task(relay(client_reader, target_writer, Pacing(upload_kbps, one_way_ms)))
                    group.create_task(relay(target_reader, client_writer, Pacing(download_kbps, one_way_ms)))
        except (OSError, TimeoutError):
            pass
        except ExceptionGroup as exc:
            _, unhandled = exc.split((OSError, TimeoutError))
            if unhandled is not None:
                raise unhandled from None
        finally:
            client_writer.close()
            if target_writer is not None:
                target_writer.close()

    server = await asyncio.start_server(connection, "127.0.0.1", listen_port, limit=16384)
    print(f"Loopback shaping: 127.0.0.1:{listen_port} -> 127.0.0.1:{target_port}", flush=True)
    async with server:
        await server.serve_forever()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--listen-port", default=7860, type=int)
    parser.add_argument("--target-port", default=7861, type=int)
    parser.add_argument("--upload-kbps", default=0.0, type=float)
    parser.add_argument("--download-kbps", default=0.0, type=float)
    parser.add_argument("--one-way-ms", default=0.0, type=float)
    args = parser.parse_args()
    if (args.listen_port == args.target_port
            or not all(1 <= port <= 65535 for port in (args.listen_port, args.target_port))
            or not all(isfinite(value) and 0 <= value <= limit for value, limit in (
                (args.upload_kbps, 1_000_000), (args.download_kbps, 1_000_000), (args.one_way_ms, 5000)
            ))):
        parser.error("Use distinct valid ports and bounded, nonnegative rates and latency")
    try:
        asyncio.run(run(args.listen_port, args.target_port, args.upload_kbps, args.download_kbps, args.one_way_ms))
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
