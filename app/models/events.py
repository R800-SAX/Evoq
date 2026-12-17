from datetime import datetime, timezone
from decimal import Decimal
from app.extensions import db


class EventCategory(db.Model):
    __tablename__ = "event_categories"

    id = db.Column(db.Integer, primary_key=True)
    slug = db.Column(db.String(80), unique=True, nullable=False, index=True)
    name = db.Column(db.String(100), nullable=False)
    description = db.Column(db.Text)

    events = db.relationship("Event", back_populates="category")


class Event(db.Model):
    __tablename__ = "events"

    id = db.Column(db.Integer, primary_key=True)
    slug = db.Column(db.String(120), unique=True, nullable=False, index=True)
    title = db.Column(db.String(180), nullable=False)
    category_id = db.Column(db.Integer, db.ForeignKey("event_categories.id", ondelete="SET NULL"), nullable=True, index=True)
    summary = db.Column(db.Text, nullable=False)
    description = db.Column(db.Text)
    venue = db.Column(db.String(200))
    city = db.Column(db.String(100))
    start_date = db.Column(db.DateTime, nullable=True, index=True)
    end_date = db.Column(db.DateTime, nullable=True)
    registration_deadline = db.Column(db.DateTime, nullable=True)
    capacity = db.Column(db.Integer, default=0, nullable=False)
    fee_inr = db.Column(db.Numeric(10, 2), default=Decimal("0.00"), nullable=False)
    is_team_event = db.Column(db.Boolean, default=False, nullable=False)
    max_team_size = db.Column(db.Integer, default=1, nullable=False)
    eligibility = db.Column(db.Text)
    prizes = db.Column(db.Text)
    rulebook_url = db.Column(db.String(255))
    status = db.Column(db.String(40), default="upcoming", nullable=False, index=True)  # upcoming, open, closed, completed, cancelled
    is_published = db.Column(db.Boolean, default=True, nullable=False)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)
    updated_at = db.Column(
        db.DateTime,
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    category = db.relationship("EventCategory", back_populates="events")
    registrations = db.relationship("Registration", back_populates="event", cascade="all, delete-orphan")
    teams = db.relationship("Team", back_populates="event", cascade="all, delete-orphan")
    matches = db.relationship("Match", back_populates="event", cascade="all, delete-orphan")

    @property
    def confirmed_count(self) -> int:
        return sum(1 for r in self.registrations if r.status in ("confirmed", "pending_payment"))

    @property
    def spots_remaining(self) -> int | None:
        if not self.capacity or self.capacity <= 0:
            return None
        return max(0, self.capacity - self.confirmed_count)


class Team(db.Model):
    __tablename__ = "teams"

    id = db.Column(db.Integer, primary_key=True)
    event_id = db.Column(db.Integer, db.ForeignKey("events.id", ondelete="CASCADE"), nullable=False, index=True)
    name = db.Column(db.String(120), nullable=False)
    captain_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    weight_category = db.Column(db.String(60))
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    event = db.relationship("Event", back_populates="teams")
    captain = db.relationship("User", foreign_keys=[captain_id])
    members = db.relationship("TeamMember", back_populates="team", cascade="all, delete-orphan")
    robot_spec = db.relationship("RobotSpecification", back_populates="team", uselist=False, cascade="all, delete-orphan")

    __table_args__ = (db.UniqueConstraint("event_id", "name", name="uq_event_team_name"),)


class TeamMember(db.Model):
    __tablename__ = "team_members"

    id = db.Column(db.Integer, primary_key=True)
    team_id = db.Column(db.Integer, db.ForeignKey("teams.id", ondelete="CASCADE"), nullable=False, index=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    full_name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(150), nullable=False)
    phone = db.Column(db.String(30))
    role_in_team = db.Column(db.String(60), default="Member")

    team = db.relationship("Team", back_populates="members")


class RobotSpecification(db.Model):
    __tablename__ = "robot_specifications"

    id = db.Column(db.Integer, primary_key=True)
    team_id = db.Column(db.Integer, db.ForeignKey("teams.id", ondelete="CASCADE"), unique=True, nullable=False)
    robot_name = db.Column(db.String(120), nullable=False)
    weight_kg = db.Column(db.Numeric(6, 2), nullable=False)
    dimensions = db.Column(db.String(120))
    weapon_type = db.Column(db.String(120))
    drive_system = db.Column(db.String(120))
    battery_spec = db.Column(db.String(120))
    safety_notes = db.Column(db.Text)
    inspection_status = db.Column(db.String(40), default="pending", nullable=False)  # pending, passed, failed
    updated_at = db.Column(
        db.DateTime,
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    team = db.relationship("Team", back_populates="robot_spec")


class Registration(db.Model):
    __tablename__ = "registrations"

    id = db.Column(db.Integer, primary_key=True)
    event_id = db.Column(db.Integer, db.ForeignKey("events.id", ondelete="CASCADE"), nullable=False, index=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    team_id = db.Column(db.Integer, db.ForeignKey("teams.id", ondelete="SET NULL"), nullable=True, index=True)
    registration_code = db.Column(db.String(40), unique=True, nullable=False, index=True)
    status = db.Column(db.String(40), default="confirmed", nullable=False, index=True)  # pending_payment, confirmed, cancelled
    notes = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    event = db.relationship("Event", back_populates="registrations")
    user = db.relationship("User", foreign_keys=[user_id])
    team = db.relationship("Team", foreign_keys=[team_id])
    ticket = db.relationship("Ticket", back_populates="registration", uselist=False, cascade="all, delete-orphan")

    __table_args__ = (db.UniqueConstraint("event_id", "user_id", name="uq_event_user_registration"),)


class Match(db.Model):
    __tablename__ = "matches"

    id = db.Column(db.Integer, primary_key=True)
    event_id = db.Column(db.Integer, db.ForeignKey("events.id", ondelete="CASCADE"), nullable=False, index=True)
    round_name = db.Column(db.String(80), nullable=False)
    weight_category = db.Column(db.String(60))
    team_a_id = db.Column(db.Integer, db.ForeignKey("teams.id", ondelete="SET NULL"), nullable=True)
    team_b_id = db.Column(db.Integer, db.ForeignKey("teams.id", ondelete="SET NULL"), nullable=True)
    scheduled_at = db.Column(db.DateTime, nullable=True)
    arena_label = db.Column(db.String(60), default="Main Arena")
    status = db.Column(db.String(40), default="scheduled", nullable=False)  # scheduled, live, completed, cancelled

    event = db.relationship("Event", back_populates="matches")
    team_a = db.relationship("Team", foreign_keys=[team_a_id])
    team_b = db.relationship("Team", foreign_keys=[team_b_id])
    result = db.relationship("Result", back_populates="match", uselist=False, cascade="all, delete-orphan")


class Result(db.Model):
    __tablename__ = "results"

    id = db.Column(db.Integer, primary_key=True)
    match_id = db.Column(db.Integer, db.ForeignKey("matches.id", ondelete="CASCADE"), unique=True, nullable=False)
    winner_team_id = db.Column(db.Integer, db.ForeignKey("teams.id", ondelete="SET NULL"), nullable=True)
    team_a_score = db.Column(db.Integer, default=0, nullable=False)
    team_b_score = db.Column(db.Integer, default=0, nullable=False)
    outcome_type = db.Column(db.String(60), default="Points")  # KO, TKO, Points, Forfeit
    notes = db.Column(db.Text)
    recorded_by_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    recorded_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    match = db.relationship("Match", back_populates="result")
    winner_team = db.relationship("Team", foreign_keys=[winner_team_id])
