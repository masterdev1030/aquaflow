from datetime import datetime, timedelta


DEFAULT_FREQUENCIES = {
    "turbidity": timedelta(hours=4),
    "ph": timedelta(hours=4),
    "chlorine_residual": timedelta(hours=4),
    "temperature": timedelta(hours=8),
    "coliform_total": timedelta(hours=24),
    "ecoli": timedelta(hours=24),
    "fluoride": timedelta(hours=12),
    "iron": timedelta(days=7),
    "manganese": timedelta(days=7),
    "tds": timedelta(days=7),
    "hardness": timedelta(days=7),
    "alkalinity": timedelta(days=7),
    "nitrate": timedelta(days=30),
    "ammonia": timedelta(days=7),
    "toc": timedelta(days=7),
    "color": timedelta(days=7),
}


class SamplingSchedule:
    def __init__(self, frequencies=None):
        self.frequencies = dict(DEFAULT_FREQUENCIES)
        if frequencies:
            self.frequencies.update(frequencies)
        self._last_sampled = {}

    def track_sample(self, parameter, timestamp=None):
        ts = timestamp or datetime.now()
        self._last_sampled[parameter] = ts

    def is_due(self, parameter, last_sampled=None):
        if last_sampled is None:
            last_sampled = self._last_sampled.get(parameter)
        if last_sampled is None:
            return True
        freq = self.frequencies.get(parameter)
        if freq is None:
            return False
        return datetime.now() - last_sampled >= freq

    def get_schedule_status(self):
        now = datetime.now()
        status = {}
        for param, freq in self.frequencies.items():
            last = self._last_sampled.get(param)
            if last is None:
                status[param] = {"status": "never_sampled", "overdue_by": None}
                continue

            next_due = last + freq
            if now >= next_due:
                overdue = now - next_due
                status[param] = {"status": "overdue", "overdue_by": overdue}
            else:
                remaining = next_due - now
                status[param] = {"status": "ok", "next_due_in": remaining}
        return status

    def overdue_parameters(self):
        return [p for p in self.frequencies if self.is_due(p)]

    # TODO: add persistence — save/load schedule state to file
