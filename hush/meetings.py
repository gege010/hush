"""Invitations: links, calendar files and private calendar addresses."""
from datetime import date, datetime, time, timedelta, timezone
import re
from urllib.parse import urlsplit

from . import net

PLATFORMS = {"Google Meet": ("meet.google.com",), "Zoom": ("zoom.us", "zoom.com"),
             "Microsoft Teams": ("teams.microsoft.com", "teams.live.com", "teams.cloud.microsoft"), "Webex": ("webex.com",)}
FIELDS = ("X-GOOGLE-CONFERENCE", "X-MICROSOFT-SKYPETEAMSMEETINGURL", "CONFERENCE", "URL", "LOCATION", "DESCRIPTION")


def platform_of(url):
    parts = urlsplit(url.strip())
    if parts.scheme != "https" or parts.username or parts.password:
        raise ValueError("bad_link")
    host = parts.hostname or ""
    for name, domains in PLATFORMS.items():
        if any(host == d or host.endswith("." + d) for d in domains):
            return name
    raise ValueError("bad_link")


def find_link(text):
    for link in re.findall(r"""https://[^\s<>"']+""", text):
        link = link.rstrip(".,);]")
        try:
            return platform_of(link), link
        except ValueError:
            continue
    return "", ""


def _local(value):
    if isinstance(value, datetime):
        return value.astimezone() if value.tzinfo else value.replace(tzinfo=datetime.now().astimezone().tzinfo)
    return datetime.combine(value, time()).astimezone()


def _people(event):
    """Names of the invited people. An address alone is not a name."""
    guests = [event.get("ORGANIZER"), *(g if isinstance(g := event.get("ATTENDEE") or [], list) else [g])]
    names = (str(getattr(guest, "params", {}).get("CN", "")).strip(' "') for guest in guests if guest)
    return list(dict.fromkeys(" ".join(n.split())[:80] for n in names if n and "@" not in n))[:40]


def _starts(event, begin, end):
    """Occurrences inside the window, repeating events included."""
    start = event.get("DTSTART").dt
    if not event.get("RRULE"):
        return [_local(start)] if begin <= _local(start) < end else []
    from dateutil.rrule import rrulestr
    rule = event["RRULE"].to_ical().decode()
    first = start if isinstance(start, datetime) else datetime.combine(start, time())
    if first.tzinfo is None:           # UNTIL may carry a zone the start lacks
        rule = re.sub(r"(UNTIL=\d{8}T\d{6})Z", r"\1", rule)
        window = [d.replace(tzinfo=None) for d in (begin, end)]
    else:
        rule = re.sub(r"UNTIL=(\d{8})(?=;|$)", r"UNTIL=\1T235959Z", rule)
        window = [d.astimezone(first.tzinfo) for d in (begin, end)]
    skipped = event.get("EXDATE") or []
    skipped = {_local(d.dt) for group in (skipped if isinstance(skipped, list) else [skipped]) for d in group.dts}
    return [d for d in map(_local, rrulestr(rule, dtstart=first).between(*window, inc=True)) if d not in skipped][:60]


def events(data, days=14, now=None):
    """Upcoming events, soonest first."""
    from icalendar import Calendar
    now = now or datetime.now(timezone.utc)
    begin, end = now - timedelta(minutes=45), now + timedelta(days=days)
    rows, moved = [], set()
    entries = [e for e in Calendar.from_ical(data).walk("VEVENT") if e.get("DTSTART")]
    for event in entries:
        if event.get("RECURRENCE-ID"):
            moved.add((str(event.get("UID")), _local(event["RECURRENCE-ID"].dt)))
    for event in entries:
        if str(event.get("STATUS", "")).upper() == "CANCELLED":
            continue
        start = event.get("DTSTART").dt
        if type(start) is date:        # all-day entries are not meetings
            continue
        platform, link = find_link(" ".join(str(event.get(f, "")) for f in FIELDS))
        for when in _starts(event, begin, end):
            if not event.get("RECURRENCE-ID") and (str(event.get("UID")), when) in moved:
                continue
            rows.append({"title": str(event.get("SUMMARY", "")), "start": when.isoformat(), "platform": platform, "link": link, "people": _people(event)})
    return sorted(rows, key=lambda r: r["start"])


def fetch(address):
    if address.startswith("webcal://"):
        address = "https://" + address[9:]
    with net.open_url(address, "calendar", timeout=20) as response:
        return response.read(20_000_000)
