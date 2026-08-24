"""Central configuration for CivicPulse."""
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
WEB_DIR = BASE_DIR / "web"
DATABASE_PATH = DATA_DIR / "civicpulse.db"
HOST = "127.0.0.1"
PORT = 8000
MAX_NAME_LENGTH = 100
MAX_EMAIL_LENGTH = 160
MAX_LOCATION_LENGTH = 160
MAX_DESCRIPTION_LENGTH = 2000
MAX_AFFECTED_PEOPLE = 1_000_000

CATEGORIES = [
    "Water", "Electricity", "Roads & Infrastructure", "Sanitation",
    "Security", "Transport", "Internet & Technology", "Healthcare",
    "Education", "Environment", "Maintenance", "Other",
]

PAKISTAN_CITIES = [
    "Islamabad", "Rawalpindi", "Lahore", "Karachi", "Faisalabad",
    "Peshawar", "Multan", "Quetta", "Gujranwala", "Sialkot",
    "Hyderabad", "Bahawalpur", "Abbottabad", "Sukkur", "Mardan",
]

PLACE_TYPES = [
    "Housing Society", "College", "University", "School", "Hospital",
    "Market", "Office", "Road / Street", "Public Area", "Transport Hub",
    "Park", "Government Facility", "Other",
]

CATEGORY_RULES = {
    "Water": {"phrases": {"water leakage": 5, "pipe burst": 6, "no water": 4, "water supply": 3, "sewer overflow": 4}, "keywords": {"water": 2, "leak": 3, "leakage": 4, "pipe": 3, "flooded": 3, "tap": 2, "drain": 2, "paani": 2, "nalka": 2}},
    "Electricity": {"phrases": {"power outage": 5, "electric shock": 7, "fallen wire": 7, "transformer fire": 8}, "keywords": {"electricity": 3, "power": 2, "outage": 4, "voltage": 3, "wire": 3, "transformer": 4, "spark": 4, "bijli": 3, "light": 2}},
    "Roads & Infrastructure": {"phrases": {"road collapse": 7, "broken road": 5, "open manhole": 6, "traffic signal": 4}, "keywords": {"road": 3, "pothole": 5, "bridge": 3, "manhole": 5, "pavement": 3, "street": 2, "signal": 2, "construction": 2, "sarak": 2}},
    "Sanitation": {"phrases": {"garbage collection": 5, "waste dumping": 5, "blocked drain": 5, "bad smell": 3}, "keywords": {"garbage": 4, "waste": 3, "trash": 3, "sewage": 5, "sanitation": 3, "dumping": 4, "kachra": 4, "smell": 2}},
    "Security": {"phrases": {"security breach": 7, "stray dogs": 4, "broken gate": 4, "unsafe area": 5}, "keywords": {"security": 4, "theft": 6, "stolen": 5, "intruder": 7, "violence": 7, "unsafe": 4, "guard": 2, "dog": 2, "chori": 5}},
    "Transport": {"phrases": {"bus delay": 4, "bus stop": 3, "parking obstruction": 4, "route cancelled": 5}, "keywords": {"bus": 3, "transport": 3, "traffic": 3, "delay": 3, "parking": 3, "route": 2, "rickshaw": 2, "station": 2}},
    "Internet & Technology": {"phrases": {"internet outage": 5, "network down": 5, "server unavailable": 5, "wifi problem": 4}, "keywords": {"internet": 4, "network": 3, "wifi": 3, "router": 3, "server": 3, "computer": 2, "portal": 2, "online": 2}},
    "Healthcare": {"phrases": {"medical emergency": 8, "clinic closed": 5, "medicine shortage": 5, "ambulance delay": 8}, "keywords": {"health": 3, "hospital": 4, "clinic": 3, "doctor": 3, "medicine": 4, "ambulance": 6, "patient": 3, "dawai": 3}},
    "Education": {"phrases": {"classroom damage": 5, "school closure": 6, "laboratory gas": 8, "exam issue": 4}, "keywords": {"school": 3, "student": 2, "students": 2, "classroom": 3, "teacher": 2, "laboratory": 4, "college": 3, "university": 3, "exam": 3}},
    "Environment": {"phrases": {"air pollution": 5, "chemical spill": 8, "tree fallen": 5, "smoke pollution": 5}, "keywords": {"pollution": 4, "smoke": 4, "chemical": 6, "spill": 6, "tree": 3, "environment": 3, "dust": 3, "park": 2}},
    "Maintenance": {"phrases": {"air conditioner": 3, "lift stuck": 6, "roof damage": 5, "broken furniture": 3}, "keywords": {"maintenance": 4, "repair": 3, "broken": 3, "lift": 4, "elevator": 4, "roof": 3, "fan": 2, "furniture": 2}},
    "Other": {"phrases": {}, "keywords": {}},
}

DEPARTMENT_MAP = {
    "Water": "Water & Sanitation", "Electricity": "Electrical Maintenance",
    "Roads & Infrastructure": "Infrastructure Department", "Sanitation": "Waste Management",
    "Security": "Security Department", "Transport": "Transport Operations",
    "Internet & Technology": "IT Department", "Healthcare": "Health Services",
    "Education": "Education Administration", "Environment": "Environment & Parks",
    "Maintenance": "Facilities Maintenance", "Other": "General Services",
}

PUBLIC_LOCATION_WORDS = {"road", "street", "campus", "market", "station", "park", "block", "hospital", "school", "college", "building", "laboratory", "society", "university"}
SAFETY_WORDS = {"danger", "dangerous", "emergency", "fire", "shock", "gas", "smoke", "injury", "injured", "threat", "violence", "flooded", "collapse", "burst", "hazard", "unsafe", "risk", "stuck", "medical", "ambulance"}
URGENCY_WORDS = {"urgent", "immediately", "immediate", "now", "critical", "emergency", "danger", "fire", "gas", "shock", "intruder", "collapse", "ambulance"}
STOP_WORDS = {"a", "an", "and", "are", "at", "be", "by", "for", "from", "has", "have", "in", "is", "it", "of", "on", "or", "our", "the", "this", "to", "was", "we", "with"}
