"""Run the standard scripted ACP control under the same kernel limits."""
from race_control import collector, Workspaces, BASE
from acp_control import Autolith


class BudgetACP(Autolith):
    async def act(self, environment, instruction):
        records = []
        def emit(role, kind, **fields):
            records.append(dict(role=role, kind=kind, **fields))

        with Workspaces(await collector(environment), BASE, [], emit) as work:
            result = await super().act(environment, instruction)
            work.record("handoff", "collector")
            return dict(result, resources=records)
