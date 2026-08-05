from sqlalchemy import text, insert
from sqlalchemy.orm import Session

from schemas import PipelineOutputSchema
from .models import ArticleChunk


def insert_entire_article(
    session: Session,
    data: PipelineOutputSchema,
):
    try:

        """
        Inserts all components of an article using raw SQL.
        If any insert fails, the ROLLBACK ensures no partial data is left.
        """
        session.execute(
            text(
                """
                INSERT INTO metadata (uuid_, title, author, link, annotation, doc_len, is_active, created_at)
                VALUES (:uuid_, :title, :author, :link, :annotation, :doc_len, :is_active, :created_at);
                """
            ),
            data.metadata.model_dump(mode="json"),
        )

        chunk_id_map = {}

        # Insert Chunks
        if data.chunks:

            chunks = [
                c.model_dump(mode="json", exclude={"text_content"}) for c in data.chunks
            ]

            query = insert(ArticleChunk).values(chunks).returning(ArticleChunk.chunk_id)
            result = session.execute(query)
            new_chunk_ids = result.scalars().all()

            chunk_id_map = {index: db_id for index, db_id in enumerate(new_chunk_ids)}

        # Update term dictionary (DF)
        unique_terms = {i.term for i in data.index_entries}

        session.execute(
            text(
                """
                INSERT INTO term_dictionary (term, df)
                VALUES (:term, 1)
                ON CONFLICT (term)
                DO UPDATE SET df = term_dictionary.df + 1;
            """
            ),
            [{"term": term} for term in unique_terms],
        )

        # Insert Inverted Index
        if data.index_entries:
            prepared_entries = []

            for entry in data.index_entries:
                real_db_id = chunk_id_map.get(entry.chunk_index)

                prepared_entries.append(
                    {"term": entry.term, "chunk_id": real_db_id, "tf": entry.tf}
                )

            session.execute(
                text(
                    """
                    INSERT INTO inverted_index (term_id, chunk_parent_id, tf)
                    VALUES (
                        (SELECT term_id FROM term_dictionary WHERE term = :term), 
                        :chunk_id, 
                        :tf
                    ); 
                """
                ),
                prepared_entries,
            )

        print(f"DONE: Article {data.metadata.uuid_} committed to database.")
    except Exception as e:
        session.rollback()
        print(f"!!! Article {data.metadata.uuid_} inserting error: {e} !!!")
        raise e
