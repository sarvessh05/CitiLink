import os
import re
import uuid
from typing import Optional, Set
from fastapi import HTTPException, UploadFile, status

from app.core.config import settings
from app.core.logging import logger

ALLOWED_PASS_MIME_TYPES: Set[str] = {
    "image/jpeg",
    "image/png",
    "image/webp",
    "application/pdf",
}

ALLOWED_EXTENSIONS: Set[str] = {
    ".jpg",
    ".jpeg",
    ".png",
    ".webp",
    ".pdf",
}


class InvalidDocumentError(Exception):
    """Raised when an uploaded document fails validation."""
    pass


class DocumentService:
    """Service handling secure file validation, sanitization, and disk storage for transit passes and KYC documents."""

    def __init__(self, media_root: str = settings.MEDIA_DIR):
        self.media_root = media_root
        os.makedirs(self.media_root, exist_ok=True)

    def _sanitize_filename(self, filename: str) -> str:
        """Sanitizes filename by stripping directory path and keeping safe characters."""
        base_name = os.path.basename(filename)
        # Keep alphanumeric, dot, hyphen, underscore
        cleaned = re.sub(r"[^a-zA-Z0-9.\-_]", "_", base_name)
        return cleaned or "document"

    async def validate_file(
        self,
        file: UploadFile,
        allowed_mimes: Optional[Set[str]] = None,
        max_bytes: int = settings.MAX_UPLOAD_SIZE_BYTES,
    ) -> bytes:
        """Validates MIME type, file extension, and file size, returning the read bytes."""
        mimes = allowed_mimes or ALLOWED_PASS_MIME_TYPES
        content_type = file.content_type or ""

        if content_type.lower() not in mimes:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Unsupported file format '{content_type}'. Allowed types: JPG, PNG, WEBP, PDF.",
            )

        filename = file.filename or ""
        _, ext = os.path.splitext(filename.lower())
        if ext not in ALLOWED_EXTENSIONS:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid file extension '{ext}'. Allowed extensions: {', '.join(ALLOWED_EXTENSIONS)}",
            )

        # Read content and enforce size limits
        content = await file.read()
        if len(content) > max_bytes:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"File '{filename}' exceeds maximum allowed size of {max_bytes // (1024 * 1024)}MB.",
            )

        if len(content) == 0:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Uploaded file is empty (0 bytes).",
            )

        # Reset pointer for downstream consumers if needed
        await file.seek(0)
        return content

    async def save_upload_file(
        self,
        file: UploadFile,
        subfolder: str = "passes",
    ) -> str:
        """Validates and securely persists an uploaded file to disk, returning its access URL."""
        content = await self.validate_file(file)

        target_dir = os.path.join(self.media_root, subfolder)
        os.makedirs(target_dir, exist_ok=True)

        original_clean = self._sanitize_filename(file.filename or "upload")
        _, ext = os.path.splitext(original_clean.lower())
        unique_name = f"{uuid.uuid4().hex[:12]}_{original_clean}"

        target_path = os.path.join(target_dir, unique_name)
        with open(target_path, "wb") as f:
            f.write(content)

        logger.info(f"Saved uploaded document: {target_path} ({len(content)} bytes)")
        return f"/media/{subfolder}/{unique_name}"

    def save_bytes(
        self,
        content: bytes,
        filename: str,
        content_type: str,
        subfolder: str = "passes",
    ) -> str:
        """Synchronously persists bytes directly (useful for tests and synthetic mock generation)."""
        if content_type.lower() not in ALLOWED_PASS_MIME_TYPES:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Unsupported file format '{content_type}'.",
            )

        target_dir = os.path.join(self.media_root, subfolder)
        os.makedirs(target_dir, exist_ok=True)

        original_clean = self._sanitize_filename(filename)
        unique_name = f"{uuid.uuid4().hex[:12]}_{original_clean}"
        target_path = os.path.join(target_dir, unique_name)

        with open(target_path, "wb") as f:
            f.write(content)

        return f"/media/{subfolder}/{unique_name}"

    def delete_file(self, file_url: str) -> bool:
        """Removes a previously saved file by relative media URL."""
        if not file_url or not file_url.startswith("/media/"):
            return False

        rel_path = file_url.replace("/media/", "", 1)
        full_path = os.path.join(self.media_root, rel_path)

        if os.path.exists(full_path):
            try:
                os.remove(full_path)
                return True
            except OSError as e:
                logger.warning(f"Failed to delete file {full_path}: {e}")
        return False


document_service = DocumentService()

