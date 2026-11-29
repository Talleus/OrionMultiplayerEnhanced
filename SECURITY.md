# Security

This version is intended for trusted LAN/private-VPN peers, not untrusted public servers.

Use GitHub **Security → Report a vulnerability** when available. Do not publish credentials, personal saves, private addresses, or working exploits against others' servers.

Setup verifies the embedded game archive, each extracted file, and the complete modified SWF before completing installation in a new folder. It does not require or read another game installation. Uninstall validates ownership and preserves added/modified files. The executable is unsigned; verify release SHA-256 checksums. A checksum is not a code signature.

The refreshed 1.0 build uses wire protocol 5. Packet size/type checks, finite-number and inventory validation, connection and rate limits, handshake timeouts, and bounded processing reject malformed or excessive network input. Network profiles and inventory use bounded JSON; network-created entity types are restricted to explicit lists. These checks reduce the issues found in the local review; they do not establish that every input or gameplay path is safe.

Guest characters use an isolated session inventory by default. Only the host can approve `/importprofile <player>` in the lobby, and imported local characters are not proof of fair progression. All peers must update together; the refreshed build cannot connect to the earlier protocol-4 build carrying the same public 1.0 name.

The bundled Adobe AIR runtime is the original game's older 30.0.0.107 runtime. Migrating and testing a supported runtime remains outstanding. No claim of complete security, public-server readiness, or full multiplayer regression coverage is made. See [the validation record](docs/TESTING.md) for checks performed and remaining scenarios.
