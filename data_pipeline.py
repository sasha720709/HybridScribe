from database import get_session, insert_entire_article
from schemas import MetaDataSchema, PipelineOutputSchema
from text_processing import lemming_text, chunking_transformer, clean_fuzzy
import json

from vault_formating import vault_engine

DATA_FILE = "assets/riva/articles_with_content.json"


def pipeline(data):
    success_count = 0
    error_count = 0

    for idx, i in enumerate(data):
        current_title = i.get("title", f"Article #{idx}")

        try:
            print(f"Processing: {current_title}...")

            article_text = clean_fuzzy(i["text_full"])

            metadata = MetaDataSchema(
                title=i.get("title"),
                author="Naama Riva",
                link=i.get("url"),
                doc_len=i.get("text_length"),
                annotation=i.get("annotation"),
                is_active=True,
            )

            pre_chunk_models = chunking_transformer(metadata, article_text)

            chunk_models = []
            index_entries = []

            for chunk_idx, chunk_obj in enumerate(pre_chunk_models):
                chunk_obj.chunk_index = chunk_idx
                chunk_models.append(chunk_obj)

                chunk_specific_entries = lemming_text(
                    text_chunk=chunk_obj.text_content, index=chunk_idx
                )
                index_entries.extend(chunk_specific_entries)

            output_data = PipelineOutputSchema(
                metadata=metadata,
                index_entries=index_entries,
                chunks=chunk_models,
                raw_content=article_text,
            )

            with get_session() as session:
                insert_entire_article(session=session, data=output_data)

            vault_engine(data=output_data)

            success_count += 1
            print(f"Success: {current_title}")

        except Exception as e:
            error_count += 1
            print(f"Error processing '{current_title}': {str(e)}")

            continue

    print(f"\n=== Pipeline Finished ===")
    print(f"Total processed: {success_count}")
    print(f"Total failed: {error_count}")


if __name__ == "__main__":
    with open(DATA_FILE, "r", encoding="utf-8") as file:
        unprocessed_data = json.load(file)
        # Убедитесь, что передаете список
        articles = unprocessed_data.get("articles", [])
        pipeline(data=articles)
