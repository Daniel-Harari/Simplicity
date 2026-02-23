import os
import requests
from pathlib import Path
from typing import Dict, Any, Optional
from io import BytesIO
from urllib.parse import urlparse
import logging
from tqdm import tqdm
from ingestor.storage_backend import StorageBackend, FileSystemBackend, S3Backend

logger = logging.getLogger(__name__)


class DownloadClient:
    """Client for downloading data from URLs and storing using pluggable storage backends."""

    def __init__(self, storage_backend: Optional[StorageBackend] = None):
        """
        Initialize the download client.

        Args:
            storage_backend: Storage backend to use. Defaults to FileSystemBackend with resources directory
        """
        if storage_backend is None:
            # Default to filesystem backend in resources directory for backward compatibility
            self.storage_backend = FileSystemBackend(Path(__file__).parents[2] / "resources")
        else:
            self.storage_backend = storage_backend

    def download(self, url: str, key: Optional[str] = None, 
                 chunk_size: int = 8192, headers: Optional[Dict[str, str]] = None,
                 storage_kwargs: Optional[Dict[str, Any]] = None, 
                 show_progress: bool = True) -> str:
        """
        Download data from URL and store using the configured backend.
        
        Args:
            url: URL to download from
            key: Storage key/path. If not provided, will extract from URL
            chunk_size: Size of chunks to download in bytes
            headers: Optional HTTP headers for the request
            storage_kwargs: Additional parameters to pass to storage backend
            show_progress: Whether to show progress bar with tqdm
            
        Returns:
            Storage identifier/path of downloaded data
        
        Raises:
            requests.RequestException: If download fails
            ValueError: If key cannot be determined
        """
        if key is None:
            key = self._extract_key_from_url(url)
        
        if not key:
            raise ValueError(f"Cannot determine storage key from URL: {url}")
        
        if storage_kwargs is None:
            storage_kwargs = {}
        
        progress_bar = None
            
        try:
            logger.info(f"Starting download from {url}")
            
            # Setup request headers
            request_headers = headers or {}
            
            # Make the request
            response = requests.get(url, headers=request_headers, stream=True, timeout=30)
            response.raise_for_status()
            
            # Get content type from response headers
            content_type = response.headers.get('content-type', 'application/octet-stream')
            storage_kwargs.setdefault('content_type', content_type)
            
            # Get total size if available
            total_size = int(response.headers.get('content-length', 0))
            
            # Create a BytesIO buffer to collect the data
            buffer = BytesIO()
            
            # Setup progress bar
            if show_progress:
                try:
                    progress_bar = tqdm(
                        total=total_size if total_size > 0 else None,
                        unit='B',
                        unit_scale=True,
                        unit_divisor=1024,
                        desc=f"Downloading {key}"
                    )
                except ImportError:
                    logger.warning("tqdm not available, falling back to basic progress logging")
                    show_progress = False
            
            try:
                # Download in chunks
                for chunk in response.iter_content(chunk_size=chunk_size):
                    if chunk:  # Filter out keep-alive chunks
                        buffer.write(chunk)
                        
                        # Update progress bar
                        if progress_bar:
                            progress_bar.update(len(chunk))
            finally:
                # Close progress bar
                if progress_bar:
                    progress_bar.close()
            
            # Reset buffer position for reading
            buffer.seek(0)
            
            # Store using the backend
            storage_path = self.storage_backend.write(buffer, key, **storage_kwargs)
            
            logger.info(f"Successfully downloaded and stored data with key: {key}")
            return storage_path
            
        except requests.RequestException as e:
            logger.error(f"Failed to download from {url}: {e}")
            raise
        except Exception as e:
            logger.error(f"Failed to store downloaded data: {e}")
            raise

    def download_with_custom_headers(self, url: str, headers: Dict[str, str],
                                     key: Optional[str] = None,
                                     storage_kwargs: Optional[Dict[str, Any]] = None) -> str:
        """
        Download data with custom headers.

        Args:
            url: URL to download from
            headers: Dictionary of custom headers
            key: Storage key/path. If not provided, will extract from URL
            storage_kwargs: Additional storage parameters

        Returns:
            Storage identifier/path of downloaded data
        """
        return self.download(url, key, headers=headers, storage_kwargs=storage_kwargs)

    def exists(self, key: str) -> bool:
        """Check if data exists in storage."""
        return self.storage_backend.exists(key)

    def delete(self, key: str) -> bool:
        """Delete data from storage."""
        return self.storage_backend.delete(key)

    def get_info(self, key: str) -> Dict[str, Any]:
        """Get information about stored data."""
        return self.storage_backend.get_info(key)

    @staticmethod
    def _extract_key_from_url(url: str) -> Optional[str]:
        """Extract storage key from URL."""
        parsed_url = urlparse(url)
        key = os.path.basename(parsed_url.path)
        return key

def create_fs_client(resources_dir: str = "resources") -> DownloadClient:
    """Create a DownloadClient with a FileSystemBackend."""
    return DownloadClient(FileSystemBackend(Path(__file__).parents[2] / resources_dir))

def create_s3_client(bucket_name: str, aws_access_key_id: Optional[str] = None, aws_secret_access_key: Optional[str] = None) -> DownloadClient:
    """Create a DownloadClient with an S3Backend."""
    return DownloadClient(S3Backend(bucket_name, aws_access_key_id, aws_secret_access_key))