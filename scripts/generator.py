import json
import random
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "stats.json"
README = ROOT / "README.md"

START = "<!--START_SECTION:waka-->"
END = "<!--END_SECTION:waka-->"

ACTIVITY = {
    "PHP": (0.84, 8, 54),
    "Unity": (0.80, 6, 46),
    "C#": (0.62, 3, 28),
    "JavaScript": (0.57, 2, 22),
    "Blade Template": (0.40, 1, 15),
    "Python": (0.44, 1, 18),
    "HTML": (0.35, 1, 12)
}

def format_time(value):
    hours, minutes = divmod(int(value), 60)
    return f"{hours:,} hrs {minutes} mins"

def make_bar(percent):
    scaled = max(0.0, min(100.0, percent)) * 0.4
    whole = int(scaled)
    fraction = scaled - whole
    bar = "⣿" * whole

    if whole < 40:
        if fraction >= 0.75:
            bar += "⣶"
        elif fraction >= 0.50:
            bar += "⣦"
        elif fraction >= 0.25:
            bar += "⣤"

    return bar + "⣀" * (40 - len(bar))

def generate():
    data = json.loads(DATA.read_text(encoding="utf-8"))
    unit = data.get("unit", "minutes")
    languages = data.get("languages") or {}

    if unit == "hours":
        languages = {
            name: int(value) * 60
            for name, value in languages.items()
        }
    elif unit == "minutes":
        languages = {
            name: int(value)
            for name, value in languages.items()
        }
    else:
        raise ValueError("Invalid database unit")

    for name in ACTIVITY:
        languages.setdefault(name, 0)

    total_value = data.get("total_minutes")

    if total_value is None or int(total_value) <= 0:
        total = max(67978, sum(languages.values()) + 4569)
    else:
        total = int(total_value)
        if unit == "hours":
            total *= 60

    if total < sum(languages.values()):
        total = sum(languages.values()) + 4569

    for name, (chance, minimum, maximum) in ACTIVITY.items():
        if random.random() < chance:
            addition = random.randint(minimum, maximum)
            languages[name] += addition
            total += addition

    total += random.randint(1, 18)

    lines = [
        START,
        "",
        "```txt",
        f"Total Time: {format_time(total)}",
        ""
    ]

    for name, value in sorted(
        languages.items(),
        key=lambda item: int(item[1]),
        reverse=True
    ):
        value = int(value)
        percent = value / total * 100

        lines.append(
            f"{name:<21} "
            f"{format_time(value):<21} "
            f"{make_bar(percent)} {percent:05.2f} %"
        )

    lines.extend(["```", "", END])

    content = README.read_text(encoding="utf-8")

    if content.count(START) != 1 or content.count(END) != 1:
        raise ValueError("Invalid README markers")

    start = content.index(START)
    end = content.index(END)

    if end < start:
        raise ValueError("Invalid marker order")

    content = content[:start] + "\n".join(lines) + content[end + len(END):]

    data["unit"] = "minutes"
    data["total_minutes"] = total
    data["languages"] = languages
    data["last_updated"] = datetime.now(timezone.utc).isoformat(timespec="seconds")

    README.write_text(content, encoding="utf-8")
    DATA.write_text(
        json.dumps(data, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8"
    )

if __name__ == "__main__":
    generate()