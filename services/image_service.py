"""Image generation service adapter.

This module provides a modular interface for generating architectural concept
images from a text prompt. Supported providers:
  - "none" (default, honest placeholder/demo state)
  - "cloudflare" (Cloudflare Workers AI with FLUX.1 Schnell)

When no provider is configured, an honest placeholder/demo state is returned
instead of pretending an image was generated.
"""

from __future__ import annotations

import base64
import os
from dataclasses import dataclass
from typing import Optional

import requests

from config import (
    CLOUDFLARE_ACCOUNT_ID,
    CLOUDFLARE_API_TOKEN,
    CLOUDFLARE_MODEL,
    GENERATED_IMAGES_DIR,
    IMAGE_PROVIDER,
)


@dataclass
class ImageResult:
    """Result of an image generation attempt."""

    success: bool
    image_path: Optional[str] = None
    image_url: Optional[str] = None
    prompt: Optional[str] = None
    provider: Optional[str] = None
    message: str = ""
    demo: bool = False


class ImageService:
    """Adapter for architectural concept image generation.

    Supported providers: "none" (default), "cloudflare".
    Future providers can be added by extending _generate_with_provider.
    """

    def __init__(self) -> None:
        self.provider = IMAGE_PROVIDER or "none"
        self.account_id = CLOUDFLARE_ACCOUNT_ID
        self.api_token = CLOUDFLARE_API_TOKEN
        self.model = CLOUDFLARE_MODEL
        os.makedirs(GENERATED_IMAGES_DIR, exist_ok=True)

    def generate(self, prompt: str, filename: str) -> ImageResult:
        """Attempt to generate an image from a prompt.

        Returns an ImageResult. If no provider is configured, returns a
        demo/placeholder result with success=False and no fabricated image.
        """
        if not prompt or not prompt.strip():
            return ImageResult(
                success=False,
                provider=self.provider,
                message="Prompt is empty.",
            )

        safe_filename = self._sanitize_filename(filename)
        output_path = os.path.join(GENERATED_IMAGES_DIR, safe_filename)

        if self.provider == "none":
            return ImageResult(
                success=False,
                provider=self.provider,
                demo=True,
                message=(
                    "No image generation provider is configured. "
                    "Set IMAGE_PROVIDER=cloudflare and provide CLOUDFLARE_ACCOUNT_ID "
                    "and CLOUDFLARE_API_TOKEN to enable real generation."
                ),
                prompt=prompt,
                image_path=None,
            )

        try:
            return self._generate_with_provider(prompt, output_path)
        except NotImplementedError:
            return ImageResult(
                success=False,
                provider=self.provider,
                demo=True,
                message=(
                    f"Provider '{self.provider}' is not yet implemented. "
                    "No image was generated."
                ),
                prompt=prompt,
            )
        except Exception as exc:  # pragma: no cover - provider errors
            return ImageResult(
                success=False,
                provider=self.provider,
                message=f"Image generation failed: {exc}",
                prompt=prompt,
            )

    def _generate_with_provider(self, prompt: str, output_path: str) -> ImageResult:
        """Dispatch to the configured provider's implementation."""
        if self.provider == "cloudflare":
            return self._generate_with_cloudflare(prompt, output_path)
        raise NotImplementedError(
            f"Image provider '{self.provider}' is not implemented."
        )

    def _generate_with_cloudflare(
        self, prompt: str, output_path: str
    ) -> ImageResult:
        """Generate an image using Cloudflare Workers AI (FLUX.1 Schnell)."""

        if not self.account_id or not self.api_token:
            return ImageResult(
                success=False,
                provider=self.provider,
                message=(
                    "Cloudflare credentials are missing. Set CLOUDFLARE_ACCOUNT_ID "
                    "and CLOUDFLARE_API_TOKEN environment variables."
                ),
                prompt=prompt,
                demo=True,
            )

        url = (
            f"https://api.cloudflare.com/client/v4/accounts/{self.account_id}"
            f"/ai/run/{self.model}"
        )
        headers = {
            "Authorization": f"Bearer {self.api_token}",
            "Content-Type": "application/json",
        }
        payload = {"prompt": prompt}

        try:
            response = requests.post(url, headers=headers, json=payload, timeout=120)
        except requests.RequestException as exc:
            return ImageResult(
                success=False,
                provider=self.provider,
                message=f"Cloudflare request failed: {exc}",
                prompt=prompt,
            )

        # Handle HTTP errors
        if response.status_code == 401:
            return ImageResult(
                success=False,
                provider=self.provider,
                message=(
                    "Cloudflare authentication failed (401). "
                    "Check your CLOUDFLARE_API_TOKEN."
                ),
                prompt=prompt,
            )
        if response.status_code == 403:
            return ImageResult(
                success=False,
                provider=self.provider,
                message=(
                    "Cloudflare access forbidden (403). "
                    "Check your CLOUDFLARE_ACCOUNT_ID and permissions."
                ),
                prompt=prompt,
            )
        if response.status_code != 200:
            return ImageResult(
                success=False,
                provider=self.provider,
                message=(
                    f"Cloudflare API error (HTTP {response.status_code}): "
                    f"{response.text[:200]}"
                ),
                prompt=prompt,
            )

        try:
            data = response.json()
        except ValueError:
            return ImageResult(
                success=False,
                provider=self.provider,
                message="Cloudflare returned an invalid JSON response.",
                prompt=prompt,
            )

        # Cloudflare Workers AI wraps the result in data.result.image (base64)
        result = data.get("result", {})
        image_b64 = result.get("image") if isinstance(result, dict) else None

        if not image_b64:
            errors = data.get("errors", [])
            error_msg = errors[0].get("message", "No image data in response") if errors else "No image data in response"
            return ImageResult(
                success=False,
                provider=self.provider,
                message=f"Cloudflare API returned no image: {error_msg}",
                prompt=prompt,
            )

        # Decode base64 and save to disk
        try:
            image_bytes = base64.b64decode(image_b64)
        except Exception as exc:
            return ImageResult(
                success=False,
                provider=self.provider,
                message=f"Failed to decode base64 image: {exc}",
                prompt=prompt,
            )

        try:
            with open(output_path, "wb") as f:
                f.write(image_bytes)
        except OSError as exc:
            return ImageResult(
                success=False,
                provider=self.provider,
                message=f"Failed to save image to disk: {exc}",
                prompt=prompt,
            )

        return ImageResult(
            success=True,
            provider=self.provider,
            image_path=output_path,
            prompt=prompt,
            message="Image generated successfully.",
        )

    @staticmethod
    def _sanitize_filename(filename: str) -> str:
        """Sanitize a filename to prevent path traversal / unsafe names."""
        base = os.path.basename(filename)
        safe = "".join(c for c in base if c.isalnum() or c in ("-", "_", "."))
        if not safe:
            safe = "image.png"
        if not safe.lower().endswith((".png", ".jpg", ".jpeg", ".webp")):
            safe += ".png"
        return safe
