import pytest

from depthkit.cli import main


def test_depth(capsys):
    assert main(["depth", "200000"]) == 0
    assert capsys.readouterr().out.strip() == "9.817 m"


def test_depth_units_and_unesco(capsys):
    assert main(["depth", "2000", "-u", "mbar", "--unesco", "--lat", "20"]) == 0
    out = capsys.readouterr().out.splitlines()
    assert out[0] == "9.837 m"
    assert out[1].startswith("9.807 m")


def test_pressure_round_trip(capsys):
    assert main(["pressure", "10", "-u", "mbar"]) == 0
    p = float(capsys.readouterr().out.split()[0])
    assert main(["depth", str(p), "-u", "mbar"]) == 0
    assert float(capsys.readouterr().out.split()[0]) == pytest.approx(10.0, abs=1e-3)


def test_speed(capsys):
    assert main(["speed", "-t", "25", "-s", "35", "-d", "1000"]) == 0
    assert capsys.readouterr().out.strip() == "1550.744 m/s"


def test_speed_warns_outside_range(capsys):
    assert main(["speed", "-t", "0", "-s", "5"]) == 0
    assert "outside the stated range" in capsys.readouterr().err


def test_filter_csv(tmp_path, capsys):
    f = tmp_path / "d.csv"
    f.write_text("time,depth\n0.0,1.00\n0.5,1.20\n1.0,1.10\n")
    assert main(["filter", str(f)]) == 0
    lines = capsys.readouterr().out.splitlines()
    assert lines[0] == "time,depth,filtered,speed"
    assert len(lines) == 4
    assert lines[1].split(",")[2] == "1.0000"


def test_filter_stdin_without_time(monkeypatch, capsys):
    import io

    monkeypatch.setattr("sys.stdin", io.StringIO("1.0\n1.1\n0.9\n"))
    assert main(["filter", "-"]) == 2
    assert "--dt" in capsys.readouterr().err
    monkeypatch.setattr("sys.stdin", io.StringIO("1.0\n1.1\n0.9\n"))
    assert main(["filter", "-", "--dt", "0.5"]) == 0
    lines = capsys.readouterr().out.splitlines()
    assert lines[0] == "depth,filtered,speed"
    assert len(lines) == 4


def test_filter_missing_file(capsys):
    assert main(["filter", "/nonexistent/depth.csv", "--dt", "1"]) == 2
    assert "depthkit:" in capsys.readouterr().err
