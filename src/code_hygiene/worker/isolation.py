"""Host-provided isolation helpers for write-capable shard runs."""

from __future__ import annotations

from typing import Callable, Mapping

from .packet import HygienePacket, Isolation, WriteIsolationError

IsolationProvider = Callable[[HygienePacket], Isolation | Mapping[str, object] | None]


def attach_host_isolation(
    packet: HygienePacket,
    provider: IsolationProvider | None = None,
) -> HygienePacket:
    """Return a packet with host isolation attached when write safety needs it."""

    if not packet.write_capable:
        return packet
    if packet.isolation.available or packet.write.approved_without_isolation:
        packet.ensure_write_safety()
        return packet
    if provider is None:
        raise WriteIsolationError("write-capable shard has no host isolation provider")

    provided = provider(packet)
    if provided is None:
        raise WriteIsolationError("host isolation provider did not return isolation")
    isolated = packet.with_isolation(provided)
    isolated.ensure_write_safety()
    return isolated


def write_retry_allowed(packet: HygienePacket) -> bool:
    """Whether a transient write-capable failure may be retried."""

    if not packet.write_capable:
        return True
    if packet.write.approved_without_isolation:
        return True
    try:
        packet.isolation.validate_for_write()
    except WriteIsolationError:
        return False
    return True

