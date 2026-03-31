from __future__ import annotations

from app.generator.base import GenerationInput, GenerationOutput, ImageGenerator
from app.generator.offline import OfflineEwasteGenerator


class GeneratorService:
    def __init__(self) -> None:
        self._generators: dict[str, ImageGenerator] = {
            OfflineEwasteGenerator.provider_name: OfflineEwasteGenerator(),
        }

    def supported_providers(self) -> list[str]:
        return sorted(self._generators.keys())

    def generate(self, provider: str, inp: GenerationInput) -> tuple[str, GenerationOutput]:
        gen = self._generators.get(provider)
        if gen is None:
            # fallback to offline to keep app usable
            gen = self._generators[OfflineEwasteGenerator.provider_name]
            provider = gen.provider_name
        return provider, gen.generate(inp)

