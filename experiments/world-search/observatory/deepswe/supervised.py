"""Use the ordinary DDB client with solve-local public policy registers."""
from policy_registers import RegisteredOwner
from pending_deliveries import delivery_channel
from dispatch_scope import scope_channel
from task_adapter import DDB
from portfolio_source import installed


class PortfolioOwner(RegisteredOwner):
    def channel(self, send):
        return delivery_channel(scope_channel(super().channel(send)))


class RegisteredDDB(DDB):
    def run(self, task, log, owner, cid, retire):
        return super().run(task, log, PortfolioOwner(owner), cid, retire)


def client(*, log_bytes=1048576, scratch=None, assembly="supervision"):
    return RegisteredDDB(log_bytes=log_bytes, scratch=scratch, **installed(assembly))
