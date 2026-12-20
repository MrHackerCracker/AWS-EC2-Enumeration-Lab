"""Exception types shared across the simulation."""


class AwsError(Exception):
    def __init__(self, code, msg, op=""):
        self.code, self.msg, self.op = code, msg, op


class CommandInterrupted(Exception):
    def __init__(self, partial_out=""):
        super().__init__("Interrupted")
        self.partial_out = partial_out
