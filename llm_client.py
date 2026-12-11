
import os

from mock_llm import mock_parse_trip_request
from schemas import TripQuery


def extract_trip_query(text: str) -> TripQuery:
    mode = os.getenv("LLM_MODE", "mock").lower()

    if mode == "mock":
        result = mock_parse_trip_request(text)

        if not result:
            raise ValueError("The model could not understand the query")

        return TripQuery.model_validate_json(result)

    raise ValueError("Unsupported LLM_MODE")
