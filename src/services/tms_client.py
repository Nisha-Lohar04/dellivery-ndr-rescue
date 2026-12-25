
import os
import time
import threading
from collections import deque

import requests
from dotenv import load_dotenv

load_dotenv()


class TMSClient:
    # Shared across all TMSClient instances in this process.
    RATE_LIMIT = 30
    RATE_WINDOW = 60

    _request_times = deque()
    _rate_lock = threading.Lock()

    def __init__(self, api_key=None):
        self.base_url = os.getenv("TMS_BASE_URL")
        self.api_key = api_key or os.getenv("TMS_API_KEY")

        if not self.base_url or not self.api_key:
            raise ValueError("TMS configuration is missing")

        self.base_url = self.base_url.rstrip("/")

        self.headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }

    @classmethod
    def _wait_for_rate_limit(cls):
        """Keep requests within 30 requests in any rolling 60-second window."""
        with cls._rate_lock:
            while True:
                now = time.monotonic()

                while (
                    cls._request_times
                    and now - cls._request_times[0] >= cls.RATE_WINDOW
                ):
                    cls._request_times.popleft()

                if len(cls._request_times) < cls.RATE_LIMIT:
                    cls._request_times.append(now)
                    return

                wait_time = (
                    cls.RATE_WINDOW - (now - cls._request_times[0])
                )
                time.sleep(max(wait_time, 0.01))

    @staticmethod
    def _retry_delay(response, attempt):
        retry_after = response.headers.get("Retry-After")

        if retry_after:
            try:
                return max(float(retry_after), 0)
            except ValueError:
                pass

        return 2 ** attempt

    def _request(self, method, endpoint, params=None,
                 payload=None, idempotency_key=None):
        url = f"{self.base_url}{endpoint}"
        max_retries = 3

        headers = self.headers.copy()

        if method == "POST":
            if not idempotency_key:
                raise ValueError("POST requests require an idempotency key")

            # Keep the same key for every retry of this logical action.
            headers["Idempotency-Key"] = idempotency_key

        for attempt in range(max_retries):
            self._wait_for_rate_limit()

            try:
                if method == "GET":
                    response = requests.get(
                        url,
                        headers=headers,
                        params=params,
                        timeout=15
                    )
                else:
                    response = requests.post(
                        url,
                        headers=headers,
                        json=payload,
                        timeout=15
                    )

            except requests.RequestException:
                if attempt == max_retries - 1:
                    raise

                time.sleep(2 ** attempt)
                continue

            if response.status_code == 429 or response.status_code >= 500:
                if attempt == max_retries - 1:
                    response.raise_for_status()

                time.sleep(self._retry_delay(response, attempt))
                continue

            response.raise_for_status()

            if not response.content:
                return {}

            return response.json()

        raise RuntimeError(f"TMS {method} request failed after retries")

    def get(self, endpoint, params=None):
        return self._request(
            method="GET",
            endpoint=endpoint,
            params=params
        )

    def post(self, endpoint, payload, idempotency_key):
        return self._request(
            method="POST",
            endpoint=endpoint,
            payload=payload,
            idempotency_key=idempotency_key
        )

    def get_all_ndrs(self, status="open", per_page=50):
        all_records = []
        page = 1
        visited_pages = set()

        while page is not None:
            if page in visited_pages:
                raise RuntimeError("TMS pagination returned a repeated page")

            visited_pages.add(page)

            result = self.get(
                "/v1/ndr",
                params={
                    "status": status,
                    "page": page,
                    "per_page": per_page
                }
            )

            records = result.get("data", [])
            all_records.extend(records)

            page = result.get("next_page")

        return all_records

    def get_shipment(self, awb):
        return self.get(f"/v1/shipments/{awb}")

    def check_pincode(self, pincode):
        return self.get(f"/v1/pincodes/{pincode}")
