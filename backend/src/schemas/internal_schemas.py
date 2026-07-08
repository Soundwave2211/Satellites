from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Optional


@dataclass
class TelemetryRecord:
    timestamp: Optional[str] = None
    satellite_id: Optional[str] = None
    satellite_name: Optional[str] = None
    source: Optional[str] = None
    mission: Optional[str] = None
    channel: Optional[str] = None
    parameter_name: Optional[str] = None
    parameter_value: Optional[float] = None
    unit: Optional[str] = None
    subsystem: Optional[str] = None
    anomaly_label: Optional[Any] = None
    error_type: Optional[str] = None
    quality_flag: Optional[str] = None
    raw_file: Optional[str] = None
    row_id: Optional[int] = None
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass
class TelemetryWideRecord:
    timestamp: Optional[str] = None
    satellite_id: Optional[str] = None
    satellite_name: Optional[str] = None
    source: Optional[str] = None
    parameters: dict[str, Any] = field(default_factory=dict)


@dataclass
class PacketRecord:
    timestamp: Optional[str] = None
    satellite_id: Optional[str] = None
    satellite_name: Optional[str] = None
    callsign: Optional[str] = None
    ground_station: Optional[str] = None
    rssi: Optional[float] = None
    snr: Optional[float] = None
    frequency: Optional[float] = None
    packet_text: Optional[str] = None
    decoded_payload: Optional[str] = None
    packet_status: Optional[str] = None
    source: Optional[str] = None
    raw_file: Optional[str] = None
    row_id: Optional[int] = None


@dataclass
class OrbitRecord:
    satellite_id: Optional[str] = None
    satellite_name: Optional[str] = None
    norad_id: Optional[str] = None
    epoch: Optional[str] = None
    inclination: Optional[float] = None
    eccentricity: Optional[float] = None
    mean_motion: Optional[float] = None
    period: Optional[float] = None
    apogee: Optional[float] = None
    perigee: Optional[float] = None
    raan: Optional[float] = None
    argument_of_perigee: Optional[float] = None
    mean_anomaly: Optional[float] = None
    source: Optional[str] = None


@dataclass
class CatalogueRecord:
    satellite_id: Optional[str] = None
    satellite_name: Optional[str] = None
    norad_id: Optional[str] = None
    object_type: Optional[str] = None
    launch_date: Optional[str] = None
    country: Optional[str] = None
    operator: Optional[str] = None
    launch_site: Optional[str] = None
    decay_date: Optional[str] = None
    source: Optional[str] = None


@dataclass
class BatteryRecord:
    timestamp: Optional[str] = None
    cycle: Optional[float] = None
    voltage: Optional[float] = None
    current: Optional[float] = None
    temperature: Optional[float] = None
    capacity: Optional[float] = None
    charge_current: Optional[float] = None
    discharge_current: Optional[float] = None
    health_indicator: Optional[float] = None
    source: Optional[str] = None
    raw_file: Optional[str] = None
    row_id: Optional[int] = None


@dataclass
class ObservationRecord:
    observation_id: Optional[str] = None
    timestamp_start: Optional[str] = None
    timestamp_end: Optional[str] = None
    satellite_id: Optional[str] = None
    satellite_name: Optional[str] = None
    ground_station: Optional[str] = None
    transmitter: Optional[str] = None
    frequency: Optional[float] = None
    status: Optional[str] = None
    decoded: Optional[bool] = None
    waterfall_status: Optional[str] = None
    source: Optional[str] = None

