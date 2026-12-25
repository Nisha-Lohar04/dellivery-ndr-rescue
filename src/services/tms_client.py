import os
import time
import requests
from dotenv import load_dotenv

load_dotenv()


class TMSClient:

    def __init__(self, api_key=None):
        self.base_url = os.getenv("TMS_BASE_URL")
        self.api_key = api_key or os.getenv("TMS_API_KEY")
        
        if not self.base_url or not self.api_key:
            raise ValueError("TMS configuration is missing")

        self.headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }

    def get(self, endpoint, params=None):

        url = f"{self.base_url}{endpoint}"

        max_retries = 3

        for attempt in range(max_retries):

            response = requests.get(
                url,
                headers=self.headers,
                params=params,
                timeout=15
            )

            # Handle rate limits
            if response.status_code == 429:

                if attempt == max_retries - 1:
                    response.raise_for_status()

                retry_after = response.headers.get("Retry-After", "2")

                try:
                    wait_time = float(retry_after)
                except ValueError:
                    wait_time = 2

                time.sleep(wait_time)
                continue

            # Handle temporary server errors
            if response.status_code >= 500:

                if attempt == max_retries - 1:
                    response.raise_for_status()

                time.sleep(2 ** attempt)
                continue

            response.raise_for_status()
            return response.json()

        raise RuntimeError("TMS request failed after retries")

    
    def post(self, endpoint, payload, idempotency_key):

        url = f"{self.base_url}{endpoint}"

        # Use the same key for every retry of this request
        headers = {
            **self.headers,
            "Idempotency-Key": idempotency_key
        }

        max_retries = 3

        for attempt in range(max_retries):

            response = requests.post(
                url,
                headers=headers,
                json=payload,
                timeout=15
            )

            # Handle rate limits
            if response.status_code == 429:

                if attempt == max_retries - 1:
                    response.raise_for_status()

                retry_after = response.headers.get("Retry-After", "2")

                try:
                    wait_time = float(retry_after)
                except ValueError:
                    wait_time = 2

                time.sleep(wait_time)
                continue

            # Retry temporary server errors
            if response.status_code >= 500:

                if attempt == max_retries - 1:
                    response.raise_for_status()

                time.sleep(2 ** attempt)
                continue

            response.raise_for_status()
            return response.json()

        raise RuntimeError("TMS POST request failed after retries")


    def get_all_ndrs(self, status="open", per_page=50):

        all_records = []
        page = 1

        while page is not None:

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