import json
from typing import Optional


def merge_by_cut(
    file1_path: str,
    file2_path: str,
    N: int,
    output_path: str = "merged.json",
    prefer_metadata_from: str = "file2",
):
    """
    Берёт первые N статей из file1 (articles[0:N]) и все статьи начиная с N из file2 (articles[N:]).
    Затем объединяет по id; при совпадении id статья из file2 перезаписывает статью из file1.

    prefer_metadata_from: "file1" или "file2" - откуда брать timestamp и source (по умолчанию file2).
    """
    if N < 0:
        raise ValueError("N must be >= 0")

    with open(file1_path, "r", encoding="utf-8") as f:
        f1 = json.load(f)

    with open(file2_path, "r", encoding="utf-8") as f:
        f2 = json.load(f)

    a1 = f1.get("articles", [])
    a2 = f2.get("articles", [])

    # Берём первые N из первого файла (если N > len(a1) — возьмём сколько есть)
    take1 = a1[:N]

    # Берём все начиная с N из второго файла (если N > len(a2) — получится пусто)
    take2 = a2[N:]

    # Словарь для объединения: сначала добавляем из file1, затем из file2 (перезапись)
    combined = {}
    for art in take1:
        art_id = art.get("id")
        if art_id is None:
            continue
        combined[art_id] = art

    for art in take2:
        art_id = art.get("id")
        if art_id is None:
            continue
        combined[art_id] = art  # перезапишет при совпадении

    # Итоговый объект
    # Как выбирать metadata: можно взять из file2 или file1
    meta_src = f2 if prefer_metadata_from == "file2" else f1
    metadata = {
        "timestamp": meta_src.get("metadata", {}).get("timestamp", ""),
        "total_articles": len(combined),
        "source": meta_src.get("metadata", {}).get("source", ""),
    }

    # Сортируем по id для последовательности (если id в формате article_000NN — лексикографическая сортировка подходит)
    merged_articles = sorted(combined.values(), key=lambda x: x.get("id", ""))

    result = {"metadata": metadata, "articles": merged_articles}

    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)

    return {"saved_to": output_path, "total": len(merged_articles)}


# взять первые 379 статей из file1 и всё, что после 379-й — из file2
res = merge_by_cut(
    "assets/articles_with_content_backup1.json",
    "assets/articles_with_content_backup2.json",
    N=368,
    output_path="assets/articles_with_content.json",
)
print(res)  # {'saved_to': 'merged.json', 'total': ...}


# merge_articles(
#     file1_path="assets/articles_with_content_backup1.json",
#     file2_path="assets/articles_with_content_backup2.json",
#     N=368,
#     M=300,
#     output_path="assets/articles_with_content.json",
# )
