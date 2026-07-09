"""
ORM models - the SQL equivalent of your Mongoose schemas.

One notable MERN->SQL difference: relationships are explicit (ForeignKey +
relationship()) instead of just nesting documents or storing ObjectId refs.
"""
import uuid
from datetime import datetime

from sqlalchemy import Column, String, DateTime, Text, Enum, ForeignKey
from sqlalchemy.orm import relationship

from .database import Base


def gen_uuid():
    return str(uuid.uuid4())


class HCP(Base):
    """A Healthcare Professional (doctor) the rep interacts with."""
    __tablename__ = "hcps"

    id = Column(String, primary_key=True, default=gen_uuid)
    name = Column(String, nullable=False)
    specialty = Column(String, nullable=True)
    hospital = Column(String, nullable=True)

    interactions = relationship("Interaction", back_populates="hcp")


class Interaction(Base):
    """A single logged HCP interaction - the core object this whole screen
    is about creating/editing."""
    __tablename__ = "interactions"

    id = Column(String, primary_key=True, default=gen_uuid)
    hcp_id = Column(String, ForeignKey("hcps.id"), nullable=False)

    interaction_type = Column(String, default="Meeting")  # Meeting, Call, Email...
    interaction_time = Column(DateTime, default=datetime.utcnow)

    attendees = Column(Text, nullable=True)          # comma-separated for simplicity
    topics_discussed = Column(Text, nullable=True)
    materials_shared = Column(Text, nullable=True)    # comma-separated material names
    samples_distributed = Column(Text, nullable=True)

    sentiment = Column(
        Enum("Positive", "Neutral", "Negative", name="sentiment_enum"),
        default="Neutral",
    )
    outcomes = Column(Text, nullable=True)
    follow_up_actions = Column(Text, nullable=True)

    # Raw free-text the rep typed/spoke, kept so the LLM (or a human) can
    # re-derive structured fields later if the extraction needs correcting.
    raw_note = Column(Text, nullable=True)

    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    hcp = relationship("HCP", back_populates="interactions")


class Material(Base):
    """Marketing/medical material (brochure, PDF, slide deck) available to share."""
    __tablename__ = "materials"

    id = Column(String, primary_key=True, default=gen_uuid)
    name = Column(String, nullable=False)
    category = Column(String, nullable=True)  # e.g. "Brochure", "Clinical Study"
