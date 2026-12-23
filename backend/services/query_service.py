"""Natural-language oceanographic query service backed by SQLAlchemy 2.0 & normalized tables."""

import logging
import re
import time
from typing import Any, Dict, List, Optional, Tuple

import pandas as pd
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.core.config import Settings
from backend.models.argo import ARGOCycle, ARGOFloat, ARGOProfile, QueryLog
from backend.schemas.query import NLQueryRequest, NLQueryResponse, QueryLogRead

logger = logging.getLogger(__name__)


class QueryService:
    """Translates natural-language oceanographic queries to SQLAlchemy 2.0 queries and logs runs."""

    OCEAN_ALIASES = {
        "indian ocean": "Indian Ocean",
        "arabian sea": "Arabian Sea",
        "bay of bengal": "Bay of Bengal",
        "pacific": "Pacific Ocean",
        "atlantic": "Atlantic Ocean",
        "southern ocean": "Southern Ocean",
    }

    def __init__(self, db: Session, settings: Settings) -> None:
        self.db = db
        self.settings = settings

    def _extract_filters(self, text: str) -> Dict[str, Any]:
        lowered = text.lower()
        filters: Dict[str, Any] = {}

        for alias, canonical in self.OCEAN_ALIASES.items():
            if alias in lowered:
                filters["ocean"] = canonical
                break

        platform_match = re.search(r"\b(\d{7})\b", text)
        if platform_match:
            filters["platform_number"] = platform_match.group(1)

        if any(word in lowered for word in ("surface", "shallow", "upper")):
            filters["max_pressure"] = 100.0
        elif any(word in lowered for word in ("deep", "abyssal", "bottom")):
            filters["min_pressure"] = 500.0

        depth_range = re.search(r"(\d+)\s*(?:m|dbar)\s*(?:to|-)\s*(\d+)\s*(?:m|dbar)", lowered)
        if depth_range:
            filters["min_pressure"] = float(depth_range.group(1))
            filters["max_pressure"] = float(depth_range.group(2))

        requested_params: List[str] = []
        if "temp" in lowered or "warm" in lowered or "thermal" in lowered:
            requested_params.append("temperature")
        if "salin" in lowered or "salt" in lowered:
            requested_params.append("salinity")
        if "oxygen" in lowered or "doxy" in lowered or "o2" in lowered:
            requested_params.append("doxy")
        if "chlorophyll" in lowered or "chla" in lowered:
            requested_params.append("chla")
        if "nitrate" in lowered:
            requested_params.append("nitrate")
        if "ph" in re.findall(r"\bph\b", lowered):
            requested_params.append("ph_in_situ_total")

        if requested_params:
            filters["parameters"] = requested_params

        return filters

    def _build_and_execute_query(
        self,
        filters: Dict[str, Any],
        limit: int,
    ) -> Tuple[List[Dict[str, Any]], str]:
        stmt = (
            select(ARGOProfile, ARGOCycle, ARGOFloat)
            .join(ARGOCycle, ARGOProfile.cycle_id == ARGOCycle.id)
            .join(ARGOFloat, ARGOCycle.float_id == ARGOFloat.id)
        )

        where_clauses: List[str] = []
        if "ocean" in filters:
            stmt = stmt.where(ARGOFloat.ocean.ilike(f"%{filters['ocean']}%"))
            where_clauses.append(f"f.ocean ILIKE '%{filters['ocean']}%'")

        if "platform_number" in filters:
            stmt = stmt.where(ARGOFloat.platform_number == filters["platform_number"])
            where_clauses.append(f"f.platform_number = '{filters['platform_number']}'")

        if "min_pressure" in filters:
            stmt = stmt.where(ARGOProfile.pressure >= filters["min_pressure"])
            where_clauses.append(f"p.pressure >= {filters['min_pressure']}")

        if "max_pressure" in filters:
            stmt = stmt.where(ARGOProfile.pressure <= filters["max_pressure"])
            where_clauses.append(f"p.pressure <= {filters['max_pressure']}")

        for param in filters.get("parameters", []):
            col = getattr(ARGOProfile, param, None)
            if col is not None:
                stmt = stmt.where(col.is_not(None))
                where_clauses.append(f"p.{param} IS NOT NULL")

        rows = self.db.execute(
            stmt.order_by(ARGOCycle.measured_at.desc(), ARGOProfile.pressure.asc()).limit(limit)
        ).all()

        where_sql = f" WHERE {' AND '.join(where_clauses)}" if where_clauses else ""
        inspectable_sql = (
            "SELECT f.platform_number, f.ocean, f.latitude, f.longitude, "
            "c.cycle_number, p.pressure, p.temperature, p.salinity, p.doxy, p.chla, c.measured_at "
            "FROM argo_profiles p "
            "JOIN argo_cycles c ON p.cycle_id = c.id "
            "JOIN argo_floats f ON c.float_id = f.id"
            f"{where_sql} ORDER BY c.measured_at DESC, p.pressure ASC LIMIT {limit};"
        )

        records = [
            {
                "platform_number": flt.platform_number,
                "ocean": flt.ocean,
                "latitude": flt.latitude,
                "longitude": flt.longitude,
                "cycle_number": cycle.cycle_number,
                "pressure": profile.pressure,
                "temperature": profile.temperature,
                "salinity": profile.salinity,
                "doxy": profile.doxy,
                "chla": profile.chla,
                "nitrate": profile.nitrate,
                "ph_in_situ_total": profile.ph_in_situ_total,
                "measured_at": cycle.measured_at.isoformat() if cycle.measured_at else None,
            }
            for profile, cycle, flt in rows
        ]
        return records, inspectable_sql

    def _synthesize_insights(self, query_text: str, records: List[Dict[str, Any]]) -> Tuple[str, str]:
        if not records:
            return (
                "No persisted ARGO profile records matched the requested filters. "
                "Ingest NetCDF data or register float profiles to analyze measurements.",
                "sql-analytics-engine",
            )

        df = pd.DataFrame(records)
        summary_parts = [
            f"Found {len(df)} measurement record(s) across {df['platform_number'].nunique()} ARGO float(s)."
        ]
        if df["temperature"].notna().any():
            summary_parts.append(
                f"Temperature ranges from {df['temperature'].min():.2f}°C to {df['temperature'].max():.2f}°C "
                f"(mean {df['temperature'].mean():.2f}°C)."
            )
        if df["salinity"].notna().any():
            summary_parts.append(
                f"Salinity ranges from {df['salinity'].min():.2f} to {df['salinity'].max():.2f} PSU "
                f"(mean {df['salinity'].mean():.2f} PSU)."
            )
        if df["pressure"].notna().any():
            summary_parts.append(
                f"Depth pressure spans {df['pressure'].min():.1f} to {df['pressure'].max():.1f} dbar."
            )

        factual_summary = " ".join(summary_parts)

        if self.settings.OPENAI_API_KEY and not self.settings.OPENAI_API_KEY.startswith("your_"):
            try:
                import openai

                client = openai.OpenAI(api_key=self.settings.OPENAI_API_KEY)
                completion = client.chat.completions.create(
                    model=self.settings.OPENAI_MODEL,
                    messages=[
                        {
                            "role": "system",
                            "content": "You are an oceanographer summarizing verified ARGO SQL query results concisely.",
                        },
                        {
                            "role": "user",
                            "content": f"User question: {query_text}\nObserved database metrics: {factual_summary}",
                        },
                    ],
                    max_tokens=220,
                    temperature=0.2,
                )
                ai_text = completion.choices[0].message.content
                if ai_text:
                    return ai_text.strip(), f"openai:{self.settings.OPENAI_MODEL}"
            except Exception as exc:
                logger.warning("OpenAI synthesis unavailable (%s); returning SQL statistics summary", exc)

        return factual_summary, "sql-analytics-engine"

    def execute_nl_query(
        self,
        payload: NLQueryRequest,
        user_id: Optional[int] = None,
    ) -> NLQueryResponse:
        """Execute a natural-language query against persisted ARGO tables and audit the run."""
        start = time.perf_counter()
        filters = self._extract_filters(payload.query)

        try:
            records, generated_sql = self._build_and_execute_query(filters, payload.limit)
            insights, provider = self._synthesize_insights(payload.query, records)
            elapsed_ms = round((time.perf_counter() - start) * 1000.0, 2)

            log_entry = QueryLog(
                user_id=user_id,
                user_query=payload.query,
                generated_sql=generated_sql,
                row_count=len(records),
                response_summary={"filters": filters, "provider": provider},
                execution_time_ms=elapsed_ms,
                success=True,
            )
            self.db.add(log_entry)
            self.db.commit()

            return NLQueryResponse(
                query=payload.query,
                generated_sql=generated_sql,
                filters_applied=filters,
                row_count=len(records),
                execution_time_ms=elapsed_ms,
                insights=insights,
                llm_provider=provider,
                records=records,
            )
        except Exception as exc:
            elapsed_ms = round((time.perf_counter() - start) * 1000.0, 2)
            self.db.rollback()
            failed_log = QueryLog(
                user_id=user_id,
                user_query=payload.query,
                row_count=0,
                execution_time_ms=elapsed_ms,
                success=False,
                error_message=str(exc),
            )
            self.db.add(failed_log)
            self.db.commit()
            raise

    def list_query_history(self, limit: int = 25, user_id: Optional[int] = None) -> List[QueryLogRead]:
        """Retrieve recent query audit logs."""
        stmt = select(QueryLog)
        if user_id is not None:
            stmt = stmt.where(QueryLog.user_id == user_id)
        rows = self.db.scalars(stmt.order_by(QueryLog.created_at.desc()).limit(limit)).all()
        return [QueryLogRead.model_validate(row) for row in rows]
