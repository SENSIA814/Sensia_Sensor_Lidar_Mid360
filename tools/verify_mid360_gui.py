"""Real GUI check: live cloud, freeze, view change, disconnect and reconnect."""
import argparse
import json
from pathlib import Path
import signal
import time
import numpy as np
from PyQt5 import QtCore, QtGui, QtWidgets
from mid360_lidar.app import Window


def main():
    from mid360_lidar.app import arguments
    args = arguments().parse_args()
    args.connect = True
    app = QtWidgets.QApplication([])
    font = QtGui.QFont("Noto Sans CJK SC")
    font.setPixelSize(13)
    app.setFont(font)
    window = Window(args)
    window.show()
    output = Path("diagnostics/mid360/gui")
    output.mkdir(parents=True, exist_ok=True)
    phase = 0
    start = time.monotonic()
    frozen = None
    result = {}
    failed = False

    def check():
        nonlocal phase, start, frozen, failed
        try:
            if time.monotonic()-start > 30:
                raise AssertionError(f"GUI phase {phase} timeout: {window.status_label.text()}")
            if window.error:
                raise AssertionError(window.error)
            if phase == 0 and window.stats.get("points", 0) > 400000:
                assert not window.cloud.stale and window.cloud.shown_points > 1000
                assert window.stats.get("invalid_packets") == 0
                window.grab().save(str(output/"live_3d.png"))
                result["first_live_status"] = window.stats
                window.pause.setChecked(True)
                frozen = window.cloud.points.copy()
                phase = 1
                start = time.monotonic()
            elif phase == 1 and time.monotonic()-start > 1.:
                assert np.array_equal(frozen, window.cloud.points)
                result["pause_keeps_acquisition_running"] = window.stats["points"] > result["first_live_status"]["points"]
                assert result["pause_keeps_acquisition_running"]
                window.pause.setChecked(False)
                window.cloud.reset_view(True)
                phase = 2
                start = time.monotonic()
            elif phase == 2 and time.monotonic()-start > .5:
                window.grab().save(str(output/"live_top.png"))
                window.toggle()
                phase = 3
                start = time.monotonic()
            elif phase == 3 and window.worker.isFinished():
                assert window.cloud.stale and window.worker.summary is not None
                assert not window.worker.summary.get("last_error")
                window.grab().save(str(output/"disconnected.png"))
                result["graceful_disconnect"] = True
                window.cloud.reset_view()
                window.toggle()
                phase = 4
                start = time.monotonic()
            elif phase == 4 and window.stats.get("points", 0) > 600000:
                assert not window.cloud.stale
                assert window.stats["invalid_packets"] == 0
                assert window.stats["socket_drops"] == 0
                assert window.stats.get("transport_drops_packets", 0) == 0
                window.grab().save(str(output/"reconnected.png"))
                result.update(reconnected=True, final_status=window.stats, visible_points=window.cloud.shown_points)
                (output/"result.json").write_text(json.dumps(result, ensure_ascii=False, indent=2))
                print(json.dumps(dict(verified=True, visible_points=window.cloud.shown_points)), flush=True)
                timer.stop()
                window.close()
        except Exception as exc:
            import traceback
            traceback.print_exc()
            failed = True
            (output/"failure.txt").write_text(str(exc))
            timer.stop()
            window.close()

    timer = QtCore.QTimer()
    timer.timeout.connect(check)
    timer.start(100)
    signal.signal(signal.SIGTERM, lambda *_: window.close())
    app.exec_()
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
