"""Everything known locally about one source address. No external lookups."""

from ipaddress import ip_address, ip_network

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..db import get_session
from ..models import Alert, Event
from ..schemas import Dataset, IpReport, NameCount

router = APIRouter(prefix="/api")

DOCUMENTATION = [ip_network(n) for n in ("192.0.2.0/24", "198.51.100.0/24", "203.0.113.0/24", "2001:db8::/32")]


def classify(value: str) -> str:
    address = ip_address(value)
    if any(address in network for network in DOCUMENTATION if network.version == address.version):
        return "documentation range (not a real host)"
    if address.is_loopback:
        return "loopback"
    if address.is_private:
        return "private network"
    return "public address"


@router.get("/ips/{ip}", response_model=IpReport)
def investigate_ip(ip: str, dataset: Dataset = Dataset.demo, session: Session = Depends(get_session)):
    try:
        ip = str(ip_address(ip))
    except ValueError:
        raise HTTPException(422, "Not a valid IP address.") from None

    where = (Event.dataset == dataset.value, Event.source_ip == ip)
    first, last, total = session.execute(
        select(func.min(Event.timestamp), func.max(Event.timestamp), func.count(Event.id)).where(*where)
    ).one()
    by_type = dict(session.execute(
        select(Event.event_type, func.count(Event.id)).where(*where).group_by(Event.event_type)
    ).all())
    usernames = session.execute(
        select(Event.username, func.count(Event.id))
        .where(*where, Event.username.is_not(None))
        .group_by(Event.username).order_by(func.count(Event.id).desc(), Event.username).limit(20)
    ).all()
    hosts = session.scalars(
        select(Event.host).where(*where, Event.host.is_not(None)).distinct().order_by(Event.host).limit(20)
    ).all()
    alerts = session.scalars(
        select(Alert).where(Alert.dataset == dataset.value, Alert.source_ip == ip)
        .order_by(Alert.last_seen.desc())
    ).all()
    events = session.scalars(
        select(Event).where(*where).order_by(Event.timestamp.desc(), Event.id.desc()).limit(50)
    ).all()

    return IpReport(
        ip=ip,
        classification=classify(ip),
        total_events=total,
        failed_logins=by_type.get("login_failed", 0),
        successful_logins=by_type.get("login_success", 0),
        first_seen=first,
        last_seen=last,
        usernames=[NameCount(name=name, count=count) for name, count in usernames],
        hosts=hosts,
        alerts=alerts,
        events=events,
    )
