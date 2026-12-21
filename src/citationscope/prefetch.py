"""Bounded concurrent network I/O. PDF parsing stays in the main process."""

from concurrent.futures import ThreadPoolExecutor
from .fulltext import known_links
from .http import Web
from .store import Store


def prefetch(web, papers, workers=4, *, transfer_timeout=None):
    if web.cache_only:
        return
    links = {}
    for paper in papers:
        choices = known_links(paper)
        if choices:
            links[choices[0].url] = choices[0].source
    tasks = list(links.items())[: max(0, (web.budget - web.calls) // 2)]

    def download(task):
        store = Store(web.store.directory, web.store.run)
        client = Web(store, 2)
        if transfer_timeout:
            client.transfer_timeout = transfer_timeout
        try:
            url, source = task
            client.get(url, source, pdf=True)
            return client.calls
        finally:
            client.client.close()
            store.close()

    with ThreadPoolExecutor(max_workers=workers) as pool:
        web.calls += sum(pool.map(download, tasks))
