from core.config.config_manager import ConfigManager
from core.logging.logger import setup_logger
from sqlalchemy import inspect, text

from utils.database.models import Base, RoomModel
from utils.database.session import SessionLocal, engine

logger = setup_logger(__name__)


def init_db() -> None:
    """Creates the tables (if missing) and seeds the fixed set of rooms."""
    Base.metadata.create_all(bind=engine)

    inspector = inspect(engine)
    existing_tables = set(inspector.get_table_names())
    if "bookings" in existing_tables:
        booking_columns = {
            column["name"] for column in inspector.get_columns("bookings")
        }
        if "client_id" not in booking_columns:
            with engine.begin() as connection:
                connection.execute(text("ALTER TABLE bookings ADD COLUMN client_id INTEGER"))
                connection.execute(
                    text("CREATE INDEX IF NOT EXISTS ix_bookings_client_id ON bookings (client_id)")
                )

    if "waitlist_entries" in existing_tables:
        waitlist_columns = {
            column["name"] for column in inspector.get_columns("waitlist_entries")
        }
        if "client_id" not in waitlist_columns:
            with engine.begin() as connection:
                connection.execute(
                    text("ALTER TABLE waitlist_entries ADD COLUMN client_id INTEGER")
                )
                connection.execute(
                    text(
                        "CREATE INDEX IF NOT EXISTS ix_waitlist_entries_client_id "
                        "ON waitlist_entries (client_id)"
                    )
                )

    rooms_config = ConfigManager.get("call_agent.rooms", []) or []
    with SessionLocal() as session:
        for room in rooms_config:
            existing = session.get(RoomModel, room["code"])
            if existing is None:
                session.add(RoomModel(code=room["code"], capacity=room["capacity"]))
                logger.info(f"Seeded room {room['code']} (capacity={room['capacity']})")
            else:
                existing.capacity = room["capacity"]
        session.commit()
