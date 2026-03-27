import enum
import uuid
from datetime import date, datetime

from pgvector.sqlalchemy import Vector
from sqlalchemy import Date, DateTime, Float, ForeignKey, String, Text, UniqueConstraint
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.config import settings
from app.database import Base


class RelationType(str, enum.Enum):
    USED_WITH = "USED_WITH"
    RELATED_TO = "RELATED_TO"
    PREREQUISITE_OF = "PREREQUISITE_OF"


class RelationSource(str, enum.Enum):
    llm = "llm"
    embedding = "embedding"
    user = "user"


class User(Base):
    __tablename__ = "users"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    email: Mapped[str | None] = mapped_column(String(320), nullable=True)
    session_key: Mapped[str | None] = mapped_column(String(64), unique=True, nullable=True, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)

    experiences: Mapped[list["Experience"]] = relationship(back_populates="user")
    skills: Mapped[list["Skill"]] = relationship(back_populates="user")
    ingestion_runs: Mapped[list["IngestionRun"]] = relationship(back_populates="user")


class Experience(Base):
    __tablename__ = "experiences"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    title: Mapped[str] = mapped_column(String(512))
    org: Mapped[str | None] = mapped_column(String(512), nullable=True)
    start_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    end_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    raw_text: Mapped[str | None] = mapped_column(Text, nullable=True)

    user: Mapped["User"] = relationship(back_populates="experiences")
    skill_links: Mapped[list["SkillExperience"]] = relationship(back_populates="experience")


class Skill(Base):
    __tablename__ = "skills"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    canonical_name: Mapped[str] = mapped_column(String(256))
    aliases: Mapped[list | None] = mapped_column(JSONB, nullable=True)
    embedding: Mapped[list[float] | None] = mapped_column(Vector(settings.embedding_dimension), nullable=True)

    user: Mapped["User"] = relationship(back_populates="skills")
    experience_links: Mapped[list["SkillExperience"]] = relationship(back_populates="skill")
    relations_out: Mapped[list["SkillRelation"]] = relationship(
        foreign_keys="SkillRelation.from_skill_id", back_populates="from_skill"
    )
    relations_in: Mapped[list["SkillRelation"]] = relationship(
        foreign_keys="SkillRelation.to_skill_id", back_populates="to_skill"
    )

    __table_args__ = (UniqueConstraint("user_id", "canonical_name", name="uq_skill_user_name"),)


class SkillExperience(Base):
    __tablename__ = "skill_experience"

    skill_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("skills.id", ondelete="CASCADE"), primary_key=True)
    experience_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("experiences.id", ondelete="CASCADE"), primary_key=True
    )
    years_inferred: Mapped[float | None] = mapped_column(Float, nullable=True)
    confidence: Mapped[float | None] = mapped_column(Float, nullable=True)
    contexts: Mapped[list | None] = mapped_column(JSONB, nullable=True)

    skill: Mapped["Skill"] = relationship(back_populates="experience_links")
    experience: Mapped["Experience"] = relationship(back_populates="skill_links")


class SkillRelation(Base):
    __tablename__ = "skill_relations"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    from_skill_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("skills.id", ondelete="CASCADE"), index=True)
    to_skill_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("skills.id", ondelete="CASCADE"), index=True)
    relation_type: Mapped[str] = mapped_column(String(32))
    source: Mapped[str] = mapped_column(String(32))
    confidence: Mapped[float | None] = mapped_column(Float, nullable=True)

    from_skill: Mapped["Skill"] = relationship(foreign_keys=[from_skill_id], back_populates="relations_out")
    to_skill: Mapped["Skill"] = relationship(foreign_keys=[to_skill_id], back_populates="relations_in")

    __table_args__ = (
        UniqueConstraint("user_id", "from_skill_id", "to_skill_id", "relation_type", name="uq_skill_edge"),
    )


class IngestionRun(Base):
    __tablename__ = "ingestion_runs"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    raw_hash: Mapped[str] = mapped_column(String(64))
    model: Mapped[str] = mapped_column(String(128))
    prompt_version: Mapped[str] = mapped_column(String(32))
    extracted_json: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)

    user: Mapped["User"] = relationship(back_populates="ingestion_runs")
