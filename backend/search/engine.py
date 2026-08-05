from .bm25 import bm25_engine
from .semantics import semantic_search_engine
from database import get_session, fetch_articles
from schemas import SearchResultListSchema, SearchResultSchema


def get_unique_aricles(sorted_hybrid: list[tuple], limit: int):
    with get_session() as session:
        rows = fetch_articles(session, sorted_hybrid, limit=limit)

    candidates = sorted_hybrid[: limit * 5]
    data_map = {row.chunk_id: row for row in rows}

    seen_articles = set()
    final_results = []

    for chunk_id, score in candidates:
        row = data_map.get(chunk_id)

        if row:
            article_uuid = row.parent_uuid

            if article_uuid not in seen_articles:

                final_results.append(
                    SearchResultSchema(
                        uuid_=article_uuid,
                        title=row.title,
                        annotation=row.annotation,
                        link=row.link,
                        score=round(score, 4),
                        best_chunk_id=chunk_id,
                    )
                )

                seen_articles.add(article_uuid)

        if len(final_results) >= limit:
            break

    return SearchResultListSchema(results=final_results)


def search_engine(query: str, limit: int = 20) -> SearchResultListSchema:
    bm25_results = bm25_engine(query)
    semantic_search_results = semantic_search_engine(query)

    final_scores = {}
    k = 60

    for rank, (chunk_id, _) in enumerate(bm25_results, start=1):
        if chunk_id not in final_scores:
            final_scores[chunk_id] = 0.0
        final_scores[chunk_id] += 1.0 / (k + rank)

    for rank, (chunk_id, _) in enumerate(semantic_search_results, start=1):
        if chunk_id not in final_scores:
            final_scores[chunk_id] = 0.0
        final_scores[chunk_id] += 1.0 / (k + rank)

    sorted_hybrid = sorted(final_scores.items(), key=lambda x: x[1], reverse=True)

    max_score = sorted_hybrid[0][1]
    normalized_hybrid = []
    for chunk_id, score in sorted_hybrid:
        normalized_score = score / max_score
        normalized_hybrid.append((chunk_id, normalized_score))

    return get_unique_aricles(normalized_hybrid, limit)


if __name__ == "__main__":
    query = "Драматическое снижение числа зарегистрированных на обучение архитектуре"
    result = search_engine(query)

    print(result)
