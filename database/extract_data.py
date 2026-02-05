from sqlalchemy.orm import Session
from sqlalchemy import text
import numpy as np


def calculate_bm25(session: Session, query: tuple[list]):
    try:
        """
        Calculates BM25 and returns tuple with
        """
        result = session.execute(
            text(
                """
                WITH 
                    stats AS (  
                        SELECT 
                            (SELECT AVG(chunk_length) FROM article_chunks) as chunk_ln_avg,
                            (SELECT COUNT(*) FROM article_chunks) as chunk_count,
                            1.2 AS k1,  
                            0.75 as b  
                    ),
                    query_terms AS (
                        SELECT 
                            term_id,    
                            LN(1 + (
                                (SELECT chunk_count FROM stats) - df + 0.5
                            ) / (df + 0.5)) as idf_value
                        FROM term_dictionary 
                        WHERE term = ANY(CAST(:list AS TEXT[]))
                    ),
                
                raw_scores AS (SELECT 
                    c.chunk_id,
                    SUM(
                        q.idf_value * (
                            (ii.tf * (s.k1 + 1)) / 
                            (ii.tf + s.k1 * (1 - s.b + s.b * (c.chunk_length / s.chunk_ln_avg)))
                        )
                    ) as bm25_score

                FROM inverted_index ii
                JOIN query_terms q ON ii.term_id = q.term_id   
                JOIN article_chunks c ON ii.chunk_parent_id = c.chunk_id 
                CROSS JOIN stats s                             
                GROUP BY c.chunk_id, c.parent_uuid
                ORDER BY bm25_score DESC
                )

                SELECT * FROM raw_scores
                WHERE bm25_score > 0.001 
                ORDER BY bm25_score DESC;
                """
            ),
            {"list": query},
        ).all()

        return [tuple([i[0], np.float64(i[1])]) for i in result]
    except Exception as e:
        print(f"{e}")


def extract_chunks_for_semantics(
    session: Session, vectors: list[tuple[int, float]]
) -> list[tuple[int, int]]:
    """
    returns tuple with chunk ids and semantic search scores
    """

    vectors_indexes = tuple(v[0] for v in vectors)

    if not vectors_indexes:
        return []

    rows = session.execute(
        text(
            """
            SELECT vector_index, chunk_id 
            FROM article_chunks
            WHERE vector_index IN :vectors_indexes
            """
        ),
        {"vectors_indexes": vectors_indexes},
    ).all()

    return rows


def fetch_articles(session: Session, ranked_chunks: list[tuple], limit=20):
    """
    Returns list of the most relevant articles with the best chunks
    """

    candidates = ranked_chunks[: limit * 5]
    candidate_ids = [c_id for c_id, score in candidates]

    if not candidate_ids:
        return []

    rows = session.execute(
        text(
            """
        SELECT c.chunk_id, c.parent_uuid, m.title, m.link, m.author, m.annotation
            FROM article_chunks c
            JOIN metadata m ON c.parent_uuid = m.uuid_
            WHERE c.chunk_id = ANY(:ids)
    """
        ),
        {"ids": candidate_ids},
    ).all()

    return rows
