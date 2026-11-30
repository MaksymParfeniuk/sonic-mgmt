import json

import pytest
import ptf.packet as scapy
import ptf.testutils as testutils
from ptf.mask import Mask


pytestmark = [
    pytest.mark.topology('t0')
]

# destination prefix used to discover the DUT active forwarding paths
ROUTE_PREFIX = "192.168.8.0/25"

# packet source and destination IP addresses
DST_IP = "192.168.8.1"
SRC_IP = "1.1.1.1"


def get_available_ports(tbinfo, ptf_indices, egress_ports, status):
    """Returns available ports"""
    topo = tbinfo["topo"]["properties"]["topology"]

    host_interfaces = set(topo["host_interfaces"])
    disabled_interfaces = set(topo.get("disabled_host_interfaces", []))

    available_indices = host_interfaces - disabled_interfaces
    available_ports = {
        iface: index
        for iface, index in ptf_indices.items()
        if (
            index in available_indices
            and index not in egress_ports
            and status.get(iface, {}).get("oper_state") == "up"
        )
    }

    return available_ports


@pytest.fixture
def clean_dataplane(ptfadapter):
    """Clean PTF dataplane before and after test execution"""

    # setup
    ptfadapter.dataplane.flush()

    yield

    # teardown
    ptfadapter.dataplane.flush()


@pytest.fixture(scope="module")
def forwarding_ports(duthosts, enum_rand_one_per_hwsku_frontend_hostname, tbinfo):
    duthost = duthosts[enum_rand_one_per_hwsku_frontend_hostname]
    mg_facts = duthost.get_extended_minigraph_facts(tbinfo)
    ptf_indices = mg_facts["minigraph_ptf_indices"]

    # retrieve the active route and its nexthop interfaces from the DUT
    out = json.loads(duthost.shell('vtysh -c "show ip route {} json"'.format(ROUTE_PREFIX),
                                   verbose=False)["stdout"])
    if ROUTE_PREFIX not in out:
        pytest.skip("Route {} is not present on the DUT".format(ROUTE_PREFIX))

    # collect active egress interfaces used by the route
    egress_ifaces = {nh["interfaceName"] for nh in out[ROUTE_PREFIX][0].get("nexthops", [])
                     if nh.get("active") and "interfaceName" in nh}
    egress_ports = []
    for iface in egress_ifaces:
        # expand PortChannels into their physical member ports
        pc = mg_facts["minigraph_portchannels"].get(iface)
        if pc:
            egress_ports.extend(ptf_indices[member] for member in pc["members"])
        elif iface in ptf_indices:
            egress_ports.append(ptf_indices[iface])
    # remove duplicate PTF indices and ensure ordering
    egress_ports = sorted(set(egress_ports))
    if not egress_ports:
        pytest.skip("No active egress ports found for route {}".format(ROUTE_PREFIX))

    # to obtain real interface status in runtime
    status = duthost.show_interface(command="status")["ansible_facts"]["int_status"]

    # find available physical ports from minigraph facts
    available_ports = get_available_ports(tbinfo=tbinfo,
                                          ptf_indices=ptf_indices,
                                          egress_ports=egress_ports,
                                          status=status)

    if len(available_ports) < 2:
        pytest.skip("Not enough ports available for traffic testing")

    # select ingress and negative verification ports
    selected_ports = sorted(
        available_ports.items(),
        key=lambda item: item[1]
    )

    ingress_port = selected_ports[0][1]
    non_egress_port = selected_ports[1][1]

    return {
        "router_mac": duthost.facts["router_mac"],
        "ingress": ingress_port,
        "egress": egress_ports,
        "non_egress": non_egress_port,
    }


def build_packets(ptfadapter, ports):
    """Helper function to build the packet and expected packet"""
    pkt = testutils.simple_tcp_packet(
        eth_dst=ports["router_mac"],
        eth_src=ptfadapter.dataplane.get_mac(0, ports["ingress"]),
        ip_src=SRC_IP,
        ip_dst=DST_IP,
        ip_ttl=64,
        tcp_sport=1234,
        tcp_dport=4321,
    )
    exp_pkt = testutils.simple_tcp_packet(
        eth_dst=ports["router_mac"],
        eth_src=ports["router_mac"],
        ip_src=SRC_IP,
        ip_dst=DST_IP,
        ip_ttl=63,
        tcp_sport=1234,
        tcp_dport=4321,
    )

    # used mask to ignore fields that can be changed during routing
    exp_pkt = Mask(exp_pkt)
    exp_pkt.set_do_not_care_scapy(scapy.Ether, "dst")
    exp_pkt.set_do_not_care_scapy(scapy.Ether, "src")
    exp_pkt.set_do_not_care_scapy(scapy.IP, "chksum")
    return pkt, exp_pkt


def test_packet_forwarding(ptfadapter, forwarding_ports, clean_dataplane):
    """Verify that a routed packet is received on an expected egress port"""
    pkt, exp_pkt = build_packets(ptfadapter, forwarding_ports)

    testutils.send(ptfadapter, forwarding_ports["ingress"], pkt)
    testutils.verify_packet_any_port(
        ptfadapter, exp_pkt, ports=forwarding_ports["egress"])


def test_forwarding_negative(ptfadapter, forwarding_ports, clean_dataplane):
    """Verify that the packet is not forwarded to an unrelated port"""
    pkt, exp_pkt = build_packets(ptfadapter, forwarding_ports)

    testutils.send(ptfadapter, forwarding_ports["ingress"], pkt)
    testutils.verify_packet_any_port(ptfadapter, exp_pkt, ports=forwarding_ports["egress"])
    testutils.verify_no_packet(ptfadapter, exp_pkt, forwarding_ports["non_egress"])

