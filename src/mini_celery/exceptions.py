class MiniCeleryError(Exception):
    pass


class ImproperlyConfigured(MiniCeleryError):
    pass


class BrokerConnectionError(MiniCeleryError):
    pass


class TaskTimeoutError(MiniCeleryError):
    pass
