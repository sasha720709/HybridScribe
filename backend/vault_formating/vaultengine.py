from .s3 import S3Vault
from dotenv import load_dotenv
import os

from schemas import PipelineOutputSchema

load_dotenv()

DATA_FILE = "assets/riva/articles_with_content.json"
AWS_REGION = os.environ.get("AWS_REGION")
S3_BUCKET_NAME = os.environ.get("S3_BUCKET_NAME")


def vault_engine(
    data: PipelineOutputSchema,
):
    vault = S3Vault(bucket_name=S3_BUCKET_NAME, region=AWS_REGION)

    vault.upload_article(
        metadata=data.metadata,
        content=data.raw_content,
    )


if __name__ == "__main__":

    # vault_engine(data="")

    S3Vault(bucket_name=S3_BUCKET_NAME, region=AWS_REGION).clear_bucket()
