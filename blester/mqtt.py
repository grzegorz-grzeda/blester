"""MQTT publisher for BLE findings."""

from __future__ import annotations

import json
import logging

import paho.mqtt.client as mqtt

from .scanner import BLEFinding

logger = logging.getLogger(__name__)


class MQTTPublisher:
    def __init__(
        self,
        host: str,
        port: int = 1883,
        username: str | None = None,
        password: str | None = None,
    ) -> None:
        self._client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
        if username:
            self._client.username_pw_set(username, password)
        self._client.on_connect = self._on_connect
        self._client.on_disconnect = self._on_disconnect
        self._client.connect(host, port)
        self._client.loop_start()

    def _on_connect(self, client, userdata, flags, reason_code, properties) -> None:
        if reason_code == 0:
            logger.info("Connected to MQTT broker")
        else:
            logger.error("MQTT connection failed: %s", reason_code)

    def _on_disconnect(self, client, userdata, disconnect_flags, reason_code, properties) -> None:
        logger.warning("Disconnected from MQTT broker: %s", reason_code)

    def publish(self, finding: BLEFinding, topic: str) -> None:
        payload = json.dumps(
            {
                "address": finding.address,
                "name": finding.name,
                "rssi": finding.rssi,
                "manufacturer_data": {
                    str(k): v.hex() for k, v in finding.manufacturer_data.items()
                },
                "service_data": {
                    uuid: data.hex() for uuid, data in finding.service_data.items()
                },
                "service_uuids": finding.service_uuids,
            }
        )
        result = self._client.publish(topic, payload)
        if result.rc != mqtt.MQTT_ERR_SUCCESS:
            logger.error("Failed to publish to %s: %s", topic, result.rc)
        else:
            logger.debug("Published %s to %s", finding.address, topic)

    def stop(self) -> None:
        self._client.loop_stop()
        self._client.disconnect()
