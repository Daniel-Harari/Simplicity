from abc import ABC, abstractmethod
from pathlib import Path
from typing import Any, Dict, Optional, BinaryIO
import logging

logger = logging.getLogger(__name__)


class StorageBackend(ABC):
    """Abstract base class for storage backends."""
    @abstractmethod
    def read(self, key: str) -> bytes:
        """Read data from storage backend."""
        pass

    @abstractmethod
    def write(self, data: BinaryIO, key: str, **kwargs) -> str:
        """
        Write data to storage backend.

        Args:
            data: Binary data stream to write
            key: Storage key/path for the data
            **kwargs: Additional backend-specific parameters

        Returns:
            String identifier/path of stored data
        """
        pass

    @abstractmethod
    def exists(self, key: str) -> bool:
        """Check if data exists at the given key."""
        pass

    @abstractmethod
    def delete(self, key: str) -> bool:
        """Delete data at the given key."""
        pass

    @abstractmethod
    def get_info(self, key: str) -> Dict[str, Any]:
        """Get metadata about stored data."""
        pass


class FileSystemBackend(StorageBackend):
    """File system storage backend."""

    def __init__(self, base_path: Path):
        """
        Initialize filesystem backend.

        Args:
            base_path: Base directory for storing files
        """
        self.base_path = base_path
        self.base_path.mkdir(parents=True, exist_ok=True)

    def read(self, key: str) -> bytes:
        """Read file from filesystem."""
        file_path = self.base_path / key

        if not file_path.exists():
            raise FileNotFoundError(f"File {key} not found")

        with open(file_path, "rb") as f:
            return f.read()

    def write(self, data: BinaryIO, key: str, **kwargs) -> str:
        """Write data to filesystem."""
        file_path = self.base_path / key

        # Create subdirectories if needed
        file_path.parent.mkdir(parents=True, exist_ok=True)

        with open(file_path, 'wb') as f:
            while True:
                chunk = data.read(8192)
                if not chunk:
                    break
                f.write(chunk)

        logger.info(f"Stored file at {file_path}")
        return str(file_path)

    def exists(self, key: str) -> bool:
        """Check if file exists."""
        return (self.base_path / key).exists()

    def delete(self, key: str) -> bool:
        """Delete file."""
        file_path = self.base_path / key
        if file_path.exists():
            file_path.unlink()
            logger.info(f"Deleted file {file_path}")
            return True
        return False

    def get_info(self, key: str) -> Dict[str, Any]:
        """Get file information."""
        file_path = self.base_path / key
        if not file_path.exists():
            raise FileNotFoundError(f"File {key} not found")

        stat = file_path.stat()
        return {
            'key': key,
            'path': str(file_path),
            'size': stat.st_size,
            'created': stat.st_ctime,
            'modified': stat.st_mtime,
            'backend': 'filesystem'
        }


class S3Backend(StorageBackend):
    """AWS S3 storage backend."""

    def __init__(self, bucket_name: str, aws_access_key_id: Optional[str] = None,
                 aws_secret_access_key: Optional[str] = None, region_name: str = 'us-east-1'):
        """
        Initialize S3 backend.

        Args:
            bucket_name: S3 bucket name
            aws_access_key_id: AWS access key (optional if using IAM roles)
            aws_secret_access_key: AWS secret key (optional if using IAM roles)
            region_name: AWS region
        """
        try:
            import boto3
            from botocore.exceptions import ClientError
        except ImportError:
            raise ImportError("boto3 is required for S3Backend. Install with: pip install boto3")

        self.bucket_name = bucket_name
        self.ClientError = ClientError

        # Initialize S3 client
        session_kwargs = {'region_name': region_name}
        if aws_access_key_id and aws_secret_access_key:
            session_kwargs.update({
                'aws_access_key_id': aws_access_key_id,
                'aws_secret_access_key': aws_secret_access_key
            })

        self.s3_client = boto3.client('s3', **session_kwargs)

    def read(self, key: str) -> bytes:
        """Read object from S3."""
        try:
            response = self.s3_client.get_object(
                Bucket=self.bucket_name,
                Key=key
            )
            return response["Body"].read()

        except self.ClientError as e:
            if e.response["Error"]["Code"] == "NoSuchKey":
                raise FileNotFoundError(f"S3 object {key} not found")
            raise

    def write(self, data: BinaryIO, key: str, **kwargs) -> str:
        """Write data to S3."""
        try:
            # S3 specific parameters
            extra_args = {}
            if 'content_type' in kwargs:
                extra_args['ContentType'] = kwargs['content_type']
            if 'metadata' in kwargs:
                extra_args['Metadata'] = kwargs['metadata']

            self.s3_client.upload_fileobj(data, self.bucket_name, key, ExtraArgs=extra_args)

            s3_uri = f"s3://{self.bucket_name}/{key}"
            logger.info(f"Stored file in S3: {s3_uri}")
            return s3_uri

        except self.ClientError as e:
            logger.error(f"Failed to upload to S3: {e}")
            raise

    def exists(self, key: str) -> bool:
        """Check if object exists in S3."""
        try:
            self.s3_client.head_object(Bucket=self.bucket_name, Key=key)
            return True
        except self.ClientError as e:
            if e.response['Error']['Code'] == '404':
                return False
            raise

    def delete(self, key: str) -> bool:
        """Delete object from S3."""
        try:
            self.s3_client.delete_object(Bucket=self.bucket_name, Key=key)
            logger.info(f"Deleted S3 object: s3://{self.bucket_name}/{key}")
            return True
        except self.ClientError as e:
            logger.error(f"Failed to delete S3 object: {e}")
            return False

    def get_info(self, key: str) -> Dict[str, Any]:
        """Get S3 object information."""
        try:
            response = self.s3_client.head_object(Bucket=self.bucket_name, Key=key)
            return {
                'key': key,
                'bucket': self.bucket_name,
                'size': response.get('ContentLength', 0),
                'last_modified': response.get('LastModified'),
                'etag': response.get('ETag', '').strip('"'),
                'content_type': response.get('ContentType', ''),
                'metadata': response.get('Metadata', {}),
                'backend': 's3'
            }
        except self.ClientError as e:
            if e.response['Error']['Code'] == '404':
                raise FileNotFoundError(f"S3 object {key} not found")
            raise
