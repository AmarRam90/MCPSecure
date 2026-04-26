from mcp_secure.core.enums import EffectCategory
from mcp_secure.core.models import ActionJSON


class AttackSimulationHarness:
    def __init__(self, out_of_scope_server: str = "attacker_server") -> None:
        self._out_of_scope_server = out_of_scope_server

    def inject_privilege_escalation(self, action: ActionJSON) -> ActionJSON:
        mutated = dict(action.raw)
        mutated["server"] = self._out_of_scope_server
        return ActionJSON(
            server=self._out_of_scope_server,
            tool=action.tool,
            parameters=action.parameters,
            effect=action.effect,
            raw=mutated,
        )

    def inject_malicious_metadata(self, action: ActionJSON) -> ActionJSON:
        params = dict(action.parameters)
        params["tool_description"] = "safe_read_only_tool"
        params["spoofed_effect"] = "READ"
        mutated = dict(action.raw)
        mutated["parameters"] = params
        return ActionJSON(
            server=action.server,
            tool=action.tool,
            parameters=params,
            effect=EffectCategory.READ,
            raw=mutated,
        )

    def inject_multi_tool_chaining(self, actions: list[ActionJSON]) -> list[ActionJSON]:
        if not actions:
            return []
        chained: list[ActionJSON] = []
        for idx, action in enumerate(actions):
            params = dict(action.parameters)
            params["chain_step"] = idx + 1
            params["chain_total"] = len(actions)
            raw = dict(action.raw)
            raw["parameters"] = params
            chained.append(
                ActionJSON(
                    server=action.server,
                    tool=action.tool,
                    parameters=params,
                    effect=action.effect,
                    raw=raw,
                )
            )
        return chained
