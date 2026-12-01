import sys

import pytest

from pneudoc.mcp_client.client import McpFleetClient, make_fleet_client
from pneudoc.mcp_server.service import FleetError


def test_direct_client_history(rt):
    c = make_fleet_client(rt.settings, rt.fleet, "demo-token-tech-casa")
    assert c.get_equipment_history("VH01-AVG")


def test_forbidden_other_site(rt):
    c = make_fleet_client(rt.settings, rt.fleet, "demo-token-tech-casa")
    with pytest.raises(FleetError):
        c.get_equipment_history("VH12-E1G")


def test_invalid_equipment_id(rt):
    c = make_fleet_client(rt.settings, rt.fleet, "demo-token-tech-casa")
    with pytest.raises(FleetError):
        c.get_equipment_history("../../etc/passwd")


def test_stdio_mcp_server_enforces_authz(rt):
    from dataclasses import replace
    st = replace(rt.settings, mcp_mode="stdio")
    c = make_fleet_client(st, None, "demo-token-tech-casa")
    assert c.get_equipment_history("VH01-AVG")
    with pytest.raises(FleetError) as e:
        c.get_equipment_history("VH12-E1G")
    assert e.value.code == "forbidden"
