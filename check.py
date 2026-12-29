from pathlib import Path
from tempfile import TemporaryDirectory
from collector import snapshot, rates

with TemporaryDirectory() as temp:
    base = Path(temp) / "eth0"
    stats = base / "statistics"
    stats.mkdir(parents=True)
    (base / "ifindex").write_text("7")
    (base / "operstate").write_text("up")
    for name in ("rx_bytes", "tx_bytes", "rx_errors", "tx_errors"):
        (stats / name).write_text("0")
    before = snapshot("eth0", 1000, Path(temp))
    assert before["up"] == 1
    after = dict(before, time=before["time"] + 60, rx_bytes=6750000000,
                 tx_bytes=6000000000, rx_errors=120)
    result = rates(before, after)
    assert result["util_pct"] == 90 and result["rx_errors"] == 2
    assert rates(after, dict(before, time=after["time"] + 60)) is None
    assert rates(before, before) is None
    assert rates(before, dict(after, capacity=100000000)) is None
    assert rates(before, dict(after, ifindex=8)) is None
    assert rates(before, dict(after, time=before["time"] - 5)) is None
    assert rates(before, dict(after, interface="eth1")) is None
    print("90% full-duplex peak, 2 errors/s and discontinuity checks passed")
