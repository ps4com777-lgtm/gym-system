from sqlalchemy import create_engine, Column, Integer, String, DateTime, Boolean, ForeignKey
from sqlalchemy.orm import sessionmaker, relationship, declarative_base
from datetime import datetime, timedelta

engine = create_engine('sqlite:///gym.db', connect_args={'check_same_thread': False})
SessionLocal = sessionmaker(bind=engine)
Base = declarative_base()

class Member(Base):
    __tablename__ = 'members'
    id = Column(Integer, primary_key=True)
    full_name = Column(String, nullable=False)
    phone = Column(String)
    access_code = Column(String, nullable=False, unique=True)
    photo = Column(String, default="")
    abonement = relationship("Abonement", back_populates="member", uselist=False)
    visits = relationship("Visit", back_populates="member")

class Abonement(Base):
    __tablename__ = 'abonements'
    id = Column(Integer, primary_key=True)
    member_id = Column(Integer, ForeignKey('members.id'), unique=True)
    type_name = Column(String, default="Безлимит")
    visits_total = Column(Integer, default=30)
    visits_left = Column(Integer, default=30)
    is_frozen = Column(Boolean, default=False)
    valid_until = Column(DateTime, default=lambda: datetime.now() + timedelta(days=30))
    member = relationship("Member", back_populates="abonement")

class Visit(Base):
    __tablename__ = 'visits'
    id = Column(Integer, primary_key=True)
    member_id = Column(Integer, ForeignKey('members.id'))
    entry_time = Column(DateTime, default=datetime.now)
    exit_time = Column(DateTime, nullable=True)
    member = relationship("Member", back_populates="visits")

class Admin(Base):
    __tablename__ = 'admins'
    id = Column(Integer, primary_key=True)
    username = Column(String, nullable=False, unique=True)
    password = Column(String, nullable=False)

Base.metadata.create_all(bind=engine)
print("База данных создана!")