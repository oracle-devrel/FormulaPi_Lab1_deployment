"""Opt-in Oracle acceptance: temporary fixture DML in a test schema, rolled back."""
import os
from pathlib import Path
import unittest
import uuid

import oracledb


@unittest.skipUnless(os.environ.get('FORMULAPI_LIVE_TEST') == '1',
                     'Set FORMULAPI_LIVE_TEST=1 to run against an Oracle test schema')
class OracleLeaderboardTests(unittest.TestCase):
    def test_actual_oracle_query(self):
        options = dict(user=os.environ['DB_USER'], password=os.environ['DB_PASSWORD'],
                       dsn=os.environ['DB_DSN'])
        if os.environ.get('TNS_ADMIN'):
            options.update(config_dir=os.environ['TNS_ADMIN'],
                           wallet_location=os.environ['TNS_ADMIN'],
                           wallet_password=os.environ['DB_WALLET_PASSWORD'])
        query = (Path(__file__).resolve().parents[1] /
                 'l3apex/application/leaderboard.sql').read_text(encoding='utf8')
        track = 'SMOKE_' + uuid.uuid4().hex[:20]
        with oracledb.connect(**options) as connection:
            try:
                with connection.cursor() as cursor:
                    for host, lap, lt, invalid in [('alpha', 1, 90000, 0),
                            ('beta', 1, 90000, 0), ('alpha', 2, 91000, 0),
                            ('alpha', 3, 89000, 1), ('alpha', 4, 0, 0)]:
                        cursor.execute('''insert into LAPTIME (ID, DATA)
                          values (:id, json_object(
                            'm_session' value 'smoke-session',
                            'm_gamehost' value :host, 'lap_num' value :lap,
                            'lap_time_in_ms' value :lt, 'sector1_in_ms' value 30000,
                            'sector2_in_ms' value 30000, 'sector3_in_ms' value :s3,
                            'm_trackid' value :track, 'm_packet_format' value 2022,
                            'invalid_lap' value :invalid returning blob))''',
                          id=uuid.uuid4().hex, host=host, lap=lap, lt=lt,
                          s3=lt-60000, track=track, invalid=invalid)
                    binds = dict(P1_TRACK=track, P1_GAMEHOST=None, P1_GAME_VERSION='2022')
                    cursor.execute(query, binds)
                    rows = cursor.fetchall()
                    self.assertEqual([row[0] for row in rows], [1, 1, 3])
                    self.assertEqual([row[15] for row in rows], ['alpha', 'beta', 'alpha'])
                    self.assertEqual(rows[0][9], '1:30.000')
                    self.assertEqual(rows[2][13], '1.000')
                    binds['P1_GAMEHOST'] = 'beta'
                    cursor.execute(query, binds)
                    self.assertEqual(len(cursor.fetchall()), 1)
                    binds['P1_GAME_VERSION'] = '2021'
                    cursor.execute(query, binds)
                    self.assertEqual(cursor.fetchall(), [])
            finally:
                connection.rollback()
