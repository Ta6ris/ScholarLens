import sqlite3,shutil,hashlib
from pathlib import Path
from citationscope.store import Store
from urllib.parse import urlsplit
from collections import Counter
import sys
dest=Path("outputs/benchmark98")/sys.argv[1]/"cache"
s=Store(dest,"live")
counts=Counter()
for name in ['benchmark97/main']:
    src=dest.parents[2]/name/'cache'
    db=sqlite3.connect((src/'citationscope.sqlite3').resolve().as_uri()+'?mode=ro',uri=True)
    for row in db.execute("select key,body,final_url,fetched_at from cache"):
        k,body,url,at=row
        host=urlsplit(url).hostname
        if not host or not body.startswith('blobs/') or '..' in body or urlsplit(url).scheme!='https':continue
        if not (host in ['api.openalex.org','api.crossref.org','api.semanticscholar.org','api.opencitations.net','arxiv.org','export.arxiv.org','aclanthology.org','www.aclweb.org','www.isca-speech.org','ellis.eu','pub.orcid.org']):continue
        source=src/body
        if not source.is_file() or hashlib.sha256(source.read_bytes()).hexdigest()!=source.name:continue
        out=dest/body
        out.parent.mkdir(exist_ok=True,parents=True)
        if not out.exists():shutil.copyfile(source,out)
        counts[host]+=s.db.execute('insert or ignore into cache values(?,?,?,?)',row).rowcount
    s.db.commit()
print(counts)
