import json
from pathlib import Path
from threading import Lock

class StateStore:
    def __init__(self, path="state.json"):
        self.path = Path(path)
        self.lock = Lock()
        self.data = {"entries": {}, "last_alerts": {}, "pending": {}}
        self.load()

    def load(self):
        if self.path.exists():
            try:
                self.data = json.loads(self.path.read_text())
            except Exception:
                pass

    def save(self):
        with self.lock:
            tmp = self.path.with_suffix(".tmp")
            tmp.write_text(json.dumps(self.data, indent=2))
            tmp.replace(self.path)

    def set_entry(self, symbol, side, price):
        self.data["entries"][symbol] = {"side": side, "price": float(price)}
        self.save()

    def remove_entry(self, symbol):
        self.data["entries"].pop(symbol, None)
        self.save()

    def entries(self):
        return dict(self.data["entries"])

    def can_alert(self, key, candle_time):
        if self.data["last_alerts"].get(key) == candle_time:
            return False
        self.data["last_alerts"][key] = candle_time
        self.save()
        return True
