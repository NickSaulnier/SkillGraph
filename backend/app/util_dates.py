from datetime import date, datetime


def parse_flex_date(s: str | None) -> date | None:
    if not s:
        return None
    t = s.strip().lower()
    if t in ("present", "current", "now"):
        return None
    for fmt in ("%Y-%m-%d", "%Y-%m", "%Y"):
        try:
            return datetime.strptime(t[:10], fmt).date()
        except ValueError:
            continue
    return None
