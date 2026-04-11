#!/usr/bin/env python3
from __future__ import annotations

import argparse
import asyncio

from middleware_py.protocol import HOST, PORT
from middleware_py.transport_tcp import LocalGameServer, run_client_cli


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Localhost RTS/FPS network server/client")
    sub = parser.add_subparsers(dest="mode", required=True)

    s = sub.add_parser("server", help="Run localhost authoritative server")
    s.add_argument("--host", default=HOST)
    s.add_argument("--port", type=int, default=PORT)

    c = sub.add_parser("client", help="Run simple CLI client")
    c.add_argument("--host", default=HOST)
    c.add_argument("--port", type=int, default=PORT)
    c.add_argument("--client-id", required=True)
    c.add_argument("--role", choices=["RTS", "FPS"], required=True)
    c.add_argument("--team", choices=["alpha", "beta"], required=True)
    return parser.parse_args()


async def _main_async(args: argparse.Namespace) -> None:
    if args.mode == "server":
        server = LocalGameServer()
        await server.start(host=args.host, port=args.port)
        await server.run_forever()
        return
    await run_client_cli(
        client_id=args.client_id,
        role=args.role,
        team=args.team,
        host=args.host,
        port=args.port,
    )


def main() -> None:
    args = parse_args()
    asyncio.run(_main_async(args))


if __name__ == "__main__":
    main()

