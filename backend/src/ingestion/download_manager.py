from __future__ import annotations

import json
import time
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import asdict, dataclass
from pathlib import Path

from .source_registry import SourceDefinition


@dataclass
class DownloadResult:
    source_id: str
    downloaded: bool
    files: list[str]
    message: str


def _download_url(url: str, target: Path, timeout: int = 30) -> Path:
    target.parent.mkdir(parents=True, exist_ok=True)
    req = urllib.request.Request(url, headers={"User-Agent": "SatLogDoctor/1.0"})
    with urllib.request.urlopen(req, timeout=timeout) as response:
        data = response.read()
    if len(data) < 10:
        raise ValueError(f"Downloaded file from {url} was unexpectedly small.")
    target.write_bytes(data)
    return target


def download_source(source: SourceDefinition, overwrite: bool = False, satnogs_max_pages: int = 2) -> DownloadResult:
    if not source.automatic_download:
        return DownloadResult(source.source_id, False, [], "Automatic download is not available for this source. Use manual upload.")
    raw_folder = Path(source.raw_folder)
    raw_folder.mkdir(parents=True, exist_ok=True)
    files: list[str] = []
    try:
        if source.source_id in {"celestrak_active", "celestrak_all_gp"}:
            target = raw_folder / ("active_satellites.csv" if source.source_id == "celestrak_active" else "celestrak_all_gp.csv")
            if target.exists() and not overwrite:
                return DownloadResult(source.source_id, True, [str(target)], "File already exists; skipped download.")
            _download_url(source.official_url, target)
            files.append(str(target))
        elif source.source_id == "satnogs_observations":
            base_url = source.official_url
            next_url: str | None = base_url
            page = 1
            all_rows: list[dict] = []
            while next_url and page <= satnogs_max_pages:
                req = urllib.request.Request(next_url, headers={"User-Agent": "SatLogDoctor/1.0"})
                with urllib.request.urlopen(req, timeout=30) as response:
                    payload = json.loads(response.read().decode("utf-8"))
                page_file = raw_folder / f"satnogs_observations_page_{page}.json"
                page_file.write_text(json.dumps(payload, indent=2), encoding="utf-8")
                files.append(str(page_file))
                if isinstance(payload, dict):
                    results = payload.get("results", [])
                    all_rows.extend(results if isinstance(results, list) else [])
                    next_url = payload.get("next")
                elif isinstance(payload, list):
                    all_rows.extend(payload)
                    next_url = None
                else:
                    next_url = None
                page += 1
                time.sleep(0.5)
            if all_rows:
                combined = raw_folder / "satnogs_observations_combined.json"
                combined.write_text(json.dumps(all_rows, indent=2), encoding="utf-8")
                files.append(str(combined))
        else:
            return DownloadResult(source.source_id, False, [], "No automatic downloader is implemented for this source.")
    except (urllib.error.URLError, TimeoutError, ValueError) as exc:
        return DownloadResult(source.source_id, False, files, f"Download failed: {exc}")

    log_file = raw_folder / "download_result.json"
    result = DownloadResult(source.source_id, True, files, "Download complete.")
    log_file.write_text(json.dumps(asdict(result), indent=2), encoding="utf-8")
    return result
