"""Daemon loop: scan BLE continuously and publish findings to MQTT."""

from __future__ import annotations

import asyncio
import logging
import signal

from .filters import FilterSet
from .mqtt import MQTTPublisher
from .scanner import BLEFinding, scan

logger = logging.getLogger(__name__)


class Daemon:
    def __init__(
        self,
        mqtt_host: str,
        mqtt_port: int = 1883,
        mqtt_username: str | None = None,
        mqtt_password: str | None = None,
        filters: FilterSet | None = None,
        scan_duration: float = 5.0,
        scan_interval: float = 0.0,
    ) -> None:
        self._mqtt = MQTTPublisher(
            host=mqtt_host,
            port=mqtt_port,
            username=mqtt_username,
            password=mqtt_password,
        )
        self._filters = filters or FilterSet()
        self._scan_duration = scan_duration
        self._scan_interval = scan_interval
        self._running = False

    def _handle_finding(self, finding: BLEFinding) -> None:
        topic = self._filters.resolve(finding.address)
        if topic is None:
            logger.debug("No filter match for %s — skipping", finding.address)
            return
        self._mqtt.publish(finding, topic)

    async def run(self) -> None:
        self._running = True
        loop = asyncio.get_running_loop()
        loop.add_signal_handler(signal.SIGINT, self._stop)
        loop.add_signal_handler(signal.SIGTERM, self._stop)

        logger.info("Daemon started (scan_duration=%.1fs)", self._scan_duration)
        try:
            while self._running:
                queue: asyncio.Queue[BLEFinding] = asyncio.Queue()
                scan_task = asyncio.create_task(
                    scan(duration=self._scan_duration, on_finding=queue)
                )
                while not scan_task.done():
                    try:
                        finding = await asyncio.wait_for(queue.get(), timeout=0.1)
                        self._handle_finding(finding)
                    except asyncio.TimeoutError:
                        pass
                await scan_task
                if self._scan_interval > 0 and self._running:
                    await asyncio.sleep(self._scan_interval)
        finally:
            self._mqtt.stop()
            logger.info("Daemon stopped")

    def _stop(self) -> None:
        logger.info("Shutdown signal received")
        self._running = False
