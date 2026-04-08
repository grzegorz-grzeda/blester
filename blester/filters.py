"""MAC address → MQTT topic filter rules."""

from __future__ import annotations

import fnmatch
import json
import logging
from dataclasses import dataclass
from pathlib import Path

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class MACFilter:
    mac: str      # normalised to upper-case; supports fnmatch wildcards (* ?)
    topic: str


class FilterSet:
    """Resolves a BLE MAC address to an MQTT topic.

    Patterns support fnmatch wildcards (``*``, ``?``), e.g.
    ``AA:BB:CC:*`` matches any device with that OUI prefix.

    Resolution order:
    1. First matching entry in *filters* (case-insensitive, wildcard-aware).
    2. *default_topic* if set.
    3. ``None`` — caller should discard the finding.
    """

    def __init__(
        self,
        filters: list[MACFilter] | None = None,
        default_topic: str | None = None,
    ) -> None:
        self._filters = [MACFilter(f.mac.upper(), f.topic) for f in (filters or [])]
        self._default_topic = default_topic

    def resolve(self, mac: str) -> str | None:
        normalised = mac.upper()
        for f in self._filters:
            if fnmatch.fnmatch(normalised, f.mac):
                return f.topic
        return self._default_topic

    @classmethod
    def from_config(cls, path: str | Path, default_topic: str | None = None) -> "FilterSet":
        """Load filters from a JSON file.

        Expected format::

            [
              {"mac": "AA:BB:CC:DD:EE:FF", "topic": "home/ble/lamp"},
              {"mac": "11:22:33:44:55:66", "topic": "home/ble/sensor"}
            ]
        """
        data = json.loads(Path(path).read_text())
        filters = [MACFilter(mac=entry["mac"], topic=entry["topic"]) for entry in data]
        logger.info("Loaded %d MAC filter(s) from %s", len(filters), path)
        return cls(filters=filters, default_topic=default_topic)

    @classmethod
    def from_cli_args(
        cls,
        args: list[str],
        default_topic: str | None = None,
    ) -> "FilterSet":
        """Parse ``MAC=topic`` strings from CLI ``--filter`` arguments."""
        filters: list[MACFilter] = []
        for arg in args:
            try:
                mac, topic = arg.split("=", 1)
            except ValueError:
                raise ValueError(f"Invalid filter format (expected MAC=topic): {arg!r}")
            filters.append(MACFilter(mac=mac.strip(), topic=topic.strip()))
        return cls(filters=filters, default_topic=default_topic)
