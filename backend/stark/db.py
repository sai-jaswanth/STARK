import os
import tempfile
from pathlib import Path
from datetime import datetime, timezone
from uuid import uuid4
from sqlalchemy import create_engine, String, Text, JSON, DateTime, ForeignKey, LargeBinary, event, text
from sqlalchemy.pool import NullPool
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, sessionmaker

ROOT = Path(__file__).resolve().parents[2]
HOSTED = os.getenv('VERCEL') == '1'
DATA = Path(os.getenv('STARK_DATA', str(Path(tempfile.gettempdir()) / 'stark-runtime') if HOSTED else str(ROOT / 'data'))).resolve()
DATA.mkdir(parents=True, exist_ok=True)
URL = os.getenv('DATABASE_URL', f'sqlite:///{(DATA / "stark.db").as_posix()}')
if URL.startswith(('postgres://','postgresql://')): URL = 'postgresql+psycopg://' + URL.split('://',1)[1]
if HOSTED and not URL.startswith('postgresql+psycopg://'): raise RuntimeError('Hosted STARK requires a durable PostgreSQL DATABASE_URL')
engine = create_engine(URL, connect_args={'check_same_thread': False} if URL.startswith('sqlite') else {}, pool_pre_ping=True,
    **({'poolclass':NullPool} if HOSTED else {}))
if URL.startswith('sqlite'):
    @event.listens_for(engine, 'connect')
    def configure_sqlite(connection, _):
        connection.execute('PRAGMA foreign_keys=ON')
        connection.execute('PRAGMA journal_mode=WAL')
        connection.execute('PRAGMA busy_timeout=10000')
Session = sessionmaker(engine, expire_on_commit=False)

def uid(): return uuid4().hex
def now(): return datetime.now(timezone.utc)

class Base(DeclarativeBase): pass

class Investigation(Base):
    __tablename__ = 'investigations'
    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=uid)
    title: Mapped[str] = mapped_column(String(160))
    description: Mapped[str] = mapped_column(Text, default='')
    kind: Mapped[str] = mapped_column(String(20), default='case')
    parent_id: Mapped[str | None] = mapped_column(String(32), nullable=True)
    excluded: Mapped[list] = mapped_column(JSON, default=list)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)

class Evidence(Base):
    __tablename__ = 'evidence'
    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=uid)
    case_id: Mapped[str] = mapped_column(ForeignKey('investigations.id'), index=True)
    name: Mapped[str] = mapped_column(String(240))
    media_type: Mapped[str] = mapped_column(String(100))
    source: Mapped[str] = mapped_column(String(200), default='Unattributed')
    sha256: Mapped[str] = mapped_column(String(64))
    stored_path: Mapped[str] = mapped_column(Text)
    pages: Mapped[list] = mapped_column(JSON)
    claims: Mapped[list] = mapped_column(JSON)
    processing: Mapped[dict] = mapped_column(JSON)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)

class Audit(Base):
    __tablename__ = 'audit'
    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=uid)
    case_id: Mapped[str] = mapped_column(ForeignKey('investigations.id'), index=True)
    action: Mapped[str] = mapped_column(String(80))
    detail: Mapped[dict] = mapped_column(JSON, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)

class Hypothesis(Base):
    __tablename__ = 'hypotheses'
    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=uid)
    case_id: Mapped[str] = mapped_column(ForeignKey('investigations.id'), index=True)
    title: Mapped[str] = mapped_column(String(120))
    statement: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)

class Original(Base):
    __tablename__ = 'original_archives'
    sha256: Mapped[str] = mapped_column(String(64), primary_key=True)
    content: Mapped[bytes] = mapped_column(LargeBinary)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)

def init_db():
    if engine.dialect.name == 'postgresql':
        with engine.begin() as connection:
            connection.execute(text('SELECT pg_advisory_xact_lock(87261001)'))
            Base.metadata.create_all(connection)
    else: Base.metadata.create_all(engine)
