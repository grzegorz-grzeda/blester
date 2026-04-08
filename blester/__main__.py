"""CLI entry point for blester."""

from __future__ import annotations

import argparse
import asyncio
import logging
import sys

from .daemon import Daemon
from .filters import FilterSet


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="blester",
        description="BLE scanner daemon — publishes findings to an MQTT topic",
    )
    parser.add_argument("--mqtt-host", required=True, help="MQTT broker hostname or IP")
    parser.add_argument("--mqtt-port", type=int, default=1883, help="MQTT broker port (default: 1883)")
    parser.add_argument("--mqtt-username", default=None, help="MQTT username")
    parser.add_argument("--mqtt-password", default=None, help="MQTT password")
    parser.add_argument("--scan-duration", type=float, default=5.0, help="BLE scan window in seconds (default: 5.0)")
    parser.add_argument("--scan-interval", type=float, default=0.0, help="Pause between scans in seconds (default: 0 = continuous)")
    parser.add_argument("--log-level", default="INFO", choices=["DEBUG", "INFO", "WARNING", "ERROR"])

    filter_group = parser.add_argument_group("filtering")
    filter_group.add_argument(
        "--filter",
        metavar="MAC=TOPIC",
        action="append",
        default=[],
        help="Route a specific MAC to a topic (repeatable, supports wildcards). Example: AA:BB:CC:*=home/ble/group",
    )
    filter_group.add_argument(
        "--filter-config",
        metavar="FILE",
        default=None,
        help="JSON file with filter rules [{\"mac\": \"...\", \"topic\": \"...\"}]",
    )
    filter_group.add_argument(
        "--default-topic",
        default=None,
        metavar="TOPIC",
        help="Fallback topic for devices not matched by any filter. Omit to discard unmatched devices.",
    )
    return parser.parse_args()


def _build_filters(args: argparse.Namespace) -> FilterSet:
    if args.filter_config and args.filter:
        print("error: --filter and --filter-config are mutually exclusive", file=sys.stderr)
        sys.exit(1)

    if args.filter_config:
        return FilterSet.from_config(args.filter_config, default_topic=args.default_topic)

    if args.filter:
        return FilterSet.from_cli_args(args.filter, default_topic=args.default_topic)

    return FilterSet(default_topic=args.default_topic)


def main() -> None:
    args = _parse_args()
    logging.basicConfig(
        level=getattr(logging, args.log_level),
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )
    filters = _build_filters(args)
    daemon = Daemon(
        mqtt_host=args.mqtt_host,
        mqtt_port=args.mqtt_port,
        mqtt_username=args.mqtt_username,
        mqtt_password=args.mqtt_password,
        filters=filters,
        scan_duration=args.scan_duration,
        scan_interval=args.scan_interval,
    )
    asyncio.run(daemon.run())


if __name__ == "__main__":
    main()
