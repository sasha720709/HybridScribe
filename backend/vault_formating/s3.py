import boto3
from botocore.exceptions import ClientError
from schemas import MetaDataSchema


class S3Vault:
    def __init__(self, bucket_name, region):
        self.s3 = boto3.client("s3")
        self.bucket_name = bucket_name

    def upload_article(self, metadata: MetaDataSchema, content: str):
        """
        Uploads metadata and markdown as a pair to S3.
        """
        article_id = str(metadata.uuid_)

        try:
            self.s3.put_object(
                Bucket=self.bucket_name,
                Key=f"metadata/{article_id}.json",
                Body=metadata.model_dump_json(
                    indent=4, exclude={"is_active", "created_at"}
                ),
                ContentType="application/json",
            )

            self.s3.put_object(
                Bucket=self.bucket_name,
                Key=f"content/{article_id}.md",
                Body=content,
                ContentType="text/markdown",
            )

            print(f"===Successfully vaulted article {article_id}===")
            return True

        except ClientError as e:
            print(f"!!!S3 Upload Failed: {e}!!!")
            return False

    def clear_bucket(self, prefix=""):
        """
        Deletes all objects in the bucket.
        """
        try:
            paginator = self.s3.get_paginator("list_objects_v2")
            pages = paginator.paginate(Bucket=self.bucket_name, Prefix=prefix)

            delete_count = 0
            for page in pages:
                if "Contents" in page:
                    delete_keys = [{"Key": obj["Key"]} for obj in page["Contents"]]

                    self.s3.delete_objects(
                        Bucket=self.bucket_name, Delete={"Objects": delete_keys}
                    )
                    delete_count += len(delete_keys)

            print(
                f"=== Successfully deleted {delete_count} objects from {self.bucket_name}/{prefix} ==="
            )
        except Exception as e:
            print(f"!!! Error during deletion: {e} !!!")

    def get_article_content(self, uuid_str: str) -> str | None:
        """
        Retrieves the markdown content of an article by its UUID.
        Returns the content string or None if not found.
        """
        key = f"content/{uuid_str}.md"

        try:
            response = self.s3.get_object(Bucket=self.bucket_name, Key=key)
            content = response["Body"].read().decode("utf-8")
            return content

        except self.s3.exceptions.NoSuchKey:
            print(f"!!! Article content not found for UUID: {uuid_str} !!!")
            return None

        except Exception as e:
            print(f"!!! Error retrieving article {uuid_str}: {e} !!!")
            return None
