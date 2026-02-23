from ingestor.download_client import create_fs_client
from ingestor.storage_to_pg import StorageToPostgresIngestor
from db.settings import settings
import fire


class IngestorCLI:

    def ingest(
        self,
        url: str,
        key: str | None = None,
        table: str = "price_paid_records",
    ):
        client = create_fs_client()

        # Download file
        stored_key = client.download(url, key=key)

        # Ingest into Postgres
        ingestor = StorageToPostgresIngestor(
            storage_backend=client.storage_backend,
            pg_dsn=settings.psycopg_dsn,
        )

        ingestor.ingest_csv(
            key=stored_key,
            table_name=table,
        )

        return {
            "status": "success",
            "stored_key": stored_key,
            "table": table,
        }


if __name__ == "__main__":
    fire.Fire(IngestorCLI)