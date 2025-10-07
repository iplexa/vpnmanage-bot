from sqlalchemy import Column, Integer, String, DateTime, Boolean, ForeignKey, Text, BigInteger, Enum as SQLEnum, func
from sqlalchemy.orm import declarative_base, relationship
import enum

Base = declarative_base()

class UserRole(enum.Enum):
    OWNER = "owner"
    ADMIN = "admin"
    STAFF = "staff"
    SUBSCRIBER = "subscriber"
    USER = "user"
    GUEST = "guest"

class UserStatus(enum.Enum):
    ACTIVE = "active"
    SUSPENDED = "suspended"
    BLOCKED = "blocked"

class User(Base):
    __tablename__ = "users"

    telegram_id = Column(BigInteger, primary_key=True, index=True, nullable=False)

    username = Column(String(100), nullable=True)
    first_name = Column(String(100), nullable=True)
    last_name = Column(String(100), nullable=True)
    language_code = Column(String(10), default="ru")

    role = Column(SQLEnum(UserRole), default=UserRole.GUEST)
    status = Column(SQLEnum(UserStatus), default=UserStatus.ACTIVE)

    # Подписка
    # subscription_status = Column(SQLEnum(SubscriptionStatus), nullable=True)
    # subscription_start = Column(DateTime, nullable=True)
    # subscription_end = Column(DateTime, nullable=True)
    # tariff_id = Column(Integer, ForeignKey("tariffs.id"), nullable=True)

    # Даты
    registration_date = Column(DateTime, default=func.now())
    last_activity = Column(DateTime, default=func.now())
    last_payment_date = Column(DateTime, nullable=True)

    # Флаги
    is_verified = Column(Boolean, default=False)

    # Связи

    # payments = relationship("Payment", back_populates="user")
    #
    # transactions = relationship("Transaction", back_populates="user")

