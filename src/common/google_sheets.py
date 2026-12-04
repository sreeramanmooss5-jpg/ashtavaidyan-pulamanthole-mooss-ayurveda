import base64
import json
import os
import random
import re
import time
import urllib.request
from typing import Any, Dict, List

from google.oauth2 import service_account
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

SCOPES = [
    "https://www.googleapis.com/auth/spreadsheets",
    "https://www.googleapis.com/auth/drive.readonly",
]


def _normalize_private_key(pk: str) -> str:
    text = pk.strip().strip('"').strip("'")
    text = text.replace("\\r\\n", "\n").replace("\\n", "\n").replace("\r\n", "\n")
    m = re.search(
        r"-----BEGIN ([A-Z0-9 ]+PRIVATE KEY)-----(.*?)-----END \1-----",
        text,
        re.DOTALL,
    )
    if m:
        label = m.group(1)
        body = re.sub(r"\s+", "", m.group(2))
        wrapped = "\n".join(body[i : i + 64] for i in range(0, len(body), 64))
        return f"-----BEGIN {label}-----\n{wrapped}\n-----END {label}-----\n"
    if not text.endswith("\n"):
        text += "\n"
    return text


def _sanitize_webhook_url(raw_url: str) -> str:
    val = (raw_url or "").strip()
    m = re.search(r"https?://[^\s\"']+", val)
    if m:
        return m.group(0).strip("[]()")
    return val


def _parse_service_account_info(raw_value: str) -> Dict[str, Any]:
    val = (raw_value or "").strip()
    if not val:
        b64_val = os.environ.get("GOOGLE_SERVICE_ACCOUNT_B64", "").strip()
        if b64_val:
            val = base64.b64decode("".join(b64_val.split())).decode("utf-8")
    if not val:
        raise ValueError("GOOGLE_SERVICE_ACCOUNT_JSON, GOOGLE_SERVICE_ACCOUNT_B64, or APPS_SCRIPT_WEBHOOK_URL is required.")
    if not val.lstrip().startswith("{"):
        val = base64.b64decode("".join(val.split())).decode("utf-8")
    info = json.loads(val)
    pk = info.get("private_key")
    if isinstance(pk, str):
        info["private_key"] = _normalize_private_key(pk)
    return info


class GoogleSheetsClient:
    def __init__(
        self,
        service_account_json: str = "",
        timeout_sec: int = 30,
        max_retries: int = 3,
        backoff_base_sec: float = 1.0,
        apps_script_url: str = "",
        apps_script_token: str = "",
    ):
        self.max_retries = max_retries
        self.backoff_base_sec = backoff_base_sec
        self.timeout_sec = timeout_sec
        raw_webhook = (apps_script_url or os.environ.get("APPS_SCRIPT_WEBHOOK_URL", "")).strip()
        raw_token = (apps_script_token or os.environ.get("APPS_SCRIPT_TOKEN", "")).strip().strip('"').strip("'")
        self._apps_script_url = _sanitize_webhook_url(raw_webhook) if raw_webhook else ""
        self._apps_script_token = raw_token
        self._service = None
        if self._apps_script_url:
            return
        info = _parse_service_account_info(service_account_json)
        creds = service_account.Credentials.from_service_account_info(info, scopes=SCOPES)
        self._service = build("sheets", "v4", credentials=creds, cache_discovery=False)

    def _call_apps_script(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        body = dict(payload)
        if self._apps_script_token:
            body["token"] = self._apps_script_token
        data = json.dumps(body).encode("utf-8")
        req = urllib.request.Request(
            self._apps_script_url,
            data=data,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=self.timeout_sec) as resp:
            out = json.loads(resp.read().decode("utf-8"))
        if not out.get("ok"):
            raise RuntimeError(f"Apps Script Sheets error: {out.get('error', 'unknown error')}")
        return out

    def _call_with_retry(self, fn):
        for attempt in range(self.max_retries + 1):
            try:
                return fn()
            except HttpError as exc:
                status = getattr(exc.resp, "status", None)
                if status in (429, 500, 502, 503, 504) and attempt < self.max_retries:
                    sleep_sec = self.backoff_base_sec * (2 ** attempt) + random.uniform(0.1, 0.4)
                    time.sleep(sleep_sec)
                    continue
                raise

    def get_values(self, spreadsheet_id: str, range_name: str) -> List[List[Any]]:
        if self._apps_script_url:
            out = self._call_apps_script({"action": "get_values", "spreadsheet_id": spreadsheet_id, "range": range_name})
            return out.get("values") or []

        def _op():
            resp = (
                self._service.spreadsheets()
                .values()
                .get(spreadsheetId=spreadsheet_id, range=range_name)
                .execute()
            )
            return resp.get("values") or []

        return self._call_with_retry(_op)

    def batch_get(self, spreadsheet_id: str, ranges: List[str]) -> Dict[str, List[List[Any]]]:
        if self._apps_script_url:
            out = self._call_apps_script({"action": "batch_get", "spreadsheet_id": spreadsheet_id, "ranges": ranges})
            return out.get("valueRanges") or {}

        def _op():
            resp = (
                self._service.spreadsheets()
                .values()
                .batchGet(spreadsheetId=spreadsheet_id, ranges=ranges)
                .execute()
            )
            out: Dict[str, List[List[Any]]] = {}
            for vr in resp.get("valueRanges") or []:
                out[vr.get("range", "")] = vr.get("values") or []
            return out

        return self._call_with_retry(_op)

    def update_values(self, spreadsheet_id: str, range_name: str, values: List[List[Any]], value_input_option: str = "USER_ENTERED") -> Dict[str, Any]:
        if self._apps_script_url:
            return self._call_apps_script({"action": "update_values", "spreadsheet_id": spreadsheet_id, "range": range_name, "values": values})

        def _op():
            return (
                self._service.spreadsheets()
                .values()
                .update(
                    spreadsheetId=spreadsheet_id,
                    range=range_name,
                    valueInputOption=value_input_option,
                    body={"values": values},
                )
                .execute()
            )

        return self._call_with_retry(_op)
