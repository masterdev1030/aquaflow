from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional, List

from .enums import TreatmentStage, ChemicalType, WaterSource, AlarmLevel


@dataclass
class WaterSample:
    timestamp: datetime
    source: WaterSource
    ph: float
    turbidity: float  # NTU
    temperature: float  # celsius
    alkalinity: float = 0.0  # mg/L as CaCO3
    hardness: float = 0.0
    tds: float = 0.0
    chlorine_residual: float = 0.0
    fluoride: float = 0.0
    iron: float = 0.0
    manganese: float = 0.0
    color: float = 0.0  # Pt-Co
    odor: int = 0  # TON
    coliform_total: float = 0.0
    ecoli: float = 0.0
    ammonia: float = 0.0
    nitrate: float = 0.0
    toc: float = 0.0
    notes: str = ""

    @property
    def is_potable(self):
        return (
            6.5 <= self.ph <= 8.5
            and self.turbidity <= 1.0
            and self.coliform_total == 0
            and self.ecoli == 0
        )

    def copy(self, **overrides):
        from dataclasses import asdict
        d = asdict(self)
        d.update(overrides)
        return WaterSample(**d)


@dataclass
class ChemicalDose:
    chemical: ChemicalType
    dose_mg_per_l: float
    flow_rate_m3h: float
    timestamp: datetime = field(default_factory=datetime.now)

    @property
    def feed_rate_kg_per_h(self):
        return self.dose_mg_per_l * self.flow_rate_m3h / 1000


@dataclass
class TreatmentResult:
    stage: TreatmentStage
    inlet: WaterSample
    outlet: WaterSample
    chemicals_used: List[ChemicalDose] = field(default_factory=list)
    detention_time_min: float = 0.0
    energy_kwh: float = 0.0
    notes: str = ""

    @property
    def turbidity_removal_pct(self):
        if self.inlet.turbidity == 0:
            return 0.0
        return (1 - self.outlet.turbidity / self.inlet.turbidity) * 100


@dataclass
class PlantConfig:
    name: str
    capacity_m3_per_day: float
    stages: List[TreatmentStage]
    num_filters: int = 4
    num_clarifiers: int = 2
    filter_area_m2: float = 25.0
    clarifier_area_m2: float = 100.0
    clear_well_volume_m3: float = 500.0
    pipe_material: str = "ductile_iron"
    pipe_diameter_m: float = 0.6

    @property
    def capacity_m3_per_h(self):
        return self.capacity_m3_per_day / 24


@dataclass
class SensorReading:
    sensor_id: str
    parameter: str
    value: float
    unit: str
    timestamp: datetime = field(default_factory=datetime.now)
    is_valid: bool = True

    def __str__(self):
        status = "OK" if self.is_valid else "INVALID"
        return f"[{self.sensor_id}] {self.parameter}: {self.value} {self.unit} ({status})"


@dataclass
class AlarmEvent:
    sensor_id: str
    parameter: str
    value: float
    threshold: float
    level: AlarmLevel
    timestamp: datetime = field(default_factory=datetime.now)
    acknowledged: bool = False
    message: str = ""

    def acknowledge(self):
        self.acknowledged = True

    def __str__(self):
        ack = "ACK" if self.acknowledged else "ACTIVE"
        return f"[{self.level.value}] {self.parameter}={self.value} (>{self.threshold}) {ack}"


@dataclass
class ChemicalStock:
    chemical: ChemicalType
    quantity_kg: float
    unit_cost: float
    supplier: str = ""
    reorder_point_kg: float = 100.0
    last_delivery: Optional[datetime] = None

    @property
    def needs_reorder(self):
        return self.quantity_kg <= self.reorder_point_kg

    @property
    def stock_value(self):
        return self.quantity_kg * self.unit_cost

    def consume(self, amount_kg):
        if amount_kg > self.quantity_kg:
            raise ValueError(f"Not enough {self.chemical.value}: need {amount_kg}, have {self.quantity_kg}")
        self.quantity_kg -= amount_kg
