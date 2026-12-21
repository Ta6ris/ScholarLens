import hashlib
import httpx
from .common import fixture, pdf_path


def fetch():
    missing = []
    with httpx.Client(follow_redirects=True, timeout=60) as client:
        for name, entry in fixture().items():
            doc = entry["doc"]
            path = pdf_path(doc)
            if path.is_file() and hashlib.sha256(path.read_bytes()).hexdigest() == doc["sha256"]:
                continue
            try:
                url = httpx.URL(doc["url"])
                if url.scheme not in ("http", "https"):
                    raise ValueError("unsupported source")
                body = client.get(url).raise_for_status().content
                if hashlib.sha256(body).hexdigest() != doc["sha256"]:
                    raise ValueError("version mismatch")
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(body)
            except (ValueError, httpx.HTTPError) as exc:
                print(name, type(exc).__name__, doc["url"])
                missing.append(name)
    if missing:
        raise SystemExit("Missing exact versions: " + ", ".join(missing))


if __name__ == "__main__":
    fetch()
