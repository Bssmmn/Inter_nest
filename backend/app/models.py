"""The database tables. More tables (listings, interests...) come later."""
import uuid
from datetime import date, datetime

from sqlalchemy import ARRAY, CheckConstraint, DateTime, ForeignKey, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class Account(Base):
    __tablename__ = 'accounts'
    __table_args__ = (
        CheckConstraint('email = lower(trim(email))', name='email_is_normalized'),
        CheckConstraint("status IN ('active', 'suspended', 'deactivated')", name='account_status'),
    )

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, server_default=func.gen_random_uuid())
    email: Mapped[str] = mapped_column(String(254), unique=True)
    password_hash: Mapped[str] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(20), server_default='active')
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class StudentProfile(Base):
    __tablename__ = 'student_profiles'

    account_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey('accounts.id', ondelete='CASCADE'), primary_key=True)
    display_name: Mapped[str] = mapped_column(String(80))
    university: Mapped[str] = mapped_column(String(120))
    city: Mapped[str] = mapped_column(String(80))
        
    gender: Mapped[str | None] = mapped_column(String(10))
    bio: Mapped[str] = mapped_column(Text, server_default='')
    bio: Mapped[str] = mapped_column(Text, server_default='')
    seeking_roommates: Mapped[bool] = mapped_column(server_default='true')
    is_demo: Mapped[bool] = mapped_column(server_default='false')


class RoommatePreferences(Base):
    __tablename__ = 'roommate_preferences'
    __table_args__ = (
        CheckConstraint('budget_min >= 0 AND budget_min <= budget_max', name='budget_range'),
        CheckConstraint('move_in_from <= move_in_to', name='move_in_range'),
        CheckConstraint('stay_months_min > 0 AND stay_months_min <= stay_months_max', name='stay_range'),
        CheckConstraint('bedtime_hour BETWEEN 21 AND 26', name='bedtime_range'),
        CheckConstraint(
            "cleanliness IN ('Not at all clean and tidy', 'Somewhat clean and tidy', 'Very clean and tidy')",
            name='cleanliness_choice'),
        CheckConstraint(
            "weekend IN ('Likes to stay in on weekends', 'Likes to go to parties on weekends')",
            name='weekend_choice'),
        CheckConstraint('main_hobby = ANY (hobbies)', name='main_hobby_in_hobbies'),
    )

    profile_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey('student_profiles.account_id', ondelete='CASCADE'), primary_key=True)

    # Rules: used to remove people who cannot live together.
    budget_min: Mapped[int]  # KZT per month
    budget_max: Mapped[int]
    move_in_from: Mapped[date]
    move_in_to: Mapped[date]
    stay_months_min: Mapped[int]
    stay_months_max: Mapped[int]
    smokes: Mapped[bool]
    accepts_smoking: Mapped[bool]
    has_pets: Mapped[bool]
    accepts_pets: Mapped[bool]

    # Habits: used by the ML model to rank the people who are left.
    cleanliness: Mapped[str] = mapped_column(String(40))
    bedtime_hour: Mapped[int]  # 21 = 9 pm, 24 = midnight, 25 = 1 am, 26 = 2 am or later
    weekend: Mapped[str] = mapped_column(String(40))
    music: Mapped[str] = mapped_column(String(40))
    main_hobby: Mapped[str] = mapped_column(String(40))
    hobbies: Mapped[list[str]] = mapped_column(ARRAY(String(40)))


class Listing(Base):
    __tablename__ = 'listings'
    __table_args__ = (
        CheckConstraint("gender IN ('woman', 'man')", name='listing_gender'),
        CheckConstraint("room_type IN ('Private room', 'Shared room', 'Whole flat')", name='listing_room_type'),
        CheckConstraint('rent > 0 AND deposit >= 0', name='listing_money'),
        CheckConstraint('places > 0 AND min_stay_months > 0', name='listing_numbers'),
    )

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, server_default=func.gen_random_uuid())
    publisher_id: Mapped[uuid.UUID | None] = mapped_column(
    ForeignKey('student_profiles.account_id', ondelete='CASCADE', name='listing_publisher'))
    title: Mapped[str] = mapped_column(String(80))
    description: Mapped[str] = mapped_column(Text, server_default='')
    gender: Mapped[str] = mapped_column(String(10))
    city: Mapped[str] = mapped_column(String(80))
    district: Mapped[str] = mapped_column(String(80))
    room_type: Mapped[str] = mapped_column(String(20))
    rent: Mapped[int]  # KZT per month
    deposit: Mapped[int]
    utilities_included: Mapped[bool]
    places: Mapped[int]
    available_from: Mapped[date]
    min_stay_months: Mapped[int]
    is_demo: Mapped[bool] = mapped_column(server_default='false')
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class LoginSession(Base):
    __tablename__ = 'sessions'

    token_hash: Mapped[str] = mapped_column(String(64), primary_key=True)
    account_id: Mapped[uuid.UUID] = mapped_column(ForeignKey('accounts.id', ondelete='CASCADE'))
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))



class PendingSignup(Base):
    __tablename__ = 'pending_signups'

    token_hash: Mapped[str] = mapped_column(String(64), primary_key=True)
    code_hash: Mapped[str] = mapped_column(Text)
    tries: Mapped[int] = mapped_column(server_default='0')
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    email: Mapped[str] = mapped_column(String(254))
    password_hash: Mapped[str] = mapped_column(Text)
    name: Mapped[str] = mapped_column(String(80))
    gender: Mapped[str] = mapped_column(String(10))
    city: Mapped[str] = mapped_column(String(80))
    university: Mapped[str] = mapped_column(String(120))