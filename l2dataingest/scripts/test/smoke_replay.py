#!/usr/bin/env python3
"""Send a synthetic complete valid lap using the bundled F1 2021/2022 layout."""
import argparse
import importlib
from pathlib import Path
import secrets
import socket
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'lib'))


def packets_for_lap(version, session_id, lap_time=90000):
    packets = importlib.import_module('telemetry_f1_' + str(version) + '.packets')
    session_type = packets.HEADER_FIELD_TO_PACKET_TYPE[(version, 1, 1)]
    lap_type = packets.HEADER_FIELD_TO_PACKET_TYPE[(version, 1, 2)]
    track_id = next((k for k, v in enumerate(packets.TRACKS) if v['name'] == 'Miami'), 0)
    session = session_type()
    session.m_track_id = track_id
    session.m_track_length = 5412
    lap1, lap2 = lap_type(), lap_type()
    lap1.m_lap_data[0].m_current_lap_num = 1
    lap1.m_lap_data[0].m_sector = 2
    lap1.m_lap_data[0].m_sector1_time_in_ms = 30000
    lap1.m_lap_data[0].m_sector2_time_in_ms = 30000
    lap1.m_lap_data[0].m_current_lap_time_in_ms = 60000
    lap2.m_lap_data[0].m_current_lap_num = 2
    lap2.m_lap_data[0].m_last_lap_time_in_ms = lap_time
    for frame, (packet, packet_id) in enumerate([(session, 1), (lap1, 2), (lap2, 2)], 1):
        header = packet.m_header
        header.m_packet_format = version
        header.m_game_major_version = 1
        header.m_game_minor_version = 0
        header.m_packet_version = 1
        header.m_packet_id = packet_id
        header.m_session_uid = session_id
        header.m_frame_identifier = frame
    return [session, lap1, lap2], packets.TRACKS[track_id]['name']


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('host')
    parser.add_argument('--version', type=int, choices=[2021, 2022], default=2022)
    args = parser.parse_args()
    session_id = secrets.randbelow(2**63)
    packets, track = packets_for_lap(args.version, session_id)
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as client:
        for packet in packets:
            client.sendto(packet.pack(), (args.host, 20777))
            time.sleep(0.3)
    print('Sent synthetic valid lap:', 'version=' + str(args.version), 'session=' + str(session_id), 'track=' + track)


if __name__ == '__main__':
    main()
