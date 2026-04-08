"""BLE scanning via bleak."""

from __future__ import annotations

import asyncio
import logging
from dataclasses import dataclass

from bleak import BleakScanner
from bleak.backends.device import BLEDevice
from bleak.backends.scanner import AdvertisementData

logger = logging.getLogger(__name__)


@dataclass
class BLEFinding:
    address: str
    name: str | None
    rssi: int
    manufacturer_data: dict[int, bytes]
    service_data: dict[str, bytes]
    service_uuids: list[str]


async def scan(
    duration: float = 5.0,
    on_finding: asyncio.Queue | None = None,
) -> list[BLEFinding]:
    """Scan for BLE advertisements for *duration* seconds.

    If *on_finding* is provided, each discovery is put into the queue
    immediately (passive streaming). Otherwise results are returned at
    the end of the scan window.
    """
    findings: list[BLEFinding] = []

    def _callback(device: BLEDevice, adv: AdvertisementData) -> None:
        finding = BLEFinding(
            address=device.address,
            name=device.name,
            rssi=adv.rssi,
            manufacturer_data=dict(adv.manufacturer_data),
            service_data=dict(adv.service_data),
            service_uuids=list(adv.service_uuids),
        )
        logger.info("Found device %s (%s) RSSI=%d", device.address, device.name, adv.rssi)
        if on_finding is not None:
            on_finding.put_nowait(finding)
        else:
            findings.append(finding)

    logger.info("BLE scan started (duration=%.1fs)", duration)
    async with BleakScanner(detection_callback=_callback):
        await asyncio.sleep(duration)
    logger.info("BLE scan finished")

    return findings
