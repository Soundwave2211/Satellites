from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class StreamingAdapterSpec:
    name: str
    status: str
    purpose: str
    expected_transport: str


ADAPTERS = [
    StreamingAdapterSpec("Yamcs", "planned", "mission database and telemetry stream integration", "HTTP/WebSocket"),
    StreamingAdapterSpec("OpenC3 COSMOS", "planned", "command and telemetry bridge", "HTTP/WebSocket"),
    StreamingAdapterSpec("NASA Open MCT", "planned", "operator display integration", "HTTP/WebSocket"),
    StreamingAdapterSpec("InfluxDB", "planned", "time-series telemetry storage", "line protocol/API"),
    StreamingAdapterSpec("TimescaleDB", "planned", "Postgres-native time-series storage", "SQL"),
    StreamingAdapterSpec("MQTT", "planned", "lightweight telemetry topic ingestion", "MQTT"),
    StreamingAdapterSpec("Kafka", "planned", "high-throughput telemetry ingestion", "Kafka"),
    StreamingAdapterSpec("RabbitMQ", "planned", "message queue ingestion", "AMQP"),
    StreamingAdapterSpec("WebSockets", "planned", "browser live telemetry updates", "WebSocket"),
]


class StreamingAdapter:
    name = "base"

    def connect(self, settings: dict[str, Any]) -> None:
        raise NotImplementedError("Streaming adapters are interface-only until a deployment target is selected.")

    def read(self) -> dict[str, Any]:
        raise NotImplementedError("Streaming adapters are interface-only until a deployment target is selected.")


def adapter_catalog() -> list[dict[str, str]]:
    return [spec.__dict__ for spec in ADAPTERS]
