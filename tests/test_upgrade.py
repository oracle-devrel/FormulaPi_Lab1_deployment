import importlib.util
import io
import logging
import json
import textwrap
import re
import sqlite3
import sys
import tarfile
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "l2dataingest/scripts/src"))
sys.path.insert(0, str(ROOT / "scripts"))
import build_packages
import f1sim_oracledb


class LeaderboardTests(unittest.TestCase):
    """Exercise the production SQL with SQLite window functions and formatting shims.

    Oracle import/SQL execution remains a separate live acceptance gate.
    """
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        def to_char(value, fmt, *args):
            if value is None:
                return None
            if fmt == 'FM00.000':
                return f"{value:06.3f}"
            if fmt == 'FM999990.000':
                return f"{value:.3f}"
            return str(int(value))
        self.db.create_function('TO_CHAR', -1, to_char)
        self.db.create_function('TRUNC', 1, lambda n: int(n))
        self.db.create_function('MOD', 2, lambda a, b: a % b)
        self.db.executescript('''CREATE TABLE LAPTIME (
          ID TEXT, "DATA$m_session" TEXT, "DATA$m_gamehost" TEXT,
          "DATA$lap_num" INTEGER, "DATA$sector1_in_ms" INTEGER,
          "DATA$sector2_in_ms" INTEGER, "DATA$sector3_in_ms" INTEGER,
          "DATA$lap_time_in_ms" INTEGER, "DATA$m_trackid" TEXT,
          "DATA$m_packet_format" INTEGER, "DATA$invalid_lap" INTEGER);''')
        self.query = (ROOT / "l3apex/application/leaderboard.sql").read_text(encoding='utf8')
        self.query = self.query.replace('FETCH FIRST 20 ROWS ONLY', 'LIMIT 20')
        # SQLite divides integers; Oracle NUMBER division retains fractional seconds.
        self.query = self.query.replace('/ 1000', '/ 1000.0')

    def tearDown(self):
        self.db.close()

    def lap(self, key, host='alpha', session='session', lap=1,
            time=90000, track='Miami', version=2022, invalid=0):
        self.db.execute('INSERT INTO LAPTIME VALUES (?,?,?,?,?,?,?,?,?,?,?)',
            [key, session, host, lap, 30000, 30000, time-60000, time,
             track, version, invalid])

    def rows(self, host=None, version='2022', track='Miami'):
        return self.db.execute(self.query, dict(P1_TRACK=track,
            P1_GAME_VERSION=version, P1_GAMEHOST=host)).fetchall()

    def test_filters_and_nonpositive_laps(self):
        self.lap('ok')
        self.lap('invalid', invalid=1)
        self.lap('zero', time=0)
        self.lap('negative', time=-1)
        self.lap('other-track', track='Monaco')
        self.lap('other-version', version=2021)
        self.lap('other-host', host='beta')
        self.assertEqual(len(self.rows()), 2)
        self.assertEqual(len(self.rows(host='alpha')), 1)
        self.assertEqual(len(self.rows(version='2021')), 1)
        self.assertEqual(self.rows(track=None), [])

    def test_ties_and_host_scoped_session_rank(self):
        self.lap('b', host='beta', time=90000)
        self.lap('a', host='alpha', time=90000)
        self.lap('c', host='alpha', lap=2, time=91000)
        rows = self.rows()
        self.assertEqual([r[0] for r in rows], [1, 1, 3])
        self.assertEqual([r[15] for r in rows], ['alpha', 'beta', 'alpha'])
        self.assertEqual([r[4] for r in rows], [1, 1, 2])
        self.assertEqual([r[14] for r in rows], [None, '0.000', '1.000'])
        self.assertEqual(rows[2][13], '1.000')
        self.assertEqual(rows[0][9], '1:30.000')

    def test_limit_and_long_lap_duration(self):
        for n in range(25):
            self.lap(str(n), lap=n, time=3600001+n)
        rows = self.rows()
        self.assertEqual(len(rows), 20)
        self.assertEqual(rows[0][9], '60:00.001')

    def test_apexlang_matches_reviewed_query_and_css(self):
        project = ROOT / 'l3apex/apexlang'
        page = (project / 'pages/p00001-home.apx').read_text(encoding='utf8')
        query = re.search(r'sqlQuery:\s*```sql\n(.*?)\n\s*```', page, re.S).group(1)
        self.assertEqual(textwrap.dedent(query).strip(), (ROOT / 'l3apex/application/leaderboard.sql').read_text(encoding='utf8').strip())
        self.assertEqual((project / 'shared-components/static-files/livelaps.css').read_bytes(), (ROOT / 'l3apex/application/livelaps.css').read_bytes())


class DatabaseWriterTests(unittest.TestCase):
    def writer(self, factory):
        factory.return_value = MagicMock()
        return f1sim_oracledb.OracleDatabaseConnection(dict(
            dbusername='SIMUSER', dbpassword='secret', dburl='db_low',
            dbwalletpassword='wallet-secret', poolsize=2))

    @patch.dict('os.environ', {'TNS_ADMIN': '/wallet'})
    @patch.object(f1sim_oracledb.oracledb, 'create_pool')
    def test_thin_wallet_and_success_closes_resources(self, factory):
        writer = self.writer(factory)
        self.assertEqual(factory.call_args.kwargs['wallet_location'], '/wallet')
        self.assertEqual(factory.call_args.kwargs['wallet_password'], 'wallet-secret')
        self.assertEqual(writer.insert('insert statement', [b'{}']), 1)
        connection = factory.return_value.acquire.return_value.__enter__.return_value
        connection.cursor.return_value.__exit__.assert_called_once()
        factory.return_value.acquire.return_value.__exit__.assert_called_once()

    @patch.object(f1sim_oracledb.oracledb, 'create_pool')
    def test_exhausted_retries_returns_failure(self, factory):
        writer = self.writer(factory)
        factory.return_value.acquire.side_effect = f1sim_oracledb.oracledb.Error('offline')
        with self.assertLogs(level=logging.ERROR):
            self.assertEqual(writer.insert('insert statement', [b'{}']), 0)
        self.assertEqual(factory.return_value.acquire.call_count, 3)


class IngestionRegressionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # Isolate main.py's local source-address probe.
        with patch('socket.socket') as socket_factory:
            socket_factory.return_value.getsockname.return_value = ('127.0.0.1', 0)
            spec = importlib.util.spec_from_file_location('formulapi_ingestion', ROOT / 'l2dataingest/scripts/src/main.py')
            cls.module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(cls.module)

    def test_failed_forward_is_requeued_and_success_is_acked(self):
        m = self.module
        m.config = {'rabbitmq': {'properties': dict(host='localhost', rmqusername='user', rmqpassword='secret')},
                    'oracledb': {'properties': {'lapdata_info': 'insert'}}}
        m.STORE_TYPE = 'rabbitmq'
        m.FORWARD_TYPE = 'oracledb'
        frame1, frame2 = MagicMock(delivery_tag=1), MagicMock(delivery_tag=2)
        props = MagicMock(headers={'location': 'lap'})
        writer = MagicMock()
        writer.insert.side_effect = [0, 1]
        with patch.object(m.pika, 'BlockingConnection') as factory, patch.object(m.time, 'sleep'), self.assertLogs(level=logging.ERROR):
            channel = factory.return_value.channel.return_value
            channel.consume.return_value = [(frame1, props, b'{}'), (frame2, props, b'{}')]
            m.consume_packet(writer)
            channel.basic_nack.assert_called_once_with(1, requeue=True)
            channel.basic_ack.assert_called_once_with(2)
            self.assertEqual(factory.call_args.args[0].credentials.username, 'user')

    def test_synthetic_complete_lap_for_both_supported_years(self):
        import importlib
        import json
        spec = importlib.util.spec_from_file_location('smoke_replay', ROOT / 'l2dataingest/scripts/test/smoke_replay.py')
        smoke = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(smoke)
        for version in [2021, 2022]:
            with self.subTest(version=version):
                m = self.module
                m.currentSession = {}
                m.lapNumber, m.lapSession, m.trackName = 1, None, None
                m.sector1_time, m.sector2_time, m.invalid_lap = None, None, None
                m.SAVE_DATA = m.FILTER_DATA = True
                m.STORE_TYPE, m.FORWARD_TYPE = 'rabbitmq', 'oracledb'
                m.VERSION, m.gamehost, m.devicename = str(version), 'smoke', 'smoke-device'
                m.TRACKS = importlib.import_module('telemetry_f1_' + str(version) + '.packets').TRACKS
                m.config = {'rabbitmq': {'properties': {'sessiondata_info': 'session', 'lapdata_info': 'lap', 'laptimedata_info': 'laptime'}}}
                m.handler = MagicMock()
                packets, track = smoke.packets_for_lap(version, 123456)
                for packet in packets:
                    m.read_data_inf('127.0.0.1', '127.0.0.1', packet)
                laptimes = [json.loads(call.args[1][0]) for call in m.handler.insert.call_args_list if call.args[0] == 'laptime']
                self.assertEqual(len(laptimes), 1)
                self.assertEqual(laptimes[0]['m_packet_format'], version)
                self.assertIsInstance(laptimes[0]['m_packet_format'], int)
                self.assertEqual(laptimes[0]['lap_time_in_ms'], 90000)
                self.assertEqual(laptimes[0]['sector3_in_ms'], 30000)
                self.assertEqual(laptimes[0]['m_trackid'], track)

    def test_binary_datagram_preserves_trailing_whitespace_bytes(self):
        m = self.module
        header = MagicMock(m_packet_format=2022, m_packet_version=1,
                           m_packet_id=0, m_game_major_version=1, m_game_minor_version=0)
        decoder = MagicMock()
        packet = MagicMock()
        decoder.from_buffer_copy.return_value = packet
        payload = b'packet bytes\x00 \r\n\t'
        handler = object.__new__(m.PacketUDPRequestHandler)
        handler.rfile = io.BytesIO(payload)
        handler.client_address = ('127.0.0.1', 20777)
        with patch.object(m, 'PacketHeader', create=True) as header_type, patch.object(m, 'find_packet_by_bestfit', return_value=None), patch.object(m, 'HEADER_FIELD_TO_PACKET_TYPE', {(2022, 1, 0): decoder}, create=True), patch.object(m, 'read_data_inf') as forward:
            header_type.from_buffer_copy.return_value = header
            handler.handle()
            decoder.from_buffer_copy.assert_called_once_with(payload)
            forward.assert_called_once_with(m.deviceip, '127.0.0.1', packet)


class PackageTests(unittest.TestCase):
    def test_archives_are_complete_reproducible_and_exclude_credentials(self):
        artifacts, _ = build_packages.packages()
        self.assertEqual(artifacts, build_packages.packages()[0])
        stack_path = ROOT / 'l1deploy/terraform/f1-simulator-tf.zip'
        self.assertLess(len(artifacts[stack_path]), 11 * 1024 * 1024, 'Resource Manager upload size limit')
        with zipfile.ZipFile(io.BytesIO(artifacts[stack_path])) as stack:
            names = stack.namelist()
            for required in ['main.tf', 'schema.yaml', '.terraform.lock.hcl',
                'modules/configuration/main.tf', 'modules/wallet/versions.tf',
                'assets/cloud/bin/install.sh', 'assets/cloud/model/controller.xml',
                'assets/ingestion.tar.gz']:
                self.assertIn(required, names)
            self.assertNotIn('terraform.tfvars', names)
            self.assertNotIn('id_rsa', names)
            with tarfile.open(fileobj=io.BytesIO(stack.read('assets/ingestion.tar.gz'))) as ingestion:
                self.assertIn('src/main.py', ingestion.getnames())
                self.assertIn('requirements.txt', ingestion.getnames())
                self.assertNotIn('f1store.yaml', ingestion.getnames())
                self.assertNotIn('f1env.sh', ingestion.getnames())
        with zipfile.ZipFile(io.BytesIO(artifacts[ROOT / 'l3apex/files/APEXapps.zip'])) as app:
            for name in ['application.apx', '.apex/apexlang.json', 'deployments/default.json',
                         'pages/p00001-home.apx', 'pages/p10011-page_help.apx',
                         'shared-components/static-files/livelaps.css',
                         'shared-components/static-files/icons/app-icon-192.png']:
                self.assertIn(name, app.namelist())
            self.assertNotIn('f100.sql', app.namelist())
            deployment = json.loads(app.read('deployments/default.json'))
            self.assertEqual(deployment['app']['id'], 100)
            self.assertEqual(deployment['app']['databaseSession']['parsingSchema'], 'SIMUSER')
            self.assertNotIn('checksumSalt', json.dumps(deployment))


if __name__ == '__main__':
    unittest.main()
