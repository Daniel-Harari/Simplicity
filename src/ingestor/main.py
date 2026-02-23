from ingestor.download_client import create_fs_client
from ingestor.storage_to_pg import StorageToPostgresIngestor


if __name__ == '__main__':
    url = 'http://prod.publicdata.landregistry.gov.uk.s3-website-eu-west-1.amazonaws.com/pp-2023.csv'
    client = create_fs_client()
    client.download(url)

    ingestor = StorageToPostgresIngestor(
        storage_backend=client.storage_backend,
        pg_dsn="postgresql://appuser:apppassword@localhost:5432/appdb"
    )

    ingestor.ingest_csv(
        key="pp-2023.csv",
        table_name="property_price_paid_uk"
    )