from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class GenerationInput:
    prompt: str
    negative_prompt: str
    style: str
    palette: str
    materials: list[str]
    width: int
    height: int
    seed: int


@dataclass(frozen=True)
class GenerationOutput:
    image_bytes: bytes
    mime_type: str


class ImageGenerator:
    provider_name: str

    def generate(self, inp: GenerationInput) -> GenerationOutput:  # pragma: no cover
        raise NotImplementedError()

