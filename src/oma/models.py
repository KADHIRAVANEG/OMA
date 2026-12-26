"""Deterministic first-order link models. SI internally; losses in decibels."""

import math
from dataclasses import dataclass, fields
from fractions import Fraction

C_M_S = 299_792_458.0


def ns(seconds: float) -> float:
    """Convert seconds to nanoseconds."""
    return seconds * 1e9


def db_to_ratio(loss_db: float) -> float:
    """Convert a power loss in dB to a transmitted power fraction."""
    return 10 ** (-loss_db / 10)


@dataclass(frozen=True)
class Link:
    """All configurable link values have no hidden defaults; see scenario provenance."""

    kind: str
    length_m: float
    rate_bps: float
    channels: int
    group_index: float
    attenuation_db_per_m: float
    frequency_hz: float
    reference_frequency_hz: float
    attenuation_exponent: float
    coupling_loss_db: float
    fixed_loss_db: float
    loss_budget_db: float
    tx_latency_s: float
    rx_latency_s: float
    equalization_latency_s: float
    switching_latency_s: float
    protocol_efficiency: float
    si_efficiency: float
    active_power_w: float
    idle_power_w: float
    laser_power_w: float
    equalization_power_w: float
    utilization: float
    ber: float
    availability: float
    packet_bits: int
    retry_overhead_s: float
    failed: bool

    def __post_init__(self) -> None:
        if self.kind not in {"electrical", "optical"}:
            raise ValueError("kind must be electrical or optical")
        for field in fields(self):
            value = getattr(self, field.name)
            if field.name in {"kind", "failed"}:
                continue
            if isinstance(value, bool) or not isinstance(value, (float, int)):
                raise ValueError(f"{field.name} must be numeric")
            if not math.isfinite(value) or value < 0:
                raise ValueError(f"{field.name} must be finite and nonnegative")
        for name in ("rate_bps", "reference_frequency_hz", "frequency_hz"):
            if getattr(self, name) <= 0:
                raise ValueError(f"{name} must be positive")
        for name in ("channels", "packet_bits"):
            value = getattr(self, name)
            if not isinstance(value, int) or value < 1:
                raise ValueError(f"{name} must be a positive integer")
        if not isinstance(self.failed, bool):
            raise ValueError("failed must be a boolean")
        if self.group_index < 1:
            raise ValueError("group_index must be >= 1 in this model")
        for name in ("protocol_efficiency", "si_efficiency", "utilization", "ber", "availability"):
            if not 0 <= getattr(self, name) <= 1:
                raise ValueError(f"{name} must be in [0, 1]")
        if self.idle_power_w > self.active_power_w:
            raise ValueError("idle_power_w cannot exceed active_power_w")
        if self.kind == "electrical" and self.laser_power_w != 0:
            raise ValueError("electrical links cannot have laser power")
        if self.kind == "optical" and (
            self.equalization_power_w != 0 or self.equalization_latency_s != 0
        ):
            raise ValueError("use optical transceiver power/latency instead of equalization")


@dataclass(frozen=True)
class Metrics:
    """Energy denominators include all wire attempts versus delivered payload respectively."""

    raw_bandwidth_bps: float
    useful_throughput_bps: float
    propagation_delay_s: float
    latency_s: float | None
    loss_db: float
    loss_margin_db: float
    total_power_w: float
    transmitted_bps: float
    energy_per_transmitted_bit_j: float | None
    energy_per_useful_bit_j: float | None
    packet_success_probability: float
    effective_availability: float


def _loss_budget(link: Link) -> tuple[float, float, bool]:
    """Use exact stated decimals where the loss law is rational and linear.

    Nontrivial frequency powers retain the original floating-point surrogate.
    """
    fixed = Fraction(str(link.fixed_loss_db)) + Fraction(str(link.coupling_loss_db))
    propagation = Fraction(str(link.length_m)) * Fraction(str(link.attenuation_db_per_m))
    limit = Fraction(str(link.loss_budget_db))
    if (
        link.kind == "optical"
        or propagation == 0
        or link.frequency_hz == link.reference_frequency_hz
        or link.attenuation_exponent == 0
    ):
        exact_loss = fixed + propagation
    elif link.attenuation_exponent == 1:
        exact_loss = fixed + propagation * (
            Fraction(str(link.frequency_hz)) / Fraction(str(link.reference_frequency_hz))
        )
    else:
        loss = (
            link.fixed_loss_db
            + link.coupling_loss_db
            + link.length_m
            * (
                link.attenuation_db_per_m
                * (link.frequency_hz / link.reference_frequency_hz) ** link.attenuation_exponent
            )
        )
        return loss, link.loss_budget_db - loss, loss <= link.loss_budget_db

    margin = limit - exact_loss
    return float(exact_loss), float(margin), margin >= 0


def evaluate(link: Link, *, normalized_raw_bps: float | None = None) -> Metrics:
    """Compute mean rates with independent bit errors and unlimited idealized retries.

    Packet latency is store-and-forward serialization plus per-attempt delay;
    retry overhead applies only to failed attempts. Availability gates throughput,
    not conditional successful-packet latency. Loss budget is a binary feasibility
    gate, not a BER prediction. Power remains provisioned during outages.
    A comparison can supply its explicitly matched aggregate raw rate rather
    than round-trip through a nominal per-channel rate. Ordinary scenarios
    still use their configured channel count and rate.
    """
    raw = link.rate_bps * link.channels if normalized_raw_bps is None else normalized_raw_bps
    if isinstance(raw, bool) or not math.isfinite(raw) or raw <= 0:
        raise ValueError("aggregate raw rate must be finite and positive")
    loss, margin, within_budget = _loss_budget(link)
    propagation = link.length_m * link.group_index / C_M_S
    success = 0.0 if link.ber == 1 else math.exp(link.packet_bits * math.log1p(-link.ber))
    availability = link.availability if not link.failed and within_budget else 0.0
    service_rate = raw * link.si_efficiency
    attempt_time = (
        (link.packet_bits / service_rate if service_rate else math.inf)
        + propagation
        + link.tx_latency_s
        + link.rx_latency_s
        + (link.equalization_latency_s + link.switching_latency_s)
    )
    # Pipelined attempts with simplified retry stalls; no propagation stop-and-wait penalty.
    retry_factor = 1 / (1 + (1 - success) * link.retry_overhead_s * service_rate / link.packet_bits)
    transmitted = service_rate * link.utilization * availability * retry_factor
    useful = transmitted * link.protocol_efficiency * success
    latency = (
        (attempt_time + (1 - success) * link.retry_overhead_s) / success
        if success > 0 and availability > 0 and service_rate > 0
        else None
    )
    power = (
        link.idle_power_w
        + link.utilization * (link.active_power_w - link.idle_power_w)
        + link.laser_power_w
        + link.equalization_power_w
    )
    return Metrics(
        raw,
        useful,
        propagation,
        latency,
        loss,
        margin,
        power,
        transmitted,
        power / transmitted if transmitted > 0 else None,
        power / useful if useful > 0 else None,
        success,
        availability,
    )
