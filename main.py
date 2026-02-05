import os
from uuid import UUID
from fastapi import FastAPI, HTTPException, Depends
from fastapi.middleware.cors import CORSMiddleware

from vault_formating import S3Vault
from schemas import (
    SearchResultListSchema,
    SearchRequestSchema,
    SearchResultSchema,
    ArticleContentSchema,
)
from search import search_engine

app = FastAPI(title="Search Engine API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

S3_BUCKET_NAME = os.getenv("S3_BUCKET_NAME", "my-search-bucket")
AWS_REGION = os.getenv("AWS_REGION", "us-east-1")
vault_client = S3Vault(bucket_name=S3_BUCKET_NAME, region=AWS_REGION)


def get_vault():
    return vault_client


@app.post("/search", response_model=SearchResultListSchema)
async def search_endpoint(request: SearchRequestSchema):
    """
    Gets Query, Returns List of relevant articles
    """
    query_text = request.query
    results = search_engine(query_text)

    return results


@app.get("/article/{article_uuid}", response_model=ArticleContentSchema)
async def get_article_content(article_uuid: UUID, vault: S3Vault = Depends(get_vault)):
    """
    gets UUID and returs markdown text of article uploading it from S3.
    """
    uuid_str = str(article_uuid)
    content = vault.get_article_content(uuid_str)

    if content is None:
        raise HTTPException(status_code=404, detail="Article not found in S3 vault")

    return ArticleContentSchema(uuid_=article_uuid, content=content)


# Запуск для отладки:
# if __name__ == "__main__":
#     import uvicorn
#     uvicorn.run(app, host="0.0.0.0", port=8000)
