"""Receive one raw backup stream over TCP and save it to a new file."""

import argparse
from pathlib import Path
import socket
import sys
import time


BUFFER_BYTES = 256 * 1024
MIB = 1024 * 1024
PROGRESS_INTERVAL = 16 * MIB


def receive(output, bind_address, port, expected_bytes):
    if output.exists():
        raise FileExistsError(f"Output already exists: {output}")
    output.parent.mkdir(parents=True, exist_ok=True)

    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as listener:
        listener.bind((bind_address, port))
        listener.listen(1)
        address, bound_port = listener.getsockname()
        print(f"Listening on {address}:{bound_port} for {output}", flush=True)
        connection, _ = listener.accept()
        with connection, output.open("xb") as destination:
            received = 0
            next_report = PROGRESS_INTERVAL
            started = time.monotonic()
            while True:
                chunk = connection.recv(BUFFER_BYTES)
                if not chunk:
                    break
                if expected_bytes is not None and received + len(chunk) > expected_bytes:
                    raise ValueError(f"Sender exceeded the expected {expected_bytes:,} bytes")
                destination.write(chunk)
                received += len(chunk)
                if received >= next_report:
                    elapsed = max(time.monotonic() - started, 0.001)
                    print(f"{received / MIB:,.1f} MiB at {received / MIB / elapsed:,.1f} MiB/s", flush=True)
                    next_report += PROGRESS_INTERVAL

    if received == 0:
        raise ValueError("The sender closed the connection without sending any bytes")
    if expected_bytes is not None and received != expected_bytes:
        raise ValueError(f"Incomplete transfer: received {received:,} of {expected_bytes:,} bytes")
    print(f"Saved {received:,} bytes to {output}", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="new output file")
    parser.add_argument("--bind", default="127.0.0.1", help="receiver's local IPv4 address")
    parser.add_argument("--port", type=int, default=4444, help="local TCP port (default: 4444)")
    parser.add_argument("--expected-bytes", type=int, help="require exactly this many bytes")
    args = parser.parse_args()
    if not 0 <= args.port <= 65535:
        parser.error("--port must be between 0 and 65535")
    if args.expected_bytes is not None and args.expected_bytes <= 0:
        parser.error("--expected-bytes must be positive")

    try:
        receive(args.output, args.bind, args.port, args.expected_bytes)
    except (OSError, ValueError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print("Transfer interrupted", file=sys.stderr)
        return 130
    return 0


if __name__ == "__main__":
    sys.exit(main())
