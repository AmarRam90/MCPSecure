from mcp_secure.core.enums import EffectCategory


class EffectClassifier:
    def classify(self, raw_action: dict) -> EffectCategory:
        effect = str(raw_action.get("effect", "READ")).upper()
        if effect == "WRITE":
            return EffectCategory.WRITE
        if effect == "SENSITIVE":
            return EffectCategory.SENSITIVE
        return EffectCategory.READ
