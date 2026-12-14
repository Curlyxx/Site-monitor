from datetime import datetime

from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, String, func
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    pass


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    hashed_password: Mapped[str] = mapped_column(String(255))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    monitors: Mapped[list["Monitor"]] = relationship(
        back_populates="owner", cascade="all, delete-orphan"
    )

# TABLE users (
#     id              SERIAL PRIMARY KEY,
#     email           VARCHAR(255) NOT NULL UNIQUE,
#     hashed_password VARCHAR(255) NOT NULL,
#     created_at      TIMESTAMPTZ NOT NULL DEFAULT now()
# );


# CREATE INDEX ix_users_email ON users (email);

class Monitor(Base):
    __tablename__ = "monitors"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    name: Mapped[str] = mapped_column(String(100))
    url: Mapped[str] = mapped_column(String(2048))
    interval_seconds: Mapped[int] = mapped_column(Integer, default=300)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    is_up: Mapped[bool | None] = mapped_column(Boolean, nullable=True)
    last_checked_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    owner: Mapped["User"] = relationship(back_populates="monitors")
    results: Mapped[list["CheckResult"]] = relationship(
        back_populates="monitor", cascade="all, delete-orphan"
    )


# TABLE monitors (
#     id               SERIAL PRIMARY KEY,
#     user_id          INTEGER NOT NULL,
#     name             VARCHAR(100) NOT NULL,
#     url              VARCHAR(2048) NOT NULL,
#     interval_seconds INTEGER NOT NULL DEFAULT 300,
#     is_active        BOOLEAN NOT NULL DEFAULT TRUE,
#     is_up            BOOLEAN NULL,
#     last_checked_at  TIMESTAMPTZ NULL,
#     created_at       TIMESTAMPTZ NOT NULL DEFAULT now(),

#     CONSTRAINT fk_monitors_user
#         FOREIGN KEY (user_id)
#         REFERENCES users (id)
#         ON DELETE CASCADE
# );

# CREATE INDEX ix_monitors_user_id ON monitors (user_id);

class CheckResult(Base):
    __tablename__ = "check_results"

    id: Mapped[int] = mapped_column(primary_key=True)
    monitor_id: Mapped[int] = mapped_column(
        ForeignKey("monitors.id", ondelete="CASCADE"), index=True
    )
    ok: Mapped[bool] = mapped_column(Boolean)
    status_code: Mapped[int | None] = mapped_column(Integer, nullable=True)
    latency_ms: Mapped[int | None] = mapped_column(Integer, nullable=True)
    error: Mapped[str | None] = mapped_column(String(500), nullable=True)
    checked_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), index=True
    )

    monitor: Mapped["Monitor"] = relationship(back_populates="results")
    
    
#     TABLE check_results (
#     id          SERIAL PRIMARY KEY,
#     monitor_id  INTEGER NOT NULL,
#     ok          BOOLEAN NOT NULL,
#     status_code INTEGER NULL,
#     latency_ms  INTEGER NULL,
#     error       VARCHAR(500) NULL,
#     checked_at  TIMESTAMPTZ NOT NULL DEFAULT now(),

#     CONSTRAINT fk_check_results_monitor
#         FOREIGN KEY (monitor_id)
#         REFERENCES monitors (id)
#         ON DELETE CASCADE
# );

# CREATE INDEX ix_check_results_monitor_id ON check_results (monitor_id);
# CREATE INDEX ix_check_results_checked_at ON check_results (checked_at);