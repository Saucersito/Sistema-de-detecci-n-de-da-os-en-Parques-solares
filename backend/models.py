from sqlalchemy import Column, Integer, String, Float, ForeignKey, JSON
from sqlalchemy.orm import relationship
from database import Base


class Project(Base):
    __tablename__ = "projects"

    id = Column(Integer, primary_key=True)
    name = Column(String)

    analyses = relationship(
        "Analysis",
        back_populates="project",
        cascade="all, delete"
    )


class Analysis(Base):
    __tablename__ = "analyses"

    id = Column(Integer, primary_key=True)
    project_id = Column(Integer, ForeignKey("projects.id"))
    date = Column(String)
    image_path = Column(String)

    project = relationship("Project", back_populates="analyses")

    panels = relationship(
        "Panel",
        back_populates="analysis",
        cascade="all, delete"
    )


class Panel(Base):
    __tablename__ = "panels"

    id = Column(Integer, primary_key=True)
    analysis_id = Column(Integer, ForeignKey("analyses.id"))

    x1 = Column(Float)
    y1 = Column(Float)
    x2 = Column(Float)
    y2 = Column(Float)

    status = Column(String)
    visual_id = Column(Integer)
    maintenance_status = Column(String)
    maintenance_history = Column(JSON)

    box_points = Column(JSON)
    lat = Column(Float)
    lon = Column(Float)
    gps_box = Column(JSON)

    analysis = relationship("Analysis", back_populates="panels")
