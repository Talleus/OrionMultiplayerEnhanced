# Networking

The mod uses host-authoritative TCP; the default port is **27015/TCP**. Everyone should use the same refreshed installer. This build uses wire protocol version `5` and mod compatibility label `1.0`; the public package version is `1.0`. It cannot connect to the earlier protocol-4 build with the same public version name.

Start with a trusted LAN/private VPN. The host must have a room running. Use the host's reachable IP: `127.0.0.1` only reaches the same computer; `0.0.0.0` is not a client destination. Keep firewall access scoped to the intended private network.

The project does not configure routers, provide a relay, or promise a hardened public server. The host limits pending and active connections, requires a bounded one-time handshake, and checks packet schemas and rates. Clients also cap incoming packet processing and validate player, creature, inventory, and buff state. Imports of a guest character require the host to approve `/importprofile <id|name>` in the lobby. A guest otherwise joins with a new, isolated network inventory; the guest’s local profile and saves are left untouched. Continue to use trusted players on a private network.

`tools/mp_bot.py` is a local protocol test client. It joins, acknowledges world initialization, sends chat/typing, and requests commands. It has no graphical client or full simulation. Bot success alone does not prove real multiplayer rendering/gameplay.
