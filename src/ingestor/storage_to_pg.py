import io
import psycopg2
from typing import Optional
from contextlib import closing


class StorageToPostgresIngestor:
    def __init__(self, storage_backend, pg_dsn: str):
        """
        Args:
            storage_backend: Instance of StorageBackend
            pg_dsn: PostgreSQL DSN connection string
        """
        self.storage = storage_backend
        self.pg_dsn = pg_dsn

    def ingest_csv(
        self,
        key: str,
        table_name: str,
        delimiter: str = ",",
        header: bool = False
    ):
        """
        Stream CSV from storage into Postgres using COPY.
        """

        with closing(psycopg2.connect(self.pg_dsn)) as conn:
            with conn.cursor() as cursor:

                # 🔥 STREAM from storage
                if hasattr(self.storage, "s3_client"):
                    # S3 streaming
                    response = self.storage.s3_client.get_object(
                        Bucket=self.storage.bucket_name,
                        Key=key
                    )
                    file_obj = response["Body"]
                else:
                    # Filesystem streaming
                    file_path = self.storage.base_path / key
                    file_obj = open(file_path, "rb")

                with file_obj:
                    cursor.copy_expert(
                        sql=f"""
                            COPY {table_name}
                            FROM STDIN
                            WITH (
                                FORMAT CSV,
                                DELIMITER '{delimiter}',
                                HEADER {'TRUE' if header else 'FALSE'}
                            )
                        """,
                        file=file_obj,
                    )

                conn.commit()