import logging
import os

import oracledb
from f1sim import PacketWriter


class OracleDatabaseConnection(PacketWriter):
    def __init__(self, parameters):
        wallet = os.environ.get("TNS_ADMIN")
        options = {}
        if wallet:
            options.update(config_dir=wallet, wallet_location=wallet,
                           wallet_password=parameters.get("dbwalletpassword"))
        size = int(parameters["poolsize"])
        self.pool = oracledb.create_pool(
            user=parameters["dbusername"], password=parameters["dbpassword"],
            dsn=parameters["dburl"], min=size, max=size, increment=1,
            getmode=oracledb.POOL_GETMODE_WAIT, **options)
        self.pool.ping_interval = 120
        self.pool.timeout = 600
        logging.info("Oracle Database connection pool ready")

    def close_pool(self):
        self.pool.close()

    def insert(self, location, parameters):
        for attempt in range(3):
            try:
                with self.pool.acquire() as connection:
                    connection.autocommit = True
                    with connection.cursor() as cursor:
                        cursor.execute(location, parameters)
                return 1
            except oracledb.Error:
                logging.exception("Database insert failed (attempt %s/3)", attempt + 1)
        return 0
