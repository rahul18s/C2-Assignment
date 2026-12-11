from ska.corpus import DocumentMeta


def is_indexable(meta: DocumentMeta) -> bool:
    """Skip superseded versions so v1 leave policy never enters the index."""
    if meta.status is None:
        return True
    return "superseded" not in meta.status.lower()


def filter_indexable_documents(metas: list[DocumentMeta]) -> list[DocumentMeta]:
    return [m for m in metas if is_indexable(m)]