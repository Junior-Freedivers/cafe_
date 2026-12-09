"""Сборка приложения: БД, сервисы. Используется интерфейсом, скриптами и тестами."""
from __future__ import annotations

from dataclasses import dataclass

from cafe_lite.config import Settings, load_settings
from cafe_lite.db import Database
from cafe_lite.seed import seed_reference_data
from cafe_lite.services.auth_service import AuthService
from cafe_lite.services.clock import Clock
from cafe_lite.services.employee_service import EmployeeService
from cafe_lite.services.file_storage import FileStorage
from cafe_lite.services.order_service import OrderService
from cafe_lite.services.payment_service import PaymentService
from cafe_lite.services.report_service import ReportService
from cafe_lite.services.shift_service import ShiftService


@dataclass
class AppContext:
    settings: Settings
    db: Database
    clock: Clock
    storage: FileStorage
    auth: AuthService
    employees: EmployeeService
    shifts: ShiftService
    orders: OrderService
    payments: PaymentService
    reports: ReportService

    def close(self) -> None:
        self.db.close()


def build_context(settings: Settings | None = None, clock: Clock | None = None, seed: bool = True) -> AppContext:
    settings = settings or load_settings()
    settings.data_dir.mkdir(parents=True, exist_ok=True)
    db = Database(settings.db_path)
    db.create_schema()
    if seed:
        with db.transaction() as conn:
            seed_reference_data(conn)
    clock = clock or Clock()
    storage = FileStorage(settings.data_dir)
    shifts = ShiftService(db, clock)
    return AppContext(
        settings=settings,
        db=db,
        clock=clock,
        storage=storage,
        auth=AuthService(db),
        employees=EmployeeService(db, storage, clock, shifts),
        shifts=shifts,
        orders=OrderService(db, clock),
        payments=PaymentService(db, clock),
        reports=ReportService(db, clock),
    )
