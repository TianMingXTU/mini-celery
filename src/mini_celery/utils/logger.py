import logging


# TODO 色彩魔法
def get_logger(name: str):
    logger = logging.getLogger(name)
    logger.setLevel(logging.DEBUG)

    # 处理器
    # consol_logger
    consol_logger = logging.StreamHandler()
    consol_logger.setLevel(logging.WARNING)

    # file_logger
    file_logger = logging.FileHandler(filename="app.log", encoding="utf-8")
    file_logger.setLevel(logging.INFO)

    # 格式器
    fmt = logging.Formatter("[%(asctime)s][%(levelname)s][%(module)s] - %(message)s")
    consol_logger.setFormatter(fmt)
    file_logger.setFormatter(fmt)

    logger.addHandler(consol_logger)
    logger.addHandler(file_logger)

    return logger
