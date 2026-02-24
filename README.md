# aquaflow

Water treatment plant monitoring and optimization toolkit.

Simulates conventional surface water treatment processes (coagulation, flocculation, sedimentation, rapid gravity filtration, disinfection) with real engineering calculations. Tracks water quality against EPA/WHO standards, manages chemical dosing, and provides process optimization tools.

## Setup

```
pip install -r requirements.txt
```

## Usage

Analyze raw water quality:
```
python main.py analyze data/sample_raw_water.json --standard EPA
```

Simulate a treatment train:
```
python main.py treat --turbidity 60 --ph 7.1 --temp 16 --profile medium_conventional
```

Generate a daily ops report:
```
python main.py report --production 48000 --hours 23.5 --energy 1250
```

Energy optimization:
```
python main.py optimize --pump-power 75 --flow-pct 70
```

## Project Structure

- `aquaflow/core/` — Data models, enums, constants
- `aquaflow/treatment/` — Treatment process modules (coag, floc, sed, filtration, disinfection, pH, fluoridation)
- `aquaflow/intake/` — Raw water characterization and source monitoring
- `aquaflow/chemical/` — Dosing calculations, inventory, jar test simulation, cost analysis
- `aquaflow/quality/` — Water quality analysis, sampling schedules, compliance checking
- `aquaflow/hydraulics/` — Flow, head loss, pumping, detention time calculations
- `aquaflow/sludge/` — Sludge production, thickening, disposal planning
- `aquaflow/monitoring/` — Sensor management, alarms, dashboard, trend analysis
- `aquaflow/optimization/` — Energy, chemical, and process control optimization
- `aquaflow/reporting/` — Daily/monthly reports, compliance reports, data export
- `aquaflow/utils/` — Unit conversions, validators, math helpers, file I/O
- `config/` — Plant profiles, settings, regulatory limits
- `tests/` — Unit tests
- `examples/` — Usage examples
- `data/` — Sample data files

## Tests

```
python -m pytest tests/
```

## Key Formulas

Treatment calculations use standard environmental engineering references:
- Stokes' law for sedimentation
- Kozeny-Carman for filter headloss
- Hazen-Williams / Darcy-Weisbach for pipe flow
- CT concept for disinfection compliance
- Camp number (Gt) for flocculation design
- Langelier Saturation Index for corrosion control
