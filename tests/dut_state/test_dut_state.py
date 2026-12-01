import pytest
from tests.common.helpers.dut_ports import decode_dut_port_name
from tests.conftest import generate_port_lists, generate_params_frontend_hostname

pytestmark = [pytest.mark.topology("t0")]


def pytest_generate_tests(metafunc):
    if "dut_port" not in metafunc.fixturenames:
        return

    active_duts = set(generate_params_frontend_hostname(metafunc))

    params = [p for p in generate_port_lists(metafunc, "all_ports") if decode_dut_port_name(p)[0] in active_duts]
    metafunc.parametrize("dut_port", params)


@pytest.fixture
def temporary_file(tmp_path):
    file_path = tmp_path / "dut_state.txt"
    file_path.write_text("DUT state verification")

    yield file_path

    file_path.unlink(missing_ok=True)


def test_temporary_file(temporary_file):
    assert temporary_file.exists()
    assert temporary_file.read_text() == "DUT state verification"


def test_dut_show_version(duthosts, enum_frontend_dut_hostname):
    duthost = duthosts[enum_frontend_dut_hostname]
    res = duthost.command("show version")

    # check command execution
    assert res["rc"] == 0, "show version failed: {}".format(res["stderr"])
    assert res["stdout_lines"], "show version returned no output"

    # check output
    fields = ("SONiC Software Version", "Platform", "HwSKU", "ASIC", "Kernel")
    for field in fields:
        assert field in res["stdout"], "'{}' missing from show version".format(field)

    # check against facts
    assert duthost.facts["platform"] in res["stdout"]
    assert duthost.facts["hwsku"] in res["stdout"]


def test_dut_show_interfaces(duthosts, enum_frontend_dut_hostname, enum_asic_index, tbinfo):
    duthost = duthosts[enum_frontend_dut_hostname]

    res = duthost.command("show interfaces status")
    # check command execution
    assert res["rc"] == 0, "show interfaces status failed: {}".format(res["stderr"])
    # check output format
    lines = res["stdout_lines"]
    assert lines and "Interface" in lines[0]

    rows = lines[2:]
    assert rows, "no interface found"


@pytest.fixture(scope="module")
def interfaces_status(duthosts):
    return {
        dut.hostname: dut.show_interface(command="status")["ansible_facts"]["int_status"]
        for dut in duthosts.frontend_nodes
    }


def test_interface_status(dut_port, interfaces_status):
    dut_name, port = decode_dut_port_name(dut_port)
    status = interfaces_status[dut_name]

    if port not in status:
        pytest.fail(f"{port} is missing from show interfaces status on {dut_name}")

    assert status[port]["admin_state"] in ("up", "down")
    assert status[port]["oper_state"] in ("up", "down")
