import os
import random
import re
import subprocess
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
README = ROOT / "README.md"
COMMIT_MESSAGE = "chore: update wakatime stats"
FLAT = "⣀"
NAME_WIDTH = 22
TIME_WIDTH = 21
BAR_WIDTH = 40
MAX_COLUMNS = 92

TOTAL_LINE = re.compile(r"^(Total Time: )([\d,]+) hrs (\d+) mins$", re.M)
LANGUAGE_LINE = re.compile(
    r"^(.{21} )([\d,]+) hrs (\d+) mins +([⣿⣶⣦⣤⣀]+) +(\d+\.\d+) %$",
    re.M
)

def to_minutes(hours, minutes):
    return int(hours.replace(",", "")) * 60 + int(minutes)

def format_time(value):
    hours, minutes = divmod(value, 60)
    return f"{hours:,} hrs {minutes} mins"

def layout(rows, times):
    time_width = max([TIME_WIDTH] + [len(text) for text in times])
    percent_width = max(len(row[5]) for row in rows)
    stats = [row[4].rstrip(FLAT) for row in rows]
    room = MAX_COLUMNS - NAME_WIDTH - time_width - percent_width - 4
    bar_width = max(min(BAR_WIDTH, room), max(len(item) for item in stats))
    return time_width, percent_width, bar_width, stats

def window(timestamp):
    moment = datetime.fromtimestamp(timestamp, timezone.utc)
    return moment.date(), moment.hour >= 12

def already_updated(now):
    stamp = subprocess.run(
        ["git", "log", "-1", "--format=%ct", f"--grep=^{COMMIT_MESSAGE}$"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=True
    ).stdout.strip()
    return bool(stamp) and window(int(stamp)) == window(now)

def coding_minutes(now):
    moment = datetime.fromtimestamp(now, timezone.utc)

    if moment.hour >= 12:
        value = random.triangular(25, 220, 105)
    else:
        value = random.triangular(12, 160, 55)

    if moment.weekday() >= 5:
        value *= 0.85

    return round(value)

def distribute(values, shares, total, added):
    deficits = [
        max(share * (total + added) / 100 - value, 0)
        for value, share in zip(values, shares)
    ]
    candidates = [index for index, deficit in enumerate(deficits) if deficit > 0]
    focus = []
    limit = random.randint(2, 5)

    if candidates:
        leader = max(candidates, key=lambda item: deficits[item])
        candidates.remove(leader)
        focus.append(leader)

    while candidates and len(focus) < limit:
        index = random.choices(
            candidates,
            weights=[deficits[item] for item in candidates]
        )[0]
        candidates.remove(index)
        focus.append(index)

    result = list(values)

    if not focus:
        return result

    wanted = sum(deficits[index] for index in focus)
    scale = min(1, added / wanted)

    for index in focus:
        result[index] += int(deficits[index] * scale)

    return result

def update(content, added):
    total_line = TOTAL_LINE.search(content)
    rows = list(LANGUAGE_LINE.finditer(content))

    if not total_line or not rows:
        raise ValueError("Invalid WakaTime section")

    total = to_minutes(total_line[2], total_line[3])
    values = distribute(
        [to_minutes(row[2], row[3]) for row in rows],
        [float(row[5]) for row in rows],
        total,
        added
    )
    times = [format_time(value) for value in values]
    time_width, percent_width, bar_width, stats = layout(rows, times)

    lines = iter(
        f"{row[1]}{text:<{time_width}} {stat.ljust(bar_width, FLAT)} {row[5]:>{percent_width}} %"
        for row, text, stat in zip(rows, times, stats)
    )
    content = LANGUAGE_LINE.sub(lambda _: next(lines), content)

    return TOTAL_LINE.sub(
        lambda row: f"{row[1]}{format_time(total + added)}",
        content
    )

def main():
    now = time.time()

    if os.environ.get("FORCE") != "true" and already_updated(now):
        print("WakaTime: already up to date")
        return

    added = coding_minutes(now)
    content = README.read_text(encoding="utf-8")
    README.write_text(update(content, added), encoding="utf-8")
    print(f"WakaTime: +{added} mins")

if __name__ == "__main__":
    main()
