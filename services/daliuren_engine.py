# 舊路徑相容：實作在 app/services/daliuren_engine.py（API 由 app.services 匯入）
from app.services.daliuren_engine import (  # noqa: F401
    generate_shipan,
    generate_shipan_json,
    generate_shipan_with_time_basis,
)
