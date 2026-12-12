"""Pydantic request/response schemas for Open Landing Builder."""

from __future__ import annotations

import re
from typing import Any, Literal
from urllib.parse import urlparse

from pydantic import BaseModel, Field, field_validator, model_validator

SLUG_RE = re.compile(r"^[a-z0-9][a-z0-9-]{1,119}$")
FLAG_KEY_RE = re.compile(r"^[a-z0-9][a-z0-9_-]{1,119}$")
VARIANT_ID_RE = re.compile(r"^[a-zA-Z0-9][a-zA-Z0-9_-]{0,63}$")
SAFE_SESSION_RE = re.compile(r"^[a-zA-Z0-9][a-zA-Z0-9_.-]{0,99}$")
FORBIDDEN_SCHEMES = {"javascript", "data", "vbscript", "file"}


def _validate_slug(value: str) -> str:
    norm = value.strip().lower().replace(" ", "-")
    if not SLUG_RE.match(norm):
        raise ValueError(
            "Slug must be 2–120 characters, start with a letter or digit, and use only lowercase letters, numbers, and hyphens."
        )
    return norm


def _validate_safe_url(value: str, *, allow_empty: bool = False) -> str:
    raw = value.strip()
    if not raw:
        if allow_empty:
            return ""
        raise ValueError("URL cannot be empty.")
    parsed = urlparse(raw)
    scheme = (parsed.scheme or "").lower()
    if scheme in FORBIDDEN_SCHEMES:
        raise ValueError(f"Unsupported URL scheme '{scheme}'. Use http:// or https://.")
    if scheme and scheme not in ("http", "https"):
        raise ValueError(f"Unsupported URL scheme '{scheme}'. Use http:// or https://.")
    if scheme in ("http", "https") and not parsed.netloc:
        raise ValueError("URL must include a valid hostname.")
    return raw


class PageCreate(BaseModel):
    slug: str = Field(..., min_length=2, max_length=120)
    title: str = Field(..., min_length=1, max_length=200)
    template_type: Literal["advertorial", "listicle", "comparison", "quiz"] = "advertorial"
    brand_name: str = Field(default="Aurelia Swim & Shine", max_length=120)
    shopify_url: str = Field(
        default="https://aurelia-shine.myshopify.com/products/waterproof-chain",
        max_length=2000,
    )
    utm_campaign: str = Field(default="", max_length=160)
    status: Literal["draft", "published"] = "draft"
    theme: dict[str, Any] = Field(default_factory=dict)
    puck_data: dict[str, Any] = Field(default_factory=lambda: {"content": [], "root": {"props": {}}})
    variants_data: dict[str, Any] = Field(default_factory=dict)

    @field_validator("slug")
    @classmethod
    def check_slug(cls, v: str) -> str:
        return _validate_slug(v)

    @field_validator("title")
    @classmethod
    def check_title(cls, v: str) -> str:
        cleaned = v.strip()
        if not cleaned:
            raise ValueError("Title cannot be blank.")
        return cleaned

    @field_validator("shopify_url")
    @classmethod
    def check_shopify_url(cls, v: str) -> str:
        return _validate_safe_url(v, allow_empty=True)


class PageUpdate(BaseModel):
    slug: str | None = Field(default=None, min_length=2, max_length=120)
    title: str | None = Field(default=None, min_length=1, max_length=200)
    template_type: Literal["advertorial", "listicle", "comparison", "quiz"] | None = None
    brand_name: str | None = Field(default=None, max_length=120)
    shopify_url: str | None = Field(default=None, max_length=2000)
    utm_campaign: str | None = Field(default=None, max_length=160)
    status: Literal["draft", "published"] | None = None
    theme: dict[str, Any] | None = None
    puck_data: dict[str, Any] | None = None
    variants_data: dict[str, Any] | None = None

    @field_validator("slug")
    @classmethod
    def check_slug(cls, v: str | None) -> str | None:
        return _validate_slug(v) if v is not None else None

    @field_validator("title")
    @classmethod
    def check_title(cls, v: str | None) -> str | None:
        if v is None:
            return None
        cleaned = v.strip()
        if not cleaned:
            raise ValueError("Title cannot be blank.")
        return cleaned

    @field_validator("shopify_url")
    @classmethod
    def check_shopify_url(cls, v: str | None) -> str | None:
        return _validate_safe_url(v, allow_empty=True) if v is not None else None


class VariantConfig(BaseModel):
    variant_id: str = Field(..., min_length=1, max_length=64)
    name: str = Field(..., min_length=1, max_length=120)
    weight: float = Field(default=50.0, ge=0.0, le=100.0)
    is_control: bool = False
    description: str = Field(default="", max_length=400)

    @field_validator("variant_id")
    @classmethod
    def check_variant_id(cls, v: str) -> str:
        cleaned = v.strip()
        if not VARIANT_ID_RE.match(cleaned):
            raise ValueError(
                "variant_id must start with a letter or digit and use only letters, digits, hyphens, or underscores."
            )
        return cleaned

    @field_validator("name")
    @classmethod
    def check_name(cls, v: str) -> str:
        cleaned = v.strip()
        if not cleaned:
            raise ValueError("Variant name cannot be blank.")
        return cleaned


def _validate_variant_list(variants: list[VariantConfig]) -> list[VariantConfig]:
    if len(variants) < 2:
        raise ValueError("An experiment requires at least 2 variants.")
    seen: set[str] = set()
    total_weight = 0.0
    for v in variants:
        if v.variant_id in seen:
            raise ValueError(f"Duplicate variant_id '{v.variant_id}'.")
        seen.add(v.variant_id)
        total_weight += v.weight
    if total_weight <= 0:
        raise ValueError("Total variant traffic weight must be greater than 0.")
    return variants


class ExperimentCreate(BaseModel):
    name: str = Field(..., min_length=2, max_length=200)
    page_id: str = Field(..., min_length=1, max_length=120)
    flag_key: str = Field(..., min_length=2, max_length=120)
    hypothesis: str = Field(default="", max_length=1000)
    status: Literal["running", "paused", "completed"] = "running"
    min_visitors: int = Field(default=1000, ge=50, le=10_000_000)
    min_days: int = Field(default=14, ge=1, le=365)
    variants: list[VariantConfig]

    @field_validator("name")
    @classmethod
    def check_name(cls, v: str) -> str:
        cleaned = v.strip()
        if len(cleaned) < 2:
            raise ValueError("Experiment name must be at least 2 characters.")
        return cleaned

    @field_validator("flag_key")
    @classmethod
    def check_flag_key(cls, v: str) -> str:
        cleaned = v.strip().lower().replace(" ", "-")
        if not FLAG_KEY_RE.match(cleaned):
            raise ValueError(
                "flag_key must be 2–120 characters, start with a letter or digit, and use lowercase letters, numbers, hyphens, or underscores."
            )
        return cleaned

    @field_validator("variants")
    @classmethod
    def check_variants(cls, v: list[VariantConfig]) -> list[VariantConfig]:
        return _validate_variant_list(v)


class ExperimentUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=200)
    hypothesis: str | None = Field(default=None, max_length=1000)
    status: Literal["running", "paused", "completed"] | None = None
    min_visitors: int | None = Field(default=None, ge=50, le=10_000_000)
    min_days: int | None = Field(default=None, ge=1, le=365)
    variants: list[VariantConfig] | None = None

    @field_validator("name")
    @classmethod
    def check_name(cls, v: str | None) -> str | None:
        if v is None:
            return None
        cleaned = v.strip()
        if len(cleaned) < 2:
            raise ValueError("Experiment name must be at least 2 characters.")
        return cleaned

    @field_validator("variants")
    @classmethod
    def check_variants(cls, v: list[VariantConfig] | None) -> list[VariantConfig] | None:
        return _validate_variant_list(v) if v is not None else None


class RrwebBatchIn(BaseModel):
    session_id: str = Field(..., min_length=1, max_length=100)
    page_id: str = Field(default="", max_length=120)
    slug: str = Field(default="", max_length=120)
    variant_id: str = Field(default="control", max_length=64)
    device: str = Field(default="desktop", max_length=32)
    viewport_w: int = Field(default=1280, ge=0, le=10000)
    viewport_h: int = Field(default=800, ge=0, le=10000)
    events: list[dict[str, Any]] = Field(default_factory=list)
    clicked_cta: bool = False
    max_scroll_pct: float = Field(default=0.0, ge=0.0, le=100.0)

    @field_validator("session_id")
    @classmethod
    def check_session_id(cls, v: str) -> str:
        cleaned = v.strip()
        if not SAFE_SESSION_RE.match(cleaned):
            raise ValueError("session_id must start with an alphanumeric character and use only safe identifier characters.")
        return cleaned


class EventIn(BaseModel):
    session_id: str = Field(default="", max_length=100)
    page_id: str = Field(default="", max_length=120)
    slug: str = Field(default="", max_length=120)
    variant_id: str = Field(default="control", max_length=64)
    event_type: Literal["view", "scroll_depth", "cta_click", "click"]
    x_pct: float | None = Field(default=None, ge=0.0, le=100.0)
    y_pct: float | None = Field(default=None, ge=0.0, le=100.0)
    x_px: int | None = Field(default=None, ge=0, le=100000)
    y_px: int | None = Field(default=None, ge=0, le=100000)
    viewport_w: int | None = Field(default=None, ge=0, le=10000)
    viewport_h: int | None = Field(default=None, ge=0, le=10000)
    scroll_pct: float | None = Field(default=None, ge=0.0, le=100.0)
    element_selector: str = Field(default="", max_length=200)
    element_text: str = Field(default="", max_length=200)
    target_url: str = Field(default="", max_length=2000)
    meta: dict[str, Any] = Field(default_factory=dict)


class SnapshotCreate(BaseModel):
    url: str = Field(..., min_length=4, max_length=2000)
    title: str = Field(default="", max_length=200)
    notes: str = Field(default="", max_length=1000)

    @field_validator("url")
    @classmethod
    def check_url(cls, v: str) -> str:
        cleaned = v.strip()
        if len(cleaned) < 4:
            raise ValueError("A valid http:// or https:// URL is required.")
        return cleaned


class UtmBuildRequest(BaseModel):
    base_url: str = Field(..., min_length=1, max_length=2000)
    utm_source: str = Field(default="meta", max_length=120)
    utm_medium: str = Field(default="paid_social", max_length=120)
    utm_campaign: str = Field(default="q4_prospecting", max_length=160)
    utm_content: str = Field(default="control", max_length=120)
    utm_term: str = Field(default="", max_length=120)
    variant_id: str = Field(default="control", max_length=64)
    page_slug: str = Field(default="", max_length=120)

    @field_validator("base_url")
    @classmethod
    def check_base_url(cls, v: str) -> str:
        return _validate_safe_url(v, allow_empty=False)


class SettingsUpdate(BaseModel):
    values: dict[str, str]

    @model_validator(mode="after")
    def check_non_null(self) -> "SettingsUpdate":
        if not isinstance(self.values, dict):
            raise ValueError("values must be a key-value map.")
        return self
