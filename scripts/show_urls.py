"""Print the laptop's LAN IP addresses and the URLs to open on a phone. Works with no internet."""
from __future__ import annotations

import socket
import sys

PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 8000


def lan_ips() -> list[str]:
    """IPv4 addresses of this machine's network adapters, excluding loopback and link-local."""
    ips: set[str] = set()
    try:
        for info in socket.getaddrinfo(socket.gethostname(), None, socket.AF_INET):
            ips.add(info[4][0])
    except socket.gaierror:
        pass
    return sorted(ip for ip in ips if not ip.startswith(("127.", "169.254.")))


def main() -> None:
    print("=" * 64)
    print(" LinguaGrid is starting on port", PORT)
    print(f"   This laptop:   http://localhost:{PORT}/        (API docs: /docs)")
    ips = lan_ips()
    for ip in ips:
        print(f"   Phone (Wi-Fi): http://{ip}:{PORT}/m      health: http://{ip}:{PORT}/api/health")
    if not ips:
        print("   No LAN address found: join the phone's hotspot to use Wi-Fi.")
    print(f"   Phone (USB):   adb reverse tcp:{PORT} tcp:{PORT}  then  http://localhost:{PORT}/m")
    print(" Wi-Fi tip: set the hotspot network to 'Private' in Windows, or the firewall blocks the phone.")
    print("=" * 64)


if __name__ == "__main__":
    main()
