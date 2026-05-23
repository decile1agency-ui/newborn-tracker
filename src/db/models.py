from datetime import datetime, timezone
from sqlalchemy import Column, String, Float, Boolean, Integer, DateTime, Text, ForeignKey
from sqlalchemy.orm import declarative_base, relationship

Base = declarative_base()


class Contract(Base):
    __tablename__ = "contracts"

    symbol = Column(String, primary_key=True)
    strike = Column(Float)
    expiry_date = Column(DateTime)
    side = Column(String(4))
    onboard_ts = Column(DateTime)
    listing_spot = Column(Float)
    listing_iv = Column(Float)
    listing_mark = Column(Float)
    dte_at_listing = Column(Float)
    tracking_active = Column(Boolean, default=True)
    peak_mark = Column(Float)
    peak_iv = Column(Float)
    peak_ts = Column(DateTime)

    snapshots = relationship("Snapshot", back_populates="contract")


class Snapshot(Base):
    __tablename__ = "snapshots"

    id = Column(Integer, primary_key=True, autoincrement=True)
    symbol = Column(String, ForeignKey("contracts.symbol"))
    ts = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    mark_price = Column(Float)
    iv = Column(Float)
    spot = Column(Float)
    oi = Column(Float)
    volume_24h = Column(Float)
    bid = Column(Float)
    ask = Column(Float)

    contract = relationship("Contract", back_populates="snapshots")


class Alert(Base):
    __tablename__ = "alerts"

    id = Column(Integer, primary_key=True, autoincrement=True)
    symbol = Column(String)
    alert_type = Column(String)
    triggered_ts = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    payload_json = Column(Text)
    sent = Column(Boolean, default=False)
