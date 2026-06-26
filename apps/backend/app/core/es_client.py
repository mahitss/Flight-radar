import logging
import math
from elasticsearch import Elasticsearch
from sqlalchemy.orm import Session
from sqlalchemy import text
from backend.app.core.config import settings

logger = logging.getLogger(__name__)

class AviationSearchEngine:
    """Enterprise search gateway. Abstracts Elasticsearch indexing and geo-searches with an active SQL fallback."""

    def __init__(self):
        self.client = None
        self.is_mock = True
        
        try:
            self.client = Elasticsearch(
                settings.ELASTICSEARCH_URL,
                request_timeout=2.0,
                max_retries=1
            )
            # Test ping
            if self.client.ping():
                self.is_mock = False
                logger.info("AviationSearchEngine successfully bound to Elasticsearch.")
            else:
                raise ConnectionError("Elasticsearch ping failed.")
        except Exception as e:
            logger.warning(f"AviationSearchEngine failed to reach Elasticsearch ({e}). Operating in DB Fallback Mode.")
            self.client = None
            self.is_mock = True

    def index_flight(self, flight_id: int, callsign: str, icao24: str, lat: float, lon: float, alt: float):
        """Index a flight coordinates state for geo-search."""
        if self.is_mock:
            return
        try:
            doc = {
                "flight_id": flight_id,
                "callsign": callsign,
                "icao24": icao24,
                "location": {
                    "lat": lat,
                    "lon": lon
                },
                "altitude": alt,
                "timestamp": datetime.utcnow().isoformat()
            }
            self.client.index(index="active_flights", id=str(flight_id), document=doc)
        except Exception as e:
            logger.error(f"ES indexing error: {e}")

    def search_nearest_airports(self, lat: float, lon: float, distance_km: float, db: Session) -> list[dict]:
        """Radius search to locate airports within a specific distance."""
        if not self.is_mock and self.client:
            try:
                query = {
                    "query": {
                        "bool": {
                            "filter": {
                                "geo_distance": {
                                    "distance": f"{distance_km}km",
                                    "location": {
                                        "lat": lat,
                                        "lon": lon
                                    }
                                }
                            }
                        }
                    }
                }
                res = self.client.search(index="airports", body=query)
                return [hit["_source"] for hit in res["hits"]["hits"]]
            except Exception as e:
                logger.error(f"ES geo distance search error: {e}. Falling back to DB.")

        # SQL Fallback (Using Haversine approx: 1 deg lat ~= 111 km, 1 deg lon ~= 111 * cos(lat) km)
        # We query and calculate in Python or simple bounding box SQL filter
        lat_delta = distance_km / 111.0
        lon_delta = distance_km / (111.0 * abs(math.cos(math.radians(lat))))
        
        sql_query = text("""
            SELECT icao, name, city, country, latitude, longitude
            FROM airports
            WHERE latitude BETWEEN :min_lat AND :max_lat
              AND longitude BETWEEN :min_lon AND :max_lon
        """)
        
        rows = db.execute(sql_query, {
            "min_lat": lat - lat_delta,
            "max_lat": lat + lat_delta,
            "min_lon": lon - lon_delta,
            "max_lon": lon + lon_delta
        }).fetchall()
        
        results = []
        for r in rows:
            # Check actual distance using Haversine
            dist = self._haversine(lat, lon, r[4], r[5])
            if dist <= distance_km:
                results.append({
                    "icao": r[0],
                    "name": r[1],
                    "city": r[2],
                    "country": r[3],
                    "latitude": r[4],
                    "longitude": r[5],
                    "distance_km": round(dist, 1)
                })
        return sorted(results, key=lambda x: x["distance_km"])

    def search_flights_in_bounding_box(
        self, 
        top_left_lat: float, top_left_lon: float, 
        bottom_right_lat: float, bottom_right_lon: float,
        db: Session
    ) -> list[dict]:
        """Bounding Box search to fetch all active flights cruising inside a map viewport."""
        if not self.is_mock and self.client:
            try:
                query = {
                    "query": {
                        "bool": {
                            "filter": {
                                "geo_bounding_box": {
                                    "location": {
                                        "top_left": {
                                            "lat": top_left_lat,
                                            "lon": top_left_lon
                                        },
                                        "bottom_right": {
                                            "lat": bottom_right_lat,
                                            "lon": bottom_right_lon
                                        }
                                    }
                                }
                            }
                        }
                    }
                }
                res = self.client.search(index="active_flights", body=query)
                return [hit["_source"] for hit in res["hits"]["hits"]]
            except Exception as e:
                logger.error(f"ES bounding box search error: {e}. Falling back to DB.")

        # SQL Fallback
        sql_query = text("""
            SELECT f.id, f.callsign, f.icao24, t.latitude, t.longitude, t.altitude, t.heading, t.ground_speed
            FROM flight_telemetry t
            JOIN flights f ON t.flight_id = f.id
            WHERE t.id IN (SELECT MAX(id) FROM flight_telemetry GROUP BY flight_id)
              AND f.status IN ('active', 'delayed')
              AND t.latitude BETWEEN :bottom_lat AND :top_lat
              AND t.longitude BETWEEN :left_lon AND :right_lon
        """)
        
        # SQL bounding box check handles standard lat limits
        rows = db.execute(sql_query, {
            "bottom_lat": min(top_left_lat, bottom_right_lat),
            "top_lat": max(top_left_lat, bottom_right_lat),
            "left_lon": min(top_left_lon, bottom_right_lon),
            "right_lon": max(top_left_lon, bottom_right_lon)
        }).fetchall()
        
        return [
            {
                "flight_id": r[0],
                "callsign": r[1],
                "icao24": r[2],
                "latitude": r[3],
                "longitude": r[4],
                "altitude": r[5],
                "heading": r[6],
                "ground_speed": r[7]
            }
            for r in rows
        ]

    def autocomplete_hubs(self, term: str, db: Session) -> list[dict]:
        """Search query auto-complete for airports and airlines."""
        if not self.is_mock and self.client:
            try:
                query = {
                    "query": {
                        "multi_match": {
                            "query": term,
                            "type": "bool_prefix",
                            "fields": ["icao", "iata", "name", "city"]
                        }
                    }
                }
                res = self.client.search(index="airports", body=query)
                return [hit["_source"] for hit in res["hits"]["hits"]]
            except Exception as e:
                logger.error(f"ES autocomplete search error: {e}. Falling back to DB.")

        # SQL Fallback
        sql_query = text("""
            SELECT icao, name, city, country
            FROM airports
            WHERE icao LIKE :term OR name LIKE :term OR city LIKE :term
            LIMIT 10
        """)
        rows = db.execute(sql_query, {"term": f"%{term}%"}).fetchall()
        return [
            {"icao": r[0], "name": r[1], "city": r[2], "country": r[3]}
            for r in rows
        ]

    @staticmethod
    def _haversine(lat1, lon1, lat2, lon2) -> float:
        """Calculate the great-circle distance between two points in kilometers."""
        r = 6371.0 # Earth radius
        d_lat = math.radians(lat2 - lat1)
        d_lon = math.radians(lon2 - lon1)
        a = (
            math.sin(d_lat / 2) ** 2 +
            math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) * math.sin(d_lon / 2) ** 2
        )
        c = 2 * math.asin(math.sqrt(a))
        return r * c

search_engine = AviationSearchEngine()
from datetime import datetime
