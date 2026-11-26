import os
from datetime import datetime, timezone
from sqlalchemy import create_engine, String, Integer, Text, ForeignKey, JSON, DateTime, event
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, sessionmaker
from dotenv import load_dotenv
load_dotenv()
URL=os.getenv('DATABASE_URL','sqlite:///./recon.db')
engine=create_engine(URL,connect_args={'check_same_thread':False} if URL.startswith('sqlite') else {},pool_pre_ping=True)
if URL.startswith('sqlite'):
    @event.listens_for(engine,'connect')
    def sqlite_config(conn, _):
        conn.execute('PRAGMA foreign_keys=ON'); conn.execute('PRAGMA busy_timeout=5000')
SessionLocal=sessionmaker(bind=engine,expire_on_commit=False)
def now(): return datetime.now(timezone.utc)
class Base(DeclarativeBase): pass
class Run(Base):
    __tablename__='runs'
    id:Mapped[str]=mapped_column(String(36),primary_key=True)
    created_at:Mapped[datetime]=mapped_column(DateTime(timezone=True),default=now)
    left_name:Mapped[str]=mapped_column(String(255)); right_name:Mapped[str]=mapped_column(String(255))
    mapping:Mapped[dict]=mapped_column(JSON); summary:Mapped[dict]=mapped_column(JSON)
class Finding(Base):
    __tablename__='findings'
    id:Mapped[int]=mapped_column(Integer,primary_key=True,autoincrement=True)
    run_id:Mapped[str]=mapped_column(ForeignKey('runs.id',ondelete='CASCADE'),index=True)
    key:Mapped[str]=mapped_column(Text); status:Mapped[str]=mapped_column(String(32),index=True)
    evidence:Mapped[dict]=mapped_column(JSON)
    investigation:Mapped[dict|None]=mapped_column(JSON,nullable=True)
    review:Mapped[str]=mapped_column(String(20),default='pending')
    review_note:Mapped[str|None]=mapped_column(Text,nullable=True)
    version:Mapped[int]=mapped_column(Integer,default=0)
class Audit(Base):
    __tablename__='audit_events'
    id:Mapped[int]=mapped_column(Integer,primary_key=True,autoincrement=True)
    run_id:Mapped[str]=mapped_column(ForeignKey('runs.id',ondelete='CASCADE'),index=True)
    finding_id:Mapped[int|None]=mapped_column(Integer,nullable=True)
    created_at:Mapped[datetime]=mapped_column(DateTime(timezone=True),default=now)
    event:Mapped[str]=mapped_column(String(40)); detail:Mapped[dict]=mapped_column(JSON)
def get_db():
    with SessionLocal() as s: yield s
