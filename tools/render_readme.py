"""Render documentation images from a real .m360 recording; no sensor access.

The input recording is intentionally not part of the published repository.
QT_QPA_PLATFORM=offscreen python3 -m tools.render_readme capture.m360
"""
import argparse
from pathlib import Path
import sys

import numpy as np
from PyQt5 import QtCore, QtGui, QtWidgets

from mid360_lidar.app import CloudView
from mid360_lidar.points import decode_points
from mid360_lidar.protocol import parse_data
from mid360_lidar.wire import Decoder, DATA


class RecordedView(CloudView):
    def paintEvent(self, event):
        super().paintEvent(event)
        painter = QtGui.QPainter(self)
        painter.fillRect(12, 8, 620, 62, QtGui.QColor("#0b1220"))
        font = QtGui.QFont("Noto Sans CJK SC")
        font.setPixelSize(20)
        painter.setFont(font)
        painter.setPen(QtGui.QColor("#7ce5b2"))
        painter.drawText(22, 33, "实机记录回放 · MID360 / S600")
        font.setPixelSize(16)
        painter.setFont(font)
        painter.setPen(QtGui.QColor("#91a6be"))
        painter.drawText(22, 59, "0.5 s 点云积累  /  高度着色  /  雷达原生坐标，单位 m")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("recording", type=Path)
    parser.add_argument("--output", type=Path, default=Path("assets/readme"))
    parser.add_argument("--allow-zero-point-crc", action="store_true")
    args = parser.parse_args()
    decoder, chunks, start = Decoder(), [], None
    done = False
    with args.recording.open("rb") as source:
        while not done:
            data = source.read(65536)
            if not data:
                break
            for kind, raw, wall, mono in decoder.feed(data):
                if kind != DATA:
                    continue
                p = parse_data(raw, wall, mono, allow_zero_point_crc=args.allow_zero_point_crc)
                if p.data_type == 0:
                    continue
                start = p.timestamp_ns if start is None else start
                if p.timestamp_ns-start > 500_000_000:
                    done = True
                    break
                xyz, intensity, _, _ = decode_points(p)
                chunks.append(np.column_stack((xyz, intensity)))
    if not chunks:
        raise RuntimeError("No point cloud found in recording")
    points = np.concatenate(chunks)
    app = QtWidgets.QApplication(sys.argv[:1])
    font = QtGui.QFont("Noto Sans CJK SC")
    font.setPixelSize(16)
    app.setFont(font)
    view = RecordedView()
    view.setFixedSize(1200, 740)
    view.points = points
    view.stale = False
    view.scale = 65
    args.output.mkdir(parents=True, exist_ok=True)
    view.show()
    app.processEvents()
    view.grab().save(str(args.output/"pointcloud-recording.png"))
    view.reset_view(True)
    view.scale = 65
    app.processEvents()
    view.grab().save(str(args.output/"pointcloud-top.png"))
    view.close()
    print(f"Rendered a real recording: {len(points)} raw points in the selected 0.5 s window")


if __name__ == "__main__":
    main()
