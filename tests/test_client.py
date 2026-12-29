from datetime import datetime
import pytest
import pytz
from libre_link_up.client import (
    LibreLinkUpClient,
    _convert_timestamp_string_to_datetime,
)
from libre_link_up.custom_types import ReadingSource


@pytest.mark.dependency()
def test_login(client: LibreLinkUpClient) -> None:
    client.login()
    assert client.jwt_token is not None


@pytest.mark.dependency(depends=["test_login"])
def test_connections(client: LibreLinkUpClient) -> None:
    connections = client.get_connections()
    assert "data" in connections
    assert len(connections["data"]) > 0


# test the raw connection data
def test_raw_connection(client: LibreLinkUpClient) -> None:
    raw_connection = client.get_raw_connection()
    assert raw_connection["patientId"] is not None
    assert raw_connection["firstName"] is not None
    assert raw_connection["lastName"] is not None


@pytest.mark.dependency(depends=["test_login"])
def test_get_connection(client: LibreLinkUpClient) -> None:
    connection = client.get_connection()
    assert connection is not None


@pytest.mark.dependency(depends=["test_login"])
def test_get_raw_graph_data(client: LibreLinkUpClient) -> None:
    data = client.get_raw_graph_readings()
    assert "data" in data
    assert len(data["data"]) > 0
    assert "connection" in data["data"]
    assert len(data["data"]["graphData"]) > 0


@pytest.mark.dependency(depends=["test_login"])
def test_get_graph_data(client: LibreLinkUpClient) -> None:
    graph_values = client.get_graph_readings()
    assert len(graph_values) > 0
    assert graph_values[0].unix_timestamp is not None
    assert graph_values[0].value is not None
    assert graph_values[0].value_in_mg_per_dl is not None
    assert graph_values[0].source == ReadingSource.GRAPH


@pytest.mark.dependency(depends=["test_login"])
def test_get_raw_logbook_data(client: LibreLinkUpClient, capsys) -> None:
    logbook_data = client.get_raw_logbook_readings()
    captured = capsys.readouterr()

    # Check that the warning message was printed
    assert (
        "Error: Logbook readings have been removed from the LibreLinkUp API"
        in captured.out
    )

    # Check that empty data is returned
    assert "data" in logbook_data
    assert len(logbook_data["data"]) == 0


@pytest.mark.dependency(depends=["test_login"])
def test_get_logbook_data(client: LibreLinkUpClient, capsys) -> None:
    logbook_data = client.get_logbook_readings()
    captured = capsys.readouterr()

    # Check that the warning message was printed
    assert (
        "Error: Logbook readings have been removed from the LibreLinkUp API"
        in captured.out
    )

    # Check that empty list is returned
    assert len(logbook_data) == 0
    assert isinstance(logbook_data, list)


@pytest.mark.dependency(depends=["test_login"])
def test_get_glucose_data(client: LibreLinkUpClient) -> None:
    glucose_data = client.get_latest_reading()
    assert glucose_data.unix_timestamp is not None
    assert glucose_data.value is not None
    assert glucose_data.value_in_mg_per_dl is not None
    assert glucose_data.source == ReadingSource.LATEST_READING


def test_without_timezone():
    timestamp = "4/1/2024 4:36:19 PM"
    expected = datetime.strptime(timestamp, "%m/%d/%Y %I:%M:%S %p").timestamp()
    result = _convert_timestamp_string_to_datetime(timestamp, None)
    assert result == expected


def test_with_timezone():
    timestamp = "4/1/2024 4:36:19 PM"
    country = "GB"
    result = _convert_timestamp_string_to_datetime(timestamp, country)
    assert result == 1711985779.0


@pytest.mark.parametrize(("month", "utc_hour"), [(1, 11), (7, 10)])
def test_swedish_timezone(month, utc_hour):
    timestamp = f"{month}/15/2024 12:00:00 PM"
    result = _convert_timestamp_string_to_datetime(timestamp, "SE")
    expected = datetime(2024, month, 15, utc_hour, tzinfo=pytz.UTC)
    assert result == expected.timestamp()
    assert result == _convert_timestamp_string_to_datetime(
        timestamp, "Europe/Stockholm"
    )


@pytest.mark.parametrize("country", ["US", "ZZ"])
def test_ambiguous_or_unknown_timezone(country):
    with pytest.raises(pytz.UnknownTimeZoneError):
        _convert_timestamp_string_to_datetime("1/15/2024 12:00:00 PM", country)
